from opstools.defaults import DEFAULT_WAYBILL_DATE, DEFAULT_ISSUE_DATE
from enum import Enum
import hashlib
import random
import re
from typing import Optional, Dict, Any, List, Tuple
from pydantic import BaseModel, Field, model_validator


KNOWN_ROAD_CODES = {
    "SP", "ATSF", "SF", "UP", "WP", "CNW", "CBQ", "GN", "NP",
    "PRR", "NYC", "BO", "CO", "MP", "TP", "RI", "MILW", "SOO",
    "IC", "SOU", "SAL", "ACL", "LN", "DRGW", "SLSF", "MKT", "KCS",
    "NKP", "WAB", "ERIE", "DLW", "LV", "RDG", "NH", "BM", "CN", "CP",
    "SMV", "NWP", "PE", "TNO", "SSW", "BNSF", "CSX", "NS",
}


def infer_home_road_code(railroad_name: Optional[str]) -> Optional[str]:
    """Infers a short AAR reporting mark (e.g. 'SP', 'ATSF') from a layout railroad name."""
    if not railroad_name:
        return None
    raw = railroad_name.strip()
    upper = raw.upper()
    if upper in KNOWN_ROAD_CODES or (2 <= len(upper) <= 4 and upper.isalpha()):
        return upper
    mapping = [
        ("SOUTHERN PACIFIC", "SP"),
        ("SANTA FE", "ATSF"),
        ("ATCHISON", "ATSF"),
        ("UNION PACIFIC", "UP"),
        ("WESTERN PACIFIC", "WP"),
        ("PENNSYLVANIA", "PRR"),
        ("NEW YORK CENTRAL", "NYC"),
        ("BURLINGTON", "CBQ"),
        ("GREAT NORTHERN", "GN"),
        ("NORTHERN PACIFIC", "NP"),
        ("MISSOURI PACIFIC", "MP"),
        ("TEXAS & PACIFIC", "TP"),
        ("RIO GRANDE", "DRGW"),
        ("SANTA MARIA VALLEY", "SMV"),
    ]
    for needle, code in mapping:
        if needle in upper:
            return code
    return None


def _parse_route_interchanges(
    route: str, extra_roads: Optional[set] = None
) -> List[Tuple[str, str, str]]:
    """
    Parses a routing string such as 'ATSF - STOCKTON - SP' or 'MP - MARSH - TP - ELP - SP'
    into (from_road, junction, to_road) triples.
    """
    if not route:
        return []
    tokens = [t.strip().upper() for t in re.split(r"\s*[-–—/]\s*", route) if t.strip()]
    if len(tokens) < 3:
        return []
    roads = KNOWN_ROAD_CODES | (extra_roads or set())

    def _is_road(tok: str) -> bool:
        if tok in roads:
            return True
        return len(tokens) == 3 and 2 <= len(tok) <= 4 and tok.isalpha()

    triples: List[Tuple[str, str, str]] = []
    i = 0
    while i + 2 < len(tokens):
        r_from, jct, r_to = tokens[i], tokens[i + 1], tokens[i + 2]
        if _is_road(r_from) and jct not in roads and _is_road(r_to):
            triples.append((r_from, jct, r_to))
            i += 2
        else:
            i += 1
    return triples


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

# Standard AAR Rule 260 Railroad Accounting Codes for OpSIG & interline carriers
AAR_RAILROAD_CODES: Dict[str, Tuple[str, str]] = {
    "AS": ("032", "ALTON & SOUTHERN R.R."),
    "A&S": ("032", "ALTON & SOUTHERN R.R."),
    "ACL": ("028", "ATLANTIC COAST LINE R.R."),
    "BO": ("050", "BALTIMORE & OHIO R.R."),
    "B&O": ("050", "BALTIMORE & OHIO R.R."),
    "BM": ("069", "BOSTON & MAINE R.R."),
    "B&M": ("069", "BOSTON & MAINE R.R."),
    "BNSF": ("777", "BNSF RAILWAY CO."),
    "CN": ("103", "CANADIAN NATIONAL RY."),
    "CP": ("105", "CANADIAN PACIFIC RY."),
    "CO": ("125", "CHESAPEAKE & OHIO RY. CO."),
    "C&O": ("125", "CHESAPEAKE & OHIO RY. CO."),
    "CNW": ("131", "CHICAGO & NORTH WESTERN RY."),
    "C&NW": ("131", "CHICAGO & NORTH WESTERN RY."),
    "MILW": ("140", "MILWAUKEE ROAD (C.M.ST.P.&P.)"),
    "RI": ("145", "CHICAGO, ROCK ISLAND & PACIFIC R.R."),
    "CRIP": ("145", "CHICAGO, ROCK ISLAND & PACIFIC R.R."),
    "CSX": ("712", "CSX TRANSPORTATION"),
    "DLW": ("189", "DELAWARE, LACKAWANNA & WESTERN R.R."),
    "DRGW": ("197", "DENVER & RIO GRANDE WESTERN R.R."),
    "D&RGW": ("197", "DENVER & RIO GRANDE WESTERN R.R."),
    "ERIE": ("240", "ERIE RAILROAD CO."),
    "IC": ("351", "ILLINOIS CENTRAL R.R."),
    "KCS": ("400", "KANSAS CITY SOUTHERN RY."),
    "LV": ("431", "LEHIGH VALLEY R.R."),
    "LN": ("444", "LOUISVILLE & NASHVILLE R.R."),
    "L&N": ("444", "LOUISVILLE & NASHVILLE R.R."),
    "MKT": ("490", "MISSOURI-KANSAS-TEXAS R.R."),
    "MP": ("494", "MISSOURI PACIFIC R.R."),
    "NH": ("548", "NEW HAVEN R.R."),
    "NKP": ("541", "NICKEL PLATE ROAD (N.Y.C.&ST.L.)"),
    "NP": ("558", "NORTHERN PACIFIC RY. CO."),
    "NS": ("555", "NORFOLK SOUTHERN RY."),
    "NWP": ("559", "NORTHWESTERN PACIFIC R.R."),
    "OE": ("600", "OREGON ELECTRIC RY. CO."),
    "PE": ("608", "PACIFIC ELECTRIC RY."),
    "RDG": ("623", "READING COMPANY"),
    "SLSF": ("693", "ST. LOUIS-SAN FRANCISCO RY."),
    "SSW": ("694", "ST. LOUIS SOUTHWESTERN RY."),
    "SAL": ("712", "SEABOARD AIR LINE R.R."),
    "SOO": ("720", "SOO LINE R.R."),
    "SOU": ("724", "SOUTHERN RAILWAY CO."),
    "SPS": ("727", "SPOKANE, PORTLAND & SEATTLE RY."),
    "SP&S": ("727", "SPOKANE, PORTLAND & SEATTLE RY."),
    "SMV": ("741", "SANTA MARIA VALLEY R.R."),
    "TNO": ("759", "TEXAS & NEW ORLEANS R.R."),
    "T&NO": ("759", "TEXAS & NEW ORLEANS R.R."),
    "TP": ("763", "TEXAS & PACIFIC RY."),
    "WAB": ("825", "WABASH RAILROAD CO."),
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
    marker_shape: Optional[str] = Field(None, description="Optional Rick Fortin-style cycle marker shape: 'square' (East) or 'triangle' (West)")


class WaybillRecord(BaseModel):
    """
    Loaded freight waybill matching prototype AAR Standard Form.
    Sized to fit inside standard 2.5" x 3.5" gaming card sleeves.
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
    weight_lbs: Optional[int] = Field(42000, description="Net / billed lading weight in lbs")
    tare_lbs: Optional[int] = Field(None, description="Optional tare weight in lbs (estimated from AAR type if omitted)")
    gross_lbs: Optional[int] = Field(None, description="Optional gross weight in lbs (computed as tare + net if omitted)")
    weigh_at: Optional[str] = Field(None, description="Optional scale station if car must be weighed en route")
    stamps: List[str] = Field(default_factory=list, description="Optional explicit rubber stamp texts, e.g. ['DO NOT HUMP', 'RUSH']")
    interchange_stamps: List[str] = Field(default_factory=list, description="Optional explicit interchange/junction stamp texts, e.g. ['STOCKTON / SP / OCT 14 1953']")
    special_instructions: Optional[str] = Field(None, description="e.g. Standard Ice at all icing stations, Do not hump")
    cycles: Optional[List[WaybillCycle]] = Field(None, description="Optional explicit 4-cycle movements for 4-cycle waybills")
    is_company_service: bool = Field(False, description="True for MOW / Company Service non-revenue waybills")
    car_count: int = Field(1, description="Number of cars in a multi-car cut waybill (e.g. beets, logs, ballast)")
    cut_cars: List[str] = Field(default_factory=list, description="Explicit car numbers in a multi-car cut block")
    compartments: List[str] = Field(default_factory=list, description="Multi-compartment tank car contents breakdown")

    @property
    def is_mow(self) -> bool:
        if self.is_company_service:
            return True
        text = f"{self.shipper} {self.consignee} {self.commodity}".lower()
        return any(k in text for k in ("mow", "maintenance of way", "company service", "company fuel", "outfit car", "ballast"))

    @property
    def weight_summary(self) -> Dict[str, Optional[str]]:
        """Returns formatted Gross / Tare / Net weight strings in lbs."""
        if self.weight_lbs is None and self.gross_lbs is None:
            return {"net": None, "tare": None, "gross": None}
        net = self.weight_lbs or 0
        default_tare = {
            "RS": 54000,
            "RP": 54000,
            "TM": 46000,
            "TA": 46000,
            "FM": 42000,
        }.get((self.car_aar_type or "XM").upper(), 44000)
        tare = self.tare_lbs if self.tare_lbs is not None else default_tare
        gross = self.gross_lbs if self.gross_lbs is not None else (tare + net)
        return {
            "net": f"{net:,}",
            "tare": f"{tare:,}",
            "gross": f"{gross:,}",
        }

    @property
    def effective_stamps(self) -> List[Dict[str, str]]:
        """
        Combines explicit rubber stamps and auto-inferred handling stamps
        (up to 2 stamps per waybill card for clean legibility).
        """
        candidates: List[str] = []
        seen = set()

        def _add(label: str):
            norm = label.strip().upper()
            if norm and norm not in seen:
                seen.add(norm)
                candidates.append(norm)

        for s in self.stamps:
            _add(s)

        combined_text = f"{self.commodity} {self.special_instructions or ''}".lower()
        if self.is_mow:
            _add("COMPANY SERVICE")
        if self.is_perishable:
            _add("PERISHABLE")
        if self.weigh_at:
            _add(f"WEIGH AT {self.weigh_at.strip().upper()}")
        elif "weigh" in combined_text:
            _add("WEIGH")
        if any(k in combined_text for k in ("dangerous", "flammable", "explosive")):
            _add("DANGEROUS")
        if "do not hump" in combined_text:
            _add("DO NOT HUMP")
        if any(k in combined_text for k in ("rush", "red ball")):
            _add("RUSH")

        angle_choices = [-15, -13, -11, -9, -7, -5, -4, 4, 5, 7, 9, 11, 13, 15]
        result: List[Dict[str, Any]] = []
        for idx, text in enumerate(candidates[:2]):
            if any(k in text for k in ("PERISHABLE", "DANGEROUS", "EXPLOSIVE", "HUMP", "RUSH")):
                color_cls = "stamp-red"
            elif "WEIGH" in text:
                color_cls = "stamp-purple"
            else:
                color_cls = "stamp-blue"

            seed_src = "|".join([
                self.waybill_number or "",
                self.origin_station,
                self.destination_station,
                self.commodity,
                self.car_number or "",
                text,
                str(idx),
            ])
            seed_int = int(hashlib.md5(seed_src.encode("utf-8")).hexdigest(), 16)
            rng = random.Random(seed_int)
            angle_deg = rng.choice(angle_choices)
            dx_px = rng.randint(-20, 0)
            dy_px = rng.randint(-4, 12)
            opacity = round(rng.uniform(0.68, 0.86), 2)

            result.append({
                "text": text,
                "color_class": color_cls,
                "angle": f"{angle_deg}deg",
                "dx_px": dx_px,
                "dy_px": dy_px,
                "opacity": f"{opacity:.2f}",
            })
        return result

    def get_interchange_stamps(
        self,
        home_road: Optional[str] = None,
        home_stations: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generates circular or oval rubber interchange stamps for inbound/completed
        interchanges (or explicit `interchange_stamps` overrides). Outbound cars
        originating on the home road or home stations receive no interchange stamps.
        """
        default_date = (self.date or "TRANSFERRED").strip().upper()
        specs: List[Tuple[str, str, str]] = []

        if self.interchange_stamps:
            for entry in self.interchange_stamps:
                raw = (entry or "").strip()
                if not raw:
                    continue
                if "/" in raw:
                    parts = [p.strip().upper() for p in raw.split("/") if p.strip()]
                    if len(parts) >= 3:
                        specs.append((parts[1], parts[0], parts[2]))
                    elif len(parts) == 2:
                        specs.append((parts[1], parts[0], default_date))
                    else:
                        specs.append(("INTERCHANGE", parts[0], default_date))
                else:
                    specs.append(("INTERCHANGE", raw.upper(), default_date))
        else:
            origin_code = infer_home_road_code(self.origin_road)
            norm_home = infer_home_road_code(home_road)
            if not norm_home and not home_stations:
                return []

            extra_roads = {r for r in (origin_code, norm_home) if r}
            interchanges = _parse_route_interchanges(self.route, extra_roads=extra_roads)
            if not interchanges:
                return []

            if norm_home and (origin_code == norm_home or interchanges[0][0] == norm_home):
                return []

            if home_stations:
                orig_lower = (self.origin_station or "").lower()
                dest_lower = (self.destination_station or "").lower()
                origin_is_home = any(s.lower() in orig_lower for s in home_stations if s)
                dest_is_home = any(s.lower() in dest_lower for s in home_stations if s)
                if origin_is_home and not dest_is_home:
                    return []

            completed: List[Tuple[str, str, str]] = []
            for r_from, jct, r_to in interchanges:
                completed.append((r_from, jct, r_to))
                if norm_home and r_to == norm_home:
                    break

            for r_from, jct, r_to in completed:
                specs.append((f"{r_from} • {r_to}", jct, default_date))

        angle_choices = [-16, -13, -10, -7, -4, 4, 7, 10, 13, 16]
        color_choices = ["ic-stamp-blue", "ic-stamp-teal", "ic-stamp-indigo"]
        shape_choices = ["stamp-circle", "stamp-oval"]
        result: List[Dict[str, Any]] = []

        for idx, (top_text, junction, date_text) in enumerate(specs[:2]):
            seed_src = "|".join([
                self.waybill_number or "",
                self.origin_station,
                self.destination_station,
                junction,
                top_text,
                str(idx),
            ])
            seed_int = int(hashlib.md5(seed_src.encode("utf-8")).hexdigest(), 16)
            rng = random.Random(seed_int)
            result.append({
                "top_text": top_text,
                "junction": junction,
                "date_text": date_text,
                "shape_class": rng.choice(shape_choices),
                "color_class": rng.choice(color_choices),
                "angle": f"{rng.choice(angle_choices)}deg",
                "dx_px": rng.randint(-10, 10),
                "dy_px": rng.randint(-5, 5),
                "opacity": f"{round(rng.uniform(0.64, 0.84), 2):.2f}",
            })
        return result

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
            aar_match = None
            raw_tokens = [
                t.strip()
                for t in re.split(r"[\s/,–—-]+", f"{orig} {wb_prefix}")
                if t.strip()
            ]
            for tok in raw_tokens:
                if tok in AAR_RAILROAD_CODES:
                    aar_match = AAR_RAILROAD_CODES[tok]
                    break
            if aar_match is None:
                for tok in raw_tokens:
                    stripped = tok.replace("&", "")
                    if stripped in AAR_RAILROAD_CODES:
                        aar_match = AAR_RAILROAD_CODES[stripped]
                        break

            if aar_match is not None:
                code, official_name = aar_match
                carrier = self.origin_road.upper() if len(orig) > 12 else official_name
                style = {
                    "road_code": code,
                    "carrier_name": carrier,
                    "full_name": f"{code} {carrier} {code}",
                    "form_no": "A.A.R. Form AD-98",
                    "font_class": "font-generic",
                    "paper_tint": "#ffffff",
                }
            else:
                carrier = self.origin_road.upper()
                style = {
                    "road_code": "",
                    "carrier_name": carrier,
                    "full_name": carrier,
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


def is_tank_car_aar(aar_type: Optional[str]) -> bool:
    """Return True if an AAR car type designates a tank car (TM, TA, TL, TP, TMI, etc.)."""
    return (aar_type or "").strip().upper().startswith("T")


_STATE_LONGITUDE: Dict[str, float] = {
    "AK": -152.0, "HI": -157.0, "BC": -123.0, "WA": -120.5, "OR": -120.5, "CA": -119.5,
    "NV": -117.0, "ID": -114.5, "AB": -114.5, "UT": -111.5, "AZ": -111.5, "MT": -110.0,
    "WY": -107.5, "SK": -106.0, "CO": -105.5, "NM": -106.0, "ND": -100.5, "SD": -100.0,
    "NE": -99.5, "TX": -99.0, "KS": -98.5, "OK": -97.5, "MB": -97.0, "MN": -94.5,
    "IA": -93.5, "MO": -92.5, "AR": -92.5, "LA": -92.0, "WI": -89.5, "IL": -89.0,
    "MS": -89.5, "AL": -86.8, "TN": -86.3, "IN": -86.1, "MI": -84.5, "KY": -85.0,
    "ON": -84.0, "GA": -83.5, "OH": -82.8, "FL": -81.8, "SC": -81.0, "WV": -80.5,
    "NC": -79.5, "VA": -78.5, "PA": -77.5, "MD": -76.8, "DE": -75.5, "NY": -75.0,
    "NJ": -74.5, "QC": -73.5, "VT": -72.7, "CT": -72.7, "MA": -71.8, "NH": -71.5,
    "RI": -71.5, "ME": -69.0, "NB": -66.0, "NS": -63.5,
}

_WEST_HINTS = {
    "san francisco", "oakland", "san jose", "richmond", "avon", "eugene",
    "portland", "seattle", "tacoma", "spokane", "vancouver", "sacramento",
    "west staging", "westbound",
}
_EAST_HINTS = {
    "los angeles", "ogden", "el paso", "denver", "chicago", "kansas city",
    "new orleans", "st. louis", "houston", "dallas", "salt lake", "roseville",
    "stockton", "fresno", "bakersfield", "east staging", "eastbound",
}
_EAST_ROADS = {"UP", "CNW", "PRR", "NYC", "CBQ", "MP", "RI", "DRGW", "TNO", "T&NO", "IC", "SOU", "BO", "CO"}


def infer_destination_marker_shape(
    destination_station: str,
    route: str = "",
    home_stations: Optional[List[str]] = None,
    home_state: Optional[str] = None,
) -> Optional[str]:
    """
    Infers Rick Fortin-style 4-cycle marker shape for off-layout destinations:
      - 'square' for eastern off-layout destinations
      - 'triangle' for western/northwestern off-layout destinations
      - None for on-layout destinations
    """
    dest = (destination_station or "").strip()
    if not dest:
        return None
    dest_lower = dest.lower()
    dest_city = dest_lower.split(",")[0].strip()

    for stn in (home_stations or []):
        stn_city = (stn or "").split(",")[0].strip().lower()
        if stn_city and (stn_city == dest_city or stn_city == dest_lower):
            return None

    route_lower = (route or "").lower()
    if "eastbound" in dest_lower or "eastbound" in route_lower or "east staging" in dest_lower:
        return "square"
    if "westbound" in dest_lower or "westbound" in route_lower or "west staging" in dest_lower:
        return "triangle"

    # Determine reference home longitude (default CA)
    ref_state = (home_state or "").strip().upper()
    if not ref_state:
        for stn in (home_stations or []):
            m_st = re.search(r",\s*([A-Z]{2})\b", (stn or "").upper())
            if m_st and m_st.group(1) in _STATE_LONGITUDE:
                ref_state = m_st.group(1)
                break
    home_lon = _STATE_LONGITUDE.get(ref_state or "CA", -119.5)

    m_dest = re.search(r",\s*([A-Z]{2})\b", dest.upper())
    if m_dest and m_dest.group(1) in _STATE_LONGITUDE:
        dest_lon = _STATE_LONGITUDE[m_dest.group(1)]
        if dest_lon > home_lon + 0.5:
            return "square"
        if dest_lon < home_lon - 0.5:
            return "triangle"

    if any(h in dest_lower for h in _WEST_HINTS):
        return "triangle"
    if any(h in dest_lower for h in _EAST_HINTS):
        return "square"

    route_tokens = {t.strip().upper() for t in re.split(r"[\s\-–—/]+", route or "") if t.strip()}
    if route_tokens & _EAST_ROADS:
        return "square"
    return None


def build_four_cycle_waybills(
    waybills: List[WaybillRecord],
    home_stations: Optional[List[str]] = None,
    home_state: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Builds a 4-cycle waybill dataset (Moves 1-4) with one card per physical car
    (using that car's own stacked shipments for Moves 1 & 3 when multiple waybills exist),
    or one card per unassigned waybill. Moves 2 and 4 represent empty positioning/return legs.
    """
    grouped: Dict[Any, List[WaybillRecord]] = {}
    for idx_in, wb in enumerate(waybills):
        if wb.car_reporting_marks and wb.car_number:
            key: Any = ("car", f"{wb.car_reporting_marks.strip().upper()} {wb.car_number.strip()}")
        else:
            key = ("unassigned", idx_in)
        grouped.setdefault(key, []).append(wb)

    by_aar: Dict[str, List[WaybillRecord]] = {}
    primary_loaded: List[Tuple[List[WaybillRecord], WaybillRecord]] = []
    for car_wbs in grouped.values():
        loaded_wbs = [w for w in car_wbs if not (w.commodity or "").strip().upper().startswith("EMPTY")] or car_wbs
        primary_loaded.append((loaded_wbs, loaded_wbs[0]))
        by_aar.setdefault(loaded_wbs[0].car_aar_type, []).append(loaded_wbs[0])

    aar_offsets: Dict[str, int] = {}
    results: List[Dict[str, Any]] = []

    for loaded_wbs, wb in primary_loaded:
        if wb.cycles:
            raw_cycles = list(wb.cycles)
            padded = []
            for i in range(4):
                c = raw_cycles[i % len(raw_cycles)]
                shape = c.marker_shape or infer_destination_marker_shape(
                    c.destination_station, c.route, home_stations=home_stations, home_state=home_state
                )
                padded.append(c.model_copy(update={"cycle_number": i + 1, "marker_shape": shape}))
            results.append({"waybill": wb, "cycles": padded})
            continue

        group = by_aar.get(wb.car_aar_type, [wb])
        idx = aar_offsets.get(wb.car_aar_type, 0)
        aar_offsets[wb.car_aar_type] = idx + 1
        if len(loaded_wbs) > 1:
            alt_wb = loaded_wbs[1]
        elif len(group) > 1:
            alt_wb = group[(idx + 1) % len(group)]
        else:
            alt_wb = wb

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
            marker_shape=infer_destination_marker_shape(
                wb.destination_station, wb.route, home_stations=home_stations, home_state=home_state
            ),
        )
        is_tank = is_tank_car_aar(wb.car_aar_type)
        m2_route = _reverse_route(wb.route)
        move2 = WaybillCycle(
            cycle_number=2,
            is_empty=True,
            origin_station=wb.destination_station,
            shipper=wb.consignee,
            destination_station=alt_wb.origin_station,
            destination_track="Tank Return / Refinery" if is_tank else "Loading Track",
            consignee=alt_wb.shipper,
            route=m2_route,
            commodity=f"EMPTY TANK CAR (LAST: {wb.commodity})" if is_tank else "EMPTY — FOR LOADING",
            special_instructions=(
                "DANGEROUS EMPTY — Reverse route. Retain placards."
                if is_tank
                else "Spot empty car for outbound loading."
            ),
            marker_shape=infer_destination_marker_shape(
                alt_wb.origin_station, m2_route, home_stations=home_stations, home_state=home_state
            ),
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
            marker_shape=infer_destination_marker_shape(
                alt_wb.destination_station, alt_wb.route, home_stations=home_stations, home_state=home_state
            ),
        )
        m4_route = _reverse_route(alt_wb.route)
        move4 = WaybillCycle(
            cycle_number=4,
            is_empty=True,
            origin_station=alt_wb.destination_station,
            shipper=alt_wb.consignee,
            destination_station=wb.origin_station,
            destination_track="Tank Return / Home" if is_tank else "Loading / Home Route",
            consignee=wb.shipper,
            route=m4_route,
            commodity=f"EMPTY TANK CAR (LAST: {alt_wb.commodity})" if is_tank else "EMPTY — HOME ROUTE",
            special_instructions=(
                "DANGEROUS EMPTY — Reverse route (record rights). Retain DANGEROUS EMPTY placards."
                if is_tank
                else "Return empty via reverse route under Car Service Rules."
            ),
            marker_shape=infer_destination_marker_shape(
                wb.origin_station, m4_route, home_stations=home_stations, home_state=home_state
            ),
        )
        results.append({"waybill": wb, "cycles": [move1, move2, move3, move4]})

    return results


def limit_waybills_per_car(
    waybills: List[WaybillRecord],
    empty_cars: Optional[List["EmptyCarRecord"]] = None,
    max_per_car: Optional[int] = None,
) -> Tuple[List[WaybillRecord], List["EmptyCarRecord"]]:
    """
    Caps the number of printed bills (loaded waybills + empty car bills) per physical car.
    When max_per_car >= 2 and a car has an empty car bill, reserves 1 slot for its empty return.
    Unassigned waybills (missing reporting marks or number) are always preserved.
    """
    ebs = list(empty_cars or [])
    if max_per_car is None or max_per_car <= 0:
        return list(waybills), ebs

    eb_by_car: Dict[str, "EmptyCarRecord"] = {}
    for eb in ebs:
        key = f"{eb.reporting_marks.strip().upper()} {eb.car_number.strip()}"
        if key not in eb_by_car:
            eb_by_car[key] = eb

    wb_counts: Dict[str, int] = {}
    kept_wbs: List[WaybillRecord] = []
    for wb in waybills:
        if wb.car_reporting_marks and wb.car_number:
            key = f"{wb.car_reporting_marks.strip().upper()} {wb.car_number.strip()}"
            wb_limit = (max_per_car - 1) if (max_per_car >= 2 and key in eb_by_car) else max_per_car
            if wb_counts.get(key, 0) >= wb_limit:
                continue
            wb_counts[key] = wb_counts.get(key, 0) + 1
        kept_wbs.append(wb)

    kept_ebs: List["EmptyCarRecord"] = []
    seen_eb_cars: set = set()
    for eb in ebs:
        key = f"{eb.reporting_marks.strip().upper()} {eb.car_number.strip()}"
        if key in seen_eb_cars:
            continue
        if wb_counts.get(key, 0) < max_per_car:
            seen_eb_cars.add(key)
            kept_ebs.append(eb)

    return kept_wbs, kept_ebs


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
    private_owner: Optional[str] = Field(None, description="Private car line or owner name (e.g. Union Tank Car Co., GATX)")
    return_via_route: Optional[str] = Field(None, description="Reverse/home return routing for private-owner cars")
    instructions: str = Field("Return empty via Reverse Route or direct to home rails under Car Service Rules.")

    @property
    def is_private_owner(self) -> bool:
        if self.private_owner:
            return True
        marks = (self.reporting_marks or "").strip().upper()
        return marks.endswith("X") or marks in {"PFE", "SFRD", "FGE", "WFE", "BREX", "MDT"}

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


class OverlaySlipType(str, Enum):
    DIVERSION = "diversion"
    HOLD = "hold"
    OFF_SPOT = "off_spot"
    STOP_OFF = "stop_off"
    CLEAN_OUT = "clean_out"
    TEMP_WAYBILL = "temp_waybill"


_OVERLAY_STYLES: Dict[OverlaySlipType, Dict[str, str]] = {
    OverlaySlipType.DIVERSION: {
        "title": "DIVERSION / RECONSIGNMENT",
        "subtitle": "CHANGE DESTINATION OR CONSIGNEE EN ROUTE",
        "form_no": "Form 162",
        "bg_color": "#dbeafe",
        "paper_label": "Light Blue Stock",
        "accent_color": "#1e40af",
    },
    OverlaySlipType.HOLD: {
        "title": "HOLD CAR ORDER",
        "subtitle": "DO NOT MOVE BEYOND DESIGNATED HOLD TRACK",
        "form_no": "Form 164",
        "bg_color": "#fef3c7",
        "paper_label": "Amber / Buff Stock",
        "accent_color": "#b45309",
    },
    OverlaySlipType.OFF_SPOT: {
        "title": "OFF-SPOT NOTICE",
        "subtitle": "INDUSTRY SPUR FULL — HOLD FOR RE-SPOT",
        "form_no": "Form 166",
        "bg_color": "#ede9fe",
        "paper_label": "Lavender Stock",
        "accent_color": "#5b21b6",
    },
    OverlaySlipType.STOP_OFF: {
        "title": "STOP-OFF PRIVILEGE",
        "subtitle": "STOP TO PARTIALLY LOAD OR UNLOAD",
        "form_no": "Form 168",
        "bg_color": "#d1fae5",
        "paper_label": "Light Green Stock",
        "accent_color": "#065f46",
    },
    OverlaySlipType.CLEAN_OUT: {
        "title": "CLEAN-OUT & CONDITION",
        "subtitle": "RELEASE EMPTY TO CLEAN-OUT TRACK BEFORE LOADING",
        "form_no": "Form 170",
        "bg_color": "#ffedd5",
        "paper_label": "Peach Stock",
        "accent_color": "#9a3412",
    },
    OverlaySlipType.TEMP_WAYBILL: {
        "title": "TEMPORARY WAYBILL",
        "subtitle": "NON-REVENUE / CAR MOVING AHEAD OF REGULAR BILLING",
        "form_no": "Form 172",
        "bg_color": "#f3f4f6",
        "paper_label": "Manila / Buff Stock",
        "accent_color": "#374151",
    },
}


class OverlaySlipRecord(BaseModel):
    """
    Special-action sleeve overlay slip (2.5" x 3.5") placed in front of an active waybill
    inside a Tony Thompson gaming-card sleeve (Diversion, Hold, Off-Spot, Stop-Off, Clean-Out).
    """
    slip_type: OverlaySlipType = Field(..., description="Overlay category")
    reporting_marks: Optional[str] = Field(None, description="Optional car reporting marks")
    car_number: Optional[str] = Field(None, description="Optional car number")
    station: str = Field(..., description="Station where order applies")
    track: Optional[str] = Field(None, description="Hold, clean-out, or stop-off track")
    new_destination: Optional[str] = Field(None, description="Diverted destination station/city")
    new_consignee: Optional[str] = Field(None, description="New consignee or stop-off party")
    new_route: Optional[str] = Field(None, description="Updated routing if diverted")
    reason: Optional[str] = Field(None, description="Reason or commodity note")
    date: Optional[str] = Field(DEFAULT_ISSUE_DATE, description="Order issue date")
    authorized_by: str = Field("Agent", description="Issuing agent, yardmaster, or dispatcher")
    instructions: Optional[str] = Field(None, description="Special crew instructions")

    @property
    def slip_style(self) -> Dict[str, str]:
        return dict(_OVERLAY_STYLES[self.slip_type])


def default_overlay_slips(station: str = "Guadalupe") -> List[OverlaySlipRecord]:
    """Returns a starter set of 5 prototype overlay slips when none are configured."""
    return [
        OverlaySlipRecord(
            slip_type=OverlaySlipType.DIVERSION,
            reporting_marks="PFE",
            car_number="41982",
            station=station,
            new_destination="Kansas City, MO",
            new_consignee="Midwest Produce Exchange",
            new_route="SP - OGDEN - UP",
            reason="Shipper reconsignment wire #412",
            authorized_by="C. D. Agent",
            instructions="Re-ice to full capacity before forwarding.",
        ),
        OverlaySlipRecord(
            slip_type=OverlaySlipType.HOLD,
            station=station,
            track="Hold Track",
            reason="Awaiting billing / shipper release",
            authorized_by="F. K. Harmon, YM",
            instructions="Hold on designated yard track until released by Agent.",
        ),
        OverlaySlipRecord(
            slip_type=OverlaySlipType.OFF_SPOT,
            station="Santa Maria",
            track="Team Track",
            reason="Packing House Spur full (4/4 cars)",
            authorized_by="J. D. Thompson",
            instructions="Spot at Door 1 on next switch after pull.",
        ),
        OverlaySlipRecord(
            slip_type=OverlaySlipType.STOP_OFF,
            station="Santa Maria",
            track="Team Track",
            new_consignee="Valley Farm Implement Co.",
            reason="Partial unload (2 tractors)",
            authorized_by="Agent",
            instructions="Forward balance of load to final destination on waybill.",
        ),
        OverlaySlipRecord(
            slip_type=OverlaySlipType.CLEAN_OUT,
            station=station,
            track="Rip / Clean-Out Track",
            reason="Remove dunnage and sweep floor",
            authorized_by="E. H. Miller",
            instructions="Release as Class A boxcar when swept clean.",
        ),
        OverlaySlipRecord(
            slip_type=OverlaySlipType.TEMP_WAYBILL,
            reporting_marks="SP",
            car_number="94821",
            station=station,
            new_destination="San Luis Obispo, CA",
            new_consignee="Freight Agent (Regular Billing Follows)",
            new_route="SP Coast Line",
            reason="Car moving ahead of revenue waybill #A-74901",
            authorized_by="C. D. Agent",
            instructions="Deliver only upon surrender of regular revenue waybill.",
        ),
    ]


class WeighSlipRecord(BaseModel):
    """
    Track Scale Weigh Slip / Scale Ticket (SP Form 158, 2.5" x 3.5").
    """
    reporting_marks: str = Field(..., description="Car initial")
    car_number: str = Field(..., description="Car road number")
    aar_type: str = Field("XM", description="AAR mechanical designation")
    scale_station: str = Field("Guadalupe", description="Track scale station")
    waybill_number: Optional[str] = Field("A-74821", description="Associated waybill serial number")
    commodity: str = Field("Freight", description="Lading description")
    gross_lbs: Optional[int] = Field(None, description="Scale gross weight in lbs")
    tare_lbs: Optional[int] = Field(None, description="Marked tare weight in lbs")
    net_lbs: Optional[int] = Field(None, description="Computed net weight in lbs")
    date: Optional[str] = Field(DEFAULT_ISSUE_DATE, description="Weigh date")
    weighmaster: str = Field("H. G. Scales, Weighmaster", description="Weighmaster signature")


def build_weigh_slips(
    waybills: List[WaybillRecord],
    default_scale_station: str = "Guadalupe",
) -> List[WeighSlipRecord]:
    """Builds weigh slips from waybills requesting track scale weighing, with sample fallbacks."""
    slips: List[WeighSlipRecord] = []
    for wb in waybills:
        needs_weigh = bool(wb.weigh_at) or "weigh" in (wb.special_instructions or "").lower()
        if not needs_weigh:
            continue
        ws = wb.weight_summary
        tare_val = int(ws["tare"].replace(",", "")) if ws.get("tare") else 44000
        gross_val = int(ws["gross"].replace(",", "")) if ws.get("gross") else (tare_val + (wb.weight_lbs or 42000))
        net_val = max(0, gross_val - tare_val)
        slips.append(
            WeighSlipRecord(
                reporting_marks=wb.car_reporting_marks or "SP",
                car_number=wb.car_number or "94821",
                aar_type=wb.car_aar_type,
                scale_station=wb.weigh_at or default_scale_station,
                waybill_number=wb.waybill_number,
                commodity=wb.commodity,
                gross_lbs=gross_val,
                tare_lbs=tare_val,
                net_lbs=net_val,
                date=wb.date or DEFAULT_ISSUE_DATE,
            )
        )
    if not slips:
        slips = [
            WeighSlipRecord(
                reporting_marks="SP",
                car_number="154302",
                aar_type="HM",
                scale_station=default_scale_station,
                waybill_number="A-74880",
                commodity="Crushed Limestone",
                gross_lbs=146000,
                tare_lbs=44000,
                net_lbs=102000,
            ),
            WeighSlipRecord(
                reporting_marks="SP",
                car_number="350814",
                aar_type="GS",
                scale_station=default_scale_station,
                waybill_number="A-74885",
                commodity="Sugar Beets",
                gross_lbs=132400,
                tare_lbs=44000,
                net_lbs=88400,
            ),
        ]
    return slips


class CabooseCardRecord(BaseModel):
    """
    2.5" x 3.5" Caboose Assignment / Pool Card (SP Form C-14).
    """
    reporting_marks: str = Field("SP", description="Caboose reporting marks")
    car_number: str = Field(..., description="Caboose number, e.g. 1024")
    aar_type: str = Field("NE", description="AAR caboose code")
    car_class: str = Field("C-30-1 Steel Cupola", description="Caboose class or description")
    home_terminal: str = Field("Guadalupe Yard", description="Assigned home terminal")
    assigned_train: str = Field("Pool Service", description="Assigned train symbol or pool")
    conductor: Optional[str] = Field("J. D. Thompson", description="Assigned conductor")
    pool_status: str = Field("ASSIGNED", description="ASSIGNED or POOL SERVICE")
    notes: Optional[str] = Field("Keep markers, flags, and torpedoes stocked.", description="Crew / servicing notes")


def build_caboose_cards(
    cars: List[Any],
    trains: Optional[List[Any]] = None,
    home_road: str = "SP",
    home_terminal: str = "Guadalupe Yard",
) -> List[CabooseCardRecord]:
    """Builds 2.5" x 3.5" caboose assignment/pool cards from roster NE cars and train assignments."""
    train_by_cab: Dict[str, Any] = {}
    for t in (trains or []):
        if getattr(t, "caboose", None):
            train_by_cab[t.caboose.strip().upper()] = t

    cards: List[CabooseCardRecord] = []
    seen = set()
    for c in cars:
        if (getattr(c, "aar_type", "") or "").upper() != "NE":
            continue
        desig = f"{c.reporting_marks} {c.car_number}".strip().upper()
        seen.add(desig)
        trn = train_by_cab.get(desig)
        cards.append(
            CabooseCardRecord(
                reporting_marks=c.reporting_marks,
                car_number=c.car_number,
                aar_type=c.aar_type,
                car_class=c.car_type_desc or "Bay Window / Cupola Caboose",
                home_terminal=c.home_division or home_terminal,
                assigned_train=trn.name if trn else "Pool Service",
                conductor=trn.conductor if trn else "Extra Board",
                pool_status="ASSIGNED" if trn else "POOL SERVICE",
                notes=c.notes or "Keep markers, flags, and torpedoes stocked.",
            )
        )
    for cab_key, trn in train_by_cab.items():
        if cab_key in seen:
            continue
        parts = cab_key.split()
        marks = parts[0] if len(parts) > 1 else home_road
        num = parts[-1]
        cards.append(
            CabooseCardRecord(
                reporting_marks=marks,
                car_number=num,
                home_terminal=home_terminal,
                assigned_train=trn.name,
                conductor=trn.conductor,
                pool_status="ASSIGNED",
            )
        )
    if not cards:
        cards.append(
            CabooseCardRecord(
                reporting_marks=home_road,
                car_number="1024",
                home_terminal=home_terminal,
                assigned_train="SP Local 501",
                conductor="J. D. Thompson",
                pool_status="ASSIGNED",
            )
        )
    return cards


def default_mow_waybills(home_station: str = "Guadalupe, CA") -> List[WaybillRecord]:
    """Returns starter MOW / Company Service non-revenue waybills."""
    return [
        WaybillRecord(
            waybill_number="MOW-101",
            origin_station=home_station,
            shipper="MOW Roadmaster — Stores",
            destination_station="Santa Maria, CA",
            destination_track="MOW Siding",
            consignee="Section Gang #4",
            route="SP Coast Line (Company Service)",
            commodity="Crushed Rock Ballast",
            car_reporting_marks="SPMW",
            car_number="4120",
            car_aar_type="HM",
            is_company_service=True,
            car_count=3,
            cut_cars=["SPMW 4120", "SPMW 4121", "SPMW 4122"],
            special_instructions="COMPANY SERVICE — NON-REVENUE. Spot for section ballast dump.",
        ),
        WaybillRecord(
            waybill_number="MOW-102",
            origin_station=home_station,
            shipper="Fuel & Water Dept.",
            destination_station="San Luis Obispo, CA",
            destination_track="Engine House Fuel Track",
            consignee="Roundhouse Foreman",
            route="SP Coast Line (Company Service)",
            commodity="Company Bunker C Fuel & Lube Oil",
            car_reporting_marks="SPMW",
            car_number="884",
            car_aar_type="TM",
            is_company_service=True,
            compartments=["Comp A: Bunker C Fuel (6,000 gal)", "Comp B: Journal Oil (2,000 gal)", "Comp C: Valve Oil (2,000 gal)"],
            special_instructions="COMPANY SERVICE — NON-REVENUE. Multi-compartment tender.",
        ),
    ]
