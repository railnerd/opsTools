from opstools.defaults import (
    DEFAULT_SESSION_DATE,
    DEFAULT_ERA,
    DEFAULT_DIVISION_NAME,
    DEFAULT_CHIEF_DISPATCHER,
)
from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field


class TrackType(str, Enum):
    INDUSTRY = "industry"
    TEAM = "team"
    YARD = "yard"
    INTERCHANGE = "interchange"
    CAR_FLOAT = "car_float"
    STAGING = "staging"
    SIDING = "siding"


class Spot(BaseModel):
    name: str = Field(..., description="Spot designation, e.g. Door 1, Port Track 1, Starboard Track 3")
    description: Optional[str] = None


class Track(BaseModel):
    name: str = Field(..., description="Track name, e.g. House Track, Packing House Spur, Car Float Slip 1")
    track_type: TrackType = Field(TrackType.INDUSTRY, description="Function of the track")
    capacity_cars: int = Field(3, description="Capacity in standard 40ft/50ft cars")
    industry_name: Optional[str] = Field(None, description="Industry, connecting railroad, or float terminal name")
    connecting_railroads: List[str] = Field(
        default_factory=list,
        description="Reporting marks of railroads served via this interchange, car float, or staging track (e.g. ['ATSF', 'WP', 'UP'])",
    )
    junction_name: Optional[str] = Field(
        None,
        description="Prototype interchange junction or marine terminal (e.g. 'Guadalupe Jct', 'SF Pier 43')",
    )
    idler_required: bool = Field(
        False,
        description="For car_float tracks: whether a reach/idler flatcar is required on the float bridge apron",
    )
    commodities_received: List[str] = Field(default_factory=list, description="Commodities accepted")
    commodities_shipped: List[str] = Field(default_factory=list, description="Commodities produced")
    spots: List[Spot] = Field(default_factory=list, description="Specific door, unloading, or barge track spots")


class Station(BaseModel):
    name: str = Field(..., description="Station or Town name, e.g. Santa Barbara, Guadalupe")
    code: Optional[str] = Field(None, description="Telegraph or station code, e.g. SBA, GPE")
    order: int = Field(0, description="Sequential milepost order along the line")
    milepost: Optional[float] = Field(None, description="Station milepost from division origin")
    facilities: List[str] = Field(
        default_factory=list,
        description="Station facilities, e.g. ['W', 'F', 'T', 'P', 'TO', 'R', 'B'] (Water, Fuel, Turntable, Phone, Train Order, Register, Bulletin)",
    )
    train_order_office: bool = Field(True, description="Whether station has an open train order office")
    tracks: List[Track] = Field(default_factory=list)


class Train(BaseModel):
    name: str = Field(..., description="Train identification / symbol, e.g. 'SP Local 501 (Santa Maria Turn)'")
    train_number: Optional[str] = Field(None, description="Timetable train schedule number, e.g. '501', '502'")
    class_type: str = Field("4th Class (Local Freight)", description="Timetable class: '1st Class', '2nd Class', '4th Class', or 'Extra'")
    description: Optional[str] = Field(None, description="Operational purpose of the train")
    engine: str = Field("SP 2788", description="Locomotive assignment, e.g. 'SP 2788 (Consolidation 2-8-0)'")
    caboose: Optional[str] = Field(None, description="Caboose / Waycar, e.g. 'SP 1024'")
    conductor: str = Field("J. D. Thompson", description="Assigned conductor")
    engineer: Optional[str] = Field("W. C. Myers", description="Assigned engineer")
    staging_track: Optional[str] = Field(None, description="Assigned mole or staging track, e.g. 'Staging Track 1'")
    departure_time: Optional[str] = Field(None, description="Scheduled departure time, e.g. '07:30 AM'")
    arrival_time: Optional[str] = Field(None, description="Scheduled arrival time, e.g. '11:45 AM'")
    direction: Optional[str] = Field(None, description="Operating timetable direction, e.g. 'WESTBOUND' or 'EASTBOUND'")
    stations: List[str] = Field(default_factory=list, description="Stations served by this train (empty = all stations)")
    tracks: List[str] = Field(default_factory=list, description="Specific tracks or industries served (empty = all tracks at served stations)")


class MarineTransfer(BaseModel):
    transfer_id: str = Field(..., description="Unique transfer identifier, e.g. 'F-101'")
    name: str = Field(..., description="Transfer service name, e.g. 'Morning Richmond Transfer'")
    float_name: str = Field("SP Float No. 18", description="Name or number of car float barge")
    tugboat: str = Field("Tug 'Sea Wolf'", description="Assigned tugboat name")
    apron_track: str = Field("China Basin Float Slip", description="Serving float slip / bridge apron track name")
    connecting_railroads: List[str] = Field(default_factory=list, description="Railroads reached via this transfer, e.g. ['ATSF']")
    origin_terminal: str = Field("Richmond Yard, CA", description="Off-layout marine origin terminal")
    destination_terminal: Optional[str] = Field(None, description="Off-layout destination terminal")
    arrival_time: Optional[str] = Field("07:30 AM", description="Scheduled barge arrival time at slip")
    departure_time: Optional[str] = Field("08:45 AM", description="Scheduled barge departure / cast-off time")
    capacity_cars: int = Field(8, description="Capacity of this car float barge in cars")


class Layout(BaseModel):
    railroad_name: str = Field("Southern Pacific - Coast Division", description="Layout railroad name")
    era: Optional[str] = Field(DEFAULT_ERA, description="Modeled era/date")
    session_date: str = Field(DEFAULT_SESSION_DATE, description="Default operating session date printed on paperwork")
    division_name: str = Field(DEFAULT_DIVISION_NAME, description="Division name printed on dispatching paperwork")
    chief_dispatcher: str = Field(DEFAULT_CHIEF_DISPATCHER, description="Chief train dispatcher name (e.g. 'J. B. Barnes')")
    output_dir: Optional[str] = Field(None, description="Default directory where generated paperwork is saved")
    stations: List[Station] = Field(default_factory=list)
    trains: List[Train] = Field(default_factory=list, description="Scheduled trains operating on the layout")
    marine_transfers: List[MarineTransfer] = Field(default_factory=list, description="Scheduled car float marine transfers")

    @property
    def has_car_float(self) -> bool:
        """Returns True if the layout specifies any CAR_FLOAT tracks or marine transfers."""
        if self.marine_transfers:
            return True
        for stn in self.stations:
            for trk in stn.tracks:
                if trk.track_type == TrackType.CAR_FLOAT or trk.track_type == "car_float":
                    return True
        return False

    @property
    def has_staging(self) -> bool:
        """Returns True if the layout specifies any STAGING tracks."""
        for stn in self.stations:
            for trk in stn.tracks:
                if trk.track_type == TrackType.STAGING or trk.track_type == "staging":
                    return True
        return False

    def find_marine_transfer(self, query: str) -> Optional[MarineTransfer]:
        q = query.strip().lower()
        for t in self.marine_transfers:
            if t.transfer_id.lower() == q or q in t.name.lower() or q in t.float_name.lower():
                return t
        return None

    def find_gateway_for_route(self, route: str) -> Optional[tuple]:
        """
        Finds the best matching (Station, Track) gateway (car_float, interchange, or staging)
        on the layout for a given waybill route string.
        Prioritizes specific connecting_railroads matches (Car Float / Interchange -> Staging).
        """
        route_upper = route.upper()
        fallback_gateway = None

        # First pass: look for explicit connecting_railroads match on car_float, interchange, or staging
        for stn in self.stations:
            for trk in stn.tracks:
                if trk.track_type in (TrackType.CAR_FLOAT, TrackType.INTERCHANGE, TrackType.STAGING):
                    if fallback_gateway is None:
                        fallback_gateway = (stn, trk)
                    for rr in trk.connecting_railroads:
                        if rr.upper() in route_upper:
                            return (stn, trk)

        return fallback_gateway
