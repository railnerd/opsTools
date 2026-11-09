from opstools.models.roster import Car
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.models.switchlist import SwitchListSheet, SwitchMove, MoveAction
from opstools.renderers.card_renderer import (
    render_sleeve_backers,
    render_sleeve_labels,
    render_prototype_waybills,
    render_empty_car_bills,
    render_empty_car_waybills,
    render_bad_orders,
)
from opstools.renderers.switch_list_renderer import render_switch_list


def test_render_sleeve_backers():
    cars = [
        Car(reporting_marks="SP", car_number="94821", aar_type="XM", length=40),
        Car(reporting_marks="PFE", car_number="41982", aar_type="RS", length=40),
    ]
    html = render_sleeve_backers(cars)
    assert "SP 94821" in html
    assert "PFE 41982" in html
    assert "2.5in" in html
    assert "3.5in" in html


def test_render_sleeve_labels():
    cars = [Car(reporting_marks="UP", car_number="185340", aar_type="XM", length=40)]
    html = render_sleeve_labels(cars)
    assert "UP 185340" in html
    assert "2.625in" in html
    assert "94200" in html


def test_render_prototype_waybills():
    wb = [
        WaybillRecord(
            origin_road="SOUTHERN PACIFIC",
            origin_station="Santa Maria, CA",
            shipper="Citrus Assn",
            destination_station="Chicago, IL",
            consignee="Hammond Co",
            route="SP-UP",
            commodity="Celery",
            car_aar_type="RS",
        ),
        WaybillRecord(
            origin_road="ATCHISON TOPEKA & SANTA FE",
            origin_station="Moline, IL",
            shipper="Deere Works",
            destination_station="Santa Maria, CA",
            consignee="Valley Impl",
            route="ATSF-SP",
            commodity="Tractors",
            car_aar_type="XM",
        ),
    ]
    html = render_prototype_waybills(wb)
    assert "PERISHABLE WAYBILL" in html
    assert "721 SOUTHERN PACIFIC COMPANY 721" in html
    assert "022 SANTA FE RAILWAY 022" in html
    assert "Form 504 Std" in html
    assert "Santa Maria, CA" in html
    assert "Celery" in html


def test_render_empty_car_bills():
    empty = [
        EmptyCarRecord(
            reporting_marks="PFE",
            car_number="66120",
            aar_type="RS",
            home_road="PFE",
            home_junction="Roseville",
            destination_station="Santa Maria",
            billing_station="Guadalupe",
        )
    ]
    html = render_empty_car_bills(empty)
    assert "EMPTY CAR BILL" in html
    assert "Form 151" in html
    assert "FOR HOME" in html
    assert "FOR LOADING" in html
    assert "Santa Maria" in html
    assert "Guadalupe" in html
    # Also test backwards compatibility alias
    assert render_empty_car_waybills(empty) == html


def test_render_bad_orders():
    bo = [
        BadOrderRecord(
            reporting_marks="SP",
            car_number="53180",
            defect="Bent brake staff",
            station_set_out="Guadalupe",
        )
    ]
    html = render_bad_orders(bo)
    assert "BAD ORDER" in html
    assert "Bent brake staff" in html


def test_render_switch_lists():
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
    full_html = render_switch_list(sheet, half_sheet=False)
    assert "FORM 2603" in full_html
    assert "SP 94821" in full_html

    half_html = render_switch_list(sheet, half_sheet=True)
    assert "4.25 x 11" in half_html
    assert "SP 94821" in half_html
    assert "ENGINEMAN COPY" not in half_html

    # Also test multi-train side-by-side batching (2 trains on 1 Letter page)
    sheet2 = SwitchListSheet(
        train_id="Local 504",
        engine="SP 2827",
        conductor="W. R. Davis",
        station="Coast Division",
        moves=[move],
    )
    multi_html = render_switch_list([sheet, sheet2], half_sheet=True)
    assert "Local 502" in multi_html
    assert "Local 504" in multi_html
