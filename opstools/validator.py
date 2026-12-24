"""
Configuration Validator ("Doctor") for opsTools layout, roster, and traffic files.
Checks YAML/CSV syntax, Pydantic schemas, and cross-references with plain-English fix hints.
"""

import copy
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
import yaml
from pydantic import BaseModel, Field, ValidationError

from opstools.defaults import DEFAULT_WAYBILL_DATE
from opstools.models.layout import Layout, Station, TrackType
from opstools.models.roster import Car
from opstools.models.waybill import (
    WaybillRecord,
    EmptyCarRecord,
    BadOrderRecord,
    infer_home_road_code,
    is_tank_car_aar,
)


GENERIC_TRACK_NAMES = {
    "",
    "holding yard",
    "loading track",
    "loading / home route",
    "rip track",
    "team track",
    "industry spur",
    "hold",
}


class ValidationIssue(BaseModel):
    severity: Literal["error", "warning"]
    category: Literal["syntax", "schema", "cross_ref", "capacity"]
    file: Literal["layout", "trains", "roster", "traffic"]
    location: str
    message: str
    suggestion: Optional[str] = None
    fix_code: Optional[str] = None
    fix_label: Optional[str] = None
    target_tab: Optional[str] = None
    target_section: Optional[str] = None
    target_index: Optional[int] = None


class ValidationReport(BaseModel):
    issues: List[ValidationIssue] = Field(default_factory=list)
    error_count: int = 0
    warning_count: int = 0
    is_valid: bool = True
    summary: Dict[str, int] = Field(default_factory=dict)


def _match_on_layout_station(station_str: Optional[str], stations: List[Station]) -> Optional[Station]:
    if not station_str:
        return None
    raw = station_str.strip().lower()
    city = station_str.split(",")[0].strip().lower()
    for stn in stations:
        stn_lower = stn.name.strip().lower()
        if stn_lower == raw or stn_lower == city:
            return stn
    return None


def _track_exists_at_station(stn: Station, track_query: str) -> bool:
    if not stn.tracks:
        return True
    q = track_query.strip().lower()
    for trk in stn.tracks:
        t_name = trk.name.strip().lower()
        if t_name in q or q in t_name:
            return True
        if trk.industry_name:
            ind = trk.industry_name.strip().lower()
            if ind in q or q in ind:
                return True
        for spot in trk.spots:
            s_name = spot.name.strip().lower()
            if s_name and (s_name in q or q in s_name):
                return True
    return False


def _available_tracks_hint(stn: Station) -> str:
    if not stn.tracks:
        return f"Station '{stn.name}' currently has no tracks defined."
    names = [t.name for t in stn.tracks]
    return f"Available tracks at {stn.name}: {', '.join(names)}"


def _translate_pydantic_error(err: ValidationError, file_label: Literal["layout", "trains", "roster", "traffic"], prefix: str = "") -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    valid_track_types = ", ".join(t.value for t in TrackType)
    for item in err.errors():
        loc_parts = [str(p) for p in item.get("loc", [])]
        loc_str = ".".join(loc_parts)
        if prefix:
            loc_str = f"{prefix}.{loc_str}" if loc_str else prefix
        msg = item.get("msg", "Invalid value")
        suggestion: Optional[str] = None
        if loc_parts and loc_parts[-1] == "track_type":
            suggestion = f"Use one of the valid track_type values: {valid_track_types}."
        elif "missing" in item.get("type", "").lower() or "field required" in msg.lower():
            field_name = loc_parts[-1] if loc_parts else "field"
            suggestion = f"Add the required '{field_name}' field at {loc_str}."
        elif "int" in item.get("type", "").lower():
            field_name = loc_parts[-1] if loc_parts else "field"
            suggestion = f"Provide a whole number (integer) for '{field_name}'."
        issues.append(
            ValidationIssue(
                severity="error",
                category="schema",
                file=file_label,
                location=loc_str or file_label,
                message=msg,
                suggestion=suggestion,
            )
        )
    return issues


def validate_models(
    layout: Layout,
    cars: List[Car],
    waybills: List[WaybillRecord],
    empty_cars: List[EmptyCarRecord],
    bad_orders: List[BadOrderRecord],
) -> ValidationReport:
    """Runs structural and cross-reference checks across parsed opsTools models."""
    issues: List[ValidationIssue] = []

    if not layout.stations:
        issues.append(
            ValidationIssue(
                severity="warning",
                category="cross_ref",
                file="layout",
                location="stations",
                message="Layout defines no stations.",
                suggestion="Add at least one station with tracks in your layout configuration or /editor.",
                target_tab="stations",
                target_section="stations",
                target_index=0,
            )
        )

    if not cars:
        issues.append(
            ValidationIssue(
                severity="warning",
                category="cross_ref",
                file="roster",
                location="cars",
                message="Roster contains no freight cars.",
                suggestion="Add cars in roster.yaml, import a roster CSV, or use /editor.",
                target_tab="roster",
                target_section="cars",
                target_index=0,
            )
        )

    # Check roster uniqueness and build index
    roster_map: Dict[str, Car] = {}
    for idx, car in enumerate(cars):
        key = f"{car.reporting_marks.strip().upper()} {car.car_number.strip()}"
        if key in roster_map:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="cross_ref",
                    file="roster",
                    location=f"cars[{idx}] ({key})",
                    message=f"Duplicate car entry '{key}' found in roster.",
                    suggestion="Remove or renumber duplicate car records so sleeve labels stay unique.",
                    fix_code="dedupe_roster_car",
                    fix_label="Remove Duplicate Car",
                    target_tab="roster",
                    target_section="cars",
                    target_index=idx,
                )
            )
        roster_map[key] = car

    # Check trains referencing stations and staging tracks
    all_track_names = {
        trk.name.strip().lower()
        for stn in layout.stations
        for trk in stn.tracks
    }
    for idx, trn in enumerate(layout.trains):
        for stn_name in trn.stations:
            if _match_on_layout_station(stn_name, layout.stations) is None:
                available = ", ".join(s.name for s in layout.stations) or "(none)"
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="layout",
                        location=f"trains[{idx}] ({trn.name}).stations",
                        message=f"Train '{trn.name}' references unknown station '{stn_name}'.",
                        suggestion=f"Check spelling against defined stations: {available}.",
                        target_tab="trains",
                        target_section="trains",
                        target_index=idx,
                    )
                )
        if trn.staging_track and trn.staging_track.strip().lower() not in all_track_names:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="cross_ref",
                    file="layout",
                    location=f"trains[{idx}] ({trn.name}).staging_track",
                    message=f"Train '{trn.name}' references staging track '{trn.staging_track}', which was not found on any station.",
                    suggestion="Ensure staging_track matches a track name in stations[].tracks.",
                    target_tab="trains",
                    target_section="trains",
                    target_index=idx,
                )
            )

    # Check waybills
    seen_wb_nums: Dict[str, int] = {}
    for idx, wb in enumerate(waybills):
        label = wb.waybill_number or f"#{idx + 1}"
        if wb.waybill_number:
            if wb.waybill_number in seen_wb_nums:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label})",
                        message=f"Duplicate waybill_number '{wb.waybill_number}' (first seen at waybills[{seen_wb_nums[wb.waybill_number]}]).",
                        suggestion="Use unique waybill numbers so printed paperwork can be tracked unambiguously.",
                        fix_code="dedupe_waybill_number",
                        fix_label="Assign Unique Number",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
            seen_wb_nums[wb.waybill_number] = idx

        if wb.car_reporting_marks and wb.car_number:
            car_key = f"{wb.car_reporting_marks.strip().upper()} {wb.car_number.strip()}"
            matched_car = roster_map.get(car_key)
            if matched_car is None and roster_map:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label})",
                        message=f"Waybill '{label}' assigns car '{car_key}', which is not in the roster.",
                        suggestion="Add the car to the roster or update car_reporting_marks / car_number.",
                        fix_code="add_missing_car_to_roster",
                        fix_label="Add Car to Roster",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
            elif matched_car is not None and wb.car_aar_type.upper() != matched_car.aar_type.upper():
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label})",
                        message=(
                            f"Waybill '{label}' specifies car_aar_type '{wb.car_aar_type}', "
                            f"but roster car '{car_key}' has aar_type '{matched_car.aar_type}'."
                        ),
                        suggestion=f"Update car_aar_type to '{matched_car.aar_type}' or verify the assigned car.",
                        fix_code="sync_waybill_aar",
                        fix_label=f"Sync AAR to '{matched_car.aar_type}'",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )

        dest_stn = _match_on_layout_station(wb.destination_station, layout.stations)
        if dest_stn and wb.destination_track:
            trk_clean = wb.destination_track.strip().lower()
            if trk_clean not in GENERIC_TRACK_NAMES and not _track_exists_at_station(dest_stn, wb.destination_track):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).destination_track",
                        message=(
                            f"Waybill '{label}' targets track '{wb.destination_track}' at on-layout station "
                            f"'{dest_stn.name}', which does not match any track or spot there."
                        ),
                        suggestion=_available_tracks_hint(dest_stn),
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )

        # Waybill semantic / prototype sanity checks
        from opstools.importers.opsig import infer_aar_car_type

        aar = (wb.car_aar_type or "XM").strip().upper()
        comm = (wb.commodity or "").strip()
        comm_upper = comm.upper()
        inferred = infer_aar_car_type(comm)

        if is_tank_car_aar(aar) and comm_upper.startswith("EMPTY"):
            if not is_tank_car_aar(inferred):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).commodity",
                        message=(
                            f"Empty tank car waybill '{label}' ({aar}) lists incompatible prior lading '{comm}'."
                        ),
                        suggestion="Update commodity to 'EMPTY TANK CAR (LAST CONTAINED PETROLEUM PRODUCTS)'.",
                        fix_code="fix_empty_tank_lading",
                        fix_label="Fix Empty Tank Lading",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
            has_dangerous = any("DANGEROUS EMPTY" in s.upper() for s in (wb.stamps or [])) or (
                "DANGEROUS EMPTY" in (wb.special_instructions or "").upper()
            )
            if not has_dangerous:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).stamps",
                        message=f"Empty tank car waybill '{label}' ({aar}) is missing the DANGEROUS EMPTY stamp.",
                        suggestion="Add 'DANGEROUS EMPTY' to stamps.",
                        fix_code="add_dangerous_empty_stamp",
                        fix_label="Add DANGEROUS EMPTY Stamp",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
        elif comm and not comm_upper.startswith("EMPTY"):
            if is_tank_car_aar(aar) and not is_tank_car_aar(inferred):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).commodity",
                        message=f"Tank car waybill '{label}' ({aar}) is billed with non-liquid commodity '{comm}'.",
                        suggestion="Use a liquid/chemical/petroleum commodity (e.g. Fuel Oil) or assign a boxcar/flatcar.",
                        fix_code="fix_waybill_commodity",
                        fix_label="Set to Fuel Oil",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
            elif inferred == "TM" and not is_tank_car_aar(aar) and not any(
                pkg in comm.lower() for pkg in ("canned", "drummed", "bottled", "cased", "barrel", "packaged", "crated")
            ):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).car_aar_type",
                        message=f"Waybill '{label}' ships bulk liquid '{comm}' in non-tank car '{aar}'.",
                        suggestion="Assign a tank car (TM) or specify packaged/drummed goods.",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
            elif (aar == "SM" and inferred != "SM") or (inferred == "SM" and aar != "SM"):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).commodity",
                        message=f"Stock-car mismatch on waybill '{label}': car type '{aar}' with commodity '{comm}'.",
                        suggestion="Stock cars (SM) should carry livestock; non-stock cars should not.",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
            elif aar in ("RS", "RP") and inferred in ("TM", "HM", "GS", "FM", "SM"):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).commodity",
                        message=f"Refrigerator car waybill '{label}' ({aar}) is billed with incompatible '{comm}'.",
                        suggestion="Reefers (RS/RP) carry perishables or protected merchandise, not bulk/open-top/liquid freight.",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )
            elif aar in ("HM", "HT") and inferred in ("RS", "SM", "TM"):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).commodity",
                        message=f"Open hopper waybill '{label}' ({aar}) is billed with incompatible '{comm}'.",
                        suggestion="Open hoppers (HM/HT) carry coal, ore, ballast, or aggregate.",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )

            if wb.weight_lbs is not None and wb.weight_lbs <= 0 and not wb.is_mow:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"waybills[{idx}] ({label}).weight_lbs",
                        message=f"Loaded waybill '{label}' has non-positive lading weight ({wb.weight_lbs} lbs).",
                        suggestion="Enter a realistic lading weight in lbs (or mark as an EMPTY / MOW movement).",
                        target_tab="waybills",
                        target_section="waybills",
                        target_index=idx,
                    )
                )

        if (
            wb.origin_station.strip().lower() == wb.destination_station.strip().lower()
            and wb.shipper.strip().lower() == wb.consignee.strip().lower()
        ):
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="cross_ref",
                    file="traffic",
                    location=f"waybills[{idx}] ({label})",
                    message=f"Waybill '{label}' has identical origin/destination ({wb.origin_station}) and shipper/consignee ({wb.shipper}).",
                    suggestion="Update either the origin or destination so the car makes a real movement.",
                    target_tab="waybills",
                    target_section="waybills",
                    target_index=idx,
                )
            )

    # Check empty cars
    for idx, eb in enumerate(empty_cars):
        car_key = f"{eb.reporting_marks.strip().upper()} {eb.car_number.strip()}"
        matched_car = roster_map.get(car_key)
        if matched_car is None and roster_map:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="cross_ref",
                    file="traffic",
                    location=f"empty_cars[{idx}] ({car_key})",
                    message=f"Empty car bill references '{car_key}', which is not in the roster.",
                    suggestion="Add the car to roster.yaml or check reporting_marks / car_number.",
                    fix_code="add_missing_car_to_roster",
                    fix_label="Add Car to Roster",
                    target_tab="extras",
                    target_section="empty_cars",
                    target_index=idx,
                )
            )
        if is_tank_car_aar(eb.aar_type):
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="cross_ref",
                    file="traffic",
                    location=f"empty_cars[{idx}] ({car_key}).aar_type",
                    message=(
                        f"Empty tank car '{car_key}' ({eb.aar_type}) should not travel on an SP Form 151 Empty Car Bill."
                    ),
                    suggestion=(
                        "Move this empty return to 'waybills:' as a regular Freight Waybill marked "
                        "EMPTY TANK CAR (LAST CONTAINED ...) with a DANGEROUS EMPTY stamp."
                    ),
                    fix_code="empty_tank_to_waybill",
                    fix_label="Convert to Tank Waybill",
                    target_tab="extras",
                    target_section="empty_cars",
                    target_index=idx,
                )
            )
        dest_stn = _match_on_layout_station(eb.destination_station, layout.stations)
        if dest_stn and eb.destination_track:
            trk_clean = eb.destination_track.strip().lower()
            if trk_clean not in GENERIC_TRACK_NAMES and not _track_exists_at_station(dest_stn, eb.destination_track):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="cross_ref",
                        file="traffic",
                        location=f"empty_cars[{idx}] ({car_key}).destination_track",
                        message=(
                            f"Empty car bill for '{car_key}' targets '{eb.destination_track}' at "
                            f"'{dest_stn.name}', which does not match any track there."
                        ),
                        suggestion=_available_tracks_hint(dest_stn),
                        target_tab="extras",
                        target_section="empty_cars",
                        target_index=idx,
                    )
                )

    # Check bad orders
    for idx, bo in enumerate(bad_orders):
        car_key = f"{bo.reporting_marks.strip().upper()} {bo.car_number.strip()}"
        matched_car = roster_map.get(car_key)
        if matched_car is None and roster_map:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="cross_ref",
                    file="traffic",
                    location=f"bad_orders[{idx}] ({car_key})",
                    message=f"Bad order slip references '{car_key}', which is not in the roster.",
                    suggestion="Add the car to the roster or check reporting_marks / car_number.",
                    fix_code="add_missing_car_to_roster",
                    fix_label="Add Car to Roster",
                    target_tab="extras",
                    target_section="bad_orders",
                    target_index=idx,
                )
            )
        stn_setout = _match_on_layout_station(bo.station_set_out, layout.stations)
        if layout.stations and stn_setout is None:
            available = ", ".join(s.name for s in layout.stations)
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="cross_ref",
                    file="traffic",
                    location=f"bad_orders[{idx}] ({car_key}).station_set_out",
                    message=f"Bad order slip sets out '{car_key}' at unknown station '{bo.station_set_out}'.",
                    suggestion=f"Use a configured station ({available}) if it should appear on local switch lists.",
                    target_tab="extras",
                    target_section="bad_orders",
                    target_index=idx,
                )
            )

    # Check stacked/multiple waybill decks per car and layout track capacity
    from collections import Counter

    car_bill_counts: Counter = Counter()
    for wb in waybills:
        if wb.car_reporting_marks and wb.car_number:
            car_bill_counts[f"{wb.car_reporting_marks.strip().upper()} {wb.car_number.strip()}"] += 1
    for eb in empty_cars:
        car_bill_counts[f"{eb.reporting_marks.strip().upper()} {eb.car_number.strip()}"] += 1

    over_4_cars = {k: v for k, v in car_bill_counts.items() if v > 4}
    total_capacity = sum(t.capacity_cars for s in layout.stations for t in s.tracks)
    total_bills = len(waybills) + len(empty_cars)
    if over_4_cars:
        first_car, first_cnt = next(iter(over_4_cars.items()))
        issues.append(
            ValidationIssue(
                severity="warning",
                category="capacity",
                file="traffic",
                location="waybills",
                message=(
                    f"{len(over_4_cars)} car(s) have more than 4 bills (e.g. {first_car}: {first_cnt} bills; "
                    f"{total_bills} total bills)."
                ),
                suggestion="Limit each car to at most 4 bills (3 loaded waybills + 1 empty return).",
                fix_code="limit_to_4_per_car",
                fix_label="Limit to 4 Bills per Car",
                target_tab="waybills",
                target_section="waybills",
                target_index=0,
            )
        )

    if layout.stations and total_capacity > 0:
        if len(cars) > total_capacity:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    category="capacity",
                    file="roster",
                    location="cars",
                    message=(
                        f"Roster has {len(cars)} cars, which exceeds total layout track capacity ({total_capacity} cars)."
                    ),
                    suggestion="Keep active roster at ~60–75% of track capacity so crews have room to switch.",
                    target_tab="roster",
                    target_section="cars",
                    target_index=0,
                )
            )
        from opstools.engine.ops_engine import OpsEngine

        inv = OpsEngine(layout, cars=cars, waybills=waybills, empty_cars=empty_cars, bad_orders=bad_orders).generate_inventory_audit()
        stn_index_by_name = {s.name.strip().lower(): idx for idx, s in enumerate(layout.stations)}
        for alert in inv.alerts:
            if alert.alert_type == "OVER_CAPACITY":
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        category="capacity",
                        file="layout",
                        location=f"stations ({alert.station} / {alert.track_name})",
                        message=alert.message,
                        suggestion="Reassign some cars to another track/interchange or increase track capacity_cars.",
                        target_tab="stations",
                        target_section="stations",
                        target_index=stn_index_by_name.get(alert.station.strip().lower(), 0),
                    )
                )

    err_count = sum(1 for i in issues if i.severity == "error")
    warn_count = sum(1 for i in issues if i.severity == "warning")
    summary = {
        "stations": len(layout.stations),
        "tracks": sum(len(s.tracks) for s in layout.stations),
        "trains": len(layout.trains),
        "cars": len(cars),
        "waybills": len(waybills),
        "empty_cars": len(empty_cars),
        "bad_orders": len(bad_orders),
    }
    return ValidationReport(
        issues=issues,
        error_count=err_count,
        warning_count=warn_count,
        is_valid=(err_count == 0),
        summary=summary,
    )


def validate_raw_data(
    layout_data: Dict[str, Any],
    roster_data: Dict[str, Any],
    traffic_data: Dict[str, Any],
) -> ValidationReport:
    """Validates raw parsed dictionaries for layout, roster, and traffic."""
    issues: List[ValidationIssue] = []

    layout_obj: Optional[Layout] = None
    try:
        layout_obj = Layout(**(layout_data or {}))
    except ValidationError as exc:
        issues.extend(_translate_pydantic_error(exc, "layout"))

    cars_list: List[Car] = []
    raw_cars = (roster_data or {}).get("cars", [])
    if not isinstance(raw_cars, list):
        issues.append(
            ValidationIssue(
                severity="error",
                category="schema",
                file="roster",
                location="cars",
                message="'cars' must be a list of car entries.",
                suggestion="Ensure roster.yaml starts with 'cars:' followed by '- reporting_marks: ...' items.",
            )
        )
    else:
        for idx, item in enumerate(raw_cars):
            try:
                cars_list.append(Car(**(item or {})))
            except ValidationError as exc:
                issues.extend(_translate_pydantic_error(exc, "roster", prefix=f"cars[{idx}]"))

    wb_list: List[WaybillRecord] = []
    raw_wbs = (traffic_data or {}).get("waybills", [])
    if not isinstance(raw_wbs, list):
        issues.append(
            ValidationIssue(
                severity="error",
                category="schema",
                file="traffic",
                location="waybills",
                message="'waybills' must be a list of waybill entries.",
                suggestion="Ensure traffic.yaml defines 'waybills:' as a YAML list.",
            )
        )
    else:
        for idx, item in enumerate(raw_wbs):
            try:
                wb_list.append(WaybillRecord(**(item or {})))
            except ValidationError as exc:
                issues.extend(_translate_pydantic_error(exc, "traffic", prefix=f"waybills[{idx}]"))

    eb_list: List[EmptyCarRecord] = []
    raw_ebs = (traffic_data or {}).get("empty_cars", [])
    if not isinstance(raw_ebs, list):
        issues.append(
            ValidationIssue(
                severity="error",
                category="schema",
                file="traffic",
                location="empty_cars",
                message="'empty_cars' must be a list of empty car entries.",
                suggestion="Ensure traffic.yaml defines 'empty_cars:' as a YAML list.",
            )
        )
    else:
        for idx, item in enumerate(raw_ebs):
            try:
                eb_list.append(EmptyCarRecord(**(item or {})))
            except ValidationError as exc:
                issues.extend(_translate_pydantic_error(exc, "traffic", prefix=f"empty_cars[{idx}]"))

    bo_list: List[BadOrderRecord] = []
    raw_bos = (traffic_data or {}).get("bad_orders", [])
    if not isinstance(raw_bos, list):
        issues.append(
            ValidationIssue(
                severity="error",
                category="schema",
                file="traffic",
                location="bad_orders",
                message="'bad_orders' must be a list of bad order entries.",
                suggestion="Ensure traffic.yaml defines 'bad_orders:' as a YAML list.",
            )
        )
    else:
        for idx, item in enumerate(raw_bos):
            try:
                bo_list.append(BadOrderRecord(**(item or {})))
            except ValidationError as exc:
                issues.extend(_translate_pydantic_error(exc, "traffic", prefix=f"bad_orders[{idx}]"))

    if layout_obj is not None:
        cross_report = validate_models(layout_obj, cars_list, wb_list, eb_list, bo_list)
        issues.extend(cross_report.issues)
        summary = cross_report.summary
    else:
        summary = {
            "stations": 0,
            "tracks": 0,
            "trains": 0,
            "cars": len(cars_list),
            "waybills": len(wb_list),
            "empty_cars": len(eb_list),
            "bad_orders": len(bo_list),
        }

    err_count = sum(1 for i in issues if i.severity == "error")
    warn_count = sum(1 for i in issues if i.severity == "warning")
    return ValidationReport(
        issues=issues,
        error_count=err_count,
        warning_count=warn_count,
        is_valid=(err_count == 0),
        summary=summary,
    )


def _load_yaml_checked(
    path: Path,
    file_label: Literal["layout", "roster", "traffic"],
    issues: List[ValidationIssue],
) -> Optional[Dict[str, Any]]:
    if not path.exists():
        issues.append(
            ValidationIssue(
                severity="error",
                category="syntax",
                file=file_label,
                location=str(path),
                message=f"File not found: {path}",
                suggestion=f"Run 'ops init' or create {path.name} (or use 'ops serve' -> /editor).",
            )
        )
        return None
    text = path.read_text(encoding="utf-8")
    try:
        parsed = yaml.safe_load(text)
        if parsed is None:
            return {}
        if not isinstance(parsed, dict):
            issues.append(
                ValidationIssue(
                    severity="error",
                    category="syntax",
                    file=file_label,
                    location=str(path.name),
                    message=f"Expected a YAML mapping/object at the top level of {path.name}.",
                    suggestion="Check indentation and make sure top-level keys (like 'stations:' or 'cars:') end with a colon.",
                )
            )
            return None
        return parsed
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        loc = f"line {mark.line + 1}, col {mark.column + 1}" if mark else str(path.name)
        hint = "Check YAML indentation (2 spaces per level) and quotes around colons or special characters."
        if "\t" in text:
            hint = "Tab characters detected in YAML file — replace tabs with spaces (YAML requires spaces for indentation)."
        issues.append(
            ValidationIssue(
                severity="error",
                category="syntax",
                file=file_label,
                location=loc,
                message=f"YAML syntax error: {getattr(exc, 'problem', str(exc))}",
                suggestion=hint,
            )
        )
        return None


def validate_files(
    layout_path: Path,
    roster_path: Path,
    traffic_path: Path,
    trains_path: Optional[Path] = None,
) -> ValidationReport:
    """Loads YAML or CSV files from disk and returns a ValidationReport."""
    from opstools.discovery import resolve_trains_file
    from opstools.models.layout import Train

    issues: List[ValidationIssue] = []

    # Load layout (YAML or CSV)
    layout_data: Optional[Dict[str, Any]] = None
    if layout_path.suffix.lower() == ".csv":
        if not layout_path.exists():
            issues.append(
                ValidationIssue(
                    severity="error",
                    category="syntax",
                    file="layout",
                    location=str(layout_path),
                    message=f"Layout CSV file not found: {layout_path}",
                    suggestion="Verify the layout CSV path or run 'ops init --csv'.",
                )
            )
        else:
            from opstools.importers.csv_importer import import_layout_csv
            try:
                layout_obj = import_layout_csv(layout_path, trains_path=None)
                layout_data = layout_obj.model_dump()
            except Exception as exc:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        category="syntax",
                        file="layout",
                        location=str(layout_path.name),
                        message=f"Failed to parse layout CSV: {exc}",
                        suggestion="Ensure CSV headers include station_name and track_name.",
                    )
                )
    else:
        layout_data = _load_yaml_checked(layout_path, "layout", issues)

    # Load optional/separate trains file (YAML or CSV)
    resolved_trains = resolve_trains_file(layout_path, trains_path)
    if resolved_trains is not None and (trains_path is not None or resolved_trains.exists()):
        parsed_trains: Optional[List[Dict[str, Any]]] = None
        if resolved_trains.suffix.lower() == ".csv":
            if not resolved_trains.exists():
                issues.append(
                    ValidationIssue(
                        severity="error",
                        category="syntax",
                        file="trains",
                        location=str(resolved_trains),
                        message=f"Trains CSV file not found: {resolved_trains}",
                        suggestion="Verify the trains CSV path or run 'ops init --csv'.",
                    )
                )
            else:
                from opstools.importers.csv_importer import import_trains_csv
                try:
                    t_objs = import_trains_csv(resolved_trains)
                    parsed_trains = [t.model_dump(mode="json") for t in t_objs]
                except Exception as exc:
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            category="syntax",
                            file="trains",
                            location=str(resolved_trains.name),
                            message=f"Failed to parse trains CSV: {exc}",
                            suggestion="Ensure CSV headers include train_name / name.",
                        )
                    )
        else:
            trains_raw = _load_yaml_checked(resolved_trains, "trains", issues)
            if trains_raw is not None:
                raw_list = trains_raw if isinstance(trains_raw, list) else trains_raw.get("trains", [])
                if not isinstance(raw_list, list):
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            category="schema",
                            file="trains",
                            location="trains",
                            message="'trains' must be a YAML list.",
                            suggestion="Define scheduled trains as a list under 'trains:'.",
                        )
                    )
                else:
                    valid_trains = []
                    for idx, item in enumerate(raw_list):
                        try:
                            valid_trains.append(Train(**item).model_dump(mode="json"))
                        except ValidationError as exc:
                            issues.extend(_translate_pydantic_error(exc, "trains", f"trains[{idx}]"))
                    parsed_trains = valid_trains
        if parsed_trains is not None and layout_data is not None:
            layout_data["trains"] = parsed_trains

    # Load roster (YAML or CSV)
    roster_data: Optional[Dict[str, Any]] = None
    if roster_path.suffix.lower() == ".csv":
        if not roster_path.exists():
            issues.append(
                ValidationIssue(
                    severity="error",
                    category="syntax",
                    file="roster",
                    location=str(roster_path),
                    message=f"Roster CSV file not found: {roster_path}",
                    suggestion="Verify the roster CSV path or run 'ops init --csv'.",
                )
            )
        else:
            from opstools.importers.csv_importer import import_roster_csv
            try:
                cars = import_roster_csv(roster_path)
                roster_data = {"cars": [c.model_dump() for c in cars]}
            except Exception as exc:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        category="syntax",
                        file="roster",
                        location=str(roster_path.name),
                        message=f"Failed to parse roster CSV: {exc}",
                        suggestion="Ensure CSV headers include reporting_marks and car_number.",
                    )
                )
    else:
        roster_data = _load_yaml_checked(roster_path, "roster", issues)

    # Load traffic (YAML or CSV)
    traffic_data: Optional[Dict[str, Any]] = None
    if traffic_path.suffix.lower() == ".csv":
        if not traffic_path.exists():
            issues.append(
                ValidationIssue(
                    severity="error",
                    category="syntax",
                    file="traffic",
                    location=str(traffic_path),
                    message=f"Traffic CSV file not found: {traffic_path}",
                    suggestion="Verify the traffic CSV path or run 'ops init --csv'.",
                )
            )
        else:
            from opstools.importers.csv_importer import (
                import_waybills_csv,
                import_empty_cars_csv,
                import_bad_orders_csv,
            )
            try:
                wbs = import_waybills_csv(traffic_path)
                empty_csv = traffic_path.parent / "empty_cars.csv"
                bo_csv = traffic_path.parent / "bad_orders.csv"
                ebs = import_empty_cars_csv(empty_csv) if empty_csv.exists() else []
                bos = import_bad_orders_csv(bo_csv) if bo_csv.exists() else []
                traffic_data = {
                    "waybills": [w.model_dump() for w in wbs],
                    "empty_cars": [e.model_dump() for e in ebs],
                    "bad_orders": [b.model_dump() for b in bos],
                }
            except Exception as exc:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        category="syntax",
                        file="traffic",
                        location=str(traffic_path.name),
                        message=f"Failed to parse traffic CSV: {exc}",
                        suggestion="Ensure CSV headers include origin_station, destination_station, and commodity.",
                    )
                )
    else:
        traffic_data = _load_yaml_checked(traffic_path, "traffic", issues)

    if issues or layout_data is None or roster_data is None or traffic_data is None:
        # Validate whatever parsed cleanly alongside syntax/schema errors
        partial = validate_raw_data(
            layout_data or {},
            roster_data or {"cars": []},
            traffic_data or {"waybills": [], "empty_cars": [], "bad_orders": []},
        )
        all_issues = issues + [i for i in partial.issues if i.file not in {
            "layout" if layout_data is None else "",
            "roster" if roster_data is None else "",
            "traffic" if traffic_data is None else "",
        }]
        err_count = sum(1 for i in all_issues if i.severity == "error")
        warn_count = sum(1 for i in all_issues if i.severity == "warning")
        return ValidationReport(
            issues=all_issues,
            error_count=err_count,
            warning_count=warn_count,
            is_valid=(err_count == 0),
            summary=partial.summary,
        )

    return validate_raw_data(layout_data, roster_data, traffic_data)


class FixAction(BaseModel):
    fix_code: str
    description: str


class AutoFixResult(BaseModel):
    applied: List[FixAction] = Field(default_factory=list)
    layout: Dict[str, Any] = Field(default_factory=dict)
    roster: Dict[str, Any] = Field(default_factory=dict)
    traffic: Dict[str, Any] = Field(default_factory=dict)
    validation: ValidationReport


def _car_key_from_dict(marks: Optional[str], num: Optional[str]) -> Optional[str]:
    if not marks or not num:
        return None
    return f"{str(marks).strip().upper()} {str(num).strip()}"


def _next_mt_waybill_number(road: str, existing_numbers: set) -> str:
    seq = 1
    while True:
        cand = f"{road}-MT-{seq:04d}"
        if cand not in existing_numbers:
            existing_numbers.add(cand)
            return cand
        seq += 1


def _convert_empty_tank_to_waybill(
    eb: Dict[str, Any],
    layout_data: Dict[str, Any],
    waybills: List[Dict[str, Any]],
    existing_wb_nums: set,
) -> Dict[str, Any]:
    marks = str(eb.get("reporting_marks") or "").strip().upper()
    num = str(eb.get("car_number") or "").strip()
    aar = str(eb.get("aar_type") or "TM").strip().upper()
    home_road = str(eb.get("home_road") or marks or "SP").strip().upper()
    railroad_name = layout_data.get("railroad_name") or "SOUTHERN PACIFIC COMPANY"
    road = infer_home_road_code(railroad_name) or "SP"

    from opstools.importers.opsig import infer_aar_car_type

    last_comm = "PETROLEUM PRODUCTS"
    for wb in waybills:
        if (
            str(wb.get("car_reporting_marks") or "").strip().upper() == marks
            and str(wb.get("car_number") or "").strip() == num
        ):
            comm = str(wb.get("commodity") or "").strip()
            if comm and not comm.upper().startswith("EMPTY") and is_tank_car_aar(infer_aar_car_type(comm)):
                last_comm = comm.upper()
                break

    stations = layout_data.get("stations") or []
    first_station = stations[0].get("name") if stations and isinstance(stations[0], dict) else "Guadalupe, CA"
    origin_station = eb.get("billing_station") or first_station
    home_jct = eb.get("home_junction")
    route = eb.get("return_via_route") or (
        f"{road} - {home_jct} - {home_road}" if home_jct else f"{road} - RECORD RIGHTS (REVERSE ROUTE)"
    )

    wb_num = _next_mt_waybill_number(road, existing_wb_nums)
    record = WaybillRecord(
        waybill_number=wb_num,
        date=eb.get("date") or DEFAULT_WAYBILL_DATE,
        origin_road=railroad_name,
        origin_station=origin_station,
        shipper=f"Local Agent ({origin_station})",
        destination_station=eb.get("destination_station") or "Avon, CA",
        destination_track=eb.get("destination_track"),
        consignee=eb.get("private_owner") or f"{home_road} Tank Car Return / Refinery",
        route=route,
        commodity=f"EMPTY TANK CAR (LAST CONTAINED {last_comm})",
        car_reporting_marks=marks,
        car_number=num,
        car_aar_type=aar,
        weight_lbs=0,
        stamps=["DANGEROUS EMPTY"],
        special_instructions=(
            "DANGEROUS EMPTY — Return via reverse route (record rights). Retain DANGEROUS EMPTY placards."
        ),
    )
    return record.model_dump(exclude_none=True, mode="json")


def autofix_raw_data(
    layout_data: Dict[str, Any],
    roster_data: Dict[str, Any],
    traffic_data: Dict[str, Any],
    fix_code: Optional[str] = None,
    target_section: Optional[str] = None,
    target_index: Optional[int] = None,
) -> AutoFixResult:
    """
    Applies safe automatic fixes for known Doctor issues on deep-copied layout/roster/traffic dicts
    and returns the updated dicts alongside a fresh ValidationReport.
    """
    layout_copy = copy.deepcopy(layout_data or {})
    roster_copy = copy.deepcopy(roster_data or {"cars": []})
    traffic_copy = copy.deepcopy(traffic_data or {"waybills": [], "empty_cars": [], "bad_orders": []})

    cars: List[Dict[str, Any]] = roster_copy.setdefault("cars", [])
    waybills: List[Dict[str, Any]] = traffic_copy.setdefault("waybills", [])
    empty_cars: List[Dict[str, Any]] = traffic_copy.setdefault("empty_cars", [])
    bad_orders: List[Dict[str, Any]] = traffic_copy.setdefault("bad_orders", [])
    applied: List[FixAction] = []

    def _wants(code: str, section: str, idx: int) -> bool:
        if fix_code is None:
            return True
        if fix_code != code:
            return False
        if target_section is not None and target_section != section:
            return False
        if target_index is not None and target_index != idx:
            return False
        return True

    # 1. Convert empty tank cars on SP Form 151 Empty Car Bills to Freight Waybills
    existing_wb_nums = {
        str(w.get("waybill_number")).strip()
        for w in waybills
        if isinstance(w, dict) and w.get("waybill_number")
    }
    remove_eb_indices: List[int] = []
    for idx, eb in enumerate(empty_cars):
        if isinstance(eb, dict) and is_tank_car_aar(eb.get("aar_type")) and _wants("empty_tank_to_waybill", "empty_cars", idx):
            new_wb = _convert_empty_tank_to_waybill(eb, layout_copy, waybills, existing_wb_nums)
            waybills.append(new_wb)
            remove_eb_indices.append(idx)
            car_label = f"{eb.get('reporting_marks', '')} {eb.get('car_number', '')}".strip()
            applied.append(
                FixAction(
                    fix_code="empty_tank_to_waybill",
                    description=f"Converted empty tank car {car_label} ({eb.get('aar_type')}) to Freight Waybill {new_wb['waybill_number']} (DANGEROUS EMPTY).",
                )
            )
    for idx in reversed(remove_eb_indices):
        empty_cars.pop(idx)

    # 2. Remove duplicate roster cars
    seen_cars: set = set()
    remove_car_indices: List[int] = []
    for idx, c in enumerate(cars):
        if not isinstance(c, dict):
            continue
        key = _car_key_from_dict(c.get("reporting_marks"), c.get("car_number"))
        if key and key in seen_cars:
            if _wants("dedupe_roster_car", "cars", idx):
                remove_car_indices.append(idx)
                applied.append(
                    FixAction(
                        fix_code="dedupe_roster_car",
                        description=f"Removed duplicate roster entry for {key}.",
                    )
                )
        elif key:
            seen_cars.add(key)
    for idx in reversed(remove_car_indices):
        cars.pop(idx)

    # 3. Add missing cars referenced by waybills, empty_cars, or bad_orders to roster
    roster_by_key: Dict[str, Dict[str, Any]] = {}
    for c in cars:
        if isinstance(c, dict):
            k = _car_key_from_dict(c.get("reporting_marks"), c.get("car_number"))
            if k:
                roster_by_key[k] = c

    if roster_by_key:
        for section_name, items, m_field, n_field, aar_field in (
            ("waybills", waybills, "car_reporting_marks", "car_number", "car_aar_type"),
            ("empty_cars", empty_cars, "reporting_marks", "car_number", "aar_type"),
            ("bad_orders", bad_orders, "reporting_marks", "car_number", None),
        ):
            for idx, item in enumerate(items):
                if not isinstance(item, dict):
                    continue
                k = _car_key_from_dict(item.get(m_field), item.get(n_field))
                if k and k not in roster_by_key and _wants("add_missing_car_to_roster", section_name, idx):
                    marks = str(item.get(m_field)).strip().upper()
                    num = str(item.get(n_field)).strip()
                    aar = str(item.get(aar_field) or "XM").strip().upper() if aar_field else "XM"
                    new_car = {
                        "reporting_marks": marks,
                        "car_number": num,
                        "aar_type": aar,
                        "home_road": str(item.get("home_road") or marks).strip().upper(),
                    }
                    cars.append(new_car)
                    roster_by_key[k] = new_car
                    applied.append(
                        FixAction(
                            fix_code="add_missing_car_to_roster",
                            description=f"Added missing car {k} ({aar}) to roster.",
                        )
                    )

    # 4. Sync mismatched waybill car_aar_type with roster
    for idx, wb in enumerate(waybills):
        if not isinstance(wb, dict):
            continue
        k = _car_key_from_dict(wb.get("car_reporting_marks"), wb.get("car_number"))
        matched = roster_by_key.get(k) if k else None
        if matched and str(wb.get("car_aar_type") or "").upper() != str(matched.get("aar_type") or "").upper():
            if _wants("sync_waybill_aar", "waybills", idx):
                old_aar = wb.get("car_aar_type")
                new_aar = matched["aar_type"]
                wb["car_aar_type"] = new_aar
                applied.append(
                    FixAction(
                        fix_code="sync_waybill_aar",
                        description=f"Updated waybill {wb.get('waybill_number') or idx + 1} car_aar_type from {old_aar} to {new_aar} for {k}.",
                    )
                )

    # 5. Deduplicate waybill_number
    seen_wb: set = set()
    all_wb = {
        str(w.get("waybill_number")).strip()
        for w in waybills
        if isinstance(w, dict) and w.get("waybill_number")
    }
    for idx, wb in enumerate(waybills):
        if not isinstance(wb, dict) or not wb.get("waybill_number"):
            continue
        num_str = str(wb["waybill_number"]).strip()
        if num_str in seen_wb:
            if _wants("dedupe_waybill_number", "waybills", idx):
                suffix = 2
                cand = f"{num_str}-{suffix}"
                while cand in all_wb:
                    suffix += 1
                    cand = f"{num_str}-{suffix}"
                wb["waybill_number"] = cand
                all_wb.add(cand)
                seen_wb.add(cand)
                applied.append(
                    FixAction(
                        fix_code="dedupe_waybill_number",
                        description=f"Renamed duplicate waybill_number '{num_str}' at waybills[{idx}] to '{cand}'.",
                    )
                )
        else:
            seen_wb.add(num_str)

    # 5b. Fix waybill commodity / empty tank lading / DANGEROUS EMPTY stamp issues
    from opstools.importers.opsig import infer_aar_car_type

    for idx, wb in enumerate(waybills):
        if not isinstance(wb, dict):
            continue
        aar = str(wb.get("car_aar_type") or "XM").strip().upper()
        comm = str(wb.get("commodity") or "").strip()
        comm_upper = comm.upper()
        inferred = infer_aar_car_type(comm)
        wb_lbl = wb.get("waybill_number") or idx + 1

        if is_tank_car_aar(aar) and comm_upper.startswith("EMPTY"):
            if not is_tank_car_aar(inferred) and _wants("fix_empty_tank_lading", "waybills", idx):
                wb["commodity"] = "EMPTY TANK CAR (LAST CONTAINED PETROLEUM PRODUCTS)"
                applied.append(
                    FixAction(
                        fix_code="fix_empty_tank_lading",
                        description=f"Updated empty tank car waybill {wb_lbl} lading to PETROLEUM PRODUCTS.",
                    )
                )
            stamps = list(wb.get("stamps") or [])
            instr = str(wb.get("special_instructions") or "")
            if not any("DANGEROUS EMPTY" in str(s).upper() for s in stamps) and "DANGEROUS EMPTY" not in instr.upper():
                if _wants("add_dangerous_empty_stamp", "waybills", idx):
                    stamps.append("DANGEROUS EMPTY")
                    wb["stamps"] = stamps
                    applied.append(
                        FixAction(
                            fix_code="add_dangerous_empty_stamp",
                            description=f"Added DANGEROUS EMPTY stamp to empty tank car waybill {wb_lbl}.",
                        )
                    )
        elif comm and not comm_upper.startswith("EMPTY") and is_tank_car_aar(aar) and not is_tank_car_aar(inferred):
            if _wants("fix_waybill_commodity", "waybills", idx):
                wb["commodity"] = "Fuel Oil"
                applied.append(
                    FixAction(
                        fix_code="fix_waybill_commodity",
                        description=f"Updated tank car waybill {wb_lbl} commodity from '{comm}' to 'Fuel Oil'.",
                    )
                )

    # 6. Trim extra stacked decks (keep at most 1 active bill per physical car)
    from collections import Counter

    bill_counts: Counter = Counter()
    for wb in waybills:
        if isinstance(wb, dict):
            k = _car_key_from_dict(wb.get("car_reporting_marks"), wb.get("car_number"))
            if k:
                bill_counts[k] += 1
    for eb in empty_cars:
        if isinstance(eb, dict):
            k = _car_key_from_dict(eb.get("reporting_marks"), eb.get("car_number"))
            if k:
                bill_counts[k] += 1

    has_over_4 = any(v > 4 for v in bill_counts.values())
    if fix_code == "limit_to_4_per_car" or (fix_code is None and has_over_4):
        eb_cars = {
            _car_key_from_dict(eb.get("reporting_marks"), eb.get("car_number"))
            for eb in empty_cars
            if isinstance(eb, dict)
        }
        eb_cars.discard(None)

        wb_kept_counts: Counter = Counter()
        kept_wbs = []
        removed_wbs = 0
        for wb in waybills:
            if isinstance(wb, dict):
                k = _car_key_from_dict(wb.get("car_reporting_marks"), wb.get("car_number"))
                if k:
                    wb_limit = 3 if k in eb_cars else 4
                    if wb_kept_counts[k] >= wb_limit:
                        removed_wbs += 1
                        continue
                    wb_kept_counts[k] += 1
            kept_wbs.append(wb)

        seen_eb_cars: set = set()
        kept_ebs = []
        removed_ebs = 0
        for eb in empty_cars:
            if isinstance(eb, dict):
                k = _car_key_from_dict(eb.get("reporting_marks"), eb.get("car_number"))
                if k:
                    if k in seen_eb_cars or wb_kept_counts[k] >= 4:
                        removed_ebs += 1
                        continue
                    seen_eb_cars.add(k)
            kept_ebs.append(eb)

        if removed_wbs > 0 or removed_ebs > 0:
            waybills = kept_wbs
            empty_cars = kept_ebs
            traffic_copy["waybills"] = kept_wbs
            traffic_copy["empty_cars"] = kept_ebs
            applied.append(
                FixAction(
                    fix_code="limit_to_4_per_car",
                    description=(
                        f"Trimmed {removed_wbs} extra waybill(s) and {removed_ebs} extra empty bill(s) "
                        "to limit each car to at most 4 bills."
                    ),
                )
            )

    if fix_code == "trim_extra_decks":
        seen_active = set()
        for bo in bad_orders:
            if isinstance(bo, dict):
                k = _car_key_from_dict(bo.get("reporting_marks"), bo.get("car_number"))
                if k:
                    seen_active.add(k)

        kept_wbs = []
        removed_wbs = 0
        for wb in waybills:
            if isinstance(wb, dict):
                k = _car_key_from_dict(wb.get("car_reporting_marks"), wb.get("car_number"))
                if k:
                    if k in seen_active:
                        removed_wbs += 1
                        continue
                    seen_active.add(k)
            kept_wbs.append(wb)

        kept_ebs = []
        removed_ebs = 0
        for eb in empty_cars:
            if isinstance(eb, dict):
                k = _car_key_from_dict(eb.get("reporting_marks"), eb.get("car_number"))
                if k:
                    if k in seen_active:
                        removed_ebs += 1
                        continue
                    seen_active.add(k)
            kept_ebs.append(eb)

        if removed_wbs > 0 or removed_ebs > 0:
            traffic_copy["waybills"] = kept_wbs
            traffic_copy["empty_cars"] = kept_ebs
            applied.append(
                FixAction(
                    fix_code="trim_extra_decks",
                    description=(
                        f"Trimmed {removed_wbs} extra waybill(s) and {removed_ebs} extra empty bill(s) "
                        "to keep 1 active bill per car."
                    ),
                )
            )

    validation = validate_raw_data(layout_copy, roster_copy, traffic_copy)
    return AutoFixResult(
        applied=applied,
        layout=layout_copy,
        roster=roster_copy,
        traffic=traffic_copy,
        validation=validation,
    )


def autofix_files(
    layout_path: Path,
    roster_path: Path,
    traffic_path: Path,
    trains_path: Optional[Path] = None,
) -> AutoFixResult:
    """Loads YAML workspace files, applies safe automatic fixes, writes updated YAML, and returns AutoFixResult."""
    if roster_path.suffix.lower() == ".csv" or traffic_path.suffix.lower() == ".csv":
        raise ValueError("Automatic --fix only supports YAML roster and traffic files (not CSV).")

    from opstools.discovery import resolve_trains_file

    layout_data = yaml.safe_load(layout_path.read_text(encoding="utf-8")) or {}
    resolved_trains = resolve_trains_file(layout_path, trains_path)
    if resolved_trains is not None and resolved_trains.exists() and resolved_trains.suffix.lower() != ".csv":
        trains_raw = yaml.safe_load(resolved_trains.read_text(encoding="utf-8")) or {}
        if isinstance(trains_raw, list):
            layout_data["trains"] = trains_raw
        elif isinstance(trains_raw, dict) and "trains" in trains_raw:
            layout_data["trains"] = trains_raw["trains"]

    roster_data = yaml.safe_load(roster_path.read_text(encoding="utf-8")) or {"cars": []}
    traffic_data = yaml.safe_load(traffic_path.read_text(encoding="utf-8")) or {
        "waybills": [],
        "empty_cars": [],
        "bad_orders": [],
    }

    result = autofix_raw_data(layout_data, roster_data, traffic_data)
    if result.applied:
        applied_codes = {a.fix_code for a in result.applied}
        if applied_codes & {"add_missing_car_to_roster", "dedupe_roster_car"}:
            roster_path.write_text(yaml.safe_dump(result.roster, sort_keys=False), encoding="utf-8")
        if applied_codes & {
            "empty_tank_to_waybill",
            "sync_waybill_aar",
            "dedupe_waybill_number",
            "trim_extra_decks",
            "limit_to_4_per_car",
            "fix_empty_tank_lading",
            "add_dangerous_empty_stamp",
            "fix_waybill_commodity",
        }:
            traffic_path.write_text(yaml.safe_dump(result.traffic, sort_keys=False), encoding="utf-8")

    return result
