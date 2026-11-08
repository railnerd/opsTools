from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


# Prototype Railroad Accounting Codes, Form Numbers, Heralds, and Typography Styles
RAILROAD_WAYBILL_STYLES: Dict[str, Dict[str, Any]] = {
    "SP": {
        "road_code": "730",
        "full_name": "730 — SOUTHERN PACIFIC COMPANY — 730",
        "form_no": "Form C.S. 102 (Rev. 4-50)",
        "herald": "sp",
        "herald_text": "S.P. LINES",
        "font_class": "font-sp",
        "border_style": "border-sp",
        "paper_tint": "#fffdf7",
        "header_tint": "#f5f1e4",
    },
    "ATSF": {
        "road_code": "022",
        "full_name": "022 — THE ATCHISON, TOPEKA AND SANTA FE RY. CO. — 022",
        "form_no": "Form 504 Standard",
        "herald": "atsf",
        "herald_text": "Santa Fe",
        "font_class": "font-atsf",
        "border_style": "border-atsf",
        "paper_tint": "#fdfcf7",
        "header_tint": "#eef3f7",
    },
    "UP": {
        "road_code": "802",
        "full_name": "802 — UNION PACIFIC RAILROAD COMPANY — 802",
        "form_no": "Form 3102-A",
        "herald": "up",
        "herald_text": "UNION PACIFIC",
        "font_class": "font-up",
        "border_style": "border-up",
        "paper_tint": "#fffef6",
        "header_tint": "#f9f3d9",
    },
    "WP": {
        "road_code": "840",
        "full_name": "840 — THE WESTERN PACIFIC RAILROAD COMPANY — 840",
        "form_no": "Form A.D. 104",
        "herald": "wp",
        "herald_text": "FEATHER RIVER ROUTE",
        "font_class": "font-wp",
        "border_style": "border-wp",
        "paper_tint": "#fbfaf5",
        "header_tint": "#f2efe6",
    },
    "PRR": {
        "road_code": "620",
        "full_name": "620 — THE PENNSYLVANIA RAILROAD — 620",
        "form_no": "Form A.D. 7101",
        "herald": "prr",
        "herald_text": "PRR",
        "font_class": "font-prr",
        "border_style": "border-prr",
        "paper_tint": "#fcfaf5",
        "header_tint": "#f5ebe9",
    },
    "NYC": {
        "road_code": "540",
        "full_name": "540 — NEW YORK CENTRAL SYSTEM — 540",
        "form_no": "Form A.R. 10",
        "herald": "nyc",
        "herald_text": "NEW YORK CENTRAL",
        "font_class": "font-nyc",
        "border_style": "border-nyc",
        "paper_tint": "#fafaf8",
        "header_tint": "#eceff1",
    },
    "CBQ": {
        "road_code": "195",
        "full_name": "195 — CHICAGO, BURLINGTON & QUINCY R.R. CO. — 195",
        "form_no": "Form 14-B",
        "herald": "cbq",
        "herald_text": "Burlington Route",
        "font_class": "font-cbq",
        "border_style": "border-cbq",
        "paper_tint": "#fdfcf8",
        "header_tint": "#f3efe8",
    },
    "GN": {
        "road_code": "310",
        "full_name": "310 — GREAT NORTHERN RAILWAY COMPANY — 310",
        "form_no": "Form 1205",
        "herald": "gn",
        "herald_text": "GREAT NORTHERN",
        "font_class": "font-gn",
        "border_style": "border-gn",
        "paper_tint": "#fbfcf9",
        "header_tint": "#eaf2ed",
    },
}


class WaybillRecord(BaseModel):
    """
    Loaded freight waybill matching prototype AAR Standard Form.
    Sized to fit inside standard 2.5" x 3.5" baseball card sleeves.
    """
    waybill_number: Optional[str] = Field("A-74821", description="Waybill serial number")
    date: Optional[str] = Field("OCT 14 1953", description="Waybill date")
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
        form number, and herald badge from `origin_road` or `waybill_number`.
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
                "full_name": self.origin_road.upper(),
                "form_no": "A.A.R. Standard Form No. AD-98",
                "herald": "generic",
                "herald_text": orig.split()[0] if orig else "RR",
                "font_class": "font-generic",
                "border_style": "border-generic",
                "paper_tint": "#fffdf7",
                "header_tint": "#f7f4ea",
            }

        # Apply pink paper stock for perishable freight waybills (Tony Thompson style)
        if self.is_perishable:
            style["paper_tint"] = "#fdf0f2"
            style["header_tint"] = "#f9dce1"
            style["title_override"] = "PERISHABLE FREIGHT WAYBILL"
        else:
            style["title_override"] = "FREIGHT WAYBILL"

        return style


class EmptyCarRecord(BaseModel):
    """
    Empty car slip / home route card.
    Historically printed on yellow / manila card stock.
    """
    reporting_marks: str = Field(..., description="Car initial")
    car_number: str = Field(..., description="Car number")
    aar_type: str = Field("XM", description="AAR mechanical code")
    home_road: str = Field(..., description="Owning railroad")
    home_junction: str = Field(..., description="Home junction or junction received from")
    destination_station: str = Field(..., description="Destination station for loading or return")
    destination_track: Optional[str] = Field("Holding Yard", description="Track or classification")
    billing_station: str = Field(..., description="Station issuing the empty slip")
    date: Optional[str] = Field("OCT 15 1953", description="Date issued")
    instructions: str = Field("Return empty via Reverse Route or direct to home rails under Car Service Rules.")


class BadOrderRecord(BaseModel):
    """
    Bad order slip overlay.
    Historically red/salmon colored slip inserted in front of car paperwork.
    """
    reporting_marks: str = Field(...)
    car_number: str = Field(...)
    defect: str = Field(..., description="e.g. Defective Coupler Knuckle, Hot Journal, Broken Air Hose")
    station_set_out: str = Field(..., description="Station where car must be set out")
    track: str = Field("Rip Track", description="Repair / Rip track")
    date: Optional[str] = Field("OCT 15 1953")
    inspector: Optional[str] = Field("E. H. Miller, Car Foreman")
