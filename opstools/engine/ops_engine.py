from typing import List, Optional, Dict
from opstools.models.roster import Car
from opstools.models.layout import Layout
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.models.switchlist import SwitchListSheet, SwitchMove, MoveAction


class OpsEngine:
    """
    Model Railroad Operations Engine.
    Coordinates cars, waybills, and layout stations to generate prototypical switch lists.
    """

    def __init__(
        self,
        layout: Layout,
        cars: Optional[List[Car]] = None,
        waybills: Optional[List[WaybillRecord]] = None,
        empty_cars: Optional[List[EmptyCarRecord]] = None,
        bad_orders: Optional[List[BadOrderRecord]] = None,
    ):
        self.layout = layout
        self.cars = {c.full_designation: c for c in (cars or [])}
        self.waybills = waybills or []
        self.empty_cars = empty_cars or []
        self.bad_orders = bad_orders or []

    def generate_switch_list(
        self,
        train_id: str = "Local 502",
        engine: str = "SP 2788",
        conductor: str = "J. D. Thompson",
        date: str = "OCTOBER 15, 1953",
        station_scope: Optional[str] = None,
    ) -> SwitchListSheet:
        """
        Generates a switch list for a designated train by inspecting active waybills,
        empty car bills, and bad order setouts.
        """
        moves: List[SwitchMove] = []
        seq = 1

        # 1. Process Bad Orders first (immediate setout priority)
        for bo in self.bad_orders:
            moves.append(
                SwitchMove(
                    sequence=seq,
                    action=MoveAction.SETOUT,
                    car_initials=bo.reporting_marks,
                    car_number=bo.car_number,
                    car_kind=self._find_car_kind(bo.reporting_marks, bo.car_number),
                    station=bo.station_set_out,
                    track=bo.track,
                    spot="Hold for Repairs",
                    destination=f"{bo.station_set_out} Rip Track",
                    contents="BAD ORDER",
                    remarks=f"DEFECT: {bo.defect}",
                )
            )
            seq += 1

        # 2. Process loaded waybills
        for wb in self.waybills:
            car_init = wb.car_reporting_marks or "SP"
            car_num = wb.car_number or "10001"
            car_kind = wb.car_aar_type

            # Check if this is an inbound setout or outbound pickup
            # For our local session, if origin is Santa Maria, it's a PICKUP
            # If destination is Santa Maria, it's a SETOUT
            if "Santa Maria" in wb.origin_station:
                action = MoveAction.PICKUP
                station_loc = "Santa Maria"
                track_loc = "Packing House Spur"
                spot_loc = "Door 1"
                dest = f"{wb.destination_station} via {wb.route}"
                contents = wb.commodity
            else:
                action = MoveAction.SETOUT
                station_loc = wb.destination_station.split(",")[0]
                track_loc = wb.destination_track or "Team Track"
                spot_loc = "Spot as directed"
                dest = wb.destination_station
                contents = wb.commodity

            moves.append(
                SwitchMove(
                    sequence=seq,
                    action=action,
                    car_initials=car_init,
                    car_number=car_num,
                    car_kind=car_kind,
                    station=station_loc,
                    track=track_loc,
                    spot=spot_loc,
                    destination=dest,
                    contents=contents,
                    remarks=wb.special_instructions,
                )
            )
            seq += 1

        # 3. Process empty car distributions
        for ec in self.empty_cars:
            moves.append(
                SwitchMove(
                    sequence=seq,
                    action=MoveAction.SETOUT if "Santa Maria" in ec.destination_station else MoveAction.PICKUP,
                    car_initials=ec.reporting_marks,
                    car_number=ec.car_number,
                    car_kind=ec.aar_type,
                    station=ec.destination_station.split(",")[0],
                    track=ec.destination_track or "Yard",
                    spot="Position for Loading",
                    destination=f"{ec.home_road} Home Route",
                    contents="MT (Empty)",
                    remarks=ec.instructions,
                )
            )
            seq += 1

        territory = station_scope or (
            f"{self.layout.stations[0].name} to {self.layout.stations[-1].name}"
            if self.layout.stations
            else "Coast Division Branch"
        )

        return SwitchListSheet(
            railroad=self.layout.railroad_name.upper(),
            division="COAST DIVISION",
            form_number="FORM 2603 - CONDUCTOR'S SWITCH LIST",
            train_id=train_id,
            engine=engine,
            conductor=conductor,
            date=date,
            station=territory,
            moves=moves,
        )

    def _find_car_kind(self, initials: str, number: str) -> str:
        key = f"{initials} {number}"
        if key in self.cars:
            return self.cars[key].aar_type
        return "XM"
