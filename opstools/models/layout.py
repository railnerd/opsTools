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
    tracks: List[Track] = Field(default_factory=list)


class Layout(BaseModel):
    railroad_name: str = Field("Southern Pacific - Coast Division", description="Layout railroad name")
    era: Optional[str] = Field("October 1953", description="Modeled era/date")
    stations: List[Station] = Field(default_factory=list)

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
