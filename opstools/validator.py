"""
Configuration Validator ("Doctor") for opsTools layout, roster, and traffic files.
Checks YAML/CSV syntax, Pydantic schemas, and cross-references with plain-English fix hints.
"""

from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
import yaml
from pydantic import BaseModel, Field, ValidationError

from opstools.models.layout import Layout, Station, TrackType
from opstools.models.roster import Car
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord, is_tank_car_aar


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
