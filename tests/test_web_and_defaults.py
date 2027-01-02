import threading
import socketserver
import urllib.request
import urllib.error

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
        ("/waybills", "<title>OpsTools &bull; Waybills &amp; Car Cards</title>"),
        ("/switchlists", "Conductor's Switch List"),
        ("/dispatch", "Employee Timetable (ETT No. 154)"),
        ("/simulator", "simLabelPos"),
        ("/simulator", "simShowLabel"),
        ("/simulator", "simShowStamps"),
        ("/simulator", "Prototypical Waybill (Standard)"),
        ("/simulator", "Prototypical Waybill (Perishable)"),
        ("/simulator", "PERISHABLE WAYBILL"),
        ("/waybills", 'Gaming Card Sized Waybills (2.5" x 3.5")'),
        ("/waybills", 'Micro-Mark Pocket Waybills (2" x 3" Single-Move)'),
        ("/waybills", 'Micro-Mark Single-Move Waybills (2" x 3")'),
        ("/waybills", 'Micro-Mark 4-Cycle Waybills (2" x 3" Pockets)'),
        ("/waybills", "Micro-Mark 4-Cycle Waybills — Foldover"),
        ("/waybills", "Micro-Mark 4-Cycle Waybills — Double-Sided Duplex"),
        ("/print/timetable", "TIMETABLE No. 154"),
        ("/print/timetable?half=1", "TIMETABLE No. 154"),
        ("/print/train-sheet", "FORM 2611"),
        ("/print/train-orders", "FORM 19"),
        ("/print/clearance", "CLEARANCE CARD (FORM A)"),
        ("/print/track-warrant", "half-page"),
        ("/print/track-warrant?full=1", "full-page"),
        ("/print/waybills-micromark", 'Micro-Mark Sized Freight Waybills (2" x 3")'),
        ("/print/waybills?size=micromark", "repeat(4, 2.0in)"),
        ("/print/waybills-4cycle", 'Micro-Mark 4-Cycle Waybills (2" x 3" Foldover)'),
        ("/print/waybills-micromark?cycles=4", "repeat(2, 4.0in)"),
        ("/print/waybills-4cycle-duplex", 'Micro-Mark 4-Cycle Waybills (2" x 3" Double-Sided Duplex)'),
        ("/print/waybills-4cycle-duplex?filter=standard", "duplex-back-page"),
        ("/print/waybills-4cycle?duplex=1", "duplex-back-page"),
        ("/print/empty-micromark", 'Micro-Mark Sized Empty Car Bills (2" x 3")'),
        ("/print/empty?size=micromark", "repeat(4, 2.0in)"),
        ("/print/overlays", "DIVERSION / RECONSIGNMENT"),
        ("/print/overlays?type=hold", "HOLD CAR ORDER"),
        ("/print/overlays?type=temp_waybill", "TEMPORARY WAYBILL"),
        ("/print/weigh-slips", "TRACK SCALE WEIGHT"),
        ("/print/caboose-cards", "CABOOSE ASSIGNMENT"),
        ("/print/mow-waybills", "COMPANY SERVICE WAYBILL"),
        ("/print/duplex-calibration", "OPSTOOLS DUPLEX &amp; SCALE CALIBRATION"),
        ("/print/inventory", "FORM 2608"),
        ("/print/pairs-list", "FORM 2612"),
        ("/api/inventory", '"total_tracks"'),
        ("/waybills", "Sleeve Overlay Slips"),
        ("/waybills", "dashboard-filter-bar"),
        ("/waybills", "setDashboardView"),
        ("/waybills", 'data-section-group="sleeves"'),
        ("/waybills", 'data-section-group="micromark"'),
        ("/switchlists", "/print/switchlist"),
        ("/switchlists", "/print/yardlist"),
        ("/dispatch", "/print/timetable"),
        ("/dispatch", "/print/train-orders"),
        ("/print/labels", '<body class="label-top">'),
        ("/print/labels?label=bottom", '<body class="">'),
        ("/print/labels?label=top", '<body class="label-top">'),
        ("/print/waybills", '<body class="label-top">'),
        ("/print/waybills?label=bottom", '<body class="">'),
        ("/print/waybills?label=top", '<body class="label-top">'),
        ("/print/empty", '<body class="label-top">'),
        ("/print/empty?label=bottom", '<body class="">'),
        ("/print/empty?label=top", '<body class="label-top">'),
        ("/print/badorders", '<body class="label-top">'),
        ("/print/badorders?label=bottom", '<body class="">'),
        ("/print/badorders?label=top", '<body class="label-top">'),
        ("/print/overlays", '<body class="label-top">'),
        ("/print/overlays?label=bottom", '<body class="">'),
        ("/print/overlays?label=top", '<body class="label-top">'),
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


def test_server_custom_data_paths(tmp_path):
    """Verify that opsTools server loads custom layout, roster, and traffic files when configured."""
    custom_layout = tmp_path / "custom_layout.yaml"
    custom_layout.write_text(
        """
railroad_name: "Great Northern Railway"
division_name: "Cascade Division"
chief_dispatcher: "E. J. Gardner"
session_date: "AUGUST 12, 1956"
stations:
  - name: "Skykomish"
    code: "SKY"
    order: 1
    tracks:
      - name: "Passing Siding"
        track_type: "siding"
        capacity_cars: 25
""",
        encoding="utf-8",
    )
    custom_roster = tmp_path / "custom_roster.yaml"
    custom_roster.write_text(
        """
cars:
  - reporting_marks: "GN"
    car_number: "11234"
    aar_type: "XM"
    length: 40
""",
        encoding="utf-8",
    )

    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS["layout"] = str(custom_layout)
        server.CONFIGURED_PATHS["roster"] = str(custom_roster)
        server.CONFIGURED_PATHS["traffic"] = None

        data = server.load_app_data()
        assert data["layout"].railroad_name == "Great Northern Railway"
        assert data["layout"].division_name == "Cascade Division"
        assert len(data["cars"]) == 1
        assert data["cars"][0].reporting_marks == "GN"
        assert data["cars"][0].car_number == "11234"
    finally:
        server.CONFIGURED_PATHS.update(old_paths)


def test_all_print_templates_share_base_css():
    """All 15 printable templates pull common CSS from templates/shared/ (no duplicates, no leaked Jinja)."""
    from opstools.models.roster import Car
    from opstools.models.switchlist import (
        CarFloatCut,
        CarFloatManifest,
        MoleStagingSheet,
        SwitchListSheet,
        YardListSheet,
    )
    from opstools.models.waybill import BadOrderRecord, EmptyCarRecord, WaybillRecord
    from opstools.renderers.card_renderer import (
        render_bad_orders,
        render_caboose_cards,
        render_duplex_calibration,
        render_empty_car_bills,
        render_micromark_4cycle_waybills,
        render_micromark_empty_car_bills,
        render_micromark_waybills,
        render_prototype_waybills,
        render_sleeve_labels,
        render_weigh_slips,
    )
    from opstools.renderers.dispatch_renderer import (
        render_dispatcher_train_sheet,
        render_employee_timetable,
        render_track_warrant,
        render_train_orders_form19,
    )
    from opstools.renderers.switch_list_renderer import (
        render_car_float_manifest,
        render_inventory_sheet,
        render_mole_staging_sheet,
        render_pairs_list,
        render_switch_list,
        render_yard_list,
    )
    from opstools.models.waybill import build_weigh_slips, build_caboose_cards
    from opstools.engine.ops_engine import OpsEngine

    cars = [Car(reporting_marks="SP", car_number="94821", aar_type="XM", length=40)]
    wb = [
        WaybillRecord(
            origin_station="Santa Maria, CA",
            shipper="Shipper",
            destination_station="Chicago, IL",
            consignee="Consignee",
            route="SP-UP",
            commodity="Celery",
            car_aar_type="RS",
        )
    ]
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
    bo = [BadOrderRecord(reporting_marks="SP", car_number="53180", defect="Hot journal", station_set_out="Guadalupe")]
    sw_sheet = SwitchListSheet(train_id="Local 502", engine="SP 2788", conductor="J. Thompson", station="Guadalupe")
    yard_sheet = YardListSheet(yard_name="GUADALUPE YARD", yardmaster="F. K. Harmon")
    float_manifest = CarFloatManifest(
        float_name="SP Float No. 18",
        tugboat="Sea Wolf",
        apron_track="Slip 2",
        port_cut=CarFloatCut(track_name="Port"),
        starboard_cut=CarFloatCut(track_name="Starboard"),
    )
    mole_sheet = MoleStagingSheet(staging_terminal="Guadalupe Mole", mole_operator="Yardmaster")

    tt_engine = TimetableEngine(_layout())
    ops_engine = OpsEngine(_layout(), cars=cars, waybills=wb, empty_cars=empty, bad_orders=bo)
    pages = [
        render_sleeve_labels(cars),
        render_prototype_waybills(wb),
        render_micromark_waybills(wb),
        render_micromark_4cycle_waybills(wb),
        render_micromark_4cycle_waybills(wb, double_sided=True),
        render_empty_car_bills(empty),
        render_micromark_empty_car_bills(empty),
        render_bad_orders(bo),
        render_weigh_slips(build_weigh_slips(wb)),
        render_caboose_cards(build_caboose_cards(cars)),
        render_duplex_calibration(),
        render_switch_list(sw_sheet, half_sheet=False),
        render_switch_list(sw_sheet, half_sheet=True),
        render_yard_list(yard_sheet),
        render_car_float_manifest(float_manifest),
        render_mole_staging_sheet(mole_sheet),
        render_inventory_sheet(ops_engine.generate_inventory_audit()),
        render_pairs_list(ops_engine.generate_pairs_list()),
        render_employee_timetable(tt_engine.generate_employee_timetable()),
        render_dispatcher_train_sheet(tt_engine.generate_dispatcher_train_sheet()),
        render_train_orders_form19(tt_engine.generate_form19_order_sheet()),
        render_clearance_form_a(tt_engine.generate_clearance_card_sheet()),
        render_track_warrant(tt_engine.generate_track_warrant_sheet()),
    ]
    for html in pages:
        assert html.count(".controls-bar {") == 1
        assert html.count(".btn-print {") == 1
        assert "function opsPrintPage" in html
        assert "opstools.pref." in html
        assert 'onclick="window.print()"' not in html
        assert "{%" not in html and "{{" not in html


def test_no_car_float_not_served(tmp_path):
    """Verify that when a layout has no car float, float manifests are not served and omitted from web UI."""
    no_float_layout = tmp_path / "layout_no_float.yaml"
    no_float_layout.write_text(
        """
railroad_name: "Inland Shortline"
session_date: "MAY 10, 1956"
stations:
  - name: "Valley"
    tracks:
      - name: "Team Track"
        track_type: "team"
        capacity_cars: 4
""",
        encoding="utf-8",
    )
    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS["layout"] = str(no_float_layout)
        server.CONFIGURED_PATHS["roster"] = None
        server.CONFIGURED_PATHS["traffic"] = None

        data = server.load_app_data()
        assert data["layout"].has_car_float is False
        assert data["float_manifest"] is None

        socketserver.TCPServer.allow_reuse_address = True
        httpd = socketserver.TCPServer(("127.0.0.1", 0), server.OpsHttpHandler)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        srv_url = f"http://127.0.0.1:{port}"

        try:
            # 1. /print/float-manifest must return 404
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(f"{srv_url}/print/float-manifest")
            assert exc_info.value.code == 404

            # 2. Switch Lists page must NOT include the Car Float Transfer Manifest card
            with urllib.request.urlopen(f"{srv_url}/switchlists") as resp:
                index_html = resp.read().decode("utf-8")
                assert "Car Float Transfer Manifest" not in index_html
                assert "/print/float-manifest" not in index_html
        finally:
            httpd.shutdown()
            httpd.server_close()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)


def test_no_staging_not_served(tmp_path):
    """Verify that when a layout has no staging tracks, mole staging sheets are not served and omitted from web UI."""
    no_staging_layout = tmp_path / "layout_no_staging.yaml"
    no_staging_layout.write_text(
        """
railroad_name: "Inland Shortline"
session_date: "MAY 10, 1956"
stations:
  - name: "Valley"
    tracks:
      - name: "Team Track"
        track_type: "team"
        capacity_cars: 4
      - name: "Yard Track 1"
        track_type: "yard"
        capacity_cars: 6
""",
        encoding="utf-8",
    )
    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS["layout"] = str(no_staging_layout)
        server.CONFIGURED_PATHS["roster"] = None
        server.CONFIGURED_PATHS["traffic"] = None

        data = server.load_app_data()
        assert data["layout"].has_staging is False
        assert data["mole_sheet"] is None

        socketserver.TCPServer.allow_reuse_address = True
        httpd = socketserver.TCPServer(("127.0.0.1", 0), server.OpsHttpHandler)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        srv_url = f"http://127.0.0.1:{port}"

        try:
            # 1. /print/active-staging and /print/mole-sheet must return 404
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(f"{srv_url}/print/active-staging")
            assert exc_info.value.code == 404

            with pytest.raises(urllib.error.HTTPError) as exc_info2:
                urllib.request.urlopen(f"{srv_url}/print/mole-sheet")
            assert exc_info2.value.code == 404

            # 2. Switch Lists page must NOT include the Active Staging Yardmaster Sheet card
            with urllib.request.urlopen(f"{srv_url}/switchlists") as resp:
                index_html = resp.read().decode("utf-8")
                assert "Active Staging Yardmaster Sheet" not in index_html
                assert "/print/active-staging" not in index_html

            # 3. Topology page must NOT show Staging Mole Capacity card or Active Staging callout
            with urllib.request.urlopen(f"{srv_url}/topology") as resp:
                top_html = resp.read().decode("utf-8")
                assert "Staging Mole Capacity" not in top_html
                assert "Active Staging Mole &amp; Off-Layout Gateway Yards" not in top_html
        finally:
            httpd.shutdown()
            httpd.server_close()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)


def test_favicon_204_and_app_data_cache(base_url, tmp_path):
    # /favicon.ico should return 200 immediately without error
    with urllib.request.urlopen(base_url + "/favicon.ico") as resp:
        assert resp.status == 200

    # load_app_data should reuse cached object when files are unchanged and invalidate on edit
    (tmp_path / "layout.yaml").write_text("railroad_name: Cache RR One\nstations: []\n", encoding="utf-8")
    (tmp_path / "roster.yaml").write_text("cars: []\n", encoding="utf-8")
    (tmp_path / "traffic.yaml").write_text("waybills: []\nempty_cars: []\nbad_orders: []\n", encoding="utf-8")

    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": str(tmp_path), "layout": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        first = server.load_app_data()
        second = server.load_app_data()
        assert first is second
        assert first["layout"].railroad_name == "Cache RR One"

        (tmp_path / "layout.yaml").write_text("railroad_name: Cache RR Two Updated\nstations: []\n", encoding="utf-8")
        third = server.load_app_data()
        assert third is not first
        assert third["layout"].railroad_name == "Cache RR Two Updated"

        # Lazy derived sheets should not be materialized until accessed
        assert not third.is_materialized("yard_sheet")
        assert not third.is_materialized("all_sheets")
        yard = third["yard_sheet"]
        assert yard is not None
        assert third.is_materialized("yard_sheet")
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_renderer_jinja_env_singletons():
    from opstools.renderers import dispatch_renderer, switch_list_renderer, topology_renderer

    assert dispatch_renderer._get_jinja_env() is dispatch_renderer._get_jinja_env()
    assert switch_list_renderer.get_switch_env() is switch_list_renderer.get_switch_env()
    assert topology_renderer.get_topology_env() is topology_renderer.get_topology_env()


def test_home_page_lists_layouts_and_nav(base_url):
    import json as _json

    with urllib.request.urlopen(base_url + "/") as resp:
        html = resp.read().decode("utf-8")
    assert "Your Layouts" in html
    assert "opsnav" in html  # shared top navigation
    assert 'class="brand active" href="/"' in html
    assert ">Layouts<" not in html
    assert "Switch Lists" in html
    # Waybills, Switch Lists, and Dispatch pages each carry the shared nav
    for route in ("/waybills", "/switchlists", "/dispatch", "/print", "/paperwork"):
        with urllib.request.urlopen(base_url + route) as resp:
            assert resp.status == 200
            assert "opsnav" in resp.read().decode("utf-8")
    with urllib.request.urlopen(base_url + "/api/workspaces/summaries") as resp:
        data = _json.loads(resp.read().decode("utf-8"))
    assert data["ok"] is True
    assert data["summaries"]["__sample__"]["ok"] is True
    assert data["summaries"]["__sample__"]["stations"] > 0


def test_editor_save_preserves_overlay_slips(tmp_path):
    import json as _json
    from pathlib import Path
    import shutil
    import yaml

    ws = tmp_path / "ws"
    ws.mkdir()
    for fn in ("layout.yaml", "roster.yaml", "traffic.yaml", "trains.yaml"):
        shutil.copyfile(Path("opstools/templates/examples/alameda_shelf") / fn, ws / fn)

    traffic_path = ws / "traffic.yaml"
    tdata = yaml.safe_load(traffic_path.read_text(encoding="utf-8")) or {}
    tdata["overlay_slips"] = [
        {
            "slip_type": "hold",
            "station": "Alameda",
            "track": "Team Track",
            "reason": "Awaiting release",
        }
    ]
    traffic_path.write_text(yaml.safe_dump(tdata, sort_keys=False), encoding="utf-8")

    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": str(ws), "layout": None, "trains": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                layout_data = yaml.safe_load((ws / "layout.yaml").read_text(encoding="utf-8"))
                trains_data = yaml.safe_load((ws / "trains.yaml").read_text(encoding="utf-8"))
                layout_data["trains"] = trains_data.get("trains", [])
                cars_data = yaml.safe_load((ws / "roster.yaml").read_text(encoding="utf-8"))["cars"]
                payload = {
                    "layout": layout_data,
                    "cars": cars_data,
                    "waybills": tdata.get("waybills", []),
                    "empty_cars": tdata.get("empty_cars", []),
                    "bad_orders": tdata.get("bad_orders", []),
                }
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/editor/save",
                    data=_json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req) as resp:
                    assert _json.loads(resp.read().decode("utf-8"))["ok"] is True

                saved_traffic = yaml.safe_load(traffic_path.read_text(encoding="utf-8"))
                assert len(saved_traffic.get("overlay_slips", [])) == 1
                assert saved_traffic["overlay_slips"][0]["station"] == "Alameda"
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_oversized_json_body_rejected(base_url):
    import http.client
    import json as _json

    host, port = base_url.replace("http://", "").split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=5)
    conn.putrequest("POST", "/api/editor/validate")
    conn.putheader("Content-Type", "application/json")
    conn.putheader("Content-Length", str(server.MAX_JSON_BODY_BYTES + 1))
    conn.endheaders()
    resp = conn.getresponse()
    body = _json.loads(resp.read().decode("utf-8"))
    conn.close()
    assert resp.status == 400
    assert body["ok"] is False


def test_all_waybills_includes_empty_car_bills(base_url):
    with urllib.request.urlopen(base_url + "/print/waybills") as resp:
        html = resp.read().decode("utf-8")
    assert "FREIGHT WAYBILL" in html
    assert "EMPTY CAR BILL" in html
    assert "Canary Empty" in html

    with urllib.request.urlopen(base_url + "/print/waybills?filter=standard") as resp:
        std_html = resp.read().decode("utf-8")
    assert "FREIGHT WAYBILL" in std_html
    assert "EMPTY CAR BILL" not in std_html

    with urllib.request.urlopen(base_url + "/print/waybills-micromark") as resp:
        mm_html = resp.read().decode("utf-8")
    assert "FREIGHT WAYBILL" in mm_html
    assert "EMPTY CAR BILL" in mm_html


def test_editor_autofix_endpoint_and_ui(base_url):
    import json as _json

    with urllib.request.urlopen(base_url + "/editor") as resp:
        editor_html = resp.read().decode("utf-8")
    assert "runAutoFix" in editor_html
    assert "jumpToIssue" in editor_html
    assert "runAutoFixFromBtn" in editor_html
    assert "jumpToIssueFromBtn" in editor_html
    assert 'onclick="jumpToIssue(${JSON.stringify' not in editor_html
    assert "btn-autofix-all" in editor_html

    payload = {
        "layout": {
            "railroad_name": "Southern Pacific",
            "stations": [
                {
                    "name": "Guadalupe",
                    "order": 1,
                    "tracks": [{"name": "Team Track", "track_type": "team", "capacity_cars": 4}],
                }
            ],
        },
        "cars": [{"reporting_marks": "GATX", "car_number": "28415", "aar_type": "TM", "home_road": "GATX"}],
        "waybills": [],
        "empty_cars": [
            {
                "reporting_marks": "GATX",
                "car_number": "28415",
                "aar_type": "TM",
                "home_road": "GATX",
                "home_junction": "Avon",
                "destination_station": "Avon, CA",
                "billing_station": "Guadalupe",
            }
        ],
        "bad_orders": [],
    }
    req = urllib.request.Request(
        base_url + "/api/editor/autofix",
        data=_json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        res = _json.loads(resp.read().decode("utf-8"))
    assert res["ok"] is True
    assert len(res["applied"]) == 1
    assert res["applied"][0]["fix_code"] == "empty_tank_to_waybill"
    assert res["empty_cars"] == []
    assert len(res["waybills"]) == 1
    assert "DANGEROUS EMPTY" in res["waybills"][0]["stamps"]
    assert res["validation"]["warning_count"] == 0


def test_editor_generate_traffic_max_waybills(base_url):
    import json as _json

    with urllib.request.urlopen(base_url + "/editor") as resp:
        editor_html = resp.read().decode("utf-8")
    assert "opsig-max-waybills" in editor_html

    payload = {
        "layout": {
            "railroad_name": "Southern Pacific",
            "stations": [
                {
                    "name": "Guadalupe",
                    "order": 1,
                    "tracks": [
                        {
                            "name": "Cannery Spur",
                            "track_type": "industry",
                            "capacity_cars": 4,
                            "commodities_shipped": ["Canned Goods"],
                            "commodities_received": ["Tin Plate"],
                        }
                    ],
                }
            ],
        },
        "cars": [
            {"reporting_marks": "SP", "car_number": str(94000 + i), "aar_type": "XM", "home_road": "SP"}
            for i in range(4)
        ],
        "opsig_mode": "per_car",
        "per_car": 4,
        "max_waybills": 5,
        "include_empty": True,
        "local_count": 0,
        "bridge_count": 0,
    }
    req = urllib.request.Request(
        base_url + "/api/editor/generate-traffic",
        data=_json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        res = _json.loads(resp.read().decode("utf-8"))
    assert res["ok"] is True
    assert len(res["waybills"]) + len(res["empty_cars"]) == 5


def test_workspace_summary_and_opsig_caches(tmp_path):
    from unittest.mock import patch
    from opstools.discovery import SAMPLE_LAYOUT_DIR
    import shutil

    server.clear_app_data_cache()
    ws = tmp_path / "cached_ws"
    ws.mkdir()
    for fn in ("layout.yaml", "trains.yaml", "roster.yaml", "traffic.yaml"):
        shutil.copyfile(SAMPLE_LAYOUT_DIR / fn, ws / fn)

    with patch("opstools.web.server.summarize_layout_dir", wraps=server.summarize_layout_dir) as spy_sum:
        s1 = server._summarize_layout_dir_cached(ws)
        s2 = server._summarize_layout_dir_cached(ws)
        assert s1 == s2
        assert spy_sum.call_count == 1

        # Modifying roster.yaml invalidates the summary cache automatically
        roster_p = ws / "roster.yaml"
        roster_p.write_text(roster_p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        s3 = server._summarize_layout_dir_cached(ws)
        assert s3["ok"] is True
        assert spy_sum.call_count == 2

    with patch("opstools.web.server.load_opsig_file", wraps=server.load_opsig_file) as spy_opsig:
        r1 = server._load_opsig_records_for_web()
        first_calls = spy_opsig.call_count
        assert first_calls >= 1
        r2 = server._load_opsig_records_for_web()
        assert r1 is r2
        assert spy_opsig.call_count == first_calls


def test_waybills_per_car_limit_ui_and_route(base_url):
    with urllib.request.urlopen(base_url + "/waybills") as resp:
        wb_dash = resp.read().decode("utf-8")
    assert "setPerCarLimit" in wb_dash
    assert "Bills / Car:" in wb_dash

    with urllib.request.urlopen(base_url + "/print/waybills?per_car=2") as resp:
        assert resp.status == 200
        html2 = resp.read().decode("utf-8")
    assert "FREIGHT WAYBILL" in html2


def test_help_page_and_usability_ui_elements(base_url):
    with urllib.request.urlopen(base_url + "/help") as resp:
        assert resp.status == 200
        help_html = resp.read().decode("utf-8")
    assert "opsnav" in help_html
    assert "Quick Guide &amp; Reference" in help_html
    assert "AAR Mechanical Car Type Codes" in help_html
    assert "Boxcar (General Service)" in help_html
    assert 'href="/help"' in help_html

    with urllib.request.urlopen(base_url + "/waybills") as resp:
        wb_html = resp.read().decode("utf-8")
    assert "Car Cards &amp; Waybills vs. Switch Lists:" in wb_html
    assert "active-prefs-summary" in wb_html
    assert "Empty Car Bills" in wb_html

    with urllib.request.urlopen(base_url + "/switchlists") as resp:
        sl_html = resp.read().decode("utf-8")
    assert "Switch Lists vs. Car Cards &amp; Waybills:" in sl_html

    with urllib.request.urlopen(base_url + "/editor") as resp:
        ed_html = resp.read().decode("utf-8")
    assert "onboarding-checklist" in ed_html
    assert "tab-badge-stations" in ed_html
    assert "waybill-filter" in ed_html
    assert "waybill-group-by-car" in ed_html
    assert "addWaybillForCar" in ed_html
    assert "openOpsigForCar" in ed_html
    assert "opsig-target-car" in ed_html
    assert "WAYBILL_AAR_PRESETS" in ed_html
    assert "buildDefaultWaybillForCar" in ed_html
    assert "Fresh Vegetables" in ed_html
    assert "Fuel Oil" in ed_html
    assert "Feeder Cattle" in ed_html
    assert "beforeunload" in ed_html


def test_packet_builder_and_api_respect_per_car_and_shapes(tmp_path):
    import json as _json
    from pathlib import Path
    import shutil
    from opstools.discovery import load_layout_file, load_roster_file, load_traffic_bundle
    from opstools.renderers.packet_builder import build_session_packet_items

    ws = tmp_path / "ws"
    ws.mkdir()
    for fn in ("layout.yaml", "roster.yaml", "traffic.yaml", "trains.yaml"):
        shutil.copyfile(Path("opstools/templates/examples/sp_coast_division") / fn, ws / fn)

    layout = load_layout_file(ws / "layout.yaml", trains_file=ws / "trains.yaml")
    cars = load_roster_file(ws / "roster.yaml")
    traffic = load_traffic_bundle(ws / "traffic.yaml")

    all_items = dict((stem, html) for _, stem, html in build_session_packet_items(
        layout, cars, traffic["waybills"], traffic["empty_cars"], traffic["bad_orders"],
        section="waybills", card_system="gaming",
    ))
    capped_items = dict((stem, html) for _, stem, html in build_session_packet_items(
        layout, cars, traffic["waybills"], traffic["empty_cars"], traffic["bad_orders"],
        section="waybills", card_system="gaming", max_per_car=1,
    ))
    assert capped_items["07_waybills_standard"].count('class="waybill-card') <= all_items["07_waybills_standard"].count('class="waybill-card')

    shapes_items = dict((stem, html) for _, stem, html in build_session_packet_items(
        layout, cars, traffic["waybills"], traffic["empty_cars"], traffic["bad_orders"],
        section="waybills", card_system="micromark-4cycle-duplex", destination_shapes=True,
    ))
    assert "show-cycle-shapes" in shapes_items["07_waybills_standard"]

    out_dir = tmp_path / "packet_out"
    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": str(ws), "layout": None, "trains": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/export/packet",
                    data=_json.dumps({
                        "output_dir": str(out_dir),
                        "section": "waybills",
                        "format": "html",
                        "card_system": "micromark-4cycle",
                        "max_per_car": "2",
                        "label_position": "bottom",
                        "destination_shapes": True,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req) as resp:
                    res = _json.loads(resp.read().decode("utf-8"))
                assert res["ok"] is True
                assert (out_dir / "07_waybills_standard.html").exists()
                assert "show-cycle-shapes" in (out_dir / "07_waybills_standard.html").read_text(encoding="utf-8")
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.clear()
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_nav_shows_doctor_badge_when_issues_exist(tmp_path):
    from pathlib import Path
    import shutil
    import yaml

    ws = tmp_path / "bad_ws"
    ws.mkdir()
    for fn in ("layout.yaml", "roster.yaml", "traffic.yaml", "trains.yaml"):
        shutil.copyfile(Path("opstools/templates/examples/alameda_shelf") / fn, ws / fn)

    # Introduce an empty tank car on SP Form 151 to trigger a Config Doctor warning
    tpath = ws / "traffic.yaml"
    tdata = yaml.safe_load(tpath.read_text(encoding="utf-8")) or {}
    tdata.setdefault("empty_cars", []).append({
        "reporting_marks": "GATX",
        "car_number": "84120",
        "aar_type": "TM",
        "home_road": "GATX",
        "home_junction": "Bakersfield",
        "destination_station": "Alameda",
        "billing_station": "Alameda",
    })
    tpath.write_text(yaml.safe_dump(tdata, sort_keys=False), encoding="utf-8")

    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": str(ws), "layout": None, "trains": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        html = server.OpsHttpHandler._with_nav("<body>hello</body>", "/waybills")
        assert 'href="/editor?doctor=1"' in html
        assert "opsnav-doctor" in html
    finally:
        server.CONFIGURED_PATHS.clear()
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_single_car_opsig_generation_web_and_cli(base_url, tmp_path):
    import json as _json
    import shutil
    import subprocess
    import sys
    from pathlib import Path
    import yaml

    # 1. Web API: single-car generation for a PFE reefer
    payload = {
        "cars": [{"reporting_marks": "PFE", "car_number": "41982", "aar_type": "RS", "length": 40}],
        "opsig_mode": "per_car",
        "per_car": 2,
        "max_year": 1960,
        "include_empty": True,
        "local_count": 0,
        "bridge_count": 0,
    }
    req = urllib.request.Request(
        base_url + "/api/editor/generate-traffic",
        data=_json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        res = _json.loads(resp.read().decode("utf-8"))
    assert res["ok"] is True
    assert len(res["waybills"]) >= 1
    assert all(w["car_reporting_marks"] == "PFE" and w["car_number"] == "41982" for w in res["waybills"])
    assert all(e["reporting_marks"] == "PFE" and e["car_number"] == "41982" for e in res["empty_cars"])

    # 2. CLI: ops opsig generate-waybills --car "PFE 41982"
    ws = tmp_path / "cli_ws"
    ws.mkdir()
    for fn in ("layout.yaml", "roster.yaml", "traffic.yaml", "trains.yaml"):
        shutil.copyfile(Path("opstools/templates/examples/alameda_shelf") / fn, ws / fn)
    yaml_out = tmp_path / "single_car_traffic.yaml"
    html_out = tmp_path / "single_car_wb.html"
    proc = subprocess.run(
        [
            sys.executable, "-m", "opstools.cli",
            "opsig", "generate-waybills",
            "-L", str(ws),
            "--car", "PFE 41982",
            "--per-car", "2",
            "--yaml-out", str(yaml_out),
            "-o", str(html_out),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.returncode == 0
    saved = yaml.safe_load(yaml_out.read_text(encoding="utf-8"))
    assert len(saved["waybills"]) >= 1
    assert all(w["car_reporting_marks"] == "PFE" and str(w["car_number"]) == "41982" for w in saved["waybills"])


def test_yaml_utils_opsig_cache_gzip_and_editor_qol(base_url):
    import gzip
    import yaml
    from opstools.importers.opsig import OpSigIndustry
    from opstools.yaml_utils import _YAML_LOADER, yaml_dump, yaml_load

    # 1. yaml_utils round-trip and CSafeLoader preference
    if hasattr(yaml, "CSafeLoader"):
        assert _YAML_LOADER is yaml.CSafeLoader
    sample = {"railroad_name": "SP", "cars": [{"marks": "SP", "num": "94821"}]}
    assert yaml_load(yaml_dump(sample)) == sample

    # 2. OpSigIndustry cached parsed_year / inferred_aar preserve equality
    ind1 = OpSigIndustry(
        era="53",
        industry_name="Salinas Valley Growers",
        city="Salinas",
        state="CA",
        railroad="SP",
        direction="S",
        commodity="Fresh Vegetables",
    )
    ind2 = OpSigIndustry(
        era="53",
        industry_name="Salinas Valley Growers",
        city="Salinas",
        state="CA",
        railroad="SP",
        direction="S",
        commodity="Fresh Vegetables",
    )
    assert ind1.parsed_year == 1953
    assert ind1.inferred_aar == "RS"
    assert ind1 == ind2  # cache population must not break equality

    # 3. Gzip compression on /editor + new Editor QoL controls
    req = urllib.request.Request(
        base_url + "/editor",
        headers={"Accept-Encoding": "gzip"},
    )
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        assert resp.headers.get("Content-Encoding") == "gzip"
        raw = gzip.decompress(resp.read()).decode("utf-8")
    for token in (
        "discardChanges",
        "duplicateTrack",
        "duplicateCar",
        "duplicateWaybill",
        "clearWaybillsForCar",
        "facilities-modal",
        "STATION_FACILITIES",
        "facilityLabel",
        "openFacilitiesModal",
        "applyFacilitiesModal",
    ):
        assert token in raw


def test_favicon_and_apple_touch_icons(base_url):
    with urllib.request.urlopen(base_url + "/") as resp:
        home_html = resp.read().decode("utf-8")
    assert 'rel="icon" href="/favicon.ico"' in home_html
    assert 'rel="apple-touch-icon" href="/apple-touch-icon.png"' in home_html

    with urllib.request.urlopen(base_url + "/favicon.ico") as resp:
        assert resp.status == 200
        assert resp.headers.get("Content-Type") == "image/x-icon"
        ico_bytes = resp.read()
    assert ico_bytes[:4] == b"\x00\x00\x01\x00"

    for icon_path in ("/apple-touch-icon.png", "/apple-touch-icon-precomposed.png"):
        with urllib.request.urlopen(base_url + icon_path) as resp:
            assert resp.status == 200
            assert resp.headers.get("Content-Type") == "image/png"
            png_bytes = resp.read()
        assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
