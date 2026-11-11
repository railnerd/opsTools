from opstools.defaults import DEFAULT_SESSION_DATE, DEFAULT_TIMETABLE_EFFECTIVE, DEFAULT_CHIEF_DISPATCHER, DEFAULT_DIVISION_NAME
from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class TimetableStationRow(BaseModel):
    """
    Station row in an Employee Timetable schedule matrix.
    """
    station_name: str
    code: str = ""
    milepost: float = 0.0
    siding_capacity_cars: int = 0
    facilities: List[str] = Field(default_factory=list)
    is_train_order_office: bool = True

    @property
    def facilities_str(self) -> str:
        return " ".join(self.facilities)


class TimetableColumn(BaseModel):
    """
    A single train column in the Employee Timetable (e.g. Schedule No. 501 Westward).
    """
    train_number: str = "501"
    train_name: str = ""
    direction: str = "WESTWARD"
    class_type: str = "Fourth Class"
    schedule_type: str = "Daily Ex. Sun."
    engine: str = ""
    caboose: Optional[str] = None
    station_times: Dict[str, str] = Field(default_factory=dict)


class EmployeeTimetable(BaseModel):
    """
    Prototypical Employee Timetable (ETT) containing schedule matrices,
    station physical data, and special operating rules.
    """
    railroad_name: str = "SOUTHERN PACIFIC COMPANY"
    division_name: str = "COAST DIVISION"
    subdivision_name: str = "SANTA MARIA BRANCH"
    timetable_number: str = "154"
    effective_date: str = DEFAULT_TIMETABLE_EFFECTIVE
    superintendent: str = "E. D. Moody, Superintendent"
    chief_dispatcher: str = f"{DEFAULT_CHIEF_DISPATCHER}, Chief Train Dispatcher"
    stations: List[TimetableStationRow] = Field(default_factory=list)
    westward_columns: List[TimetableColumn] = Field(default_factory=list)
    eastward_columns: List[TimetableColumn] = Field(default_factory=list)
    special_instructions: List[str] = Field(default_factory=list)


class TrainSheetColumn(BaseModel):
    """
    A single train entry on the Dispatcher's Train Sheet (Form 2611).
    """
    train_symbol: str
    train_number: str = ""
    direction: str = "WESTWARD"
    engine: str = ""
    engineer: str = ""
    conductor: str = ""
    caboose: str = ""
    loaded_cars: int = 0
    empty_cars: int = 0
    total_cars: int = 0
    gross_tons: int = 0
    departure_station: str = ""
    departure_time: str = ""
    arrival_station: str = ""
    arrival_time: str = ""
    station_os: Dict[str, Dict[str, str]] = Field(
        default_factory=dict,
        description="Maps station name to {'ar': str, 'dep': str}",
    )


class DispatcherTrainSheet(BaseModel):
    """
    Dispatcher's Record of Movement of Trains (SP Form 2611).
    """
    railroad_name: str = "SOUTHERN PACIFIC COMPANY"
    division_name: str = "COAST DIVISION"
    date_str: str = DEFAULT_SESSION_DATE
    dispatcher_name: str = f"{DEFAULT_CHIEF_DISPATCHER}, Train Dispatcher"
    stations: List[TimetableStationRow] = Field(default_factory=list)
    trains: List[TrainSheetColumn] = Field(default_factory=list)
    weather_notes: str = "Fair, 68° F, Calm"
    first_trick_dispatcher: str = f"{DEFAULT_CHIEF_DISPATCHER} (07:00 - 15:00)"
    second_trick_dispatcher: str = "W. R. Sterling (15:00 - 23:00)"
    third_trick_dispatcher: str = "H. L. Thorne (23:00 - 07:00)"


class Form19BlankOrder(BaseModel):
    """
    Blank Form 19 Train Order slip template.
    """
    order_number: str = ""
    date_str: str = ""
    to_train: str = ""
    at_station: str = ""
    body_text: str = ""
    operator_x: str = ""
    time_x: str = ""
    made_time: str = ""
    operator_signature: str = ""


class Form19OrderSheet(BaseModel):
    railroad_name: str = "SOUTHERN PACIFIC COMPANY"
    date_str: str = ""
    orders: List[Form19BlankOrder] = Field(default_factory=list)


class ClearanceCardBlank(BaseModel):
    """
    Blank Clearance Card Form A template.
    """
    station: str = ""
    date_str: str = DEFAULT_SESSION_DATE
    time_str: str = ""
    to_train: str = ""
    order_count: str = ""
    order_numbers: str = ""
    signals_displayed: str = "STOP"
    chief_dispatcher: str = DEFAULT_CHIEF_DISPATCHER
    operator_name: str = ""


class ClearanceCardSheet(BaseModel):
    railroad_name: str = "SOUTHERN PACIFIC COMPANY"
    date_str: str = DEFAULT_SESSION_DATE
    cards: List[ClearanceCardBlank] = Field(default_factory=list)


class TrackWarrantBlank(BaseModel):
    """
    Blank Track Warrant Form (GCOR Rule 14 / TWC Form) template.
    """
    warrant_number: str = ""
    date_str: str = ""
    to_train: str = ""
    at_station: str = ""
    dispatcher: str = ""
    ok_time: str = ""
    copied_by: str = ""
    relayed_to: str = ""
    clear_time: str = ""
    clear_by: str = ""


class TrackWarrantSheet(BaseModel):
    """
    Sheet or pad of blank Track Warrant forms (GCOR Rule 14).
    """
    railroad_name: str = "SOUTHERN PACIFIC TRANSPORTATION CO."
    division_name: str = DEFAULT_DIVISION_NAME
    full_sheet: bool = False
    page_count: int = 1
    warrants: List[TrackWarrantBlank] = Field(default_factory=list)

