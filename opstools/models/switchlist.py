from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field


class MoveAction(str, Enum):
    PICKUP = "PICKUP"
    SETOUT = "SETOUT"
    HOLD = "HOLD"
    OFFSPOT = "OFF-SPOT"
    MOVE = "MOVE"


class SwitchMove(BaseModel):
    sequence: int = Field(..., description="Order of work")
    action: MoveAction = Field(MoveAction.SETOUT, description="Operation to perform")
    car_initials: str = Field(..., description="Car initials")
    car_number: str = Field(..., description="Car road number")
    car_kind: str = Field("XM", description="AAR type code")
    station: str = Field(..., description="Station or yard location")
    track: str = Field(..., description="Track or spur name")
    spot: Optional[str] = Field(None, description="Spot location, e.g. Door 2")
    destination: str = Field(..., description="Train / Final Destination")
    contents: str = Field("MT", description="Commodity or MT (Empty)")
    remarks: Optional[str] = Field(None, description="Special notes or hazmat instructions")


class SwitchListSheet(BaseModel):
    railroad: str = Field("SOUTHERN PACIFIC COMPANY", description="Operating railroad")
    division: str = Field("COAST DIVISION", description="Operating division")
    form_number: str = Field("FORM 2603 - CONDUCTOR'S SWITCH LIST", description="Prototypical form title")
    train_id: str = Field("Extra 2788 West (Local 502)", description="Train identification")
    engine: str = Field("SP 2788 (Consolidation 2-8-0)", description="Engine assignment")
    conductor: str = Field("J. D. Thompson", description="Conductor name")
    engineer: Optional[str] = Field("W. C. Myers", description="Engineer name")
    date: str = Field("OCTOBER 15, 1953", description="Session date")
    station: str = Field("Guadalupe to Santa Maria", description="Territory / Station covered")
    moves: List[SwitchMove] = Field(default_factory=list)


class YardTrackStatus(BaseModel):
    name: str = Field(..., description="Track name")
    track_type: str = Field("yard", description="Track type (yard, interchange, staging, rip)")
    capacity: int = Field(8, description="Capacity in standard 40ft/50ft cars")
    assignment: str = Field(..., description="Current classification block / purpose")
    car_count: int = Field(0, description="Cars classified or held on track")


class YardClassification(BaseModel):
    sequence: int = Field(..., description="Cut / switch order")
    car_initials: str = Field(..., description="Car reporting marks")
    car_number: str = Field(..., description="Car road number")
    car_kind: str = Field("XM", description="AAR mechanical designation")
    inbound_from: str = Field(..., description="Inbound train or source track")
    assigned_track: str = Field(..., description="Yard track assigned for classification")
    outbound_to: str = Field(..., description="Outbound train, block, or destination")
    contents: str = Field("MT", description="Lading or MT (Empty)")
    block: str = Field("General", description="Block assignment name")
    remarks: Optional[str] = Field(None, description="Special instructions, hazmat, or repair defect notes")


class YardListSheet(BaseModel):
    railroad: str = Field("SOUTHERN PACIFIC COMPANY", description="Operating railroad")
    division: str = Field("COAST DIVISION", description="Operating division")
    form_number: str = Field("FORM 2605 - YARDMASTER'S CLASSIFICATION SHEET", description="Prototypical form title")
    yard_name: str = Field("Guadalupe Yard", description="Yard terminal name")
    yardmaster: str = Field("F. K. Harmon", description="Yardmaster on duty")
    date: str = Field("OCTOBER 15, 1953", description="Session date")
    shift: str = Field("1st Trick (07:00 - 15:00)", description="Operating shift / trick")
    tracks: List[YardTrackStatus] = Field(default_factory=list, description="Yard track inventory and block assignments")
    classifications: List[YardClassification] = Field(default_factory=list, description="Car classification cuts")
