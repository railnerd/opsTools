from opstools.defaults import DEFAULT_WAYBILL_DATE
import csv
import re
from pathlib import Path
from typing import List, Dict, Optional

from opstools.models.roster import Car
from opstools.models.waybill import WaybillRecord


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
    m = re.search(r"(\d+)", str(val))
    return int(m.group(1)) if m else default


def import_roster_csv(path: Path) -> List[Car]:
    """
    Imports rolling stock cars from a CSV file (such as Excel, Apple Numbers,
    Google Sheets, or JMRI OperationsPro roster exports).
    Supports flexible column header names.
    """
    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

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
                built_date=built,
                capacity_tons=_parse_int(capy_str, 50),
            )
        )

    return cars


def import_waybills_csv(path: Path) -> List[WaybillRecord]:
    """
    Imports loaded freight waybills from a CSV spreadsheet.
    """
    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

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
                car_reporting_marks=car_marks,
                car_number=car_num,
                car_aar_type=car_aar.upper(),
                weight_lbs=_parse_int(weight_str, 42000),
                special_instructions=instructions,
            )
        )
        seq += 1

    return waybills
