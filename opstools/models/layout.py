from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field


class TrackType(str, Enum):
    INDUSTRY = "industry"
    TEAM = "team"
    YARD = "yard"
    INTERCHANGE = "interchange"
    STAGING = "staging"
    SIDING = "siding"


class Spot(BaseModel):
    name: str = Field(..., description="Spot designation, e.g. Door 1, Bulk Silo, Unloading Ramp")
    description: Optional[str] = None


class Track(BaseModel):
    name: str = Field(..., description="Track name, e.g. House Track, Packing House Spur, Track 1")
    track_type: TrackType = Field(TrackType.INDUSTRY, description="Function of the track")
    capacity_cars: int = Field(3, description="Capacity in standard 40ft/50ft cars")
    industry_name: Optional[str] = Field(None, description="Industry served by track")
    commodities_received: List[str] = Field(default_factory=list, description="Commodities accepted")
    commodities_shipped: List[str] = Field(default_factory=list, description="Commodities produced")
    spots: List[Spot] = Field(default_factory=list, description="Specific door or unloading spots")


class Station(BaseModel):
    name: str = Field(..., description="Station or Town name, e.g. Santa Barbara, Guadalupe")
    code: Optional[str] = Field(None, description="Telegraph or station code, e.g. SBA, GPE")
    order: int = Field(0, description="Sequential milepost order along the line")
    tracks: List[Track] = Field(default_factory=list)


class Layout(BaseModel):
    railroad_name: str = Field("Southern Pacific - Coast Division", description="Layout railroad name")
    era: Optional[str] = Field("October 1953", description="Modeled era/date")
    stations: List[Station] = Field(default_factory=list)
