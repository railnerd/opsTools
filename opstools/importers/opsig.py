from opstools.defaults import DEFAULT_WAYBILL_DATE, DEFAULT_DIVISION_NAME
import random
import re
import urllib.request
from pathlib import Path
from typing import Iterable, List, Optional, Dict, Any, Tuple

from opstools.models.layout import Layout, TrackType
from opstools.models.roster import Car
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, is_tank_car_aar

# Official OpSIG Industry Database Regional TSV files
OPSIG_URLS: Dict[str, str] = {
    "est": "https://www.opsig.org/files/industrydb/OpSigEST.txt",
    "mwc": "https://www.opsig.org/files/industrydb/OpSigMWC.txt",
    "sth": "https://www.opsig.org/files/industrydb/OpSigSTH.txt",
    "wst": "https://www.opsig.org/files/industrydb/OpSigWST.txt",
}

DEFAULT_CACHE_DIR = Path(".opsig_cache")


_UNSET = object()


class OpSigIndustry:
    """
    Represents a single industry record from the OpSIG Industry Database:
    https://www.opsig.org/resources/industryDB
    """
    _DATA_SLOTS = (
        "era",
        "industry_name",
        "city",
        "state",
        "railroad",
        "direction",
        "commodity",
        "stcc",
        "reciprocal_switching",
        "source",
    )
    __slots__ = _DATA_SLOTS + ("_parsed_year", "_inferred_aar")

    def __init__(
        self,
        industry_name: str,
        city: str,
        commodity: str,
        era: str = "",
        state: str = "",
        railroad: str = "",
        direction: str = "",
        stcc: str = "",
        reciprocal_switching: str = "",
        source: str = "",
    ) -> None:
        self.era = era
        self.industry_name = industry_name
        self.city = city
        self.state = state
        self.railroad = railroad
        self.direction = direction
        self.commodity = commodity
        self.stcc = stcc
        self.reciprocal_switching = reciprocal_switching
        self.source = source
        self._parsed_year: Any = _UNSET
        self._inferred_aar: Any = _UNSET

    def __repr__(self) -> str:
        return (
            f"OpSigIndustry(industry_name={self.industry_name!r}, city={self.city!r}, "
            f"state={self.state!r}, railroad={self.railroad!r}, commodity={self.commodity!r})"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, OpSigIndustry):
            return NotImplemented
        return tuple(getattr(self, s) for s in self._DATA_SLOTS) == tuple(
            getattr(other, s) for s in self._DATA_SLOTS
        )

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
        if self._parsed_year is _UNSET:
            match = re.search(r"(\d{2,4})", self.era)
            if not match:
                self._parsed_year = None
            else:
                val = int(match.group(1))
                self._parsed_year = 1900 + val if val < 100 else val
        return self._parsed_year

    @property
    def inferred_aar(self) -> str:
        """Cached AAR car type inferred from this industry's commodity."""
        if self._inferred_aar is _UNSET:
            self._inferred_aar = infer_aar_car_type(self.commodity)
        return self._inferred_aar

    @property
    def station_state(self) -> str:
        return f"{self.city}, {self.state}".strip(", ")


def _parse_opsig_lines(lines: Iterable[str]) -> List[OpSigIndustry]:
    """Parses an iterable of tab-separated lines into OpSigIndustry records."""
    records: List[OpSigIndustry] = []
    for raw_line in lines:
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


def parse_opsig_tsv(text: str) -> List[OpSigIndustry]:
    """
    Parses tab-separated text from an OpSIG IndustryDB file into OpSigIndustry records.
    """
    return _parse_opsig_lines(text.splitlines())


def load_opsig_file(path: Path) -> List[OpSigIndustry]:
    """Streams an OpSIG TSV file line-by-line (handling UTF-8 and Windows-1252/Latin-1 encodings)."""
    try:
        with path.open("r", encoding="utf-8", errors="strict") as f:
            return _parse_opsig_lines(f)
    except UnicodeDecodeError:
        with path.open("r", encoding="latin-1") as f:
            return _parse_opsig_lines(f)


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
    if any(k in c for k in ("oil", "gasoline", "lpg", "propane", "butane", "chemical", "acid", "alcohol", "caustic", "chlorine", "asphalt", "molasses", "tallow", "kerosene", "diesel", "petroleum", "fuel", "solvent", "wine", "syrup", "lube", "naphtha", "benzene", "tar", "liquid")):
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


_DEFAULT_COMMODITIES_BY_AAR: Dict[str, List[str]] = {
    "TM": ["Fuel Oil", "Gasoline", "Diesel Fuel"],
    "TA": ["Industrial Acid", "Liquid Chemicals"],
    "TL": ["Liquid Latex", "Chemical Solvent"],
    "TP": ["LPG Propane", "Butane"],
    "TMI": ["Asphalt", "Corn Syrup"],
    "RS": ["Fresh Produce", "Citrus Fruit"],
    "RP": ["Frozen Foods", "Fresh Meat"],
    "RB": ["Canned Beverages", "Wine"],
    "SM": ["Livestock"],
    "HM": ["Coal", "Crushed Rock"],
    "HT": ["Coal", "Iron Ore"],
    "LO": ["Bulk Cement", "Soda Ash"],
    "GS": ["Structural Steel", "Scrap Metal"],
    "GB": ["Steel Pipe", "Scrap Metal"],
    "GA": ["Gravel", "Crushed Stone"],
    "FM": ["Farm Machinery", "Utility Poles"],
    "FC": ["Machinery", "Tractors"],
}


def _fallback_candidates_for_car(car: Car, layout: Layout) -> List[Tuple[str, Any, Any, str]]:
    """Builds AAR-compatible inbound candidates when no on-layout industry handles `car.aar_type`."""
    aar = (car.aar_type or "XM").strip().upper()
    comms = _DEFAULT_COMMODITIES_BY_AAR.get(aar)
    if not comms and is_tank_car_aar(aar):
        comms = _DEFAULT_COMMODITIES_BY_AAR["TM"]
    if not comms:
        return []

    target_stn = None
    target_trk = None
    for stn in layout.stations:
        for trk in stn.tracks:
            if trk.track_type in (TrackType.TEAM, TrackType.INTERCHANGE, TrackType.INDUSTRY):
                target_stn, target_trk = stn, trk
                if trk.track_type == TrackType.TEAM:
                    break
        if target_trk and target_trk.track_type == TrackType.TEAM:
            break
    if target_stn is None and layout.stations:
        target_stn = layout.stations[0]
        target_trk = target_stn.tracks[0] if target_stn.tracks else None
    if target_stn is None or target_trk is None:
        return []

    return [("INBOUND", target_stn, target_trk, comm) for comm in comms]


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
    pool_by_dir: Optional[Dict[str, List[OpSigIndustry]]] = None,
    match_cache: Optional[Dict[Tuple[str, str], List[OpSigIndustry]]] = None,
) -> WaybillRecord:
    flow_type, station, track, commodity = candidate
    aar_type = infer_aar_car_type(commodity)

    needed_dir = "R" if flow_type == "OUTBOUND" else "S"
    cache_key = (commodity, needed_dir)
    if match_cache is not None and cache_key in match_cache:
        matches = match_cache[cache_key]
    else:
        keywords = [
            w for w in re.split(r"\W+", commodity.lower())
            if len(w) >= 4 and w not in ("under", "standard", "general", "crated", "bagged", "refined")
        ]
        dir_pool = (pool_by_dir.get(needed_dir) if pool_by_dir else None)
        search_base = dir_pool if dir_pool is not None else pool

        matches = []
        for kw in keywords:
            matches = search_opsig(
                search_base,
                commodity=kw,
                direction=None if dir_pool is not None else needed_dir,
            )
            if matches:
                break
        if not matches:
            aar_is_tank = is_tank_car_aar(aar_type)
            matches = [
                ind for ind in search_base
                if ind.inferred_aar == aar_type
                or (aar_is_tank and is_tank_car_aar(ind.inferred_aar))
            ]
        if not matches:
            matches = dir_pool if dir_pool is not None else (search_opsig(pool, direction=needed_dir) or pool)
        if match_cache is not None:
            match_cache[cache_key] = matches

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

    off_aar = infer_aar_car_type(off_ind.commodity)
    off_compatible = (off_aar == aar_type) or (is_tank_car_aar(aar_type) and is_tank_car_aar(off_aar))
    commodity_label = f"{commodity} ({off_ind.commodity})" if off_compatible else commodity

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
        commodity=commodity_label,
        car_reporting_marks=car_marks,
        car_number=car_num,
        car_aar_type=aar_type,
        weight_lbs=rng.choice([36000, 42000, 48500, 54000, 62000]),
        special_instructions=special_notes,
    )


def _build_empty_car_bill(
    car: Car,
    layout: Layout,
    layout_rr_abbrev: str,
    date_str: str = DEFAULT_WAYBILL_DATE,
    cycle_idx: Optional[int] = None,
    rng: Optional[random.Random] = None,
) -> EmptyCarRecord:
    """
    Constructs a prototypical SP Form 151 Empty Car Bill for `car`.
    Foreign cars are routed FOR HOME via matching gateway/interchange tracks.
    Home road cars are routed FOR LOADING to matching on-layout industries.
    """
    r = rng or random.Random()
    home_road = (car.home_road or car.reporting_marks).upper()
    layout_road = layout_rr_abbrev.upper()

    # Determine if foreign car vs home road / captive fleet
    is_foreign = home_road not in (layout_road, "SP", "PFE", "PMT") and home_road != layout_road

    # Collect layout gateway tracks (interchange, car_float, staging)
    gateway_tracks = []
    for stn in layout.stations:
        for trk in stn.tracks:
            if trk.track_type in (TrackType.INTERCHANGE, TrackType.CAR_FLOAT, TrackType.STAGING):
                gateway_tracks.append((stn, trk))

    # Collect layout industry/team tracks that could load this car type
    industry_tracks = []
    for stn in layout.stations:
        for trk in stn.tracks:
            if trk.track_type in (TrackType.INDUSTRY, TrackType.TEAM):
                for comm in trk.commodities_shipped:
                    if infer_aar_car_type(comm) == car.aar_type:
                        industry_tracks.append((stn, trk, comm))

    if is_foreign:
        # Route FOR HOME under Car Service Rules
        matching_gateway = None
        for stn, trk in gateway_tracks:
            if trk.connecting_railroads and any(home_road in cr.upper() for cr in trk.connecting_railroads):
                matching_gateway = (stn, trk)
                break
        if not matching_gateway and gateway_tracks:
            matching_gateway = r.choice(gateway_tracks)

        if matching_gateway:
            dest_stn, dest_trk = matching_gateway
            dest_station_str = f"{dest_stn.name}, CA"
            dest_track_str = dest_trk.name
            home_junction = dest_trk.junction_name or dest_stn.name
        else:
            dest_station_str = "Guadalupe, CA"
            dest_track_str = "Interchange Track"
            home_junction = "Roseville, CA"

        billing_stn = "Santa Maria, CA" if len(layout.stations) > 1 else "Guadalupe, CA"
        purpose = "home"
        deck_str = f" (Deck #{cycle_idx})" if cycle_idx else ""
        instructions = f"Return empty to {home_road} rails via {home_junction} under Car Service Rules.{deck_str}"
    else:
        # Route FOR LOADING
        if industry_tracks:
            cand_stn, cand_trk, cand_comm = r.choice(industry_tracks)
            dest_station_str = f"{cand_stn.name}, CA"
            dest_track_str = cand_trk.name
            ind_name = cand_trk.industry_name or cand_trk.name
            instructions = f"Spot at {ind_name} for {cand_comm} loading."
        else:
            dest_station_str = "Santa Maria, CA"
            dest_track_str = "Team Track"
            instructions = "Spot at public delivery track for outbound loading."

        billing_stn = "Guadalupe, CA"
        home_junction = car.home_division or DEFAULT_DIVISION_NAME
        purpose = "loading"
        if cycle_idx:
            instructions += f" (Deck #{cycle_idx})"

    return EmptyCarRecord(
        reporting_marks=car.reporting_marks,
        car_number=car.car_number,
        aar_type=car.aar_type,
        home_road=home_road,
        home_junction=home_junction,
        destination_station=dest_station_str,
        destination_track=dest_track_str,
        billing_station=billing_stn,
        date=date_str,
        purpose=purpose,
        instructions=instructions,
    )


def _build_empty_tank_car_waybill(
    car: Car,
    layout: Layout,
    layout_rr_abbrev: str,
    wb_seq: int,
    last_commodity: Optional[str] = None,
    date_str: str = DEFAULT_WAYBILL_DATE,
    cycle_idx: Optional[int] = None,
    rng: Optional[random.Random] = None,
) -> WaybillRecord:
    """
    Constructs a prototype Freight Waybill for an empty tank car return.
    Per prototype practice (and Tony Thompson's Modeling the SP research), empty tank cars
    never move on SP Form 151 Empty Car Bills due to residual volatile vapors; they return
    on a regular Freight Waybill marked DANGEROUS EMPTY with the prior lading identified.
    """
    r = rng or random.Random()
    home_road = (car.home_road or car.reporting_marks).upper()
    layout_road = layout_rr_abbrev.upper()

    # Pick an on-layout unloading station/industry as the return origin
    origin_stn_name = layout.stations[0].name if layout.stations else "Guadalupe"
    shipper_name = f"Local Agent ({origin_stn_name})"
    gateway_track = None
    for stn in layout.stations:
        for trk in stn.tracks:
            if trk.track_type in (TrackType.INDUSTRY, TrackType.TEAM) and any(
                infer_aar_car_type(c) == car.aar_type for c in (trk.commodities_received or [])
            ):
                origin_stn_name = stn.name
                shipper_name = trk.industry_name or trk.name
            elif trk.track_type in (TrackType.INTERCHANGE, TrackType.CAR_FLOAT, TrackType.STAGING):
                if gateway_track is None:
                    gateway_track = (stn, trk)

    if gateway_track and gateway_track[1].connecting_railroads:
        conn_rr = gateway_track[1].connecting_railroads[0]
        route = f"{layout_road} - {gateway_track[1].junction_name or gateway_track[0].name} - {conn_rr}"
    else:
        route = f"{layout_road} - REVERSE ROUTE"

    dest_station = car.home_division or "Avon, CA"
    consignee = f"{home_road} Tank Car Return / Refinery"
    if last_commodity and is_tank_car_aar(infer_aar_car_type(last_commodity)):
        last_comm = last_commodity.strip().upper()
    else:
        last_comm = "PETROLEUM"
    instructions = "DANGEROUS EMPTY — Reverse route. Retain placards."

    return WaybillRecord(
        waybill_number=f"{layout_road}-MT-{wb_seq:04d}",
        date=date_str,
        origin_road=layout.railroad_name,
        origin_station=f"{origin_stn_name}, CA",
        shipper=shipper_name,
        destination_station=dest_station,
        consignee=consignee,
        route=route,
        commodity=f"EMPTY TANK CAR (LAST: {last_comm})",
        car_reporting_marks=car.reporting_marks,
        car_number=car.car_number,
        car_aar_type=car.aar_type,
        weight_lbs=0,
        stamps=["DANGEROUS EMPTY"],
        special_instructions=instructions,
    )


def generate_traffic_from_opsig(
    layout: Layout,
    opsig_records: List[OpSigIndustry],
    cars: Optional[List[Car]] = None,
    count: int = 9,
    per_car: Optional[int] = None,
    include_empty: bool = True,
    max_year: Optional[int] = None,
    date_str: str = DEFAULT_WAYBILL_DATE,
    seed: Optional[int] = None,
    max_waybills: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Automatically pairs on-layout industries in `layout` with matching off-layout
    industries from `opsig_records` based on commodities shipped and received.

    Returns a dictionary:
        {"waybills": List[WaybillRecord], "empty_cars": List[EmptyCarRecord]}

    If `per_car` is set (e.g. per_car=4) and `cars` is provided:
        - When `include_empty` is True (default) and `per_car >= 2`:
          Generates `per_car - 1` loaded waybills + 1 SP Form 151 empty car bill per car,
          forming a complete N-card session turnover deck for every car in the roster.
        - When `include_empty` is False:
          Generates all `per_car` loaded waybills for every car.
    Otherwise:
        - Generates `count` loaded waybills. If `include_empty` is True and `cars` is provided,
          also generates matching empty car movements for the layout.
    """
    rng = random.Random(seed)
    waybills: List[WaybillRecord] = []
    empty_cars: List[EmptyCarRecord] = []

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
        return {"waybills": waybills, "empty_cars": empty_cars}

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
    pool_by_dir: Dict[str, List[OpSigIndustry]] = {
        "S": search_opsig(pool, direction="S") or pool,
        "R": search_opsig(pool, direction="R") or pool,
    }
    match_cache: Dict[Tuple[str, str], List[OpSigIndustry]] = {}

    if per_car and cars:
        # Determine how many loaded waybills vs empty bills per car
        if include_empty and per_car >= 2:
            loaded_per_car = per_car - 1
            has_empty_in_deck = True
        else:
            loaded_per_car = per_car
            has_empty_in_deck = False

        cap = max_waybills if (max_waybills is not None and max_waybills > 0) else None

        for car in cars:
            if cap is not None and (len(waybills) + len(empty_cars)) >= cap:
                break

            car_is_tank = is_tank_car_aar(car.aar_type)
            car_candidates = [
                c for c in on_layout_candidates
                if infer_aar_car_type(c[3]) == car.aar_type
                or (car_is_tank and is_tank_car_aar(infer_aar_car_type(c[3])))
            ]
            if not car_candidates:
                car_candidates = _fallback_candidates_for_car(car, layout) or on_layout_candidates

            pool_shuffled = list(car_candidates)
            rng.shuffle(pool_shuffled)

            for i in range(loaded_per_car):
                if cap is not None and (len(waybills) + len(empty_cars)) >= cap:
                    break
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
                    pool_by_dir=pool_by_dir,
                    match_cache=match_cache,
                )
                waybills.append(wb)
                wb_seq += 1

            if has_empty_in_deck and (cap is None or (len(waybills) + len(empty_cars)) < cap):
                if is_tank_car_aar(car.aar_type):
                    last_comm = next(
                        (w.commodity for w in reversed(waybills) if w.car_number == car.car_number),
                        None,
                    )
                    tank_mt = _build_empty_tank_car_waybill(
                        car=car,
                        layout=layout,
                        layout_rr_abbrev=layout_rr_abbrev,
                        wb_seq=wb_seq,
                        last_commodity=last_comm,
                        date_str=date_str,
                        cycle_idx=per_car,
                        rng=rng,
                    )
                    waybills.append(tank_mt)
                    wb_seq += 1
                else:
                    empty_bill = _build_empty_car_bill(
                        car=car,
                        layout=layout,
                        layout_rr_abbrev=layout_rr_abbrev,
                        date_str=date_str,
                        cycle_idx=per_car,
                        rng=rng,
                    )
                    empty_cars.append(empty_bill)

        return {"waybills": waybills, "empty_cars": empty_cars}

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
            pool_by_dir=pool_by_dir,
            match_cache=match_cache,
        )
        waybills.append(wb)
        wb_seq += 1

    if include_empty and cars:
        num_empty = max(1, len(cars) // 3)
        sample_cars = rng.sample(cars, min(num_empty, len(cars)))
        for c in sample_cars:
            if is_tank_car_aar(c.aar_type):
                last_comm = next(
                    (w.commodity for w in reversed(waybills) if w.car_number == c.car_number),
                    None,
                )
                waybills.append(
                    _build_empty_tank_car_waybill(
                        car=c,
                        layout=layout,
                        layout_rr_abbrev=layout_rr_abbrev,
                        wb_seq=wb_seq,
                        last_commodity=last_comm,
                        date_str=date_str,
                        rng=rng,
                    )
                )
                wb_seq += 1
            else:
                eb = _build_empty_car_bill(
                    car=c,
                    layout=layout,
                    layout_rr_abbrev=layout_rr_abbrev,
                    date_str=date_str,
                    rng=rng,
                )
                empty_cars.append(eb)

    return {"waybills": waybills, "empty_cars": empty_cars}


def generate_waybills_from_opsig(
    layout: Layout,
    opsig_records: List[OpSigIndustry],
    cars: Optional[List[Car]] = None,
    count: int = 9,
    per_car: Optional[int] = None,
    include_empty: bool = False,
    max_year: Optional[int] = None,
    date_str: str = DEFAULT_WAYBILL_DATE,
    seed: Optional[int] = None,
    max_waybills: Optional[int] = None,
) -> List[WaybillRecord]:
    """
    Backwards-compatible helper returning List[WaybillRecord].
    """
    traffic = generate_traffic_from_opsig(
        layout=layout,
        opsig_records=opsig_records,
        cars=cars,
        count=count,
        per_car=per_car,
        include_empty=include_empty,
        max_year=max_year,
        date_str=date_str,
        seed=seed,
        max_waybills=max_waybills,
    )
    return traffic["waybills"]
