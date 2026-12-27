"""Shared operating-session paperwork packet builder for CLI and Web UI."""

from __future__ import annotations

import warnings
from typing import List, Optional, Tuple

from opstools.engine.ops_engine import OpsEngine
from opstools.engine.timetable_engine import TimetableEngine
from opstools.models.layout import Layout
from opstools.models.roster import Car
from opstools.models.waybill import (
    BadOrderRecord,
    EmptyCarRecord,
    WaybillRecord,
    infer_home_road_code,
    limit_waybills_per_car,
)
from opstools.renderers.card_renderer import (
    render_bad_orders,
    render_empty_car_bills,
    render_micromark_4cycle_waybills,
    render_micromark_empty_car_bills,
    render_micromark_waybills,
    render_prototype_waybills,
    render_sleeve_labels,
)
from opstools.renderers.dispatch_renderer import (
    render_dispatcher_train_sheet,
    render_employee_timetable,
)
from opstools.renderers.switch_list_renderer import (
    render_car_float_manifest,
    render_inventory_sheet,
    render_mole_staging_sheet,
    render_pairs_list,
    render_switch_list,
    render_yard_list,
)


def build_session_packet_items(
    layout: Layout,
    cars: List[Car],
    waybills: List[WaybillRecord],
    empty_cars: List[EmptyCarRecord],
    bad_orders: List[BadOrderRecord],
    section: str = "all",
    card_system: str = "gaming",
    label_position: str = "top",
    half_sheet: bool = False,
    max_per_car: Optional[int] = None,
    destination_shapes: bool = False,
) -> List[Tuple[str, str, str]]:
    """Build ordered ``(label, filename_stem, html)`` tuples for a session packet."""
    engine = OpsEngine(
        layout=layout,
        cars=cars,
        waybills=waybills,
        empty_cars=empty_cars,
        bad_orders=bad_orders,
    )
    items: List[Tuple[str, str, str]] = []

    if section in ("all", "ops"):
        sheets = engine.generate_all_switch_lists()
        if sheets:
            items.append(
                (
                    "Switch Lists (All Trains)",
                    "01_switch_lists",
                    render_switch_list(sheets, half_sheet=half_sheet),
                )
            )
        try:
            yard_sheet = engine.generate_yard_list()
            items.append(("Yardmaster Classification Sheet", "02_yard_list", render_yard_list(yard_sheet)))
        except Exception as exc:
            warnings.warn(f"Skipping yard list in packet: {exc}", RuntimeWarning, stacklevel=2)
        inv_sheet = engine.generate_inventory_audit()
        items.append(("Layout Car Inventory Audit", "03_inventory_audit", render_inventory_sheet(inv_sheet)))
        pairs_sheet = engine.generate_pairs_list()
        items.append(("Shipper-Consignee Pairs List", "04_pairs_list", render_pairs_list(pairs_sheet)))
        if layout.has_car_float:
            manifests = engine.generate_all_car_float_manifests()
            if manifests:
                items.append(("Marine Car Float Manifests", "05_car_float_manifests", render_car_float_manifest(manifests)))
        if layout.has_staging:
            mole_sheet = engine.generate_mole_staging_sheet()
            items.append(("Active Staging Sheet (The Mole)", "06_active_staging_sheet", render_mole_staging_sheet(mole_sheet)))

    if section in ("all", "waybills"):
        if card_system in ("gaming", "micromark") and max_per_car is not None:
            effective_waybills, effective_empties = limit_waybills_per_car(waybills, empty_cars, max_per_car)
        else:
            effective_waybills, effective_empties = waybills, empty_cars
        std_wbs = [w for w in effective_waybills if not w.is_perishable]
        per_wbs = [w for w in effective_waybills if w.is_perishable]
        home_road = infer_home_road_code(layout.railroad_name)
        home_stations = [s.name for s in layout.stations]

        def _render_wbs(wbs: List[WaybillRecord]) -> str:
            if card_system == "micromark-4cycle-duplex":
                return render_micromark_4cycle_waybills(
                    wbs,
                    double_sided=True,
                    home_stations=home_stations,
                    destination_shapes=destination_shapes,
                )
            if card_system == "micromark-4cycle":
                return render_micromark_4cycle_waybills(
                    wbs,
                    double_sided=False,
                    home_stations=home_stations,
                    destination_shapes=destination_shapes,
                )
            if card_system == "micromark":
                return render_micromark_waybills(wbs)
            return render_prototype_waybills(
                wbs,
                label_position=label_position,
                home_road=home_road,
                home_stations=home_stations,
            )

        if std_wbs:
            items.append(("Standard Freight Waybills", "07_waybills_standard", _render_wbs(std_wbs)))
        if per_wbs:
            items.append(("Perishable Reefer Waybills", "08_waybills_perishable", _render_wbs(per_wbs)))
        if effective_empties:
            if card_system.startswith("micromark"):
                mt_html = render_micromark_empty_car_bills(effective_empties)
            else:
                mt_html = render_empty_car_bills(effective_empties, label_position=label_position)
            items.append(("Empty Car Bills", "09_empty_car_bills", mt_html))
        if bad_orders:
            items.append(
                ("Bad Order Slips", "10_bad_order_slips", render_bad_orders(bad_orders, label_position=label_position))
            )
        if section == "waybills" and card_system == "gaming" and cars:
            items.append(("Sleeve Labels", "11_sleeve_labels", render_sleeve_labels(cars, label_position=label_position)))

    if section in ("all", "dispatch"):
        tt_engine = TimetableEngine(layout)
        tt = tt_engine.generate_employee_timetable()
        items.append(("Employee Timetable", "13_employee_timetable", render_employee_timetable(tt, half_sheet=half_sheet)))
        ts = tt_engine.generate_dispatcher_train_sheet()
        items.append(("Dispatcher's Train Sheet", "14_dispatcher_train_sheet", render_dispatcher_train_sheet(ts)))

    return items
