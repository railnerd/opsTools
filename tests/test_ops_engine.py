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

