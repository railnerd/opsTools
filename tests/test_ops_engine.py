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
