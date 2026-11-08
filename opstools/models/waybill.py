from typing import Optional
from pydantic import BaseModel, Field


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
