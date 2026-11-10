import random
import re
import urllib.request
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from pydantic import BaseModel, Field

from opstools.models.layout import Layout, TrackType
from opstools.models.roster import Car
from opstools.models.waybill import WaybillRecord

# Official OpSIG Industry Database Regional TSV files
OPSIG_URLS: Dict[str, str] = {
    "est": "https://www.opsig.org/files/industrydb/OpSigEST.txt",
    "mwc": "https://www.opsig.org/files/industrydb/OpSigMWC.txt",
    "sth": "https://www.opsig.org/files/industrydb/OpSigSTH.txt",
    "wst": "https://www.opsig.org/files/industrydb/OpSigWST.txt",
}

DEFAULT_CACHE_DIR = Path(".opsig_cache")


class OpSigIndustry(BaseModel):
    """
    Represents a single industry record from the OpSIG Industry Database:
    https://www.opsig.org/resources/industryDB
    """
    era: str = Field("", description="Observation year/era, e.g. '50', '1953', '>50'")
    industry_name: str = Field(..., description="Company or facility name")
    city: str = Field(..., description="City name")
    state: str = Field(..., description="2-letter State/Province code")
    railroad: str = Field("", description="Serving railroad initials; trailing '*' indicates model RR")
    direction: str = Field("", description="'S'=ships, 'R'=receives, ''=either/ships")
    commodity: str = Field(..., description="Principal product(s) shipped or received")
    stcc: str = Field("", description="Standard Transportation Commodity Code (if available)")
    reciprocal_switching: str = Field("", description="'yes' or 'no' if known")
    source: str = Field("", description="Contributor source code")

    @property
    def is_model_railroad(self) -> bool:
        """Model railroads in OpSIG DB have an asterisk at the end of the railroad initials."""
        rr = self.railroad.strip()
        return rr.endswith("*")

    @property
    def clean_railroad(self) -> str:
        """Returns primary serving railroad initials stripped of reciprocal/model '*' markers."""
        rr = self.railroad.strip().lstrip("*").rstrip("*")
        if "," in rr:
            rr = rr.split(",")[0].strip()
        if "(" in rr:
            rr = rr.split("(")[0].strip()
        return rr or "SP"

    @property
    def parsed_year(self) -> Optional[int]:
        """
        Normalizes OpSIG era string (e.g. '50' -> 1950, '1953' -> 1953, '>50' -> 1950)
        for era-appropriate filtering.
        """
        match = re.search(r"(\d{2,4})", self.era)
        if not match:
            return None
        val = int(match.group(1))
        if val < 100:
            return 1900 + val
        return val

    @property
    def station_state(self) -> str:
        return f"{self.city}, {self.state}".strip(", ")


def parse_opsig_tsv(text: str) -> List[OpSigIndustry]:
    """
    Parses tab-separated text from an OpSIG IndustryDB file into OpSigIndustry records.
    """
    records: List[OpSigIndustry] = []
    for raw_line in text.splitlines():
        line = raw_line.strip("\r\n")
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        # Require at least up to commodity (7 columns: indices 0..6)
        if len(cols) < 7:
            continue
        # Pad up to 10 columns if trailing empty tabs were omitted
        while len(cols) < 10:
            cols.append("")

        era, name, city, state, rr, direction, commodity, stcc, recip, source = [
            c.strip() for c in cols[:10]
        ]
        # Skip header rows if present
        if name.lower() in ("industry", "industry/company name", "company"):
            continue
        if not name or not city or not commodity:
            continue

        records.append(
            OpSigIndustry(
                era=era,
                industry_name=name,
                city=city,
                state=state,
                railroad=rr,
                direction=direction.upper(),
                commodity=commodity,
                stcc=stcc,
                reciprocal_switching=recip,
                source=source,
            )
        )
    return records


def load_opsig_file(path: Path) -> List[OpSigIndustry]:
    """Loads an OpSIG TSV file from disk (handling UTF-8 and Windows-1252/Latin-1 encodings)."""
    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")
    return parse_opsig_tsv(text)


def fetch_opsig_region(region: str = "wst", cache_dir: Path = DEFAULT_CACHE_DIR, force: bool = False) -> Path:
    """
    Downloads one of the OpSIG regional database files ('est', 'mwc', 'sth', 'wst')
    from opsig.org and caches it locally.
    """
    region_key = region.lower()
    if region_key not in OPSIG_URLS:
        raise ValueError(f"Unknown OpSIG region '{region}'. Choose from: {', '.join(OPSIG_URLS.keys())}")

    cache_dir.mkdir(parents=True, exist_ok=True)
    url = OPSIG_URLS[region_key]
    filename = url.split("/")[-1]
    dest = cache_dir / filename

    if dest.exists() and not force:
        return dest

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "opsTools/0.1 (Model Railroad Operations Toolkit; +https://www.opsig.org)"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
        dest.write_bytes(data)

    return dest


def search_opsig(
    records: List[OpSigIndustry],
    commodity: Optional[str] = None,
    state: Optional[str] = None,
    railroad: Optional[str] = None,
    direction: Optional[str] = None,
    max_year: Optional[int] = None,
    min_year: Optional[int] = None,
    prototype_only: bool = True,
    limit: Optional[int] = None,
) -> List[OpSigIndustry]:
    """
    Filters OpSIG industry records by commodity substring, state, serving railroad,
    shipping direction ('S' or 'R'), observation year range, and prototype-only status.
    """
    results: List[OpSigIndustry] = []
    comm_q = commodity.lower() if commodity else None
    state_q = state.upper() if state else None
    rr_q = railroad.upper() if railroad else None
    dir_q = direction.upper() if direction else None

    for rec in records:
        if prototype_only and rec.is_model_railroad:
            continue
        if state_q and rec.state.upper() != state_q:
            continue
        if rr_q and rr_q not in rec.railroad.upper():
            continue
        if dir_q:
            # Blank direction in OpSIG means either or ships
            if rec.direction and rec.direction != dir_q:
                continue
        if max_year is not None or min_year is not None:
            yr = rec.parsed_year
            if yr is not None:
                if max_year is not None and yr > max_year:
                    continue
                if min_year is not None and yr < min_year:
                    continue
        if comm_q and comm_q not in rec.commodity.lower():
            continue

        results.append(rec)
        if limit and len(results) >= limit:
            break

    return results


def infer_aar_car_type(commodity: str) -> str:
    """
    Infers the appropriate AAR mechanical designation from a commodity description.
    """
    c = commodity.lower()
    if any(k in c for k in ("celery", "lettuce", "orange", "citrus", "fruit", "vegetable", "produce", "meat", "frozen", "butter", "cheese", "potato", "apple", "pear", "ice", "beer")):
        return "RS"
    if any(k in c for k in ("oil", "gasoline", "lpg", "propane", "butane", "chemical", "acid", "alcohol", "caustic", "chlorine", "asphalt", "molasses", "tallow", "kerosene", "diesel")):
        return "TM"
    if any(k in c for k in ("cement", "covered", "potash", "soda ash", "plastic pellet", "flour", "malt")):
        return "LO"
    if any(k in c for k in ("coal", "coke", "ore", "ballast")):
        return "HM"
    if any(k in c for k in ("scrap", "gravel", "sand", "crushed stone", "pipe", "steel plate", "aggregate", "sugar beet")):
        return "GS"
    if any(k in c for k in ("machinery", "tractor", "implement", "pole", "transformer", "heavy", "boiler")):
        return "FM"
    if any(k in c for k in ("cattle", "livestock", "hogs", "sheep", "stock")):
        return "SM"
    return "XM"


def _build_opsig_waybill(
    candidate: Tuple[str, Any, Any, str],
    chosen_car: Optional[Car],
    layout: Layout,
    layout_rr_abbrev: str,
    pool: List[OpSigIndustry],
    wb_seq: int,
    date_str: str,
    rng: random.Random,
    cycle_idx: Optional[int] = None,
) -> WaybillRecord:
    flow_type, station, track, commodity = candidate
    aar_type = infer_aar_car_type(commodity)

    keywords = [
        w for w in re.split(r"\W+", commodity.lower())
        if len(w) >= 4 and w not in ("under", "standard", "general", "crated", "bagged", "refined")
    ]
    needed_dir = "R" if flow_type == "OUTBOUND" else "S"

    matches: List[OpSigIndustry] = []
    for kw in keywords:
        matches = search_opsig(pool, commodity=kw, direction=needed_dir)
        if matches:
            break
    if not matches:
        matches = search_opsig(pool, direction=needed_dir) or pool

    off_ind = rng.choice(matches)
    off_rr = off_ind.clean_railroad

    car_marks = chosen_car.reporting_marks if chosen_car else layout_rr_abbrev
    car_num = chosen_car.car_number if chosen_car else str(rng.randint(40000, 99999))
    if chosen_car and chosen_car.aar_type:
        aar_type = chosen_car.aar_type

    spot_name = rng.choice(track.spots).name if track.spots else None
    on_layout_track_str = f"{track.name} ({spot_name})" if spot_name else track.name
    on_layout_party = track.industry_name or f"{station.name} Freight Delivery"

    gateway = layout.find_gateway_for_route(off_rr)
    jct_str = f" - {gateway[1].junction_name.upper()} - " if (gateway and gateway[1].junction_name) else " - "

    if flow_type == "OUTBOUND":
        origin_road = layout.railroad_name.upper()
        origin_station = f"{station.name}, CA"
        shipper = on_layout_party
        destination_station = off_ind.station_state
        destination_track = "Industry Spur"
        consignee = off_ind.industry_name
        route = f"{layout_rr_abbrev}{jct_str}{off_rr}" if off_rr != layout_rr_abbrev else f"{layout_rr_abbrev} Direct"
    else:
        origin_road = f"{off_rr} LINES"
        origin_station = off_ind.station_state
        shipper = off_ind.industry_name
        destination_station = f"{station.name}, CA"
        destination_track = on_layout_track_str
        consignee = on_layout_party
        route = f"{off_rr}{jct_str}{layout_rr_abbrev}" if off_rr != layout_rr_abbrev else f"{layout_rr_abbrev} Direct"

    special_notes = None
    if aar_type == "RS":
        special_notes = "Standard Refrigeration - Re-ice at regular icing stations."
    elif aar_type == "TM":
        special_notes = "Inspect dome cover and outlet cap before moving."

    wb_num_str = f"{off_rr}-{wb_seq}"
    if cycle_idx is not None:
        wb_num_str = f"{off_rr}-{wb_seq} (Deck #{cycle_idx})"

    return WaybillRecord(
        waybill_number=wb_num_str,
        date=date_str,
        origin_road=origin_road,
        origin_station=origin_station,
        shipper=shipper,
        destination_station=destination_station,
        destination_track=destination_track,
        consignee=consignee,
        route=route,
        commodity=f"{commodity} ({off_ind.commodity})",
        car_reporting_marks=car_marks,
        car_number=car_num,
        car_aar_type=aar_type,
        weight_lbs=rng.choice([36000, 42000, 48500, 54000, 62000]),
        special_instructions=special_notes,
    )


def generate_waybills_from_opsig(
    layout: Layout,
    opsig_records: List[OpSigIndustry],
    cars: Optional[List[Car]] = None,
    count: int = 9,
    per_car: Optional[int] = None,
    max_year: Optional[int] = None,
    date_str: str = "OCT 14 1953",
    seed: Optional[int] = None,
) -> List[WaybillRecord]:
    """
    Automatically pairs on-layout industries in `layout` with matching off-layout
    industries from `opsig_records` based on commodities shipped and received.

    If `per_car` is set (e.g. per_car=3 or 4) and `cars` is provided, generates
    a varied shipment deck of N unique waybills for each car in the roster.
    Otherwise, generates `count` total waybills matching roster car types.
    """
    rng = random.Random(seed)
    waybills: List[WaybillRecord] = []

    # Collect all on-layout tracks that ship or receive commodities
    on_layout_candidates = []
    for station in layout.stations:
        for track in station.tracks:
            if track.track_type in (TrackType.INDUSTRY, TrackType.TEAM, TrackType.INTERCHANGE, TrackType.CAR_FLOAT):
                for comm in track.commodities_shipped:
                    on_layout_candidates.append(("OUTBOUND", station, track, comm))
                for comm in track.commodities_received:
                    on_layout_candidates.append(("INBOUND", station, track, comm))

    if not on_layout_candidates:
        return waybills

    # Group roster cars by AAR type for realistic assignment
    cars_by_aar: Dict[str, List[Car]] = {}
    for car in (cars or []):
        cars_by_aar.setdefault(car.aar_type, []).append(car)

    # Filter OpSIG pool by era & prototype
    pool = search_opsig(opsig_records, max_year=max_year, prototype_only=True)
    if not pool:
        pool = opsig_records

    layout_rr_abbrev = "SP"
    if "santa fe" in layout.railroad_name.lower() or "atsf" in layout.railroad_name.lower():
        layout_rr_abbrev = "ATSF"
    elif "union pacific" in layout.railroad_name.lower():
        layout_rr_abbrev = "UP"

    wb_seq = 85001

    if per_car and cars:
        # Generate a deck of varied shipments for every car in the roster
        for car in cars:
            # Match candidates for this car's AAR mechanical type
            car_candidates = [
                c for c in on_layout_candidates if infer_aar_car_type(c[3]) == car.aar_type
            ]
            if not car_candidates:
                car_candidates = on_layout_candidates

            pool_shuffled = list(car_candidates)
            rng.shuffle(pool_shuffled)

            for i in range(per_car):
                cand = pool_shuffled[i % len(pool_shuffled)]
                wb = _build_opsig_waybill(
                    candidate=cand,
                    chosen_car=car,
                    layout=layout,
                    layout_rr_abbrev=layout_rr_abbrev,
                    pool=pool,
                    wb_seq=wb_seq,
                    date_str=date_str,
                    rng=rng,
                    cycle_idx=i + 1,
                )
                waybills.append(wb)
                wb_seq += 1
        return waybills

    for _ in range(count):
        flow_type, station, track, commodity = rng.choice(on_layout_candidates)
        aar_type = infer_aar_car_type(commodity)

        matching_cars = cars_by_aar.get(aar_type, [])
        chosen_car = rng.choice(matching_cars) if matching_cars else None

        wb = _build_opsig_waybill(
            candidate=(flow_type, station, track, commodity),
            chosen_car=chosen_car,
            layout=layout,
            layout_rr_abbrev=layout_rr_abbrev,
            pool=pool,
            wb_seq=wb_seq,
            date_str=date_str,
            rng=rng,
        )
        waybills.append(wb)
        wb_seq += 1

    return waybills
