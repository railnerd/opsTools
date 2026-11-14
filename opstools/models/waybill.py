from opstools.defaults import DEFAULT_WAYBILL_DATE, DEFAULT_ISSUE_DATE
import hashlib
import random
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, model_validator


# Prototype Railroad Accounting Codes, Form Numbers, and Typography Styles (No Logos)
RAILROAD_WAYBILL_STYLES: Dict[str, Dict[str, Any]] = {
    "SP": {
        "road_code": "721",
        "carrier_name": "SOUTHERN PACIFIC COMPANY",
        "full_name": "721 SOUTHERN PACIFIC COMPANY 721",
        "form_no": "Form C.S. 102",
        "font_class": "font-sp",
        "paper_tint": "#ffffff",
    },
    "ATSF": {
        "road_code": "022",
        "carrier_name": "SANTA FE RAILWAY",
        "full_name": "022 SANTA FE RAILWAY 022",
        "form_no": "Form 504 Std",
        "font_class": "font-atsf",
        "paper_tint": "#ffffff",
    },
    "UP": {
        "road_code": "802",
        "carrier_name": "UNION PACIFIC R.R. CO.",
        "full_name": "802 UNION PACIFIC R.R. CO. 802",
        "form_no": "Form 3102-A",
        "font_class": "font-up",
        "paper_tint": "#ffffff",
    },
    "WP": {
        "road_code": "840",
        "carrier_name": "WESTERN PACIFIC R.R. CO.",
        "full_name": "840 WESTERN PACIFIC R.R. CO. 840",
        "form_no": "Form A.D. 104",
        "font_class": "font-wp",
        "paper_tint": "#ffffff",
    },
    "PRR": {
        "road_code": "620",
        "carrier_name": "PENNSYLVANIA RAILROAD",
        "full_name": "620 PENNSYLVANIA RAILROAD 620",
        "form_no": "Form A.D. 7101",
        "font_class": "font-prr",
        "paper_tint": "#ffffff",
    },
    "NYC": {
        "road_code": "540",
        "carrier_name": "NEW YORK CENTRAL SYSTEM",
        "full_name": "540 NEW YORK CENTRAL SYSTEM 540",
        "form_no": "Form A.R. 10",
        "font_class": "font-nyc",
        "paper_tint": "#ffffff",
    },
    "CBQ": {
        "road_code": "195",
        "carrier_name": "BURLINGTON ROUTE",
        "full_name": "195 BURLINGTON ROUTE 195",
        "form_no": "Form 14-B",
        "font_class": "font-cbq",
        "paper_tint": "#ffffff",
    },
    "GN": {
        "road_code": "310",
        "carrier_name": "GREAT NORTHERN RY. CO.",
        "full_name": "310 GREAT NORTHERN RY. CO. 310",
        "form_no": "Form 1205",
        "font_class": "font-gn",
        "paper_tint": "#ffffff",
    },
}


class WaybillCycle(BaseModel):
    """A single movement quadrant (Move 1..4) on a 4-cycle Micro-Mark waybill."""
    cycle_number: int = Field(..., description="Cycle/Move number (1, 2, 3, or 4)")
    is_empty: bool = Field(False, description="True if this cycle is an empty car movement")
    origin_station: str = Field(..., description="From Station, State")
    shipper: str = Field(..., description="Shipper or billing agent")
    destination_station: str = Field(..., description="To Station, State")
    destination_track: Optional[str] = Field(None, description="Spot / Track instructions")
    consignee: str = Field(..., description="Consignee or receiving agent")
    route: str = Field(..., description="Routing instructions")
    commodity: str = Field(..., description="Lading / Commodity or EMPTY status")
    special_instructions: Optional[str] = Field(None, description="Special handling instructions")


class WaybillRecord(BaseModel):
    """
    Loaded freight waybill matching prototype AAR Standard Form.
    Sized to fit inside standard 2.5" x 3.5" baseball card sleeves.
    """
    waybill_number: Optional[str] = Field("A-74821", description="Waybill serial number")
    date: Optional[str] = Field(DEFAULT_WAYBILL_DATE, description="Waybill date")
    origin_road: str = Field("SOUTHERN PACIFIC COMPANY", description="Originating carrier")
    origin_station: str = Field(..., description="From Station, State")
    shipper: str = Field(..., description="Shipper name")
    destination_station: str = Field(..., description="To Station, State")
    destination_track: Optional[str] = Field(None, description="Spot / Track instructions")
    consignee: str = Field(..., description="Consignee name")
    route: str = Field(..., description="Prototype routing, e.g. SP - OGDEN - UP - CNW")
    commodity: str = Field(..., description="Lading / Commodity description")
    car_reporting_marks: Optional[str] = Field(None, description="Optional car initial if assigned")
    car_number: Optional[str] = Field(None, description="Optional car number if assigned")
    car_aar_type: str = Field("XM", description="Required AAR car type for this shipment")
    weight_lbs: Optional[int] = Field(42000, description="Gross / Net / Billed weight")
    special_instructions: Optional[str] = Field(None, description="e.g. Standard Ice at all icing stations, Do not hump")
    cycles: Optional[List[WaybillCycle]] = Field(None, description="Optional explicit 4-cycle movements for 4-cycle waybills")

    @property
    def is_perishable(self) -> bool:
        """
        Perishable freight waybills (refrigerator cars RS/RP or iced produce/meat)
        were historically printed on pink paper stock to alert yard clerks and crews.
        """
        if self.car_aar_type in ("RS", "RP"):
            return True
        c = (self.commodity + " " + (self.special_instructions or "")).lower()
        return any(k in c for k in ("refrigeration", "re-ice", "icing", "perishable", "frozen"))

    @property
    def road_style(self) -> Dict[str, Any]:
        """
        Resolves the originating railroad's typography, accounting road code,
        and form number from `origin_road` or `waybill_number`.
        """
        orig = self.origin_road.upper()
        wb_prefix = (self.waybill_number or "").split("-")[0].upper()

        key = None
        if "SANTA FE" in orig or "ATSF" in orig or wb_prefix == "ATSF":
            key = "ATSF"
        elif "UNION PACIFIC" in orig or orig.startswith("UP ") or wb_prefix == "UP":
            key = "UP"
        elif "WESTERN PACIFIC" in orig or orig.startswith("WP ") or wb_prefix == "WP":
            key = "WP"
        elif "PENNSYLVANIA" in orig or "PRR" in orig or wb_prefix == "PRR":
            key = "PRR"
        elif "NEW YORK CENTRAL" in orig or "NYC" in orig or wb_prefix == "NYC":
            key = "NYC"
        elif "BURLINGTON" in orig or "CB&Q" in orig or "CBQ" in orig or wb_prefix in ("CBQ", "CB&Q"):
            key = "CBQ"
        elif "GREAT NORTHERN" in orig or orig.startswith("GN ") or wb_prefix == "GN":
            key = "GN"
        elif "SOUTHERN PACIFIC" in orig or orig.startswith("SP ") or wb_prefix in ("SP", "PFE"):
            key = "SP"

        if key and key in RAILROAD_WAYBILL_STYLES:
            style = dict(RAILROAD_WAYBILL_STYLES[key])
        else:
            style = {
                "road_code": "000",
                "carrier_name": self.origin_road.upper(),
                "full_name": f"000 {self.origin_road.upper()} 000",
                "form_no": "A.A.R. Form AD-98",
                "font_class": "font-generic",
                "paper_tint": "#ffffff",
            }

        # Apply pink paper stock for perishable freight waybills (Tony Thompson style)
        if self.is_perishable:
            style["paper_tint"] = "#fdf0f2"
            style["title_override"] = "PERISHABLE WAYBILL"
        else:
            style["paper_tint"] = "#ffffff"
            style["title_override"] = "FREIGHT WAYBILL"

        return style


def _reverse_route(route: str) -> str:
    """Reverses hyphen-delimited prototype routing for empty return movements."""
    if " - " in route:
        parts = [p.strip() for p in route.split(" - ") if p.strip()]
        if len(parts) >= 2:
            return " - ".join(reversed(parts))
    return f"{route} (Return)"


def build_four_cycle_waybills(waybills: List[WaybillRecord]) -> List[Dict[str, Any]]:
    """
    Builds a 4-cycle waybill dataset (Moves 1-4) for each input WaybillRecord.
    Moves 1 and 3 represent loaded legs; Moves 2 and 4 represent empty positioning/return legs.
    """
    by_aar: Dict[str, List[WaybillRecord]] = {}
    for wb in waybills:
        by_aar.setdefault(wb.car_aar_type, []).append(wb)

    aar_offsets: Dict[str, int] = {}
    results: List[Dict[str, Any]] = []

    for wb in waybills:
        if wb.cycles:
            raw_cycles = list(wb.cycles)
            padded = [
                raw_cycles[i % len(raw_cycles)].model_copy(update={"cycle_number": i + 1})
                for i in range(4)
            ]
            results.append({"waybill": wb, "cycles": padded})
            continue

        group = by_aar.get(wb.car_aar_type, [wb])
        idx = aar_offsets.get(wb.car_aar_type, 0)
        aar_offsets[wb.car_aar_type] = idx + 1
        alt_wb = group[(idx + 1) % len(group)] if len(group) > 1 else wb

        move1 = WaybillCycle(
            cycle_number=1,
            is_empty=False,
            origin_station=wb.origin_station,
            shipper=wb.shipper,
            destination_station=wb.destination_station,
            destination_track=wb.destination_track,
            consignee=wb.consignee,
            route=wb.route,
            commodity=wb.commodity,
            special_instructions=wb.special_instructions,
        )
        move2 = WaybillCycle(
            cycle_number=2,
            is_empty=True,
            origin_station=wb.destination_station,
            shipper=wb.consignee,
            destination_station=alt_wb.origin_station,
            destination_track="Loading Track",
            consignee=alt_wb.shipper,
            route=_reverse_route(wb.route),
            commodity="EMPTY — FOR LOADING",
            special_instructions="Spot empty car for outbound loading.",
        )
        move3 = WaybillCycle(
            cycle_number=3,
            is_empty=False,
            origin_station=alt_wb.origin_station,
            shipper=alt_wb.shipper,
            destination_station=alt_wb.destination_station,
            destination_track=alt_wb.destination_track,
            consignee=alt_wb.consignee,
            route=alt_wb.route,
            commodity=alt_wb.commodity,
            special_instructions=alt_wb.special_instructions,
        )
        move4 = WaybillCycle(
            cycle_number=4,
            is_empty=True,
            origin_station=alt_wb.destination_station,
            shipper=alt_wb.consignee,
            destination_station=wb.origin_station,
            destination_track="Loading / Home Route",
            consignee=wb.shipper,
            route=_reverse_route(alt_wb.route),
            commodity="EMPTY — HOME ROUTE",
            special_instructions="Return empty via reverse route under Car Service Rules.",
        )
        results.append({"waybill": wb, "cycles": [move1, move2, move3, move4]})

    return results


class EmptyCarRecord(BaseModel):
    """
    Empty car slip / home route card (SP Form 151 style).
    Historically printed on canary yellow card stock.
    """
    reporting_marks: str = Field(..., description="Car initial")
    car_number: str = Field(..., description="Car number")
    aar_type: str = Field("XM", description="AAR mechanical code")
    home_road: str = Field(..., description="Owning railroad")
    home_junction: str = Field(..., description="Home junction or junction received from")
    destination_station: str = Field(..., description="Destination station for loading or return")
    destination_track: Optional[str] = Field("Holding Yard", description="Track or classification")
    billing_station: str = Field(..., description="Station issuing the empty slip")
    date: Optional[str] = Field(DEFAULT_ISSUE_DATE, description="Date issued")
    purpose: Optional[str] = Field(None, description="'loading' or 'home' (auto-inferred if omitted)")
    instructions: str = Field("Return empty via Reverse Route or direct to home rails under Car Service Rules.")

    @property
    def is_for_loading(self) -> bool:
        """
        Determines whether the empty car is moving 'FOR LOADING' vs 'FOR HOME' on Form 151.
        """
        if self.purpose:
            return self.purpose.lower().startswith("load")
        text = f"{self.instructions} {self.destination_track or ''}".lower()
        return any(k in text for k in ("load", "spot", "spur", "packing", "house", "industry"))


# Roster of Car Inspectors and their distinct handwriting styles
INSPECTOR_HANDWRITING_MAP: Dict[str, str] = {
    "E. H. Miller": "hand-apple",
    "C. R. Vance": "hand-rocksalt",
    "W. J. O'Brien": "hand-marker",
}
HANDWRITING_CLASSES = ["hand-apple", "hand-rocksalt", "hand-marker"]


class BadOrderRecord(BaseModel):
    """
    Bad order slip overlay (SP Form 156 style).
    Historically red/salmon colored slip inserted in front of car paperwork.
    """
    reporting_marks: str = Field(...)
    car_number: str = Field(...)
    defect: str = Field(..., description="e.g. Defective Coupler Knuckle, Hot Journal, Broken Air Hose")
    station_set_out: str = Field(..., description="Station where car must be set out")
    track: str = Field("Rip Track", description="Repair / Rip track")
    date: Optional[str] = Field(DEFAULT_ISSUE_DATE)
    inspector: Optional[str] = Field(None, description="Car inspector name; randomly assigned if omitted")
    handwriting_font: Optional[str] = Field(None, description="Optional override: 'apple', 'rocksalt', or 'marker'")

    @model_validator(mode="after")
    def assign_inspector_if_missing(self) -> "BadOrderRecord":
        if not self.inspector:
            self.inspector = random.choice(list(INSPECTOR_HANDWRITING_MAP.keys()))
        return self

    @property
    def inspector_signature(self) -> str:
        """
        Returns the clean signature name (stripping titles like ', Car Inspector' if present).
        """
        if not self.inspector:
            return "E. H. Miller"
        return self.inspector.split(",")[0].strip()

    @property
    def handwriting_class(self) -> str:
        """
        Keeps handwriting consistent for a given inspector across all reports they write and sign.
        """
        if self.handwriting_font:
            key = self.handwriting_font.lower()
            if "rock" in key or "salt" in key:
                return "hand-rocksalt"
            if "marker" in key or "perm" in key:
                return "hand-marker"
            return "hand-apple"

        sig = self.inspector_signature
        for known_name, font_cls in INSPECTOR_HANDWRITING_MAP.items():
            if known_name.lower() in sig.lower():
                return font_cls

        # Deterministic fallback for any custom employee name so their handwriting never changes
        digest = int(hashlib.md5(sig.lower().encode("utf-8")).hexdigest(), 16)
        return HANDWRITING_CLASSES[digest % len(HANDWRITING_CLASSES)]
