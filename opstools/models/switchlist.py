from opstools.defaults import DEFAULT_SESSION_DATE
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
    date: str = Field(DEFAULT_SESSION_DATE, description="Session date")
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
    date: str = Field(DEFAULT_SESSION_DATE, description="Session date")
    shift: str = Field("1st Trick (07:00 - 15:00)", description="Operating shift / trick")
    tracks: List[YardTrackStatus] = Field(default_factory=list, description="Yard track inventory and block assignments")
    classifications: List[YardClassification] = Field(default_factory=list, description="Car classification cuts")


class CarFloatCar(BaseModel):
    position: int = Field(..., description="Spot position on track from apron (1=inshore/first off)")
    car_initials: str = Field(..., description="Car reporting marks")
    car_number: str = Field(..., description="Car road number")
    car_kind: str = Field("XM", description="AAR mechanical designation")
    contents: str = Field("MT", description="Lading or MT (Empty)")
    gross_tons: float = Field(..., description="Gross car weight in tons")
    destination: str = Field(..., description="Off-float destination or industry")
    remarks: Optional[str] = Field(None, description="Special instructions or hazmat")


class CarFloatCut(BaseModel):
    track_name: str = Field("Port Track", description="Track on car float: Port, Center, or Starboard")
    cars: List[CarFloatCar] = Field(default_factory=list)
    total_tons: float = Field(0.0, description="Total tonnage on this track cut")


class CarFloatManifest(BaseModel):
    railroad: str = Field("SOUTHERN PACIFIC COMPANY - MARINE DEPARTMENT", description="Operating marine entity")
    form_number: str = Field("FORM 3201 - CAR FLOAT TRANSFER MANIFEST", description="Prototypical marine form")
    transfer_id: Optional[str] = Field(None, description="Scheduled marine transfer symbol, e.g. 'F-101'")
    transfer_name: Optional[str] = Field(None, description="Transfer service name, e.g. 'Morning Richmond Transfer'")
    destination_terminal: Optional[str] = Field(None, description="Connecting terminal across water, e.g. 'Richmond Yard, CA'")
    float_name: str = Field("SP Float No. 18", description="Name/Number of barge")
    tugboat: str = Field("Tug 'Sea Wolf'", description="Tugboat assigned")
    date: str = Field(DEFAULT_SESSION_DATE, description="Manifest date")
    departure_time: str = Field("08:15 AM", description="Float departure or arrival time")
    apron_track: str = Field("China Basin Slip No. 2", description="Float bridge / apron location")
    port_cut: CarFloatCut = Field(default_factory=lambda: CarFloatCut(track_name="Port Track (West)"))
    center_cut: Optional[CarFloatCut] = Field(None, description="Center track for 3-track barges")
    starboard_cut: CarFloatCut = Field(default_factory=lambda: CarFloatCut(track_name="Starboard Track (East)"))
    total_port_tons: float = Field(0.0, description="Gross tons on Port side")
    total_starboard_tons: float = Field(0.0, description="Gross tons on Starboard side")
    weight_delta_tons: float = Field(0.0, description="Abs weight difference between Port and Starboard")
    is_balanced: bool = Field(True, description="Whether lateral weight delta is within safety limit (< 15 tons)")
    idler_required: bool = Field(True, description="Whether reach/idler cars must be used across apron")
    unloading_steps: List[str] = Field(
        default_factory=lambda: [
            "Step 1: Pull outer Port track cut (half-cut) using reach flatcars.",
            "Step 2: Pull full Starboard track cut to relieve lateral list.",
            "Step 3: Pull remaining inner Port track cut to empty the float.",
        ]
    )


class MoleCarCut(BaseModel):
    sequence: int = Field(..., description="Position in train from head-end (1 = right behind engine)")
    car_initials: str = Field(..., description="Car reporting marks")
    car_number: str = Field(..., description="Car road number")
    car_kind: str = Field("XM", description="AAR mechanical designation")
    destination_station: str = Field(..., description="Destination station on layout")
    destination_track: str = Field(..., description="Destination track or industry")
    contents: str = Field("MT", description="Lading or MT (Empty)")
    block_name: str = Field("General", description="Block grouping")
    remarks: Optional[str] = Field(None, description="Special instructions")


class MoleStagingTrack(BaseModel):
    track_name: str = Field(..., description="Staging track name, e.g. 'Staging Track 1'")
    train_id: str = Field(..., description="Train name or symbol, e.g. 'Train #501 (Guadalupe Hauler)'")
    direction: str = Field("WESTBOUND", description="Timetable direction")
    departure_time: Optional[str] = Field("07:30 AM", description="Scheduled departure time")
    engine: str = Field("SP 2788", description="Locomotive assignment")
    caboose: Optional[str] = Field("SP 1024", description="Assigned caboose")
    cars: List[MoleCarCut] = Field(default_factory=list, description="Cars blocked head-end to caboose")
    total_cars: int = Field(0, description="Total car count excluding engine/caboose")
    total_tonnage: float = Field(0.0, description="Total train gross tonnage")


class MoleStagingSheet(BaseModel):
    railroad: str = Field("SOUTHERN PACIFIC COMPANY", description="Operating railroad")
    division: str = Field("COAST DIVISION", description="Operating division")
    form_number: str = Field("FORM 2610 - ACTIVE STAGING LINEUP & TURNOVER SHEET", description="Form title")
    staging_terminal: str = Field("West Staging / Guadalupe Mole", description="Staging yard location")
    mole_operator: str = Field("Active Staging Yardmaster", description="Mole operator title")
    date: str = Field(DEFAULT_SESSION_DATE, description="Session date")
    tracks: List[MoleStagingTrack] = Field(default_factory=list)
    turnover_checklist: List[str] = Field(
        default_factory=lambda: [
            "Inbound train verified: All cars accounted for on lineup.",
            "Card sleeve turnover: Rotate active waybill to rear of deck inside sleeve.",
            "Bad order check: Set out defective cars to staging rip track.",
            "Power & caboose turned / serviced for outbound run.",
            "Outbound sleeve packet banded and placed in staging train box.",
        ]
    )


class InventoryCarEntry(BaseModel):
    car_initials: str = Field(..., description="Car reporting marks")
    car_number: str = Field(..., description="Car road number")
    car_kind: str = Field("XM", description="AAR mechanical designation")
    status: str = Field("SPOTTED", description="SPOTTED, BAD ORDER, OFF-SPOT, or IN_TRANSIT")
    contents: str = Field("MT", description="Lading or MT (Empty)")
    waybill_ref: Optional[str] = Field(None, description="Waybill number or slip reference")
    destination: Optional[str] = Field(None, description="Destination or industry")


class InventoryTrackAudit(BaseModel):
    station: str = Field(..., description="Station name")
    track_name: str = Field(..., description="Track name")
    track_type: str = Field("industry", description="Track type")
    capacity_cars: int = Field(3, description="Track capacity in standard cars")
    car_count: int = Field(0, description="Number of cars currently on track")
    utilization_pct: int = Field(0, description="Percentage of capacity utilized")
    is_over_capacity: bool = Field(False, description="True if car_count > capacity_cars")
    cars: List[InventoryCarEntry] = Field(default_factory=list)


class InventoryAlert(BaseModel):
    severity: str = Field("WARNING", description="CRITICAL or WARNING")
    alert_type: str = Field(..., description="OVER_CAPACITY, OFF_SPOT, or SIDING_FOULING")
    station: str = Field(..., description="Station name")
    track_name: str = Field(..., description="Track name")
    message: str = Field(..., description="Human-readable alert description")


class LayoutInventorySheet(BaseModel):
    railroad: str = Field("SOUTHERN PACIFIC COMPANY", description="Operating railroad")
    division: str = Field("COAST DIVISION", description="Operating division")
    form_number: str = Field("FORM 2608 - LAYOUT CAR INVENTORY & TRACK AUDIT", description="Form title")
    date: str = Field(DEFAULT_SESSION_DATE, description="Session date")
    total_roster_cars: int = Field(0, description="Total cars on roster")
    total_spotted_cars: int = Field(0, description="Cars mapped to layout tracks")
    total_tracks: int = Field(0, description="Total tracks audited")
    tracks: List[InventoryTrackAudit] = Field(default_factory=list)
    alerts: List[InventoryAlert] = Field(default_factory=list)
    unassigned_cars: List[InventoryCarEntry] = Field(default_factory=list)


class TrafficPairRow(BaseModel):
    direction: str = Field("INBOUND", description="INBOUND, OUTBOUND, or LOCAL")
    origin_station: str = Field(..., description="Origin station")
    shipper: str = Field(..., description="Origin shipper / industry")
    destination_station: str = Field(..., description="Destination station")
    consignee: str = Field(..., description="Consignee / industry")
    destination_track: Optional[str] = Field(None, description="Destination spur / track")
    commodity: str = Field(..., description="Lading / commodity")
    aar_type: str = Field("XM", description="AAR car type")
    route: str = Field(..., description="Routing instructions")
    frequency: int = Field(1, description="Number of active waybills for this pair")


class PairsListSheet(BaseModel):
    railroad: str = Field("SOUTHERN PACIFIC COMPANY", description="Operating railroad")
    division: str = Field("COAST DIVISION", description="Operating division")
    form_number: str = Field("FORM 2612 - AGENT'S SHIPPER-CONSIGNEE PAIRS LIST & TRAFFIC MATRIX", description="Form title")
    date: str = Field(DEFAULT_SESSION_DATE, description="Session date")
    total_pairs: int = Field(0, description="Distinct shipper-consignee pairs")
    total_waybills: int = Field(0, description="Total active waybills")
    pairs: List[TrafficPairRow] = Field(default_factory=list)
