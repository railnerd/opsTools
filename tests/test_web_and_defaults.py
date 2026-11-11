import threading
import socketserver
import urllib.request

import pytest

from opstools.engine.timetable_engine import TimetableEngine
from opstools.models.layout import Layout, Station, Track, TrackType
from opstools.renderers.dispatch_renderer import (
    render_clearance_form_a,
    render_dispatcher_train_sheet,
    render_employee_timetable,
)
from opstools.web import server


@pytest.fixture(scope="module")
def base_url():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), server.OpsHttpHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{port}"
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize(
    "path, marker",
    [
        ("/", "opsTools"),
        ("/print/timetable", "TIMETABLE No. 154"),
        ("/print/timetable?half=1", "TIMETABLE No. 154"),
        ("/print/train-sheet", "FORM 2611"),
        ("/print/train-orders", "FORM 19"),
        ("/print/clearance", "CLEARANCE CARD (FORM A)"),
        ("/print/track-warrant", "half-page"),
        ("/print/track-warrant?full=1", "full-page"),
    ],
)
def test_web_print_routes(base_url, path, marker):
    with urllib.request.urlopen(base_url + path) as resp:
        assert resp.status == 200
        assert marker in resp.read().decode("utf-8")


def _layout(**kw) -> Layout:
    stn = Station(
        name="Guadalupe",
        code="GPE",
        order=1,
        tracks=[Track(name="Siding", track_type=TrackType.SIDING, capacity_cars=10)],
    )
    return Layout(stations=[stn], **kw)


def test_layout_overrides_flow_into_dispatch_paperwork():
    layout = _layout(
        session_date="JUNE 3, 1957",
        division_name="Shasta Division",
        chief_dispatcher="A. B. Cole",
    )
    engine = TimetableEngine(layout)

    sheet = engine.generate_dispatcher_train_sheet()
    assert sheet.date_str == "JUNE 3, 1957"
    assert "A. B. Cole" in sheet.dispatcher_name
    html = render_dispatcher_train_sheet(sheet)
    assert "JUNE 3, 1957" in html
    assert "OCTOBER 15, 1953" not in html

    cards = engine.generate_clearance_card_sheet(count_cards=4)
    assert all(c.date_str == "JUNE 3, 1957" for c in cards.cards)
    assert all(c.chief_dispatcher == "A. B. Cole" for c in cards.cards)
    assert "JUNE 3, 1957" in render_clearance_form_a(cards)

    tt = engine.generate_employee_timetable()
    assert tt.division_name == "SHASTA DIVISION"
    assert "A. B. Cole" in tt.chief_dispatcher
    assert "SHASTA DIVISION" in render_employee_timetable(tt)


def test_explicit_date_beats_layout_default():
    engine = TimetableEngine(_layout(session_date="JUNE 3, 1957"))
    sheet = engine.generate_dispatcher_train_sheet(date_str="MAY 1, 1955")
    assert sheet.date_str == "MAY 1, 1955"


def test_dispatch_templates_share_base_css():
    """Dispatch forms pull common CSS from templates/shared/base_print.css.j2 (no duplicates, no leaked Jinja)."""
    from opstools.renderers.dispatch_renderer import (
        render_employee_timetable,
        render_dispatcher_train_sheet,
        render_train_orders_form19,
        render_track_warrant,
    )

    engine = TimetableEngine(_layout())
    pages = [
        render_employee_timetable(engine.generate_employee_timetable()),
        render_dispatcher_train_sheet(engine.generate_dispatcher_train_sheet()),
        render_train_orders_form19(engine.generate_form19_order_sheet()),
        render_clearance_form_a(engine.generate_clearance_card_sheet()),
        render_track_warrant(engine.generate_track_warrant_sheet()),
    ]
    for html in pages:
        assert html.count(".controls-bar {") == 1
        assert html.count(".btn-print {") == 1
        assert "{%" not in html and "{{" not in html
