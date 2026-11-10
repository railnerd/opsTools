from opstools.models.roster import Car
from opstools.models.layout import Layout, Station, Track, TrackType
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

