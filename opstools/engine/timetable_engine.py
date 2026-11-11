import re
from typing import List, Optional, Dict
from opstools.defaults import DEFAULT_TIMETABLE_EFFECTIVE
from opstools.models.layout import Layout, TrackType, Train
from opstools.models.waybill import WaybillRecord
from opstools.models.timetable import (
    TimetableStationRow,
    TimetableColumn,
    EmployeeTimetable,
    TrainSheetColumn,
    DispatcherTrainSheet,
    Form19BlankOrder,
    Form19OrderSheet,
    ClearanceCardBlank,
    ClearanceCardSheet,
    TrackWarrantBlank,
    TrackWarrantSheet,
)


class TimetableEngine:
    """
    Generates authentic prototype Timetable and Dispatching documents:
    - Employee Timetable (ETT No. 154)
    - Dispatcher's Train Sheet (SP Form 2611)
    - Blank Form 19 Train Order Pads
    - Blank Clearance Card Form A Slips
    - Blank Track Warrant Control Forms (GCOR Rule 14)
    """

    def __init__(self, layout: Layout):
        self.layout = layout

    def _build_station_rows(self) -> List[TimetableStationRow]:
        """
        Builds standardized timetable station rows with siding capacities,
        mileposts, and facilities.
        """
        sorted_stations = sorted(self.layout.stations, key=lambda s: s.order)
        rows: List[TimetableStationRow] = []

        base_mp = 275.4
        for i, stn in enumerate(sorted_stations):
            # Calculate siding capacity in 40ft/50ft cars
            siding_cap = sum(
                trk.capacity_cars for trk in stn.tracks if trk.track_type == TrackType.SIDING
            )

            # Milepost
            if stn.milepost is not None:
                mp = stn.milepost
            else:
                mp = round(base_mp + (i * 7.8), 1)

            # Facilities
            if stn.facilities:
                fac = list(stn.facilities)
            else:
                fac = []
                # First and last station typically have register, bulletin, fuel, water
                if i == 0 or i == len(sorted_stations) - 1:
                    fac.extend(["R", "B", "TO", "P", "W", "F"])
                else:
                    fac.extend(["P", "TO"])
                # If station has sidings or yard, add turntable/phone
                has_yard = any(t.track_type == TrackType.YARD for t in stn.tracks)
                if has_yard and "T" not in fac:
                    fac.append("T")

            rows.append(
                TimetableStationRow(
                    station_name=stn.name,
                    code=stn.code or stn.name[:3].upper(),
                    milepost=mp,
                    siding_capacity_cars=siding_cap,
                    facilities=fac,
                    is_train_order_office=stn.train_order_office,
                )
            )

        return rows

    def _extract_train_number(self, train: Train, fallback_idx: int) -> str:
        if train.train_number:
            return train.train_number
        match = re.search(r"\b(\d{2,4})\b", train.name)
        if match:
            return match.group(1)
        return str(500 + fallback_idx)

    def generate_employee_timetable(
        self,
        timetable_number: str = "154",
        effective_date: Optional[str] = None,
    ) -> EmployeeTimetable:
        """
        Generates an authentic Southern Pacific Employee Timetable (ETT).
        """
        stn_rows = self._build_station_rows()
        date_str = effective_date or DEFAULT_TIMETABLE_EFFECTIVE

        westward_cols: List[TimetableColumn] = []
        eastward_cols: List[TimetableColumn] = []

        all_trains = list(self.layout.trains)
        if not all_trains:
            # Fallback starter trains if none configured
            all_trains = [
                Train(
                    name="SP Local 501 (Westward)",
                    train_number="501",
                    direction="WESTBOUND",
                    departure_time="07:30 AM",
                    arrival_time="11:45 AM",
                    stations=[s.name for s in self.layout.stations[:2]],
                ),
                Train(
                    name="SP Local 502 (Eastward)",
                    train_number="502",
                    direction="EASTBOUND",
                    departure_time="08:15 AM",
                    arrival_time="12:30 PM",
                    stations=[s.name for s in self.layout.stations[1:]],
                ),
            ]

        for idx, train in enumerate(all_trains):
            t_num = self._extract_train_number(train, idx + 1)
            is_east = False
            if train.direction:
                is_east = "EAST" in train.direction.upper()
            else:
                try:
                    is_east = (int(t_num) % 2 == 0)
                except ValueError:
                    is_east = False

            direction_str = "EASTWARD" if is_east else "WESTWARD"

            # Determine station times
            station_times: Dict[str, str] = {}
            served = train.stations or [s.name for s in self.layout.stations]

            for s_idx, stn in enumerate(stn_rows):
                if stn.station_name not in served:
                    station_times[stn.station_name] = "—"
                else:
                    # If this is the first served station: departure
                    if stn.station_name == served[0]:
                        station_times[stn.station_name] = train.departure_time or "07:30 AM"
                    # If this is the last served station: arrival
                    elif stn.station_name == served[-1]:
                        arr = train.arrival_time or "11:45 AM"
                        station_times[stn.station_name] = f"s {arr}"
                    else:
                        station_times[stn.station_name] = "s 09:15 AM"

            col = TimetableColumn(
                train_number=t_num,
                train_name=train.name,
                direction=direction_str,
                class_type=train.class_type or "Fourth Class",
                schedule_type="Daily Ex. Sun.",
                engine=train.engine,
                caboose=train.caboose,
                station_times=station_times,
            )

            if is_east:
                eastward_cols.append(col)
            else:
                westward_cols.append(col)

        special_instructions = [
            "RULE S-72: Westward trains are superior to Eastward trains of the same class.",
            "RULE 93: Yard limits extend through Guadalupe, Santa Maria, and Surf.",
            "SPEED RESTRICTIONS: Maximum permissible speed for local freight trains 35 MPH; 15 MPH over switches and through sidings.",
            "FLOAT BRIDGE & MARINE: Heavy locomotives must not pass over float bridge aprons. A reach or idler car must be used between engine and barge.",
            "REGISTER STATIONS: Guadalupe and Surf are train register stations. Conductors must register all arrivals and departures.",
        ]

        return EmployeeTimetable(
            railroad_name=self.layout.railroad_name.upper(),
            division_name=self.layout.division_name.upper(),
            subdivision_name="SANTA MARIA BRANCH & MAIN LINE",
            timetable_number=timetable_number,
            effective_date=date_str,
            superintendent="E. D. Moody, Superintendent",
            chief_dispatcher=f"{self.layout.chief_dispatcher}, Chief Train Dispatcher",
            stations=stn_rows,
            westward_columns=westward_cols,
            eastward_columns=eastward_cols,
            special_instructions=special_instructions,
        )

    def generate_dispatcher_train_sheet(
        self,
        date_str: Optional[str] = None,
        dispatcher: Optional[str] = None,
        traffic_waybills: Optional[List[WaybillRecord]] = None,
    ) -> DispatcherTrainSheet:
        """
        Generates a Southern Pacific Form 2611 Dispatcher's Train Sheet.
        """
        stn_rows = self._build_station_rows()
        train_cols: List[TrainSheetColumn] = []

        all_trains = list(self.layout.trains)
        if not all_trains:
            all_trains = [
                Train(
                    name="SP Local 501",
                    train_number="501",
                    engine="SP 2788 (2-8-0)",
                    caboose="SP 1024",
                    conductor="J. D. Thompson",
                    engineer="W. C. Myers",
                    departure_time="07:30 AM",
                    arrival_time="11:45 AM",
                    direction="WESTBOUND",
                    stations=[s.name for s in self.layout.stations[:2]],
                ),
                Train(
                    name="SP Local 502",
                    train_number="502",
                    engine="SP 2831 (2-8-0)",
                    caboose="SP 1088",
                    conductor="H. A. Davis",
                    engineer="G. R. Adams",
                    departure_time="08:15 AM",
                    arrival_time="12:30 PM",
                    direction="EASTBOUND",
                    stations=[s.name for s in self.layout.stations[1:]],
                ),
            ]

        for idx, train in enumerate(all_trains):
            t_num = self._extract_train_number(train, idx + 1)
            direction_str = train.direction or ("EASTWARD" if idx % 2 == 1 else "WESTWARD")

            served = train.stations or [s.name for s in self.layout.stations]
            dep_stn = served[0] if served else "Guadalupe"
            arr_stn = served[-1] if served else "Santa Maria"

            station_os: Dict[str, Dict[str, str]] = {}
            for stn in stn_rows:
                if stn.station_name == dep_stn:
                    station_os[stn.station_name] = {"ar": "", "dep": train.departure_time or "07:30 AM"}
                elif stn.station_name == arr_stn:
                    station_os[stn.station_name] = {"ar": train.arrival_time or "11:45 AM", "dep": ""}
                else:
                    # Intermediate station: blank for the dispatcher to pencil in during the session!
                    station_os[stn.station_name] = {"ar": "", "dep": ""}

            train_cols.append(
                TrainSheetColumn(
                    train_symbol=train.name,
                    train_number=t_num,
                    direction=direction_str,
                    engine=train.engine,
                    engineer=train.engineer or "W. C. Myers",
                    conductor=train.conductor,
                    caboose=train.caboose or "SP 1024",
                    loaded_cars=6,
                    empty_cars=2,
                    total_cars=8,
                    gross_tons=485,
                    departure_station=dep_stn,
                    departure_time=train.departure_time or "07:30 AM",
                    arrival_station=arr_stn,
                    arrival_time=train.arrival_time or "11:45 AM",
                    station_os=station_os,
                )
            )

        return DispatcherTrainSheet(
            railroad_name=self.layout.railroad_name.upper(),
            division_name=self.layout.division_name.upper(),
            date_str=date_str or self.layout.session_date,
            dispatcher_name=dispatcher or f"{self.layout.chief_dispatcher}, Train Dispatcher",
            stations=stn_rows,
            trains=train_cols,
            weather_notes="Fair, 68° F, Calm (Barometer 30.12)",
            first_trick_dispatcher=f"{self.layout.chief_dispatcher} (07:00 - 15:00)",
            second_trick_dispatcher="W. R. Sterling (15:00 - 23:00)",
            third_trick_dispatcher="H. L. Thorne (23:00 - 07:00)",
        )

    def generate_form19_order_sheet(
        self,
        date_str: str = "",
        count_orders: int = 4,
    ) -> Form19OrderSheet:
        """
        Generates blank Form 19 Train Order slips (2 per Letter page).
        """
        orders: List[Form19BlankOrder] = []
        for _ in range(count_orders):
            orders.append(
                Form19BlankOrder(
                    order_number="",
                    date_str=date_str,
                    to_train="",
                    at_station="",
                    body_text="",
                    operator_x="",
                    time_x="",
                    made_time="",
                    operator_signature="",
                )
            )

        return Form19OrderSheet(
            railroad_name=self.layout.railroad_name.upper(),
            date_str=date_str,
            orders=orders,
        )

    def generate_clearance_card_sheet(
        self,
        date_str: Optional[str] = None,
        count_cards: int = 4,
    ) -> ClearanceCardSheet:
        """
        Generates blank Clearance Card Form A slips (4 per Letter page).
        """
        cards: List[ClearanceCardBlank] = []
        for _ in range(count_cards):
            cards.append(
                ClearanceCardBlank(
                    station="",
                    date_str=date_str or self.layout.session_date,
                    time_str="",
                    to_train="",
                    order_count="",
                    order_numbers="",
                    signals_displayed="STOP",
                    chief_dispatcher=self.layout.chief_dispatcher,
                    operator_name="",
                )
            )

        return ClearanceCardSheet(
            railroad_name=self.layout.railroad_name.upper(),
            date_str=date_str or self.layout.session_date,
            cards=cards,
        )

    def generate_track_warrant_sheet(
        self,
        sheet_count: int = 1,
        full_sheet: bool = False,
    ) -> TrackWarrantSheet:
        """
        Generates blank Track Warrant slips conforming to GCOR Rule 14.
        - If full_sheet is True: 1 warrant per Letter page (roomy full-sheet format).
        - If full_sheet is False: 2 warrants per Letter page (standard 8.5" x 5.5" half-sheets).
        """
        count_warrants = sheet_count if full_sheet else sheet_count * 2
        warrants: List[TrackWarrantBlank] = []
        for _ in range(count_warrants):
            warrants.append(
                TrackWarrantBlank(
                    warrant_number="",
                    date_str="",
                    to_train="",
                    at_station="",
                    dispatcher="",
                    ok_time="",
                    copied_by="",
                    relayed_to="",
                    clear_time="",
                    clear_by="",
                )
            )

        return TrackWarrantSheet(
            railroad_name=self.layout.railroad_name.upper(),
            division_name=self.layout.division_name,
            full_sheet=full_sheet,
            page_count=sheet_count,
            warrants=warrants,
        )

