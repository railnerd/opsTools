from typing import List, Optional, Dict, Union
from opstools.models.roster import Car
from opstools.models.layout import Layout, TrackType, Station, Track, Train, MarineTransfer
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.models.switchlist import (
    SwitchListSheet,
    SwitchMove,
    MoveAction,
    YardListSheet,
    YardTrackStatus,
    YardClassification,
    CarFloatCar,
    CarFloatCut,
    CarFloatManifest,
    MoleCarCut,
    MoleStagingTrack,
    MoleStagingSheet,
    InventoryCarEntry,
    InventoryTrackAudit,
    InventoryAlert,
    LayoutInventorySheet,
    TrafficPairRow,
    PairsListSheet,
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

    def _active_session_traffic(self):
        """
        Selects at most one active bill per physical car for single-session switch lists
        and inventory audits (priority: bad_order > first waybill > first empty_car).
        Full multi-card decks remain intact on self.waybills / self.empty_cars for waybill printing.
        """
        seen_cars = set()
        active_bos = []
        for bo in self.bad_orders:
            key = f"{bo.reporting_marks.strip().upper()} {bo.car_number.strip()}"
            if key not in seen_cars:
                seen_cars.add(key)
                active_bos.append(bo)

        active_wbs = []
        for wb in self.waybills:
            if wb.car_reporting_marks and wb.car_number:
                key = f"{wb.car_reporting_marks.strip().upper()} {wb.car_number.strip()}"
                if key in seen_cars:
                    continue
                seen_cars.add(key)
            active_wbs.append(wb)

        active_ebs = []
        for ec in self.empty_cars:
            key = f"{ec.reporting_marks.strip().upper()} {ec.car_number.strip()}"
            if key in seen_cars:
                continue
            seen_cars.add(key)
            active_ebs.append(ec)

        return active_bos, active_wbs, active_ebs

    def _generate_all_moves(self) -> List[SwitchMove]:
        moves: List[SwitchMove] = []
        seq = 1
        active_bos, active_wbs, active_ebs = self._active_session_traffic()

        # 1. Process Bad Orders first (immediate setout priority)
        for bo in active_bos:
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
        for wb in active_wbs:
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

            cut_n = max(wb.car_count, len(wb.cut_cars))
            if cut_n > 1:
                cut_note = f"CUT OF {cut_n} CARS"
                if wb.cut_cars:
                    cut_note += f" ({', '.join(wb.cut_cars[:4])})"
                remarks = f"{remarks} | {cut_note}" if remarks else cut_note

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

            # Optional "Weigh at First Scale" yard-scale move
            if wb.weigh_at or "weigh" in (wb.special_instructions or "").lower():
                scale_stn = wb.weigh_at or station_loc
                moves.append(
                    SwitchMove(
                        sequence=seq,
                        action=MoveAction.MOVE,
                        car_initials=car_init,
                        car_number=car_num,
                        car_kind=car_kind,
                        station=scale_stn,
                        track=f"{scale_stn} Track Scale",
                        spot="Weigh Car",
                        destination=dest,
                        contents=contents,
                        remarks="WEIGH AT FIRST SCALE — Record Gross/Tare/Net on Form 158.",
                    )
                )
                seq += 1

        # 3. Process empty car distributions
        for ec in active_ebs:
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
        date: Optional[str] = None,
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
                    effective_station_scope = f"{self.layout.division_name} Territory"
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
                else f"{self.layout.division_name} Branch"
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
            date=date or self.layout.session_date,
            station=effective_station_scope,
            moves=selected_moves,
        )

    def generate_all_switch_lists(self, date: Optional[str] = None) -> List[SwitchListSheet]:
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
        date: Optional[str] = None,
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
            date=date or self.layout.session_date,
            shift=shift,
            tracks=list(track_statuses.values()),
            classifications=classifications,
        )

    def generate_car_float_manifest(
        self,
        track_name: Optional[str] = None,
        transfer: Optional[Union[MarineTransfer, str]] = None,
        float_name: Optional[str] = None,
        tugboat: Optional[str] = None,
        date: Optional[str] = None,
        departure_time: Optional[str] = None,
    ) -> CarFloatManifest:
        matched_transfer: Optional[MarineTransfer] = None
        if isinstance(transfer, MarineTransfer):
            matched_transfer = transfer
        elif isinstance(transfer, str):
            matched_transfer = self.layout.find_marine_transfer(transfer)

        effective_track_name = track_name
        effective_float_name = float_name
        effective_tugboat = tugboat
        effective_departure = departure_time
        effective_capacity = None
        filter_rrs = []
        destination_terminal = None
        transfer_id = None
        transfer_name = None

        if matched_transfer:
            transfer_id = matched_transfer.transfer_id
            transfer_name = matched_transfer.name
            destination_terminal = matched_transfer.destination_terminal
            effective_track_name = effective_track_name or matched_transfer.apron_track
            effective_float_name = effective_float_name or matched_transfer.float_name
            effective_tugboat = effective_tugboat or matched_transfer.tugboat
            effective_departure = effective_departure or matched_transfer.departure_time
            effective_capacity = matched_transfer.capacity_cars
            filter_rrs = [r.upper() for r in matched_transfer.connecting_railroads]

        effective_float_name = effective_float_name or "SP Float No. 18"
        effective_tugboat = effective_tugboat or "Tug 'Sea Wolf'"
        effective_departure = effective_departure or "08:15 AM"

        # Find car float track
        float_track = None
        for stn in self.layout.stations:
            for trk in stn.tracks:
                if trk.track_type == TrackType.CAR_FLOAT:
                    if not effective_track_name or effective_track_name.lower() in trk.name.lower():
                        float_track = trk
                        break
            if float_track:
                break

        if not float_track:
            raise ValueError(f"No car float track found on layout matching '{effective_track_name or ''}'")

        capacity = effective_capacity or float_track.capacity_cars
        float_rrs = filter_rrs if filter_rrs else [r.upper() for r in float_track.connecting_railroads]
        candidate_cars = []

        # Check waybills matching float routes
        for wb in self.waybills:
            route_u = wb.route.upper()
            is_float_match = any(r in route_u for r in float_rrs) or "FLOAT" in route_u or "BARGE" in route_u
            if is_float_match:
                gross_tons = round(wb.weight_lbs / 2000.0, 1) if wb.weight_lbs else 45.0
                candidate_cars.append(
                    {
                        "car_initials": wb.car_reporting_marks,
                        "car_number": wb.car_number,
                        "car_kind": wb.car_aar_type,
                        "contents": wb.commodity,
                        "gross_tons": gross_tons,
                        "destination": wb.destination_station,
                        "remarks": wb.special_instructions,
                    }
                )

        # If not enough specific route matches, backfill from candidate waybills or empty cars
        if len(candidate_cars) < capacity:
            for wb in self.waybills:
                if len(candidate_cars) >= capacity:
                    break
                if any(c["car_initials"] == wb.car_reporting_marks and c["car_number"] == wb.car_number for c in candidate_cars):
                    continue
                gross_tons = round(wb.weight_lbs / 2000.0, 1) if wb.weight_lbs else 45.0
                candidate_cars.append(
                    {
                        "car_initials": wb.car_reporting_marks,
                        "car_number": wb.car_number,
                        "car_kind": wb.car_aar_type,
                        "contents": wb.commodity,
                        "gross_tons": gross_tons,
                        "destination": wb.destination_station,
                        "remarks": wb.special_instructions,
                    }
                )

        # Check empty cars if more capacity
        for ec in self.empty_cars:
            if len(candidate_cars) >= capacity:
                break
            candidate_cars.append(
                {
                    "car_initials": ec.reporting_marks,
                    "car_number": ec.car_number,
                    "car_kind": ec.aar_type,
                    "contents": "MT (Empty)",
                    "gross_tons": 24.0,
                    "destination": f"{ec.home_road} Home Route ({ec.home_junction})",
                    "remarks": ec.instructions,
                }
            )

        # Distribute candidate cars across Port and Starboard to balance tonnage
        port_cars: List[CarFloatCar] = []
        starboard_cars: List[CarFloatCar] = []
        port_tons = 0.0
        starboard_tons = 0.0

        # Sort cars by descending weight so greedy partition balances best
        sorted_candidates = sorted(candidate_cars, key=lambda c: c["gross_tons"], reverse=True)
        max_per_track = max(capacity // 2, 1)

        for c in sorted_candidates:
            if (port_tons <= starboard_tons and len(port_cars) < max_per_track) or len(starboard_cars) >= max_per_track:
                if len(port_cars) < max_per_track:
                    pos = len(port_cars) + 1
                    port_cars.append(CarFloatCar(position=pos, **c))
                    port_tons += c["gross_tons"]
            else:
                if len(starboard_cars) < max_per_track:
                    pos = len(starboard_cars) + 1
                    starboard_cars.append(CarFloatCar(position=pos, **c))
                    starboard_tons += c["gross_tons"]

        port_tons = round(port_tons, 1)
        starboard_tons = round(starboard_tons, 1)
        delta = round(abs(port_tons - starboard_tons), 1)
        is_bal = delta <= 15.0

        port_cut = CarFloatCut(track_name="Port Track (West)", cars=port_cars, total_tons=port_tons)
        starboard_cut = CarFloatCut(track_name="Starboard Track (East)", cars=starboard_cars, total_tons=starboard_tons)

        return CarFloatManifest(
            railroad=self.layout.railroad_name.upper(),
            form_number="FORM 3201 - CAR FLOAT TRANSFER MANIFEST",
            transfer_id=transfer_id,
            transfer_name=transfer_name,
            destination_terminal=destination_terminal,
            float_name=effective_float_name,
            tugboat=effective_tugboat,
            date=date or self.layout.session_date,
            departure_time=effective_departure,
            apron_track=float_track.name,
            port_cut=port_cut,
            center_cut=None,
            starboard_cut=starboard_cut,
            total_port_tons=port_tons,
            total_starboard_tons=starboard_tons,
            weight_delta_tons=delta,
            is_balanced=is_bal,
            idler_required=float_track.idler_required,
            unloading_steps=[
                f"Step 1: Couple reach flatcars. Pull outer {len(port_cars)//2 or 1} cars from Port Track.",
                f"Step 2: Pull all {len(starboard_cars)} cars from Starboard Track to relieve list.",
                f"Step 3: Pull remaining {len(port_cars) - (len(port_cars)//2 or 1)} cars from Port Track to clear barge.",
                "Step 4: Load outbound cuts in reverse sequence (inner Port -> Starboard -> outer Port).",
            ],
        )

    def generate_all_car_float_manifests(self, date: Optional[str] = None) -> List[CarFloatManifest]:
        """
        Generates individual car float transfer manifests for all scheduled marine transfers
        (or all car float slips configured on the layout).
        """
        if self.layout.marine_transfers:
            return [self.generate_car_float_manifest(transfer=t, date=date) for t in self.layout.marine_transfers]

        float_tracks = []
        for stn in self.layout.stations:
            for trk in stn.tracks:
                if trk.track_type == TrackType.CAR_FLOAT:
                    float_tracks.append(trk)
        if float_tracks:
            return [self.generate_car_float_manifest(track_name=t.name, date=date) for t in float_tracks]
        return [self.generate_car_float_manifest(date=date)]

    def generate_mole_staging_sheet(
        self,
        staging_station: Optional[str] = None,
        date: Optional[str] = None,
        mole_operator: str = "Active Staging Yardmaster",
    ) -> MoleStagingSheet:
        # Find staging tracks across layout or at staging_station
        staging_tracks = []
        for stn in self.layout.stations:
            if staging_station and stn.name.lower() != staging_station.lower():
                continue
            for trk in stn.tracks:
                if trk.track_type == TrackType.STAGING:
                    staging_tracks.append((stn, trk))

        if not staging_tracks:
            stn_suffix = f" at station '{staging_station}'" if staging_station else ""
            raise ValueError(
                f"No staging tracks found on layout{stn_suffix}. Define tracks with 'track_type: staging' to generate active staging sheets."
            )

        trains_to_process = list(self.layout.trains)
        if not trains_to_process:
            trains_to_process = [
                Train(
                    name="SP Local 501 (Westbound Staging Freight)",
                    description="Inbound freight from staging",
                    engine="SP 2788",
                    caboose="SP 1024",
                    staging_track=staging_tracks[0][1].name if staging_tracks else "Staging Track 1",
                    departure_time="07:30 AM",
                    direction="WESTBOUND",
                )
            ]

        mole_tracks: List[MoleStagingTrack] = []

        for i, train in enumerate(trains_to_process):
            trk_name = train.staging_track
            if not trk_name:
                trk_name = staging_tracks[i % len(staging_tracks)][1].name if staging_tracks else f"Staging Track {i+1}"

            all_moves = self._generate_all_moves()
            if train and (train.stations or train.tracks):
                train_moves = [m for m in all_moves if self._train_serves_move(train, m)]
            else:
                train_moves = all_moves

            car_cuts: List[MoleCarCut] = []
            seq = 1
            total_tons = 0.0

            seen_cars = set()
            for m in train_moves:
                car_key = (m.car_initials, m.car_number)
                if car_key in seen_cars:
                    continue
                seen_cars.add(car_key)

                weight = 42.0
                if m.contents == "MT" or "Empty" in m.contents:
                    weight = 22.0
                total_tons += weight

                car_cuts.append(
                    MoleCarCut(
                        sequence=seq,
                        car_initials=m.car_initials,
                        car_number=m.car_number,
                        car_kind=m.car_kind,
                        destination_station=m.station,
                        destination_track=m.track,
                        contents=m.contents,
                        block_name=f"{m.station} Block",
                        remarks=m.remarks,
                    )
                )
                seq += 1

            mole_tracks.append(
                MoleStagingTrack(
                    track_name=trk_name,
                    train_id=train.name,
                    direction=train.direction or "WESTBOUND",
                    departure_time=train.departure_time or "08:00 AM",
                    engine=train.engine,
                    caboose=train.caboose,
                    cars=car_cuts,
                    total_cars=len(car_cuts),
                    total_tonnage=round(total_tons, 1),
                )
            )

        terminal_name = staging_station or "West Staging / Guadalupe Mole"

        return MoleStagingSheet(
            railroad=self.layout.railroad_name.upper(),
            division="COAST DIVISION",
            form_number="FORM 2610 - ACTIVE STAGING LINEUP & TURNOVER SHEET",
            staging_terminal=terminal_name,
            mole_operator=mole_operator,
            date=date or self.layout.session_date,
            tracks=mole_tracks,
            turnover_checklist=[
                "Inbound train verified: All cars accounted for on lineup.",
                "Card sleeve turnover: Rotate active waybill to rear of deck inside sleeve.",
                "Bad order check: Set out defective cars to staging rip track.",
                "Power & caboose turned / serviced for outbound run.",
                "Outbound sleeve packet banded and placed in staging train box.",
            ],
        )

    def _find_car_kind(self, initials: str, number: str) -> str:
        key = f"{initials} {number}"
        if key in self.cars:
            return self.cars[key].aar_type
        return "XM"

    def generate_inventory_audit(self, date: Optional[str] = None) -> LayoutInventorySheet:
        """
        Generates a track-by-track car inventory roll call and capacity/fouling audit
        across all layout stations and tracks.
        """
        track_cars: Dict[tuple, List[InventoryCarEntry]] = {}
        for stn in self.layout.stations:
            for trk in stn.tracks:
                track_cars[(stn.name.lower(), trk.name.lower())] = []

        mapped_cars = set()

        def _spot_car(
            stn: Optional[Station],
            trk: Optional[Track],
            entry: InventoryCarEntry,
        ) -> bool:
            if not stn or not trk:
                return False
            key = (stn.name.lower(), trk.name.lower())
            if key in track_cars:
                track_cars[key].append(entry)
                mapped_cars.add(f"{entry.car_initials} {entry.car_number}")
                return True
            return False

        active_bos, active_wbs, active_ebs = self._active_session_traffic()

        # 1. Bad Orders -> set-out station rip/specified track
        for bo in active_bos:
            stn = self._is_on_layout(bo.station_set_out) or (self.layout.stations[0] if self.layout.stations else None)
            trk = self._find_on_layout_track(stn, bo.track) if stn else None
            _spot_car(
                stn,
                trk,
                InventoryCarEntry(
                    car_initials=bo.reporting_marks,
                    car_number=bo.car_number,
                    car_kind=self._find_car_kind(bo.reporting_marks, bo.car_number),
                    status="BAD ORDER",
                    contents="BAD ORDER",
                    waybill_ref="Form 156",
                    destination=f"Repair ({bo.defect})",
                ),
            )

        # 2. Loaded Waybills -> origin shipper track (outbound) or destination track (inbound/local)
        for wb in active_wbs:
            car_init = wb.car_reporting_marks or "SP"
            car_num = wb.car_number or "10001"
            origin_stn = self._is_on_layout(wb.origin_station)
            dest_stn = self._is_on_layout(wb.destination_station)
            if origin_stn and not dest_stn:
                stn = origin_stn
                trk = self._find_on_layout_track(stn, wb.shipper)
                dest_label = wb.destination_station
            else:
                stn = dest_stn or (self.layout.stations[0] if self.layout.stations else None)
                trk = self._find_on_layout_track(stn, wb.destination_track or wb.consignee) if stn else None
                dest_label = wb.consignee
            _spot_car(
                stn,
                trk,
                InventoryCarEntry(
                    car_initials=car_init,
                    car_number=car_num,
                    car_kind=wb.car_aar_type,
                    status="SPOTTED",
                    contents=wb.commodity,
                    waybill_ref=f"WB {wb.waybill_number or 'A-74821'}",
                    destination=dest_label,
                ),
            )

        # 3. Empty Car Bills -> destination station & track
        for ec in active_ebs:
            stn = self._is_on_layout(ec.destination_station) or (self.layout.stations[0] if self.layout.stations else None)
            trk = self._find_on_layout_track(stn, ec.destination_track) if stn else None
            _spot_car(
                stn,
                trk,
                InventoryCarEntry(
                    car_initials=ec.reporting_marks,
                    car_number=ec.car_number,
                    car_kind=ec.aar_type,
                    status="SPOTTED",
                    contents="MT (Empty)",
                    waybill_ref="Form 151",
                    destination=f"{ec.home_road} Home Route",
                ),
            )

        # Build track audits and capacity/fouling alerts
        audits: List[InventoryTrackAudit] = []
        alerts: List[InventoryAlert] = []
        total_spotted = 0

        for stn in self.layout.stations:
            for trk in stn.tracks:
                entries = track_cars.get((stn.name.lower(), trk.name.lower()), [])
                cap = max(1, trk.capacity_cars)
                count = len(entries)
                total_spotted += count
                over = count > trk.capacity_cars
                util_pct = int(round((count / cap) * 100))

                if over:
                    for idx in range(trk.capacity_cars, count):
                        if entries[idx].status == "SPOTTED":
                            entries[idx].status = "OFF-SPOT"
                    alerts.append(
                        InventoryAlert(
                            severity="CRITICAL",
                            alert_type="OVER_CAPACITY",
                            station=stn.name,
                            track_name=trk.name,
                            message=(
                                f"{stn.name} — {trk.name} has {count} cars "
                                f"(capacity {trk.capacity_cars}); {count - trk.capacity_cars} car(s) OFF-SPOT."
                            ),
                        )
                    )
                    alerts.append(
                        InventoryAlert(
                            severity="WARNING",
                            alert_type="OFF_SPOT",
                            station=stn.name,
                            track_name=trk.name,
                            message=f"{count - trk.capacity_cars} car(s) held off-spot awaiting room at {trk.name}.",
                        )
                    )

                if trk.track_type == TrackType.SIDING and count > 0:
                    alerts.append(
                        InventoryAlert(
                            severity="WARNING",
                            alert_type="SIDING_FOULING",
                            station=stn.name,
                            track_name=trk.name,
                            message=(
                                f"Passing siding {trk.name} at {stn.name} occupied by {count} car(s) — "
                                f"fouling main line meets."
                            ),
                        )
                    )

                audits.append(
                    InventoryTrackAudit(
                        station=stn.name,
                        track_name=trk.name,
                        track_type=trk.track_type.value if hasattr(trk.track_type, "value") else str(trk.track_type),
                        capacity_cars=trk.capacity_cars,
                        car_count=count,
                        utilization_pct=util_pct,
                        is_over_capacity=over,
                        cars=entries,
                    )
                )

        unassigned: List[InventoryCarEntry] = []
        for desig, car in self.cars.items():
            if desig not in mapped_cars:
                unassigned.append(
                    InventoryCarEntry(
                        car_initials=car.reporting_marks,
                        car_number=car.car_number,
                        car_kind=car.aar_type,
                        status="UNASSIGNED",
                        contents="MT (Idle)",
                        waybill_ref=None,
                        destination=car.home_division or "Yard Pool",
                    )
                )

        return LayoutInventorySheet(
            railroad=self.layout.railroad_name.upper(),
            division=self.layout.division_name.upper(),
            date=date or self.layout.session_date,
            total_roster_cars=len(self.cars),
            total_spotted_cars=total_spotted,
            total_tracks=len(audits),
            tracks=audits,
            alerts=alerts,
            unassigned_cars=unassigned,
        )

    def generate_pairs_list(self, date: Optional[str] = None) -> PairsListSheet:
        """
        Generates an Agent's Shipper-Consignee Pairs List & Traffic Matrix (Form 2612)
        summarizing all active waybill origin/destination pairs, commodities, AAR types, and routes.
        """
        grouped: Dict[tuple, TrafficPairRow] = {}
        for wb in self.waybills:
            origin_stn = self._is_on_layout(wb.origin_station)
            dest_stn = self._is_on_layout(wb.destination_station)
            if origin_stn and dest_stn:
                direction = "LOCAL"
            elif origin_stn and not dest_stn:
                direction = "OUTBOUND"
            else:
                direction = "INBOUND"
            key = (
                direction,
                wb.origin_station,
                wb.shipper,
                wb.destination_station,
                wb.consignee,
                wb.commodity,
                wb.car_aar_type,
            )
            if key in grouped:
                grouped[key].frequency += 1
            else:
                grouped[key] = TrafficPairRow(
                    direction=direction,
                    origin_station=wb.origin_station,
                    shipper=wb.shipper,
                    destination_station=wb.destination_station,
                    consignee=wb.consignee,
                    destination_track=wb.destination_track,
                    commodity=wb.commodity,
                    aar_type=wb.car_aar_type,
                    route=wb.route,
                    frequency=1,
                )

        rows = sorted(grouped.values(), key=lambda r: (r.direction, r.destination_station, r.origin_station, r.commodity))
        return PairsListSheet(
            railroad=self.layout.railroad_name.upper(),
            division=self.layout.division_name.upper(),
            date=date or self.layout.session_date,
            total_pairs=len(rows),
            total_waybills=len(self.waybills),
            pairs=rows,
        )
