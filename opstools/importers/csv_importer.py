"""
Spreadsheet (CSV) import and export helpers for opsTools.
Supports rolling stock rosters, loaded waybills, empty car bills, bad orders,
layout stations/tracks, and scheduled trains for Excel, Apple Numbers, and Google Sheets.
"""

import csv
import io
import re
from pathlib import Path
from typing import Dict, List, Optional

from opstools.defaults import (
    DEFAULT_CHIEF_DISPATCHER,
    DEFAULT_DIVISION_NAME,
    DEFAULT_ERA,
    DEFAULT_ISSUE_DATE,
    DEFAULT_SESSION_DATE,
    DEFAULT_WAYBILL_DATE,
)
from opstools.models.layout import Layout, Spot, Station, Track, TrackType, Train
from opstools.models.roster import Car
from opstools.models.waybill import BadOrderRecord, EmptyCarRecord, WaybillRecord


def _norm_key(k: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (k or "").lower())


def _pick(row_norm: Dict[str, str], aliases: List[str], default: Optional[str] = None) -> Optional[str]:
    for alias in aliases:
        val = row_norm.get(_norm_key(alias))
        if val is not None and val.strip() != "":
            return val.strip()
    return default


def _parse_int(val: Optional[str], default: int) -> int:
    if not val:
        return default
    m = re.search(r"(-?\d+)", str(val))
    return int(m.group(1)) if m else default


def _parse_float(val: Optional[str], default: Optional[float] = None) -> Optional[float]:
    if not val:
        return default
    m = re.search(r"(-?\d+(?:\.\d+)?)", str(val))
    return float(m.group(1)) if m else default


def _parse_bool(val: Optional[str], default: bool = False) -> bool:
    if val is None or val.strip() == "":
        return default
    v = val.strip().lower()
    if v in ("1", "true", "yes", "y", "on"):
        return True
    if v in ("0", "false", "no", "n", "off"):
        return False
    return default


def _parse_list(val: Optional[str]) -> List[str]:
    if not val or not val.strip():
        return []
    raw = val.strip()
    if ";" in raw or "|" in raw:
        parts = re.split(r"[;|]", raw)
    else:
        parts = raw.split(",")
    return [p.strip() for p in parts if p.strip()]


def _parse_spots(val: Optional[str]) -> List[Spot]:
    items = _parse_list(val)
    spots: List[Spot] = []
    for item in items:
        if ":" in item:
            name, desc = item.split(":", 1)
            spots.append(Spot(name=name.strip(), description=desc.strip() or None))
        else:
            spots.append(Spot(name=item))
    return spots


def _read_csv_text(path: Path) -> str:
    raw_bytes = path.read_bytes()
    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw_bytes.decode("latin-1")


def _write_csv_rows(headers: List[str], rows: List[List[object]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 1. Roster CSV Import / Export
# ---------------------------------------------------------------------------


def import_roster_csv_text(text: str) -> List[Car]:
    """Parses rolling stock cars from CSV text."""
    reader = csv.DictReader(text.splitlines())
    cars: List[Car] = []

    for row in reader:
        row_norm = {_norm_key(k): (v or "") for k, v in row.items() if k}
        marks = _pick(row_norm, ["reporting_marks", "reportingmarks", "marks", "initials", "road", "roadname"])
        number = _pick(row_norm, ["car_number", "carnumber", "number", "roadnumber", "num", "no"])
        if not marks or not number:
            continue

        aar = _pick(row_norm, ["aar_type", "aartype", "aar", "type", "cartype", "kind"], "XM")
        length_str = _pick(row_norm, ["length", "lengthft", "len"], "40")
        desc = _pick(row_norm, ["car_type_desc", "description", "desc", "class"])
        color = _pick(row_norm, ["color", "paint"])
        notes = _pick(row_norm, ["notes", "remarks", "comment", "comments"])
        home_road = _pick(row_norm, ["home_road", "homeroad", "owner"], marks)
        home_div = _pick(row_norm, ["home_division", "homedivision", "division", "pool"])
        return_jct = _pick(row_norm, ["empty_return_junction", "returnjunction", "junction"])
        built = _pick(row_norm, ["built_date", "built", "blt", "date"])
        capy_str = _pick(row_norm, ["capacity_tons", "capacity", "capy", "tons"], "50")

        cars.append(
            Car(
                reporting_marks=marks.upper(),
                car_number=number,
                aar_type=aar.upper(),
                length=_parse_int(length_str, 40),
                car_type_desc=desc,
                color=color,
                notes=notes,
                home_road=home_road,
                home_division=home_div,
                empty_return_junction=return_jct,
                built_date=built,
                capacity_tons=_parse_int(capy_str, 50),
            )
        )

    return cars


def import_roster_csv(path: Path) -> List[Car]:
    """
    Imports rolling stock cars from a CSV file (such as Excel, Apple Numbers,
    Google Sheets, or JMRI OperationsPro roster exports).
    Supports flexible column header names.
    """
    return import_roster_csv_text(_read_csv_text(path))


def roster_to_csv_text(cars: List[Car]) -> str:
    headers = [
        "reporting_marks",
        "car_number",
        "aar_type",
        "length",
        "car_type_desc",
        "color",
        "notes",
        "home_road",
        "home_division",
        "empty_return_junction",
        "built_date",
        "capacity_tons",
    ]
    rows = [
        [
            c.reporting_marks,
            c.car_number,
            c.aar_type,
            c.length,
            c.car_type_desc,
            c.color,
            c.notes,
            c.home_road,
            c.home_division,
            c.empty_return_junction,
            c.built_date,
            c.capacity_tons,
        ]
        for c in cars
    ]
    return _write_csv_rows(headers, rows)


def export_roster_csv(cars: List[Car], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(roster_to_csv_text(cars), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# 2. Loaded Waybills CSV Import / Export
# ---------------------------------------------------------------------------


def import_waybills_csv_text(text: str) -> List[WaybillRecord]:
    """Parses loaded freight waybills from CSV text."""
    reader = csv.DictReader(text.splitlines())
    waybills: List[WaybillRecord] = []

    seq = 1001
    for row in reader:
        row_norm = {_norm_key(k): (v or "") for k, v in row.items() if k}
        orig_stn = _pick(row_norm, ["origin_station", "originstation", "from", "fromstation", "origin"])
        dest_stn = _pick(row_norm, ["destination_station", "destinationstation", "to", "tostation", "destination"])
        commodity = _pick(row_norm, ["commodity", "lading", "cargo", "contents", "product"])
        if not orig_stn or not dest_stn or not commodity:
            continue

        wb_no = _pick(row_norm, ["waybill_number", "waybillno", "wbno", "number"], f"WB-{seq}")
        date = _pick(row_norm, ["date", "billingdate"], DEFAULT_WAYBILL_DATE)
        orig_road = _pick(row_norm, ["origin_road", "originroad", "carrier", "railroad"], "SOUTHERN PACIFIC COMPANY")
        shipper = _pick(row_norm, ["shipper", "sender", "fromindustry"], "Local Shipper")
        dest_trk = _pick(row_norm, ["destination_track", "destinationtrack", "track", "spot"])
        consignee = _pick(row_norm, ["consignee", "receiver", "toindustry"], "Local Consignee")
        route = _pick(row_norm, ["route", "routing", "via"], "Direct")
        car_marks = _pick(row_norm, ["car_reporting_marks", "reportingmarks", "carmarks", "initials"])
        car_num = _pick(row_norm, ["car_number", "carnumber", "carno"])
        car_aar = _pick(row_norm, ["car_aar_type", "aartype", "aar", "type"], "XM")
        weight_str = _pick(row_norm, ["weight_lbs", "weight", "lbs"], "42000")
        instructions = _pick(row_norm, ["special_instructions", "instructions", "notes", "remarks"])

        waybills.append(
            WaybillRecord(
                waybill_number=wb_no,
                date=date,
                origin_road=orig_road,
                origin_station=orig_stn,
                shipper=shipper,
                destination_station=dest_stn,
                destination_track=dest_trk,
                consignee=consignee,
                route=route,
                commodity=commodity,
                car_reporting_marks=car_marks.upper() if car_marks else None,
                car_number=car_num,
                car_aar_type=car_aar.upper(),
                weight_lbs=_parse_int(weight_str, 42000),
                special_instructions=instructions,
            )
        )
        seq += 1

    return waybills


def import_waybills_csv(path: Path) -> List[WaybillRecord]:
    """Imports loaded freight waybills from a CSV spreadsheet."""
    return import_waybills_csv_text(_read_csv_text(path))


def waybills_to_csv_text(waybills: List[WaybillRecord]) -> str:
    headers = [
        "waybill_number",
        "date",
        "origin_road",
        "origin_station",
        "shipper",
        "destination_station",
        "destination_track",
        "consignee",
        "route",
        "commodity",
        "car_reporting_marks",
        "car_number",
        "car_aar_type",
        "weight_lbs",
        "special_instructions",
    ]
    rows = [
        [
            w.waybill_number,
            w.date,
            w.origin_road,
            w.origin_station,
            w.shipper,
            w.destination_station,
            w.destination_track,
            w.consignee,
            w.route,
            w.commodity,
            w.car_reporting_marks,
            w.car_number,
            w.car_aar_type,
            w.weight_lbs,
            w.special_instructions,
        ]
        for w in waybills
    ]
    return _write_csv_rows(headers, rows)


def export_waybills_csv(waybills: List[WaybillRecord], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(waybills_to_csv_text(waybills), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# 3. Empty Car Bills (SP Form 151) CSV Import / Export
# ---------------------------------------------------------------------------


def import_empty_cars_csv_text(text: str) -> List[EmptyCarRecord]:
    """Parses empty car bills from CSV text."""
    reader = csv.DictReader(text.splitlines())
    empty_cars: List[EmptyCarRecord] = []

    for row in reader:
        row_norm = {_norm_key(k): (v or "") for k, v in row.items() if k}
        marks = _pick(row_norm, ["reporting_marks", "reportingmarks", "marks", "initials", "road"])
        number = _pick(row_norm, ["car_number", "carnumber", "number", "roadnumber", "no"])
        dest_stn = _pick(row_norm, ["destination_station", "destinationstation", "to", "destination"])
        if not marks or not number or not dest_stn:
            continue

        aar = _pick(row_norm, ["aar_type", "aartype", "aar", "type"], "XM")
        home_road = _pick(row_norm, ["home_road", "homeroad", "owner"], marks)
        home_jct = _pick(row_norm, ["home_junction", "homejunction", "junction"], "Home Junction")
        dest_trk = _pick(row_norm, ["destination_track", "destinationtrack", "track", "spot"], "Holding Yard")
        billing_stn = _pick(row_norm, ["billing_station", "billingstation", "from", "origin"], "Yard Office")
        date = _pick(row_norm, ["date", "issuedate"], DEFAULT_ISSUE_DATE)
        purpose = _pick(row_norm, ["purpose", "mode"])
        instructions = _pick(
            row_norm,
            ["instructions", "special_instructions", "notes", "remarks"],
            "Return empty via Reverse Route or direct to home rails under Car Service Rules.",
        )

        empty_cars.append(
            EmptyCarRecord(
                reporting_marks=marks.upper(),
                car_number=number,
                aar_type=aar.upper(),
                home_road=home_road,
                home_junction=home_jct,
                destination_station=dest_stn,
                destination_track=dest_trk,
                billing_station=billing_stn,
                date=date,
                purpose=purpose,
                instructions=instructions,
            )
        )

    return empty_cars


def import_empty_cars_csv(path: Path) -> List[EmptyCarRecord]:
    return import_empty_cars_csv_text(_read_csv_text(path))


def empty_cars_to_csv_text(empty_cars: List[EmptyCarRecord]) -> str:
    headers = [
        "reporting_marks",
        "car_number",
        "aar_type",
        "home_road",
        "home_junction",
        "destination_station",
        "destination_track",
        "billing_station",
        "date",
        "purpose",
        "instructions",
    ]
    rows = [
        [
            e.reporting_marks,
            e.car_number,
            e.aar_type,
            e.home_road,
            e.home_junction,
            e.destination_station,
            e.destination_track,
            e.billing_station,
            e.date,
            e.purpose,
            e.instructions,
        ]
        for e in empty_cars
    ]
    return _write_csv_rows(headers, rows)


def export_empty_cars_csv(empty_cars: List[EmptyCarRecord], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(empty_cars_to_csv_text(empty_cars), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# 4. Bad Order Slips (SP Form 156) CSV Import / Export
# ---------------------------------------------------------------------------


def import_bad_orders_csv_text(text: str) -> List[BadOrderRecord]:
    """Parses bad order slips from CSV text."""
    reader = csv.DictReader(text.splitlines())
    bad_orders: List[BadOrderRecord] = []

    for row in reader:
        row_norm = {_norm_key(k): (v or "") for k, v in row.items() if k}
        marks = _pick(row_norm, ["reporting_marks", "reportingmarks", "marks", "initials", "road"])
        number = _pick(row_norm, ["car_number", "carnumber", "number", "roadnumber", "no"])
        defect = _pick(row_norm, ["defect", "problem", "issue", "reason"])
        stn = _pick(row_norm, ["station_set_out", "stationsetout", "station", "setout"])
        if not marks or not number or not defect or not stn:
            continue

        track = _pick(row_norm, ["track", "riptrack", "spot"], "Rip Track")
        date = _pick(row_norm, ["date", "issuedate"], DEFAULT_ISSUE_DATE)
        inspector = _pick(row_norm, ["inspector", "foreman", "signedby"])
        font = _pick(row_norm, ["handwriting_font", "font"])

        bad_orders.append(
            BadOrderRecord(
                reporting_marks=marks.upper(),
                car_number=number,
                defect=defect,
                station_set_out=stn,
                track=track,
                date=date,
                inspector=inspector,
                handwriting_font=font,
            )
        )

    return bad_orders


def import_bad_orders_csv(path: Path) -> List[BadOrderRecord]:
    return import_bad_orders_csv_text(_read_csv_text(path))


def bad_orders_to_csv_text(bad_orders: List[BadOrderRecord]) -> str:
    headers = [
        "reporting_marks",
        "car_number",
        "defect",
        "station_set_out",
        "track",
        "date",
        "inspector",
        "handwriting_font",
    ]
    rows = [
        [
            b.reporting_marks,
            b.car_number,
            b.defect,
            b.station_set_out,
            b.track,
            b.date,
            b.inspector,
            b.handwriting_font,
        ]
        for b in bad_orders
    ]
    return _write_csv_rows(headers, rows)


def export_bad_orders_csv(bad_orders: List[BadOrderRecord], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(bad_orders_to_csv_text(bad_orders), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# 5. Layout Stations/Tracks & Trains CSV Import / Export
# ---------------------------------------------------------------------------


def import_trains_csv_text(text: str) -> List[Train]:
    """Parses scheduled trains from CSV text."""
    reader = csv.DictReader(text.splitlines())
    trains: List[Train] = []

    for row in reader:
        row_norm = {_norm_key(k): (v or "") for k, v in row.items() if k}
        name = _pick(row_norm, ["name", "train_name", "train", "symbol"])
        if not name:
            continue

        trains.append(
            Train(
                name=name,
                train_number=_pick(row_norm, ["train_number", "trainno", "number"]),
                class_type=_pick(row_norm, ["class_type", "class"], "4th Class (Local Freight)"),
                description=_pick(row_norm, ["description", "desc", "notes"]),
                engine=_pick(row_norm, ["engine", "loco", "locomotive"], "SP 2788"),
                caboose=_pick(row_norm, ["caboose", "waycar"]),
                conductor=_pick(row_norm, ["conductor"], "J. D. Thompson"),
                engineer=_pick(row_norm, ["engineer"], "W. C. Myers"),
                staging_track=_pick(row_norm, ["staging_track", "staging", "mole"]),
                departure_time=_pick(row_norm, ["departure_time", "departure", "departs"]),
                arrival_time=_pick(row_norm, ["arrival_time", "arrival", "arrives"]),
                direction=_pick(row_norm, ["direction", "dir"]),
                stations=_parse_list(_pick(row_norm, ["stations", "stops"])),
                tracks=_parse_list(_pick(row_norm, ["tracks", "industries"])),
            )
        )

    return trains


def import_trains_csv(path: Path) -> List[Train]:
    return import_trains_csv_text(_read_csv_text(path))


def trains_to_csv_text(trains: List[Train]) -> str:
    headers = [
        "name",
        "train_number",
        "class_type",
        "description",
        "engine",
        "caboose",
        "conductor",
        "engineer",
        "staging_track",
        "departure_time",
        "arrival_time",
        "direction",
        "stations",
        "tracks",
    ]
    rows = [
        [
            t.name,
            t.train_number,
            t.class_type,
            t.description,
            t.engine,
            t.caboose,
            t.conductor,
            t.engineer,
            t.staging_track,
            t.departure_time,
            t.arrival_time,
            t.direction,
            "; ".join(t.stations),
            "; ".join(t.tracks),
        ]
        for t in trains
    ]
    return _write_csv_rows(headers, rows)


def export_trains_csv(trains: List[Train], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(trains_to_csv_text(trains), encoding="utf-8")
    return path


def import_layout_csv_text(
    tracks_text: str,
    trains_text: Optional[str] = None,
    base_layout: Optional[Layout] = None,
) -> Layout:
    """Parses layout stations and tracks (and optional trains CSV text) into a Layout model."""
    reader = csv.DictReader(tracks_text.splitlines())
    stations_by_name: Dict[str, Station] = {}
    station_order_seq = 1

    meta = {
        "railroad_name": base_layout.railroad_name if base_layout else "Southern Pacific - Coast Division",
        "era": base_layout.era if base_layout else DEFAULT_ERA,
        "session_date": base_layout.session_date if base_layout else DEFAULT_SESSION_DATE,
        "division_name": base_layout.division_name if base_layout else DEFAULT_DIVISION_NAME,
        "chief_dispatcher": base_layout.chief_dispatcher if base_layout else DEFAULT_CHIEF_DISPATCHER,
    }
    meta_captured = False

    for row in reader:
        row_norm = {_norm_key(k): (v or "") for k, v in row.items() if k}
        if not meta_captured:
            rr = _pick(row_norm, ["railroad_name", "railroad"])
            era = _pick(row_norm, ["era"])
            sdate = _pick(row_norm, ["session_date"])
            div = _pick(row_norm, ["division_name", "division"])
            disp = _pick(row_norm, ["chief_dispatcher", "dispatcher"])
            if rr:
                meta["railroad_name"] = rr
            if era:
                meta["era"] = era
            if sdate:
                meta["session_date"] = sdate
            if div:
                meta["division_name"] = div
            if disp:
                meta["chief_dispatcher"] = disp
            meta_captured = True

        stn_name = _pick(row_norm, ["station_name", "station", "town", "city"])
        if not stn_name:
            continue

        stn_key = stn_name.strip().lower()
        if stn_key not in stations_by_name:
            stn_order = _parse_int(_pick(row_norm, ["station_order", "order"]), station_order_seq)
            station_order_seq = max(station_order_seq + 1, stn_order + 1)
            stations_by_name[stn_key] = Station(
                name=stn_name.strip(),
                code=_pick(row_norm, ["station_code", "code", "callcode"]),
                order=stn_order,
                milepost=_parse_float(_pick(row_norm, ["milepost", "mp"])),
                facilities=_parse_list(_pick(row_norm, ["facilities"])),
                train_order_office=_parse_bool(_pick(row_norm, ["train_order_office", "too"]), default=True),
                tracks=[],
            )

        trk_name = _pick(row_norm, ["track_name", "track", "spur", "siding"])
        if trk_name:
            tt_raw = (_pick(row_norm, ["track_type", "type"], "industry") or "industry").strip().lower()
            trk = Track(
                name=trk_name.strip(),
                track_type=TrackType(tt_raw),
                capacity_cars=_parse_int(_pick(row_norm, ["capacity_cars", "capacity", "cars"]), 3),
                industry_name=_pick(row_norm, ["industry_name", "industry", "customer"]),
                connecting_railroads=_parse_list(_pick(row_norm, ["connecting_railroads", "connections", "railroads"])),
                junction_name=_pick(row_norm, ["junction_name", "junction"]),
                idler_required=_parse_bool(_pick(row_norm, ["idler_required", "idler"]), default=False),
                commodities_shipped=_parse_list(_pick(row_norm, ["commodities_shipped", "shipped", "ships"])),
                commodities_received=_parse_list(_pick(row_norm, ["commodities_received", "received", "receives"])),
                spots=_parse_spots(_pick(row_norm, ["spots"])),
            )
            stations_by_name[stn_key].tracks.append(trk)

    stations_list = sorted(stations_by_name.values(), key=lambda s: s.order)
    trains_list = import_trains_csv_text(trains_text) if trains_text else (base_layout.trains if base_layout else [])
    transfers_list = base_layout.marine_transfers if base_layout else []

    return Layout(
        railroad_name=meta["railroad_name"],
        era=meta["era"],
        session_date=meta["session_date"],
        division_name=meta["division_name"],
        chief_dispatcher=meta["chief_dispatcher"],
        output_dir=base_layout.output_dir if base_layout else None,
        stations=stations_list,
        trains=trains_list,
        marine_transfers=transfers_list,
    )


def import_layout_csv(
    tracks_path: Path,
    trains_path: Optional[Path] = None,
    base_layout: Optional[Layout] = None,
) -> Layout:
    tracks_text = _read_csv_text(tracks_path)
    trains_text = _read_csv_text(trains_path) if (trains_path and trains_path.exists()) else None
    return import_layout_csv_text(tracks_text, trains_text=trains_text, base_layout=base_layout)


def layout_tracks_to_csv_text(layout: Layout) -> str:
    headers = [
        "railroad_name",
        "division_name",
        "era",
        "session_date",
        "chief_dispatcher",
        "station_name",
        "station_code",
        "station_order",
        "milepost",
        "facilities",
        "train_order_office",
        "track_name",
        "track_type",
        "capacity_cars",
        "industry_name",
        "connecting_railroads",
        "junction_name",
        "idler_required",
        "commodities_shipped",
        "commodities_received",
        "spots",
    ]
    rows: List[List[object]] = []
    for stn in layout.stations:
        fac_str = "; ".join(stn.facilities)
        too_str = "true" if stn.train_order_office else "false"
        if not stn.tracks:
            rows.append([
                layout.railroad_name,
                layout.division_name,
                layout.era,
                layout.session_date,
                layout.chief_dispatcher,
                stn.name,
                stn.code,
                stn.order,
                stn.milepost,
                fac_str,
                too_str,
                "", "", "", "", "", "", "", "", "", "",
            ])
            continue
        for trk in stn.tracks:
            spots_str = "; ".join(
                f"{sp.name}: {sp.description}" if sp.description else sp.name
                for sp in trk.spots
            )
            tt_val = trk.track_type.value if hasattr(trk.track_type, "value") else str(trk.track_type)
            rows.append([
                layout.railroad_name,
                layout.division_name,
                layout.era,
                layout.session_date,
                layout.chief_dispatcher,
                stn.name,
                stn.code,
                stn.order,
                stn.milepost,
                fac_str,
                too_str,
                trk.name,
                tt_val,
                trk.capacity_cars,
                trk.industry_name,
                "; ".join(trk.connecting_railroads),
                trk.junction_name,
                "true" if trk.idler_required else "false",
                "; ".join(trk.commodities_shipped),
                "; ".join(trk.commodities_received),
                spots_str,
            ])
    return _write_csv_rows(headers, rows)


def export_layout_tracks_csv(layout: Layout, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(layout_tracks_to_csv_text(layout), encoding="utf-8")
    return path
