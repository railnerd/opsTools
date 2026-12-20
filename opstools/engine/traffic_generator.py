"""Local, bridge/overhead, and session traffic bundle generators for opsTools."""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple

from opstools.defaults import DEFAULT_WAYBILL_DATE
from opstools.importers.opsig import (
    OpSigIndustry,
    infer_aar_car_type,
    search_opsig,
)
from opstools.models.layout import Layout, Track, TrackType, Station
from opstools.models.roster import Car
from opstools.models.waybill import (
    BadOrderRecord,
    EmptyCarRecord,
    OverlaySlipRecord,
    WaybillRecord,
    infer_home_road_code,
)

_PERISHABLE_KEYWORDS = (
    "produce",
    "fruit",
    "vegetable",
    "celery",
    "lettuce",
    "orange",
    "citrus",
    "meat",
    "dairy",
    "butter",
    "cheese",
    "fish",
    "frozen",
    "ice",
    "beer",
    "wine",
    "perishable",
)

_FALLBACK_BRIDGE_SHIPMENTS: List[Tuple[str, str, str, str, str, str, str, str]] = [
    ("Weyerhaeuser Timber", "Klamath Falls, OR", "GN", "Pacific Lumber Supply", "Phoenix, AZ", "ATSF", "Finished Lumber", "XM"),
    ("Libby McNeill & Libby", "Yakima, WA", "NP", "Southwest Grocery Co.", "El Paso, TX", "TNO", "Canned Fruit", "XM"),
    ("Kaiser Steel Corp.", "Fontana, CA", "ATSF", "Bethlehem Fabricators", "Seattle, WA", "UP", "Structural Steel", "FM"),
    ("PFE Cold Storage", "Fresno, CA", "ATSF", "Midwest Produce Mart", "Kansas City, MO", "MP", "Fresh Grapes", "RS"),
    ("Crown Zellerbach", "Camas, WA", "SP&S", "Desert Press & Box", "Tucson, AZ", "SP", "Newsprint Rolls", "XM"),
    ("General Mills", "Ogden, UT", "UP", "Coast Baking Co.", "Los Angeles, CA", "PE", "Bulk Flour", "LO"),
]


def _is_perishable_load(commodity: str, aar_type: str) -> bool:
    if aar_type == "RS":
        return True
    low = commodity.lower()
    return any(kw in low for kw in _PERISHABLE_KEYWORDS)


def _pick_car_for_aar(
    cars: Optional[List[Car]],
    aar_type: str,
    rng: random.Random,
) -> Optional[Car]:
    if not cars:
        return None
    matching = [c for c in cars if c.aar_type == aar_type]
    if matching:
        return rng.choice(matching)
    return rng.choice(cars)


def _format_station_label(station: Station) -> str:
    return station.name


def generate_local_traffic(
    layout: Layout,
    cars: Optional[List[Car]] = None,
    count: int = 6,
    date_str: str = DEFAULT_WAYBILL_DATE,
    seed: Optional[int] = None,
) -> Dict[str, List]:
    """Generate on-layout <-> on-layout local freight waybills.

    Pairs shipping industries/tracks on the layout with receiving industries/tracks
    on the layout, prioritizing commodity matches and cross-station moves.
    """
    rng = random.Random(seed)
    waybills: List[WaybillRecord] = []
    if count <= 0:
        return {"waybills": [], "empty_cars": [], "bad_orders": [], "overlay_slips": []}

    active_types = (
        TrackType.INDUSTRY,
        TrackType.TEAM,
        TrackType.INTERCHANGE,
        TrackType.CAR_FLOAT,
    )
    shippers: List[Tuple[Station, Track, str]] = []
    receivers: List[Tuple[Station, Track, str]] = []
    any_receivers: List[Tuple[Station, Track]] = []

    for station in layout.stations:
        for track in station.tracks:
            if track.track_type not in active_types:
                continue
            for comm in track.commodities_shipped:
                shippers.append((station, track, comm))
            if track.commodities_received:
                any_receivers.append((station, track))
                for comm in track.commodities_received:
                    receivers.append((station, track, comm))

    if not shippers:
        return {"waybills": [], "empty_cars": [], "bad_orders": [], "overlay_slips": []}

    if not any_receivers:
        # Fall back to any non-yard/non-main track on the layout so local moves still work
        for station in layout.stations:
            for track in station.tracks:
                if track.track_type in active_types:
                    any_receivers.append((station, track))

    home_road = infer_home_road_code(layout.railroad_name) or "SP"
    pairs: List[Tuple[Station, Track, str, Station, Track]] = []

    # 1. Exact or keyword commodity matches between distinct tracks
    for s_stn, s_trk, s_comm in shippers:
        s_low = s_comm.lower()
        s_words = {w for w in s_low.replace(",", " ").split() if len(w) > 3}
        for r_stn, r_trk, r_comm in receivers:
            if r_trk is s_trk:
                continue
            r_low = r_comm.lower()
            r_words = {w for w in r_low.replace(",", " ").split() if len(w) > 3}
            if s_low == r_low or s_low in r_low or r_low in s_low or (s_words & r_words):
                pairs.append((s_stn, s_trk, s_comm, r_stn, r_trk))

    # 2. Fallback: pair any shipper with a different track (preferring another station)
    if not pairs:
        for s_stn, s_trk, s_comm in shippers:
            diff_station = [(r_stn, r_trk) for r_stn, r_trk in any_receivers if r_trk is not s_trk and r_stn.name != s_stn.name]
            candidates = diff_station or [(r_stn, r_trk) for r_stn, r_trk in any_receivers if r_trk is not s_trk]
            for r_stn, r_trk in candidates:
                pairs.append((s_stn, s_trk, s_comm, r_stn, r_trk))

    if not pairs:
        return {"waybills": [], "empty_cars": [], "bad_orders": [], "overlay_slips": []}

    rng.shuffle(pairs)
    for i in range(count):
        s_stn, s_trk, comm, r_stn, r_trk = pairs[i % len(pairs)]
        aar_type = infer_aar_car_type(comm)
        chosen_car = _pick_car_for_aar(cars, aar_type, rng)
        is_perish = _is_perishable_load(comm, aar_type)

        wb = WaybillRecord(
            waybill_number=f"L-{91001 + i}",
            date=date_str,
            reporting_marks=chosen_car.reporting_marks if chosen_car else home_road,
            car_number=chosen_car.car_number if chosen_car else str(40100 + i),
            car_aar_type=chosen_car.aar_type if chosen_car else aar_type,
            origin_station=_format_station_label(s_stn),
            shipper=s_trk.name,
            destination_station=_format_station_label(r_stn),
            consignee=r_trk.name,
            route=home_road,
            commodity=comm,
            is_perishable=is_perish,
            remarks="Local on-layout shipment",
            cycle_index=1,
        )
        waybills.append(wb)

    return {
        "waybills": waybills,
        "empty_cars": [],
        "bad_orders": [],
        "overlay_slips": [],
    }


def _dedupe_route(parts: List[str]) -> str:
    cleaned: List[str] = []
    for p in parts:
        token = (p or "").strip()
        if token and (not cleaned or cleaned[-1] != token):
            cleaned.append(token)
    return "-".join(cleaned)


def generate_bridge_traffic(
    layout: Layout,
    opsig_records: Optional[List[OpSigIndustry]] = None,
    cars: Optional[List[Car]] = None,
    count: int = 6,
    max_year: Optional[int] = None,
    date_str: str = DEFAULT_WAYBILL_DATE,
    seed: Optional[int] = None,
) -> Dict[str, List]:
    """Generate off-layout <-> off-layout bridge (overhead) freight waybills."""
    rng = random.Random(seed)
    waybills: List[WaybillRecord] = []
    if count <= 0:
        return {"waybills": [], "empty_cars": [], "bad_orders": [], "overlay_slips": []}

    home_road = infer_home_road_code(layout.railroad_name) or "SP"
    pool: List[OpSigIndustry] = []
    if opsig_records:
        pool = search_opsig(opsig_records, max_year=max_year, prototype_only=True)
        if not pool:
            pool = list(opsig_records)

    shippers = [r for r in pool if (r.direction or "").upper().startswith("S")]
    receivers = [r for r in pool if (r.direction or "").upper().startswith("R")]

    if shippers and receivers:
        for i in range(count):
            s_rec = rng.choice(shippers)
            comm = s_rec.commodity or "General Merchandise"
            kw = comm.split(",")[0].split()[0] if comm else ""
            matching_rec = [
                r
                for r in receivers
                if (r.city != s_rec.city or r.state != s_rec.state)
                and (not kw or kw.lower() in (r.commodity or "").lower())
            ]
            if not matching_rec:
                matching_rec = [
                    r for r in receivers if (r.city != s_rec.city or r.state != s_rec.state)
                ] or receivers
            r_rec = rng.choice(matching_rec)

            aar_type = infer_aar_car_type(comm)
            chosen_car = _pick_car_for_aar(cars, aar_type, rng)
            route_str = _dedupe_route([s_rec.clean_railroad, home_road, r_rec.clean_railroad])
            is_perish = _is_perishable_load(comm, aar_type)

            wb = WaybillRecord(
                waybill_number=f"B-{92001 + i}",
                date=date_str,
                reporting_marks=chosen_car.reporting_marks if chosen_car else s_rec.clean_railroad,
                car_number=chosen_car.car_number if chosen_car else str(62000 + i),
                car_aar_type=chosen_car.aar_type if chosen_car else aar_type,
                origin_station=s_rec.station_state or "Portland, OR",
                shipper=s_rec.industry_name,
                destination_station=r_rec.station_state or "Tucson, AZ",
                consignee=r_rec.industry_name,
                route=route_str,
                commodity=comm,
                is_perishable=is_perish,
                remarks="Bridge / overhead traffic",
                cycle_index=1,
            )
            waybills.append(wb)
    else:
        for i in range(count):
            shipper, orig, orig_rr, consignee, dest, dest_rr, comm, aar_type = _FALLBACK_BRIDGE_SHIPMENTS[
                i % len(_FALLBACK_BRIDGE_SHIPMENTS)
            ]
            chosen_car = _pick_car_for_aar(cars, aar_type, rng)
            route_str = _dedupe_route([orig_rr, home_road, dest_rr])
            is_perish = _is_perishable_load(comm, aar_type)

            wb = WaybillRecord(
                waybill_number=f"B-{92001 + i}",
                date=date_str,
                reporting_marks=chosen_car.reporting_marks if chosen_car else orig_rr,
                car_number=chosen_car.car_number if chosen_car else str(62000 + i),
                car_aar_type=chosen_car.aar_type if chosen_car else aar_type,
                origin_station=orig,
                shipper=shipper,
                destination_station=dest,
                consignee=consignee,
                route=route_str,
                commodity=comm,
                is_perishable=is_perish,
                remarks="Bridge / overhead traffic",
                cycle_index=1,
            )
            waybills.append(wb)

    return {
        "waybills": waybills,
        "empty_cars": [],
        "bad_orders": [],
        "overlay_slips": [],
    }


def _coerce_model(item: Any, model_cls):
    if isinstance(item, model_cls):
        return item
    if isinstance(item, dict):
        return model_cls(**item)
    return item


def merge_traffic_bundles(
    *bundles: Dict[str, List],
    deduplicate_waybill_numbers: bool = True,
) -> Dict[str, List]:
    """Concatenate multiple traffic bundles (waybills, empty_cars, bad_orders, overlay_slips)."""
    waybills: List[WaybillRecord] = []
    empty_cars: List[EmptyCarRecord] = []
    bad_orders: List[BadOrderRecord] = []
    overlay_slips: List[OverlaySlipRecord] = []
    seen_wb_nums: Dict[str, int] = {}

    for bundle in bundles:
        if not bundle:
            continue
        for raw_wb in bundle.get("waybills") or []:
            wb = _coerce_model(raw_wb, WaybillRecord)
            if deduplicate_waybill_numbers and wb.waybill_number:
                base = wb.waybill_number
                count = seen_wb_nums.get(base, 0) + 1
                seen_wb_nums[base] = count
                if count > 1:
                    wb = wb.model_copy(update={"waybill_number": f"{base}-{count}"})
            waybills.append(wb)

        for raw_eb in bundle.get("empty_cars") or []:
            empty_cars.append(_coerce_model(raw_eb, EmptyCarRecord))
        for raw_bo in bundle.get("bad_orders") or []:
            bad_orders.append(_coerce_model(raw_bo, BadOrderRecord))
        for raw_ov in bundle.get("overlay_slips") or []:
            overlay_slips.append(_coerce_model(raw_ov, OverlaySlipRecord))

    return {
        "waybills": waybills,
        "empty_cars": empty_cars,
        "bad_orders": bad_orders,
        "overlay_slips": overlay_slips,
    }
