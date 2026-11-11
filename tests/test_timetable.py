from opstools.models.layout import Layout, Station, Track, TrackType, Train
from opstools.engine.timetable_engine import TimetableEngine
from opstools.renderers.dispatch_renderer import (
    render_employee_timetable,
    render_dispatcher_train_sheet,
    render_train_orders_form19,
    render_clearance_form_a,
    render_track_warrant,
)


def _build_test_layout() -> Layout:
    stn1 = Station(
        name="Guadalupe",
        code="GPE",
        order=1,
        milepost=275.4,
        facilities=["R", "B", "TO", "P", "W", "F", "T"],
        tracks=[
            Track(name="Passing Siding", track_type=TrackType.SIDING, capacity_cars=14),
            Track(name="Class Track 1", track_type=TrackType.YARD, capacity_cars=8),
        ],
    )
    stn2 = Station(
        name="Santa Maria",
        code="SMA",
        order=2,
        milepost=282.8,
        facilities=["TO", "P"],
        tracks=[
            Track(name="Packing Spur", track_type=TrackType.INDUSTRY, capacity_cars=4),
            Track(name="Passing Track", track_type=TrackType.SIDING, capacity_cars=10),
        ],
    )
    stn3 = Station(
        name="Surf",
        code="SRF",
        order=3,
        milepost=299.1,
        facilities=["R", "B", "TO", "P", "W"],
        tracks=[
            Track(name="Main Siding", track_type=TrackType.SIDING, capacity_cars=12),
        ],
    )

    t1 = Train(
        name="SP Local 501 (Santa Maria Turn)",
        train_number="501",
        class_type="4th Class (Local Freight)",
        direction="WESTBOUND",
        engine="SP 2788 (2-8-0)",
        caboose="SP 1024",
        conductor="J. D. Thompson",
        engineer="W. C. Myers",
        departure_time="07:30 AM",
        arrival_time="11:45 AM",
        stations=["Guadalupe", "Santa Maria"],
    )
    t2 = Train(
        name="SP Local 502 (Surf Branch Freight)",
        train_number="502",
        class_type="4th Class (Local Freight)",
        direction="EASTBOUND",
        engine="SP 2831 (2-8-0)",
        caboose="SP 1088",
        conductor="H. A. Davis",
        engineer="G. R. Adams",
        departure_time="08:15 AM",
        arrival_time="12:30 PM",
        stations=["Guadalupe", "Surf"],
    )

    return Layout(
        railroad_name="Southern Pacific - Coast Division",
        era="October 1953",
        stations=[stn1, stn2, stn3],
        trains=[t1, t2],
    )


def test_timetable_generation_and_rendering():
    layout = _build_test_layout()
    engine = TimetableEngine(layout)
    tt = engine.generate_employee_timetable(timetable_number="154")

    assert tt.timetable_number == "154"
    assert len(tt.stations) == 3
    assert tt.stations[0].station_name == "Guadalupe"
    assert tt.stations[0].siding_capacity_cars == 14
    assert tt.stations[1].siding_capacity_cars == 10
    assert tt.stations[2].siding_capacity_cars == 12

    # Check Westward & Eastward train division
    assert len(tt.westward_columns) == 1
    assert tt.westward_columns[0].train_number == "501"
    assert len(tt.eastward_columns) == 1
    assert tt.eastward_columns[0].train_number == "502"

    # Render full-sheet and half-sheet
    html_full = render_employee_timetable(tt, half_sheet=False)
    assert "TIMETABLE No. 154" in html_full
    assert "GUADALUPE" in html_full
    assert "501" in html_full
    assert "502" in html_full

    html_half = render_employee_timetable(tt, half_sheet=True)
    assert "ett-panel" in html_half


def test_dispatcher_train_sheet():
    layout = _build_test_layout()
    engine = TimetableEngine(layout)
    sheet = engine.generate_dispatcher_train_sheet(date_str="OCTOBER 15, 1953")

    assert len(sheet.stations) == 3
    assert len(sheet.trains) == 2
    assert sheet.trains[0].train_symbol == "SP Local 501 (Santa Maria Turn)"
    assert sheet.trains[0].engine == "SP 2788 (2-8-0)"
    assert sheet.trains[0].conductor == "J. D. Thompson"

    # Check station OS
    assert sheet.trains[0].station_os["Guadalupe"]["dep"] == "07:30 AM"
    assert "11:45 AM" in sheet.trains[0].station_os["Santa Maria"]["ar"]

    html = render_dispatcher_train_sheet(sheet)
    assert "FORM 2611" in html
    assert "RECORD OF MOVEMENT OF TRAINS" in html
    assert "SP 2788" in html


def test_form19_train_orders():
    layout = _build_test_layout()
    engine = TimetableEngine(layout)
    sheet = engine.generate_form19_order_sheet(count_orders=4)

    assert len(sheet.orders) == 4
    html = render_train_orders_form19(sheet)
    assert "FORM 19" in html
    assert "TRAIN ORDER NO." in html
    assert "DATE:" not in html
    assert "CONDUCTOR AND ENGINEMAN MUST EACH HAVE A COPY" in html
    assert "order-slip" in html


def test_clearance_card_form_a():
    layout = _build_test_layout()
    engine = TimetableEngine(layout)
    sheet = engine.generate_clearance_card_sheet(date_str="OCTOBER 15, 1953", count_cards=4)

    assert len(sheet.cards) == 4
    html = render_clearance_form_a(sheet)
    assert "CLEARANCE CARD (FORM A)" in html
    assert "To Conductor and Engineman" in html
    assert "clearance-card" in html


def test_track_warrant():
    layout = _build_test_layout()
    engine = TimetableEngine(layout)

    # Half-sheet (2 per page)
    sheet_half = engine.generate_track_warrant_sheet(sheet_count=1, full_sheet=False)
    assert len(sheet_half.warrants) == 2
    assert not sheet_half.full_sheet
    html_half = render_track_warrant(sheet_half)
    assert "TRACK WARRANT" in html_half
    assert "GCOR RULE 14" in html_half
    assert "FORM 1714" in html_half
    assert "Track warrant No." in html_half
    assert "half-page" in html_half

    # Full-sheet (1 per page)
    sheet_full = engine.generate_track_warrant_sheet(sheet_count=2, full_sheet=True)
    assert len(sheet_full.warrants) == 2
    assert sheet_full.full_sheet
    html_full = render_track_warrant(sheet_full)
    assert "TRACK WARRANT" in html_full
    assert "full-page" in html_full

