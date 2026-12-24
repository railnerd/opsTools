from opstools.models.roster import Car
from opstools.models.layout import Layout, Station, Track, TrackType, MarineTransfer
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.models.switchlist import MoveAction
from opstools.engine.ops_engine import OpsEngine


def test_ops_engine_generation():
    cars = [
        Car(reporting_marks="SP", car_number="94821", aar_type="XM", length=40),
        Car(reporting_marks="PFE", car_number="41982", aar_type="RS", length=40),
    ]
    station1 = Station(name="Guadalupe", code="GPE")
    station2 = Station(name="Santa Maria", code="SMA")
    layout = Layout(stations=[station1, station2])

    waybills = [
        WaybillRecord(
            origin_station="Santa Maria, CA",
            shipper="Shipper A",
            destination_station="Chicago, IL",
            consignee="Consignee B",
            route="SP-UP",
            commodity="Vegetables",
            car_reporting_marks="PFE",
            car_number="41982",
            car_aar_type="RS",
        )
    ]
    empty_cars = [
        EmptyCarRecord(
            reporting_marks="SP",
            car_number="94821",
            aar_type="XM",
            home_road="SP",
            home_junction="Coast",
            destination_station="Santa Maria, CA",
            billing_station="Guadalupe, CA",
        )
    ]
    bad_orders = [
        BadOrderRecord(
            reporting_marks="SP",
            car_number="53180",
            defect="Hot Journal",
            station_set_out="Guadalupe",
        )
    ]

    engine = OpsEngine(
        layout=layout,
        cars=cars,
        waybills=waybills,
        empty_cars=empty_cars,
        bad_orders=bad_orders,
    )

    sheet = engine.generate_switch_list(train_id="Local 502")

    # Sequence 1 should be Bad Order
    assert len(sheet.moves) == 3
    assert sheet.moves[0].contents == "BAD ORDER"
    assert sheet.moves[0].car_number == "53180"

    # Sequence 2 should be the loaded waybill (Pickup at Santa Maria)
    assert sheet.moves[1].action == MoveAction.PICKUP
    assert sheet.moves[1].car_number == "41982"

    # Sequence 3 should be empty car setout
    assert sheet.moves[2].action == MoveAction.SETOUT
    assert sheet.moves[2].car_number == "94821"


def test_car_float_and_interchange_routing():
    float_trk = Track(
        name="Car Float Slip 1",
        track_type=TrackType.CAR_FLOAT,
        capacity_cars=9,
        industry_name="Bay Car Float",
        connecting_railroads=["ATSF", "WP"],
        junction_name="Pier 43",
        idler_required=True,
    )
    staging_trk = Track(
        name="East Staging",
        track_type=TrackType.STAGING,
        capacity_cars=12,
        connecting_railroads=["UP", "CNW"],
        junction_name="Ogden",
    )
    packing_trk = Track(
        name="Packing House Spur",
        track_type=TrackType.INDUSTRY,
        capacity_cars=4,
        industry_name="Santa Maria Citrus",
    )
    station1 = Station(name="Surf", code="SRF", tracks=[float_trk])
    station2 = Station(name="Guadalupe", code="GPE", tracks=[staging_trk])
    station3 = Station(name="Santa Maria", code="SMA", tracks=[packing_trk])
    layout = Layout(stations=[station1, station2, station3])

    waybills = [
        WaybillRecord(
            origin_station="Moline, IL",
            shipper="Deere Works",
            destination_station="Santa Maria, CA",
            destination_track="Packing House Spur",
            consignee="Santa Maria Citrus",
            route="ATSF - PIER 43 - SP",
            commodity="Tractors",
            car_reporting_marks="ATSF",
            car_number="145210",
            car_aar_type="XM",
        ),
        WaybillRecord(
            origin_station="Santa Maria, CA",
            shipper="Santa Maria Citrus",
            destination_station="Chicago, IL",
            consignee="Hammond Co",
            route="SP - OGDEN - UP",
            commodity="Celery",
            car_reporting_marks="PFE",
            car_number="41982",
            car_aar_type="RS",
        ),
    ]

    engine = OpsEngine(layout=layout, waybills=waybills)
    sheet = engine.generate_switch_list()

    assert len(sheet.moves) == 2
    # Move 1: Inbound via ATSF Car Float
    m0 = sheet.moves[0]
    assert m0.action == MoveAction.SETOUT
    assert "Ex Surf Car Float Slip 1" in m0.destination
    assert "CAR FLOAT" in m0.remarks
    assert "Use idler flatcar on apron" in m0.remarks

    # Move 2: Outbound via UP East Staging
    m1 = sheet.moves[1]
    assert m1.action == MoveAction.PICKUP
    assert "To Guadalupe - East Staging" in m1.destination


def test_multi_train_dispatch_and_filtering():
    from opstools.models.layout import Train

    station_gpe = Station(name="Guadalupe", code="GPE")
    station_sma = Station(name="Santa Maria", code="SMA")

    train_turn = Train(
        name="SP Local 501 (Santa Maria Turn)",
        engine="SP 2788",
        conductor="J. D. Thompson",
        stations=["Santa Maria"],
    )
    train_yard = Train(
        name="Guadalupe Yard Switcher",
        engine="SP 1004",
        conductor="R. Martinez",
        stations=["Guadalupe"],
    )

    layout = Layout(
        stations=[station_gpe, station_sma],
        trains=[train_turn, train_yard],
    )

    waybills = [
        WaybillRecord(
            origin_station="Santa Maria, CA",
            shipper="Citrus Assn",
            destination_station="Chicago, IL",
            consignee="Hammond Co",
            route="SP-UP",
            commodity="Celery",
            car_reporting_marks="PFE",
            car_number="41982",
            car_aar_type="RS",
        ),
    ]
    bad_orders = [
        BadOrderRecord(
            reporting_marks="SP",
            car_number="53180",
            defect="Hot Journal",
            station_set_out="Guadalupe",
            track="Class Track 1",
        )
    ]

    engine = OpsEngine(
        layout=layout,
        waybills=waybills,
        bad_orders=bad_orders,
    )

    # Local 501 serves Santa Maria only
    sheet_501 = engine.generate_switch_list(train=train_turn)
    assert sheet_501.train_id == "SP Local 501 (Santa Maria Turn)"
    assert sheet_501.engine == "SP 2788"
    assert len(sheet_501.moves) == 1
    assert sheet_501.moves[0].station == "Santa Maria"
    assert sheet_501.moves[0].car_number == "41982"

    # Yard Switcher serves Guadalupe only
    sheet_yard = engine.generate_switch_list(train=train_yard)
    assert sheet_yard.train_id == "Guadalupe Yard Switcher"
    assert len(sheet_yard.moves) == 1
    assert sheet_yard.moves[0].station == "Guadalupe"
    assert sheet_yard.moves[0].car_number == "53180"

    # Generate all returns both sheets
    all_sheets = engine.generate_all_switch_lists()
    assert len(all_sheets) == 2
    assert all_sheets[0].train_id == "SP Local 501 (Santa Maria Turn)"
    assert all_sheets[1].train_id == "Guadalupe Yard Switcher"


def test_yard_classification_sheet_generation():
    class_trk1 = Track(name="Class Yard Track 1", track_type=TrackType.YARD, capacity_cars=8)
    class_trk2 = Track(name="Class Yard Track 2", track_type=TrackType.YARD, capacity_cars=8)
    rip_trk = Track(name="Rip Track", track_type=TrackType.YARD, capacity_cars=3)
    interchange_trk = Track(
        name="Interchange Track",
        track_type=TrackType.INTERCHANGE,
        capacity_cars=6,
        connecting_railroads=["SMV", "ATSF"],
    )

    yard_stn = Station(
        name="Guadalupe",
        code="GPE",
        tracks=[class_trk1, class_trk2, rip_trk, interchange_trk],
    )
    cust_stn = Station(
        name="Santa Maria",
        code="SMA",
        tracks=[Track(name="Spur", track_type=TrackType.INDUSTRY)],
    )

    layout = Layout(stations=[yard_stn, cust_stn])

    bad_orders = [
        BadOrderRecord(
            reporting_marks="SP",
            car_number="53180",
            defect="Bent brake staff",
            station_set_out="Guadalupe",
            track="Class Track 1",
        )
    ]
    waybills = [
        WaybillRecord(
            origin_station="Chicago, IL",
            shipper="Shipper X",
            destination_station="Santa Maria, CA",
            destination_track="Spur",
            consignee="Consignee Y",
            route="UP-SP",
            commodity="Machinery",
            car_reporting_marks="UP",
            car_number="185340",
            car_aar_type="XM",
        )
    ]
    empty_cars = [
        EmptyCarRecord(
            reporting_marks="ATSF",
            car_number="145210",
            aar_type="XM",
            home_road="ATSF",
            home_junction="Guadalupe Interchange",
            destination_station="Guadalupe, CA",
            billing_station="Guadalupe, CA",
            instructions="Deliver to ATSF via Interchange",
        )
    ]

    engine = OpsEngine(
        layout=layout,
        waybills=waybills,
        empty_cars=empty_cars,
        bad_orders=bad_orders,
    )

    yard_sheet = engine.generate_yard_list()
    assert "FORM 2605" in yard_sheet.form_number
    assert "GUADALUPE YARD" in yard_sheet.yard_name
    assert len(yard_sheet.tracks) == 4
    assert len(yard_sheet.classifications) == 3

    # Cut 1: Bad Order routed to Rip Track
    c0 = yard_sheet.classifications[0]
    assert c0.car_number == "53180"
    assert c0.assigned_track == "Rip Track"
    assert c0.contents == "BAD ORDER"

    # Cut 2: Inbound load classified for Santa Maria local block
    c1 = yard_sheet.classifications[1]
    assert c1.car_number == "185340"
    assert "Santa Maria Local" in c1.block
    assert c1.assigned_track == "Class Yard Track 2"

    # Cut 3: Empty car routed to Interchange
    c2 = yard_sheet.classifications[2]
    assert c2.car_number == "145210"
    assert c2.assigned_track == "Interchange Track"
    assert "Interchange" in c2.block


def test_car_float_manifest_generation():
    float_track = Track(
        name="China Basin Float Slip 2",
        track_type=TrackType.CAR_FLOAT,
        capacity_cars=6,
        idler_required=True,
        connecting_railroads=["ATSF", "WP", "NW_PACIFIC"],
    )
    station = Station(name="China Basin", code="SF", tracks=[float_track])
    layout = Layout(railroad_name="Atchison Topeka & Santa Fe", stations=[station])

    waybills = [
        WaybillRecord(
            origin_station="China Basin, CA",
            shipper="SF Freight Delivery",
            destination_station="Richmond, CA",
            consignee="Santa Fe Marine Interchange",
            route="ATSF - FLOAT - CHINA BASIN",
            commodity="Structural Steel",
            car_reporting_marks="ATSF",
            car_number="10101",
            car_aar_type="GS",
            weight_lbs=62000,
        ),
        WaybillRecord(
            origin_station="China Basin, CA",
            shipper="SF Freight Delivery",
            destination_station="Richmond, CA",
            consignee="Santa Fe Marine Interchange",
            route="ATSF - FLOAT - CHINA BASIN",
            commodity="Lumber",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
            weight_lbs=48500,
        ),
        WaybillRecord(
            origin_station="China Basin, CA",
            shipper="SF Freight Delivery",
            destination_station="Richmond, CA",
            consignee="Santa Fe Marine Interchange",
            route="ATSF - FLOAT - CHINA BASIN",
            commodity="Canned Peaches",
            car_reporting_marks="WP",
            car_number="18204",
            car_aar_type="XM",
            weight_lbs=42000,
        ),
        WaybillRecord(
            origin_station="China Basin, CA",
            shipper="SF Freight Delivery",
            destination_station="Richmond, CA",
            consignee="Santa Fe Marine Interchange",
            route="ATSF - FLOAT - CHINA BASIN",
            commodity="Box Shook",
            car_reporting_marks="PFE",
            car_number="41982",
            car_aar_type="RS",
            weight_lbs=38000,
        ),
    ]

    engine = OpsEngine(layout=layout, waybills=waybills)
    manifest = engine.generate_car_float_manifest(
        float_name="ATSF Barge No. 5",
        tugboat="Tug 'Paul P. Hastings'",
    )

    assert "FORM 3201" in manifest.form_number
    assert manifest.float_name == "ATSF Barge No. 5"
    assert manifest.tugboat == "Tug 'Paul P. Hastings'"
    assert manifest.apron_track == "China Basin Float Slip 2"
    assert manifest.idler_required is True
    assert len(manifest.port_cut.cars) == 2
    assert len(manifest.starboard_cut.cars) == 2
    assert manifest.total_port_tons > 0
    assert manifest.total_starboard_tons > 0
    # Balanced delta should be small
    assert manifest.weight_delta_tons <= 15.0
    assert manifest.is_balanced is True
    assert len(manifest.unloading_steps) == 4

    # Test scheduled MarineTransfer
    transfer_atsf = MarineTransfer(
        transfer_id="F-101",
        name="Morning Richmond Transfer",
        float_name="ATSF Barge No. 5",
        tugboat="Tug 'Paul P. Hastings'",
        apron_track="China Basin Float Slip 2",
        connecting_railroads=["ATSF"],
        origin_terminal="Richmond Yard, CA",
        destination_terminal="Richmond Yard, CA",
        departure_time="08:45 AM",
        capacity_cars=4,
    )
    transfer_wp = MarineTransfer(
        transfer_id="F-102",
        name="Mid-Day Oakland Transfer",
        float_name="WP Float No. 2",
        tugboat="Tug 'Sea Wolf'",
        apron_track="China Basin Float Slip 2",
        connecting_railroads=["WP"],
        origin_terminal="Oakland Yard, CA",
        destination_terminal="Oakland Yard, CA",
        departure_time="12:30 PM",
        capacity_cars=4,
    )
    layout.marine_transfers = [transfer_atsf, transfer_wp]

    m_atsf = engine.generate_car_float_manifest(transfer="F-101")
    assert m_atsf.transfer_id == "F-101"
    assert m_atsf.float_name == "ATSF Barge No. 5"
    assert m_atsf.destination_terminal == "Richmond Yard, CA"

    all_manifests = engine.generate_all_car_float_manifests()
    assert len(all_manifests) == 2
    assert all_manifests[0].transfer_id == "F-101"
    assert all_manifests[1].transfer_id == "F-102"


def test_mole_staging_sheet_generation():
    from opstools.models.layout import Train

    staging_track_1 = Track(name="Staging Track 1", track_type=TrackType.STAGING, capacity_cars=10)
    staging_track_2 = Track(name="Staging Track 2", track_type=TrackType.STAGING, capacity_cars=10)
    station_staging = Station(name="West Staging", code="WST", tracks=[staging_track_1, staging_track_2])
    station_online = Station(name="Santa Maria", code="SMA", tracks=[Track(name="Team Track", track_type=TrackType.TEAM)])

    train_501 = Train(
        name="SP Local 501",
        engine="SP 2788",
        caboose="SP 1024",
        staging_track="Staging Track 1",
        departure_time="07:30 AM",
        direction="WESTBOUND",
        stations=["Santa Maria"],
    )

    layout = Layout(
        stations=[station_staging, station_online],
        trains=[train_501],
    )

    waybills = [
        WaybillRecord(
            origin_station="Eugene, OR",
            shipper="Booth-Kelly Lumber Co.",
            destination_station="Santa Maria, CA",
            destination_track="Team Track",
            consignee="Valley Lumber",
            route="SP",
            commodity="Douglas Fir Lumber",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
            weight_lbs=48000,
        ),
    ]

    engine = OpsEngine(layout=layout, waybills=waybills)
    mole_sheet = engine.generate_mole_staging_sheet(staging_station="West Staging")

    assert "FORM 2610" in mole_sheet.form_number
    assert "West Staging" in mole_sheet.staging_terminal
    assert len(mole_sheet.tracks) == 1
    t1 = mole_sheet.tracks[0]
    assert t1.track_name == "Staging Track 1"
    assert t1.train_id == "SP Local 501"
    assert t1.direction == "WESTBOUND"
    assert t1.engine == "SP 2788"
    assert t1.caboose == "SP 1024"
    assert t1.total_cars == 1
    assert t1.cars[0].car_number == "94821"
    assert len(mole_sheet.turnover_checklist) == 5


def test_multi_deck_waybills_deduplicated_on_switchlist_and_inventory():
    from opstools.models.layout import Train

    layout = Layout(
        stations=[
            Station(
                name="Alameda",
                order=1,
                tracks=[
                    Track(name="Team Track", track_type=TrackType.TEAM, capacity_cars=4),
                    Track(name="Cannery Spur", track_type=TrackType.INDUSTRY, capacity_cars=2),
                ],
            )
        ],
        trains=[Train(name="Alameda Job", stations=["Alameda"])],
    )
    cars = [Car(reporting_marks="SP", car_number="94821", aar_type="XM", length=40)]
    waybills = [
        WaybillRecord(
            waybill_number=f"WB-{i}",
            origin_station="Eugene, OR",
            shipper="Lumber Co.",
            destination_station="Alameda, CA",
            destination_track="Team Track",
            consignee="Bayview Lumber",
            route="SP",
            commodity=f"Lumber Lot {i}",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
        )
        for i in range(1, 4)
    ]
    empty_cars = [
        EmptyCarRecord(
            reporting_marks="SP",
            car_number="94821",
            aar_type="XM",
            home_road="SP",
            home_junction="Oakland",
            destination_station="Alameda, CA",
            destination_track="Team Track",
            billing_station="Alameda, CA",
        )
    ]
    engine = OpsEngine(layout=layout, cars=cars, waybills=waybills, empty_cars=empty_cars)

    sheet = engine.generate_switch_list(train_id="Alameda Job")
    assert len(sheet.moves) == 1
    assert sheet.moves[0].contents == "Lumber Lot 1"

    inv = engine.generate_inventory_audit()
    assert sum(t.car_count for t in inv.tracks) == 1
    assert inv.alerts == []

