from typing import List, Optional, Dict
from opstools.models.roster import Car
from opstools.models.layout import Layout, TrackType, Station, Track
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.models.switchlist import SwitchListSheet, SwitchMove, MoveAction


class OpsEngine:
    """
    Model Railroad Operations Engine.
    Coordinates cars, waybills, and layout stations (including interchanges,
    car floats, and off-layout staging) to generate prototypical switch lists.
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
        self._station_names = [s.name.lower() for s in self.layout.stations]

    def _is_on_layout(self, station_str: str) -> Optional[Station]:
        s_clean = station_str.split(",")[0].strip().lower()
        for stn in self.layout.stations:
            if stn.name.lower() == s_clean or stn.name.lower() in station_str.lower():
                return stn
        return None

    def _find_on_layout_track(self, stn: Station, party_or_track: Optional[str]) -> Optional[Track]:
        if not party_or_track:
            return stn.tracks[0] if stn.tracks else None
        q = party_or_track.lower()
        for trk in stn.tracks:
            if trk.name.lower() in q or q in trk.name.lower():
                return trk
            if trk.industry_name and (trk.industry_name.lower() in q or q in trk.industry_name.lower()):
                return trk
        return stn.tracks[0] if stn.tracks else None

    @staticmethod
    def _format_gateway_remarks(gateway_trk: Track, existing_remarks: Optional[str]) -> Optional[str]:
        notes = []
        if existing_remarks:
            notes.append(existing_remarks)
        if gateway_trk.track_type == TrackType.CAR_FLOAT:
            float_msg = f"CAR FLOAT ({gateway_trk.name}): Balance Port/Starboard loading."
            if gateway_trk.idler_required:
                float_msg += " Use idler flatcar on apron."
            notes.append(float_msg)
        elif gateway_trk.track_type == TrackType.INTERCHANGE and gateway_trk.junction_name:
            notes.append(f"Interchange at {gateway_trk.junction_name}")
        return " | ".join(notes) if notes else None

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
        empty car bills, and bad order setouts, including routing via interchanges,
        car floats, and staging tracks.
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

            origin_stn = self._is_on_layout(wb.origin_station)
            dest_stn = self._is_on_layout(wb.destination_station)
            gateway = self.layout.find_gateway_for_route(wb.route)

            if origin_stn and not dest_stn:
                # Outbound load from on-layout industry to off-layout destination (via gateway if defined)
                action = MoveAction.PICKUP
                src_trk = self._find_on_layout_track(origin_stn, wb.shipper)
                station_loc = origin_stn.name
                track_loc = src_trk.name if src_trk else "Industry Spur"
                spot_loc = src_trk.spots[0].name if (src_trk and src_trk.spots) else "Loading Spot"
                if gateway:
                    gw_stn, gw_trk = gateway
                    dest = f"{wb.destination_station} (To {gw_stn.name} - {gw_trk.name})"
                    remarks = self._format_gateway_remarks(gw_trk, wb.special_instructions)
                else:
                    dest = f"{wb.destination_station} via {wb.route}"
                    remarks = wb.special_instructions
                contents = wb.commodity
            else:
                # Inbound load (or local move) to an on-layout destination
                action = MoveAction.SETOUT
                station_loc = dest_stn.name if dest_stn else wb.destination_station.split(",")[0]
                dst_trk = self._find_on_layout_track(dest_stn, wb.destination_track or wb.consignee) if dest_stn else None
                track_loc = wb.destination_track or (dst_trk.name if dst_trk else "Team Track")
                spot_loc = "Spot as directed"
                if dst_trk and dst_trk.spots and not wb.destination_track:
                    spot_loc = dst_trk.spots[0].name

                if gateway and not origin_stn:
                    gw_stn, gw_trk = gateway
                    dest = f"{wb.destination_station} (Ex {gw_stn.name} {gw_trk.name})"
                    remarks = self._format_gateway_remarks(gw_trk, wb.special_instructions)
                elif dst_trk and dst_trk.track_type in (TrackType.CAR_FLOAT, TrackType.INTERCHANGE):
                    dest = wb.destination_station
                    remarks = self._format_gateway_remarks(dst_trk, wb.special_instructions)
                else:
                    dest = wb.destination_station
                    remarks = wb.special_instructions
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
                    remarks=remarks,
                )
            )
            seq += 1

        # 3. Process empty car distributions
        for ec in self.empty_cars:
            dest_stn = self._is_on_layout(ec.destination_station)
            dst_trk = self._find_on_layout_track(dest_stn, ec.destination_track) if dest_stn else None
            is_outbound_yard = dst_trk and dst_trk.track_type in (TrackType.YARD, TrackType.STAGING, TrackType.INTERCHANGE, TrackType.CAR_FLOAT)

            moves.append(
                SwitchMove(
                    sequence=seq,
                    action=MoveAction.PICKUP if is_outbound_yard else MoveAction.SETOUT,
                    car_initials=ec.reporting_marks,
                    car_number=ec.car_number,
                    car_kind=ec.aar_type,
                    station=ec.destination_station.split(",")[0],
                    track=ec.destination_track or "Yard",
                    spot="Position for Loading" if not is_outbound_yard else "Return to Home Route",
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
