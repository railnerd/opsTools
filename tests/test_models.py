import pytest
from opstools.models.roster import Car, AAR_DESIGNATIONS
from opstools.models.layout import Layout, Station, Track, TrackType
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.models.switchlist import SwitchListSheet, SwitchMove, MoveAction


def test_car_model():
    car = Car(
        reporting_marks="SP",
        car_number="94821",
        aar_type="XM",
        length=40,
        color="Boxcar Red",
    )
    assert car.full_designation == "SP 94821"
    assert "Boxcar" in car.aar_description
    assert car.color_accent == "#78281F"


def test_layout_model():
    track = Track(name="Packing Spur", track_type=TrackType.INDUSTRY, capacity_cars=4)
    station = Station(name="Santa Maria", code="SMA", tracks=[track])
    layout = Layout(railroad_name="Southern Pacific", stations=[station])

    assert len(layout.stations) == 1
    assert layout.stations[0].tracks[0].name == "Packing Spur"


def test_waybill_models():
    wb = WaybillRecord(
        origin_station="Santa Maria, CA",
        shipper="Citrus Assn",
        destination_station="Chicago, IL",
        consignee="Hammond Co",
        route="SP - UP",
        commodity="Crated Celery",
        car_aar_type="RS",
    )
    assert wb.car_aar_type == "RS"
    assert wb.origin_station == "Santa Maria, CA"

    empty = EmptyCarRecord(
        reporting_marks="SP",
        car_number="98104",
        aar_type="XM",
        home_road="SP",
        home_junction="Coast Division",
        destination_station="Guadalupe, CA",
        billing_station="Santa Maria, CA",
    )
    assert empty.reporting_marks == "SP"

    bad = BadOrderRecord(
        reporting_marks="SP",
        car_number="53180",
        defect="Broken Knuckle",
        station_set_out="Guadalupe",
    )
    assert bad.defect == "Broken Knuckle"


def test_switchlist_sheet():
    move = SwitchMove(
        sequence=1,
        action=MoveAction.SETOUT,
        car_initials="SP",
        car_number="94821",
        car_kind="XM",
        station="Santa Maria",
        track="House Track",
        destination="Santa Maria",
        contents="Lumber",
    )
    sheet = SwitchListSheet(
        train_id="Local 502",
        engine="SP 2788",
        conductor="J. Thompson",
        station="Coast Division",
        moves=[move],
    )
    assert len(sheet.moves) == 1
    assert sheet.moves[0].action == MoveAction.SETOUT
