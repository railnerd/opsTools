from typing import List, Optional, Dict
from opstools.models.roster import Car
from opstools.models.layout import Layout, TrackType, Station, Track, Train
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.models.switchlist import (
    SwitchListSheet,
    SwitchMove,
    MoveAction,
    YardListSheet,
    YardTrackStatus,
    YardClassification,
)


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

    def _generate_all_moves(self) -> List[SwitchMove]:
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

        return moves

    def find_train(self, train_query: Optional[str]) -> Optional[Train]:
        if not train_query or not self.layout.trains:
            return None
        q = train_query.strip().lower()
        for t in self.layout.trains:
            if q == t.name.lower() or q in t.name.lower():
                return t
        return None

    @staticmethod
    def _train_serves_move(train: Train, move: SwitchMove) -> bool:
        if train.stations:
            stn_names = [s.strip().lower() for s in train.stations]
            if move.station.strip().lower() not in stn_names:
                return False
        if train.tracks:
            trk_names = [t.strip().lower() for t in train.tracks]
            if not any(t in move.track.strip().lower() for t in trk_names):
                return False
        return True

    def generate_switch_list(
        self,
        train_id: Optional[str] = None,
        engine: Optional[str] = None,
        conductor: Optional[str] = None,
        engineer: Optional[str] = None,
        date: str = "OCTOBER 15, 1953",
        station_scope: Optional[str] = None,
        train: Optional[Train] = None,
    ) -> SwitchListSheet:
        """
        Generates a switch list for a designated train by inspecting active waybills,
        empty car bills, and bad order setouts.
        Supports automatic train parameter population and station/track move filtering
        when a Train model is provided.
        """
        matched_train = train or self.find_train(train_id)

        if matched_train:
            effective_train_id = train_id or matched_train.name
            effective_engine = engine or matched_train.engine
            effective_conductor = conductor or matched_train.conductor
            effective_engineer = engineer or matched_train.engineer
            if not station_scope:
                if matched_train.stations:
                    if len(matched_train.stations) == 1:
                        effective_station_scope = f"{matched_train.stations[0]} Switching District"
                    else:
                        effective_station_scope = f"{matched_train.stations[0]} to {matched_train.stations[-1]}"
                else:
                    effective_station_scope = "Coast Division Territory"
            else:
                effective_station_scope = station_scope
        else:
            effective_train_id = train_id or "Local 502"
            effective_engine = engine or "SP 2788"
            effective_conductor = conductor or "J. D. Thompson"
            effective_engineer = engineer or "W. C. Myers"
            effective_station_scope = station_scope or (
                f"{self.layout.stations[0].name} to {self.layout.stations[-1].name}"
                if self.layout.stations
                else "Coast Division Branch"
            )

        all_moves = self._generate_all_moves()

        if matched_train and (matched_train.stations or matched_train.tracks):
            selected_moves = [m for m in all_moves if self._train_serves_move(matched_train, m)]
        else:
            selected_moves = all_moves

        # Re-sequence moves 1..N
        for idx, m in enumerate(selected_moves, start=1):
            m.sequence = idx

        return SwitchListSheet(
            railroad=self.layout.railroad_name.upper(),
            division="COAST DIVISION",
            form_number="FORM 2603 - CONDUCTOR'S SWITCH LIST",
            train_id=effective_train_id,
            engine=effective_engine,
            conductor=effective_conductor,
            engineer=effective_engineer,
            date=date,
            station=effective_station_scope,
            moves=selected_moves,
        )

    def generate_all_switch_lists(self, date: str = "OCTOBER 15, 1953") -> List[SwitchListSheet]:
        """
        Generates individual switch lists for all scheduled trains configured on the layout.
        If no trains are explicitly configured, returns a single default switch list.
        """
        if self.layout.trains:
            return [self.generate_switch_list(train=t, date=date) for t in self.layout.trains]
        return [self.generate_switch_list(date=date)]

    def generate_yard_list(
        self,
        yard_station: Optional[str] = None,
        date: str = "OCTOBER 15, 1953",
        yardmaster: str = "F. K. Harmon",
        shift: str = "1st Trick (07:00 - 15:00)",
    ) -> YardListSheet:
        """
        Generates a prototypical Yardmaster Classification Sheet (Form 2605)
        showing yard track assignments, capacities, car inventory counts,
        and sequential classification cut moves.
        """
        # 1. Find target yard station
        target_stn: Optional[Station] = None
        if yard_station:
            q = yard_station.strip().lower()
            for s in self.layout.stations:
                if s.name.lower() == q or q in s.name.lower():
                    target_stn = s
                    break

        if not target_stn:
            for s in self.layout.stations:
                if any(t.track_type == TrackType.YARD for t in s.tracks):
                    target_stn = s
                    break

        if not target_stn:
            target_stn = self.layout.stations[0] if self.layout.stations else Station(name="Guadalupe")

        # 2. Build track statuses
        track_statuses: Dict[str, YardTrackStatus] = {}
        for trk in target_stn.tracks:
            name_lower = trk.name.lower()
            if "rip" in name_lower or "repair" in name_lower:
                assignment = "Bad Order Repairs & Hold"
            elif trk.track_type == TrackType.INTERCHANGE:
                rrs = ", ".join(trk.connecting_railroads) or trk.industry_name or "Connecting Roads"
                assignment = f"Interchange Transfer ({rrs})"
            elif trk.track_type == TrackType.STAGING:
                rrs = ", ".join(trk.connecting_railroads) or "Mainline"
                assignment = f"Inbound Arrival / Staging ({rrs})"
            elif "1" in trk.name:
                assignment = "Inbound Arrival & Classification"
            elif "2" in trk.name:
                assignment = "Outbound Local Block Make-up"
            else:
                assignment = f"Classification ({trk.industry_name or trk.name})"

            track_statuses[trk.name] = YardTrackStatus(
                name=trk.name,
                track_type=trk.track_type.value,
                capacity=trk.capacity_cars,
                assignment=assignment,
                car_count=0,
            )

        # 3. Classify cuts
        classifications: List[YardClassification] = []
        seq = 1

        # A. Bad Orders
        rip_trk_name = next(
            (t.name for t in target_stn.tracks if "rip" in t.name.lower() or "repair" in t.name.lower()),
            target_stn.tracks[0].name if target_stn.tracks else "Rip Track",
        )
        for bo in self.bad_orders:
            assigned_trk = rip_trk_name
            if assigned_trk in track_statuses:
                track_statuses[assigned_trk].car_count += 1

            classifications.append(
                YardClassification(
                    sequence=seq,
                    car_initials=bo.reporting_marks,
                    car_number=bo.car_number,
                    car_kind=self._find_car_kind(bo.reporting_marks, bo.car_number),
                    inbound_from=f"Train Arrival ({bo.track})",
                    assigned_track=assigned_trk,
                    outbound_to=f"{bo.station_set_out} Rip Track",
                    contents="BAD ORDER",
                    block="Rip Track",
                    remarks=f"DEFECT: {bo.defect}",
                )
            )
            seq += 1

        # B. Loaded Waybills
        for wb in self.waybills:
            car_init = wb.car_reporting_marks or "SP"
            car_num = wb.car_number or "10001"
            car_kind = wb.car_aar_type
            origin_stn = self._is_on_layout(wb.origin_station)
            dest_stn = self._is_on_layout(wb.destination_station)
            gateway = self.layout.find_gateway_for_route(wb.route)

            if dest_stn and dest_stn.name.lower() != target_stn.name.lower():
                # Bound for on-layout customer station (e.g. Santa Maria): classify to local make-up
                assigned_trk = next(
                    (t.name for t in target_stn.tracks if "2" in t.name or "local" in t.name.lower()),
                    target_stn.tracks[0].name if target_stn.tracks else "Class Track 2",
                )
                inbound_src = gateway[1].name if gateway else "Mainline Staging"
                outbound_dest = f"{wb.destination_station} ({wb.destination_track or wb.consignee})"
                block_name = f"Block 1 - {dest_stn.name} Local"
            elif origin_stn and origin_stn.name.lower() != target_stn.name.lower():
                # Originating on-layout, bound off-layout: classify to departure gateway/interchange
                assigned_trk = (
                    gateway[1].name
                    if (gateway and gateway[0].name.lower() == target_stn.name.lower())
                    else next(
                        (t.name for t in target_stn.tracks if t.track_type in (TrackType.STAGING, TrackType.INTERCHANGE)),
                        target_stn.tracks[0].name if target_stn.tracks else "East Staging",
                    )
                )
                inbound_src = f"Local Turn (ex {origin_stn.name})"
                outbound_dest = f"{wb.destination_station} via {wb.route}"
                block_name = f"Forward - {wb.route.split('-')[0].strip() if '-' in wb.route else 'Mainline'}"
            else:
                assigned_trk = next(
                    (t.name for t in target_stn.tracks if t.track_type == TrackType.INTERCHANGE),
                    target_stn.tracks[0].name if target_stn.tracks else "Interchange Track",
                )
                inbound_src = "Inbound Transfer"
                outbound_dest = wb.destination_station
                block_name = "Interchange Transfer"

            if assigned_trk in track_statuses:
                track_statuses[assigned_trk].car_count += 1

            classifications.append(
                YardClassification(
                    sequence=seq,
                    car_initials=car_init,
                    car_number=car_num,
                    car_kind=car_kind,
                    inbound_from=inbound_src,
                    assigned_track=assigned_trk,
                    outbound_to=outbound_dest,
                    contents=wb.commodity,
                    block=block_name,
                    remarks=wb.special_instructions,
                )
            )
            seq += 1

        # C. Empty Car movements
        for ec in self.empty_cars:
            if "interchange" in ec.instructions.lower():
                assigned_trk = next(
                    (t.name for t in target_stn.tracks if t.track_type == TrackType.INTERCHANGE),
                    target_stn.tracks[0].name if target_stn.tracks else "Interchange Track",
                )
                block_name = f"Interchange - {ec.home_road}"
            else:
                assigned_trk = next(
                    (t.name for t in target_stn.tracks if "1" in t.name or t.track_type == TrackType.YARD),
                    target_stn.tracks[0].name if target_stn.tracks else "Class Track 1",
                )
                block_name = f"Empty Return - {ec.home_road}"

            if assigned_trk in track_statuses:
                track_statuses[assigned_trk].car_count += 1

            classifications.append(
                YardClassification(
                    sequence=seq,
                    car_initials=ec.reporting_marks,
                    car_number=ec.car_number,
                    car_kind=ec.aar_type,
                    inbound_from="Inbound Turn (MT)",
                    assigned_track=assigned_trk,
                    outbound_to=f"{ec.home_road} Home Route",
                    contents="MT (Empty)",
                    block=block_name,
                    remarks=ec.instructions,
                )
            )
            seq += 1

        return YardListSheet(
            railroad=self.layout.railroad_name.upper(),
            division="COAST DIVISION",
            form_number="FORM 2605 - YARDMASTER'S CLASSIFICATION SHEET",
            yard_name=f"{target_stn.name.upper()} YARD",
            yardmaster=yardmaster,
            date=date,
            shift=shift,
            tracks=list(track_statuses.values()),
            classifications=classifications,
        )

    def _find_car_kind(self, initials: str, number: str) -> str:
        key = f"{initials} {number}"
        if key in self.cars:
            return self.cars[key].aar_type
        return "XM"

    def _find_car_kind(self, initials: str, number: str) -> str:
        key = f"{initials} {number}"
        if key in self.cars:
            return self.cars[key].aar_type
        return "XM"
