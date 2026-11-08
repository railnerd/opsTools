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
