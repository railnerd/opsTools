import json
import shutil
import socketserver
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml

from opstools.discovery import load_layout_file, load_roster_file, load_traffic_bundle
from opstools.importers.csv_importer import (
    export_bad_orders_csv,
    export_empty_cars_csv,
    export_layout_tracks_csv,
    export_roster_csv,
    export_trains_csv,
    export_waybills_csv,
    import_bad_orders_csv,
    import_empty_cars_csv,
    import_layout_csv,
    import_roster_csv,
    import_trains_csv,
    import_waybills_csv,
)
from opstools.models.layout import Layout, Station, Track, TrackType, Train
from opstools.models.roster import Car
from opstools.models.waybill import BadOrderRecord, EmptyCarRecord, WaybillRecord
from opstools.validator import validate_files, validate_models, validate_raw_data
from opstools.web import server


from opstools.discovery import SAMPLE_LAYOUT_DIR

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DIR = SAMPLE_LAYOUT_DIR


def _post_json(url: str, payload: dict) -> tuple:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


# ---------------------------------------------------------------------------
# 1. Validator Tests
# ---------------------------------------------------------------------------


def test_validator_passes_sample_layout():
    report = validate_files(
        SAMPLE_DIR / "layout.yaml",
        SAMPLE_DIR / "roster.yaml",
        SAMPLE_DIR / "traffic.yaml",
    )
    assert report.is_valid
    assert report.error_count == 0
    assert report.summary["stations"] == 3
    assert report.summary["cars"] == 10
    assert report.warning_count == 0


def test_validator_reports_yaml_syntax_and_tabs(tmp_path):
    layout_yaml = tmp_path / "layout.yaml"
    roster_yaml = tmp_path / "roster.yaml"
    traffic_yaml = tmp_path / "traffic.yaml"

    layout_yaml.write_text("railroad_name: Test\nstations:\n\t- name: Foo\n", encoding="utf-8")
    roster_yaml.write_text("cars: []\n", encoding="utf-8")
    traffic_yaml.write_text("waybills: []\nempty_cars: []\nbad_orders: []\n", encoding="utf-8")

    report = validate_files(layout_yaml, roster_yaml, traffic_yaml)
    assert not report.is_valid
    assert report.error_count >= 1
    err = report.issues[0]
    assert err.category == "syntax"
    assert err.file == "layout"
    assert "line 3" in err.location
    assert "Tab characters detected" in (err.suggestion or "")


def test_validator_reports_invalid_track_type_and_cross_refs():
    bad_raw = validate_raw_data(
        layout_data={
            "railroad_name": "Test RR",
            "stations": [
                {
                    "name": "Guadalupe",
                    "order": 1,
                    "tracks": [{"name": "Bad Spur", "track_type": "monorail", "capacity_cars": 3}],
                }
            ],
        },
        roster_data={"cars": []},
        traffic_data={"waybills": [], "empty_cars": [], "bad_orders": []},
    )
    assert not bad_raw.is_valid
    assert any("monorail" in i.message or "track_type" in i.location for i in bad_raw.issues)
    assert any("industry" in (i.suggestion or "") for i in bad_raw.issues)

    # Cross-reference warnings
    layout = Layout(
        railroad_name="Branch",
        stations=[Station(name="Paso Robles", order=1, tracks=[Track(name="Grain Elevator", track_type=TrackType.INDUSTRY)])],
        trains=[Train(name="Local 1", stations=["Ghost Town"], staging_track="Missing Staging")],
    )
    cars = [Car(reporting_marks="SP", car_number="1001", aar_type="XM")]
    waybills = [
        WaybillRecord(
            waybill_number="WB-1",
            origin_station="Oakland, CA",
            shipper="Mill",
            destination_station="Paso Robles, CA",
            destination_track="Wrong Spur Name",
            consignee="Elevator Co",
            route="SP",
            commodity="Grain",
            car_reporting_marks="SP",
            car_number="9999",
            car_aar_type="LO",
        )
    ]
    empties = [
        EmptyCarRecord(
            reporting_marks="SP",
            car_number="1001",
            aar_type="XM",
            home_road="SP",
            home_junction="Bayshore",
            destination_station="Paso Robles, CA",
            destination_track="Bogus Track",
            billing_station="Paso Robles, CA",
        )
    ]
    bos = [
        BadOrderRecord(
            reporting_marks="UP",
            car_number="5555",
            defect="Flat spot",
            station_set_out="Nowhere",
        )
    ]
    cross_report = validate_models(layout, cars, waybills, empties, bos)
    assert cross_report.is_valid  # warnings only
    msgs = "\n".join(i.message + " " + (i.suggestion or "") for i in cross_report.issues)
    assert "Ghost Town" in msgs
    assert "Missing Staging" in msgs
    assert "SP 9999" in msgs
    assert "Grain Elevator" in msgs
    assert "Bogus Track" in msgs
    assert "Nowhere" in msgs


# ---------------------------------------------------------------------------
# 2. Full Spreadsheet / CSV Round-Trip Tests
# ---------------------------------------------------------------------------


def test_full_csv_export_import_round_trip(tmp_path):
    layout = load_layout_file(SAMPLE_DIR / "layout.yaml")
    cars = load_roster_file(SAMPLE_DIR / "roster.yaml")
    traffic = load_traffic_bundle(SAMPLE_DIR / "traffic.yaml")

    tracks_csv = export_layout_tracks_csv(layout, tmp_path / "layout_tracks.csv")
    trains_csv = export_trains_csv(layout.trains, tmp_path / "trains.csv")
    roster_csv = export_roster_csv(cars, tmp_path / "roster.csv")
    wb_csv = export_waybills_csv(traffic["waybills"], tmp_path / "waybills.csv")
    eb_csv = export_empty_cars_csv(traffic["empty_cars"], tmp_path / "empty_cars.csv")
    bo_csv = export_bad_orders_csv(traffic["bad_orders"], tmp_path / "bad_orders.csv")

    rt_layout = import_layout_csv(tracks_csv, trains_path=trains_csv)
    rt_trains = import_trains_csv(trains_csv)
    rt_cars = import_roster_csv(roster_csv)
    rt_wbs = import_waybills_csv(wb_csv)
    rt_ebs = import_empty_cars_csv(eb_csv)
    rt_bos = import_bad_orders_csv(bo_csv)

    assert rt_layout.railroad_name == layout.railroad_name
    assert len(rt_layout.stations) == len(layout.stations)
    assert sum(len(s.tracks) for s in rt_layout.stations) == sum(len(s.tracks) for s in layout.stations)
    assert len(rt_trains) == len(layout.trains)
    assert len(rt_cars) == len(cars)
    assert len(rt_wbs) == len(traffic["waybills"])
    assert len(rt_ebs) == len(traffic["empty_cars"])
    assert len(rt_bos) == len(traffic["bad_orders"])

    # Verify nested spots & facilities survived CSV serialization
    santa_maria = next(s for s in rt_layout.stations if s.name == "Santa Maria")
    packing_spur = next(t for t in santa_maria.tracks if t.name == "Packing House Spur")
    assert [sp.name for sp in packing_spur.spots] == ["Door 1", "Door 2", "Icing Dock"]
    assert "Crated Celery" in packing_spur.commodities_shipped


# ---------------------------------------------------------------------------
# 3. CLI Tests (`init --csv`, `export`, `import`, `validate`, CSV render)
# ---------------------------------------------------------------------------


def test_cli_init_csv_export_import_validate(tmp_path):
    ws = tmp_path / "my_rr"
    r_init = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "init", str(ws), "--sample", "--csv"],
        capture_output=True,
        text=True,
    )
    assert r_init.returncode == 0, r_init.stderr
    for fname in (
        "layout.yaml",
        "roster.yaml",
        "traffic.yaml",
        "layout_tracks.csv",
        "trains.csv",
        "roster.csv",
        "waybills.csv",
        "empty_cars.csv",
        "bad_orders.csv",
    ):
        assert (ws / fname).exists(), f"Missing {fname}"

    # ops validate on generated workspace
    r_val = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "validate", "--layout-dir", str(ws), "--json"],
        capture_output=True,
        text=True,
    )
    assert r_val.returncode == 0, r_val.stdout + r_val.stderr
    val_json = json.loads(r_val.stdout)
    assert val_json["is_valid"] is True

    # ops export to separate folder
    exp_dir = tmp_path / "exported_csvs"
    r_exp = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "export", "--layout-dir", str(ws), "--dir", str(exp_dir)],
        capture_output=True,
        text=True,
    )
    assert r_exp.returncode == 0, r_exp.stderr
    assert (exp_dir / "layout_tracks.csv").exists()
    assert (exp_dir / "bad_orders.csv").exists()

    # ops import back into fresh YAML files
    imported_dir = tmp_path / "reimported"
    imported_dir.mkdir()
    r_imp_l = subprocess.run(
        [
            sys.executable, "-m", "opstools.cli", "import", "layout-csv",
            str(exp_dir / "layout_tracks.csv"),
            "--trains-csv", str(exp_dir / "trains.csv"),
            "--yaml-out", str(imported_dir / "layout.yaml"),
        ],
        capture_output=True, text=True,
    )
    assert r_imp_l.returncode == 0, r_imp_l.stderr

    r_imp_r = subprocess.run(
        [
            sys.executable, "-m", "opstools.cli", "import", "roster-csv",
            str(exp_dir / "roster.csv"),
            "--yaml-out", str(imported_dir / "roster.yaml"),
        ],
        capture_output=True, text=True,
    )
    assert r_imp_r.returncode == 0, r_imp_r.stderr

    for subcmd, csv_name in (
        ("waybills-csv", "waybills.csv"),
        ("empty-csv", "empty_cars.csv"),
        ("bad-orders-csv", "bad_orders.csv"),
    ):
        r_imp_t = subprocess.run(
            [
                sys.executable, "-m", "opstools.cli", "import", subcmd,
                str(exp_dir / csv_name),
                "--yaml-out", str(imported_dir / "traffic.yaml"),
            ],
            capture_output=True, text=True,
        )
        assert r_imp_t.returncode == 0, r_imp_t.stderr

    # Merging waybills, empty_cars, and bad_orders preserved all three sections
    traffic_data = yaml.safe_load((imported_dir / "traffic.yaml").read_text(encoding="utf-8"))
    assert len(traffic_data["waybills"]) > 0
    assert len(traffic_data["empty_cars"]) > 0
    assert len(traffic_data["bad_orders"]) > 0

    # End-to-end switchlist generation reading directly from CSV files
    sw_html = tmp_path / "csv_switchlist.html"
    r_sw = subprocess.run(
        [
            sys.executable, "-m", "opstools.cli", "switchlist",
            "--layout", str(exp_dir / "layout_tracks.csv"),
            "--roster", str(exp_dir / "roster.csv"),
            "--traffic", str(exp_dir / "waybills.csv"),
            "--all",
            "--output", str(sw_html),
        ],
        capture_output=True, text=True,
    )
    assert r_sw.returncode == 0, r_sw.stderr
    assert sw_html.exists()
    assert "CONDUCTOR" in sw_html.read_text(encoding="utf-8").upper()


# ---------------------------------------------------------------------------
# 4. Web Visual Editor & API Tests
# ---------------------------------------------------------------------------


def test_web_editor_and_save_workflow(tmp_path):
    ws = tmp_path / "web_ws"
    ws.mkdir()
    shutil.copyfile(SAMPLE_DIR / "layout.yaml", ws / "layout.yaml")
    shutil.copyfile(SAMPLE_DIR / "trains.yaml", ws / "trains.yaml")
    shutil.copyfile(SAMPLE_DIR / "roster.yaml", ws / "roster.yaml")
    shutil.copyfile(SAMPLE_DIR / "traffic.yaml", ws / "traffic.yaml")

    prev_paths = dict(server.CONFIGURED_PATHS)
    server.CONFIGURED_PATHS.update(
        {
            "layout_dir": str(ws),
            "layout": None,
            "roster": None,
            "traffic": None,
        }
    )

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), server.OpsHttpHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"

    try:
        # 1. GET /editor & dashboard button
        with urllib.request.urlopen(f"{base}/") as resp:
            assert resp.status == 200
            assert "/editor" in resp.read().decode("utf-8")

        with urllib.request.urlopen(f"{base}/editor") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "Visual Layout &amp; Traffic Editor" in html or "Visual Layout & Traffic Editor" in html

        # 2. GET /api/validate
        with urllib.request.urlopen(f"{base}/api/validate") as resp:
            assert resp.status == 200
            val_payload = json.loads(resp.read().decode("utf-8"))
            assert val_payload["is_valid"] is True

        # 3. GET /export/*
        with urllib.request.urlopen(f"{base}/export/roster.csv") as resp:
            assert resp.status == 200
            assert "attachment" in (resp.headers.get("Content-Disposition") or "")
            assert "reporting_marks,car_number" in resp.read().decode("utf-8")

        with urllib.request.urlopen(f"{base}/export/layout.yaml") as resp:
            assert resp.status == 200
            assert "railroad_name:" in resp.read().decode("utf-8")

        # 4. POST /api/editor/import-csv
        status, imp_res = _post_json(
            f"{base}/api/editor/import-csv",
            {
                "kind": "roster",
                "csv_text": "Road,Number,Type,Length\nWAB,12345,XM,40\n",
            },
        )
        assert status == 200
        assert imp_res["ok"] is True
        assert imp_res["items"][0]["reporting_marks"] == "WAB"

        # 5. POST /api/editor/generate-opsig
        status, opsig_res = _post_json(
            f"{base}/api/editor/generate-opsig",
            {"count": 3, "max_year": 1960, "include_empty": True},
        )
        assert status == 200
        assert opsig_res["ok"] is True
        assert len(opsig_res["waybills"]) > 0

        # 6. POST /api/editor/validate rejects bad track_type
        status, bad_val = _post_json(
            f"{base}/api/editor/validate",
            {
                "layout": {
                    "railroad_name": "Bad RR",
                    "stations": [{"name": "A", "order": 1, "tracks": [{"name": "T", "track_type": "bogus"}]}],
                },
                "cars": [],
                "waybills": [],
                "empty_cars": [],
                "bad_orders": [],
            },
        )
        assert status == 200
        assert bad_val["validation"]["is_valid"] is False

        # 7. POST /api/editor/save persists YAML to tmp_path workspace
        save_payload = {
            "layout": {
                "railroad_name": "Coast Line Custom Editor RR",
                "era": "1954",
                "session_date": "MAY 12, 1954",
                "division_name": "Coast",
                "chief_dispatcher": "D. Ops",
                "stations": [
                    {
                        "name": "Lompoc",
                        "order": 1,
                        "tracks": [{"name": "Celite Spur", "track_type": "industry", "capacity_cars": 4}],
                    }
                ],
                "trains": [],
            },
            "cars": [
                {"reporting_marks": "SP", "car_number": "77701", "aar_type": "XM", "length": 40}
            ],
            "waybills": [
                {
                    "waybill_number": "ED-101",
                    "origin_station": "Oakland, CA",
                    "shipper": "Bay Supply",
                    "destination_station": "Lompoc, CA",
                    "destination_track": "Celite Spur",
                    "consignee": "Johns-Manville",
                    "route": "SP Direct",
                    "commodity": "Box Shook",
                    "car_reporting_marks": "SP",
                    "car_number": "77701",
                    "car_aar_type": "XM",
                }
            ],
            "empty_cars": [],
            "bad_orders": [],
        }
        status, save_res = _post_json(f"{base}/api/editor/save", save_payload)
        assert status == 200, save_res
        assert save_res["ok"] is True

        # Verify saved YAML cleanly reloads on dashboard without Python object tags
        saved_yaml_text = (ws / "layout.yaml").read_text(encoding="utf-8")
        assert "!!python" not in saved_yaml_text
        assert "Coast Line Custom Editor RR" in saved_yaml_text

        with urllib.request.urlopen(f"{base}/print/waybills") as resp:
            assert resp.status == 200
            wb_html = resp.read().decode("utf-8")
            assert "Johns-Manville" in wb_html
            assert "Celite Spur" in wb_html
    finally:
        httpd.shutdown()
        httpd.server_close()
        server.CONFIGURED_PATHS.clear()
        server.CONFIGURED_PATHS.update(prev_paths)


def test_validator_warns_on_tank_car_empty_bill():
    from opstools.models.layout import Layout, Station, Track, TrackType
    from opstools.models.roster import Car
    from opstools.models.waybill import EmptyCarRecord

    layout = Layout(
        railroad_name="Southern Pacific",
        stations=[
            Station(
                name="Guadalupe",
                order=1,
                tracks=[Track(name="Team Track", track_type=TrackType.TEAM, capacity_cars=4)],
            )
        ],
    )
    cars = [Car(reporting_marks="GATX", car_number="28415", aar_type="TM", length=38)]
    empty_cars = [
        EmptyCarRecord(
            reporting_marks="GATX",
            car_number="28415",
            aar_type="TM",
            home_road="GATX",
            home_junction="Avon",
            destination_station="Avon, CA",
            billing_station="Guadalupe, CA",
        )
    ]
    report = validate_models(layout, cars, [], empty_cars, [])
    tank_issues = [
        i for i in report.issues
        if i.severity == "warning" and "Empty Car Bill" in i.message
    ]
    assert len(tank_issues) == 1
    assert tank_issues[0].fix_code == "empty_tank_to_waybill"
    assert tank_issues[0].target_tab == "extras"
    assert tank_issues[0].target_section == "empty_cars"
    assert tank_issues[0].target_index == 0


def test_autofix_raw_data_all_and_targeted():
    from opstools.validator import autofix_raw_data

    layout_data = {
        "railroad_name": "Southern Pacific",
        "stations": [
            {
                "name": "Guadalupe",
                "order": 1,
                "tracks": [{"name": "Team Track", "track_type": "team", "capacity_cars": 4}],
            }
        ],
    }
    roster_data = {
        "cars": [
            {"reporting_marks": "GATX", "car_number": "28415", "aar_type": "TM", "home_road": "GATX"},
            {"reporting_marks": "GATX", "car_number": "28415", "aar_type": "TM", "home_road": "GATX"},
            {"reporting_marks": "SP", "car_number": "94821", "aar_type": "XM", "home_road": "SP"},
        ]
    }
    traffic_data = {
        "waybills": [
            {
                "waybill_number": "WB-100",
                "origin_station": "Avon, CA",
                "shipper": "Tidewater Oil",
                "destination_station": "Guadalupe",
                "consignee": "Union Oil",
                "route": "SP Direct",
                "commodity": "Diesel Fuel",
                "car_reporting_marks": "GATX",
                "car_number": "28415",
                "car_aar_type": "XM",  # mismatch -> should sync to TM
            },
            {
                "waybill_number": "WB-100",  # duplicate waybill number
                "origin_station": "Eugene, OR",
                "shipper": "Lumber Co.",
                "destination_station": "Guadalupe",
                "consignee": "Local Yard",
                "route": "SP Direct",
                "commodity": "Lumber",
                "car_reporting_marks": "ATSF",
                "car_number": "12345",  # missing from roster
                "car_aar_type": "FM",
            },
        ],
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

    # Targeted fix: only convert empty tank car, leave other issues untouched
    targeted = autofix_raw_data(
        layout_data,
        roster_data,
        traffic_data,
        fix_code="empty_tank_to_waybill",
        target_section="empty_cars",
        target_index=0,
    )
    assert len(targeted.applied) == 1
    assert targeted.applied[0].fix_code == "empty_tank_to_waybill"
    assert len(targeted.traffic["empty_cars"]) == 0
    assert len(targeted.traffic["waybills"]) == 3
    mt_wb = targeted.traffic["waybills"][-1]
    assert "DANGEROUS EMPTY" in mt_wb["stamps"]
    assert "DIESEL FUEL" in mt_wb["commodity"]
    assert len(targeted.roster["cars"]) == 3  # untouched

    # Full auto-fix: resolves all 5 issue types cleanly
    full = autofix_raw_data(layout_data, roster_data, traffic_data)
    codes = {a.fix_code for a in full.applied}
    assert codes == {
        "empty_tank_to_waybill",
        "dedupe_roster_car",
        "add_missing_car_to_roster",
        "sync_waybill_aar",
        "dedupe_waybill_number",
    }
    assert full.validation.warning_count == 0
    assert full.validation.error_count == 0
    assert len(full.traffic["empty_cars"]) == 0
    assert full.traffic["waybills"][0]["car_aar_type"] == "TM"
    assert full.traffic["waybills"][1]["waybill_number"] == "WB-100-2"
    assert any(c["reporting_marks"] == "ATSF" and c["car_number"] == "12345" for c in full.roster["cars"])


def test_autofix_files_and_cli(tmp_path):
    layout_p = tmp_path / "layout.yaml"
    roster_p = tmp_path / "roster.yaml"
    traffic_p = tmp_path / "traffic.yaml"

    layout_p.write_text(
        yaml.safe_dump(
            {
                "railroad_name": "Southern Pacific",
                "stations": [
                    {
                        "name": "Guadalupe",
                        "order": 1,
                        "tracks": [{"name": "Team Track", "track_type": "team", "capacity_cars": 4}],
                    }
                ],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    roster_p.write_text(
        yaml.safe_dump(
            {"cars": [{"reporting_marks": "UTLX", "car_number": "7701", "aar_type": "TM", "home_road": "UTLX"}]},
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    traffic_p.write_text(
        yaml.safe_dump(
            {
                "waybills": [],
                "empty_cars": [
                    {
                        "reporting_marks": "UTLX",
                        "car_number": "7701",
                        "aar_type": "TM",
                        "home_road": "UTLX",
                        "home_junction": "Watsonville",
                        "destination_station": "Avon, CA",
                        "billing_station": "Guadalupe",
                    }
                ],
                "bad_orders": [],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    r_fix = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "validate", "--layout-dir", str(tmp_path), "--fix", "--strict"],
        capture_output=True,
        text=True,
    )
    assert r_fix.returncode == 0, r_fix.stdout + r_fix.stderr
    assert "Applied 1 automatic fix(es)" in r_fix.stdout
    assert "0 error(s), 0 warning(s)" in r_fix.stdout

    updated_traffic = yaml.safe_load(traffic_p.read_text(encoding="utf-8"))
    assert updated_traffic["empty_cars"] == []
    assert len(updated_traffic["waybills"]) == 1
    assert "DANGEROUS EMPTY" in updated_traffic["waybills"][0]["stamps"]


def test_validator_detects_and_trims_multi_deck_and_over_capacity():
    from opstools.validator import autofix_raw_data

    layout_data = {
        "railroad_name": "Alameda Lead",
        "stations": [
            {
                "name": "Alameda",
                "order": 1,
                "tracks": [{"name": "Team Track", "track_type": "team", "capacity_cars": 1}],
            }
        ],
    }
    roster_data = {
        "cars": [
            {"reporting_marks": "SP", "car_number": "94821", "aar_type": "XM", "home_road": "SP"},
            {"reporting_marks": "SP", "car_number": "94822", "aar_type": "XM", "home_road": "SP"},
        ]
    }
    traffic_data = {
        "waybills": [
            {
                "waybill_number": f"WB-{i}",
                "origin_station": "Eugene, OR",
                "shipper": "Lumber Co.",
                "destination_station": "Alameda",
                "destination_track": "Team Track",
                "consignee": "Bayview Lumber",
                "route": "SP",
                "commodity": "Lumber",
                "car_reporting_marks": "SP",
                "car_number": "94821",
                "car_aar_type": "XM",
            }
            for i in range(1, 5)
        ]
        + [
            {
                "waybill_number": "WB-99",
                "origin_station": "Eugene, OR",
                "shipper": "Lumber Co.",
                "destination_station": "Alameda",
                "destination_track": "Team Track",
                "consignee": "Bayview Lumber",
                "route": "SP",
                "commodity": "Plywood",
                "car_reporting_marks": "SP",
                "car_number": "94822",
                "car_aar_type": "XM",
            }
        ],
        "empty_cars": [
            {
                "reporting_marks": "SP",
                "car_number": "94821",
                "aar_type": "XM",
                "home_road": "SP",
                "home_junction": "Oakland",
                "destination_station": "Alameda",
                "destination_track": "Team Track",
                "billing_station": "Alameda",
            }
        ],
        "bad_orders": [],
    }

    report = validate_raw_data(layout_data, roster_data, traffic_data)
    codes = {i.fix_code for i in report.issues if i.fix_code}
    cats = {i.category for i in report.issues}
    assert "limit_to_4_per_car" in codes
    assert "capacity" in cats
    assert any("OVER_CAPACITY" in i.message or "capacity 1" in i.message for i in report.issues)
    assert any("exceeds total layout track capacity" in i.message for i in report.issues)

    capped = autofix_raw_data(layout_data, roster_data, traffic_data, fix_code="limit_to_4_per_car")
    assert len(capped.applied) == 1
    assert capped.applied[0].fix_code == "limit_to_4_per_car"
    # SP 94821 kept 3 loaded + 1 empty (= 4), SP 94822 kept 1 loaded -> 4 loaded + 1 empty total
    assert len(capped.traffic["waybills"]) == 4
    assert len(capped.traffic["empty_cars"]) == 1
    assert not any(i.fix_code == "limit_to_4_per_car" for i in capped.validation.issues)

    trimmed = autofix_raw_data(layout_data, roster_data, traffic_data, fix_code="trim_extra_decks")
    assert len(trimmed.applied) == 1
    assert trimmed.applied[0].fix_code == "trim_extra_decks"
    assert len(trimmed.traffic["waybills"]) == 2
    assert len(trimmed.traffic["empty_cars"]) == 0


def test_validator_waybill_sanity_checks_and_autofixes():
    from opstools.validator import autofix_raw_data
    from opstools.discovery import ALAMEDA_EXAMPLE_DIR, INIT_TEMPLATES_DIR

    # 1. Bundled examples should pass with zero waybill sanity warnings
    for ex_dir in (SAMPLE_DIR, ALAMEDA_EXAMPLE_DIR, INIT_TEMPLATES_DIR):
        rep = validate_files(ex_dir / "layout.yaml", ex_dir / "roster.yaml", ex_dir / "traffic.yaml")
        assert rep.is_valid

    layout_data = {
        "railroad_name": "Southern Pacific",
        "stations": [
            {
                "name": "Guadalupe",
                "order": 1,
                "tracks": [{"name": "Team Track", "track_type": "team", "capacity_cars": 10}],
            }
        ],
    }
    roster_data = {
        "cars": [
            {"reporting_marks": "GATX", "car_number": "28415", "aar_type": "TM", "home_road": "GATX"},
            {"reporting_marks": "SP", "car_number": "70100", "aar_type": "SM", "home_road": "SP"},
            {"reporting_marks": "PFE", "car_number": "41982", "aar_type": "RS", "home_road": "PFE"},
        ]
    }
    traffic_data = {
        "waybills": [
            {
                "waybill_number": "WB-TANK-BAD",
                "origin_station": "Eugene, OR",
                "shipper": "Booth-Kelly",
                "destination_station": "Guadalupe",
                "consignee": "Local Yard",
                "route": "SP",
                "commodity": "Lumber (Lumber, Shook)",
                "car_reporting_marks": "GATX",
                "car_number": "28415",
                "car_aar_type": "TM",
                "weight_lbs": 42000,
            },
            {
                "waybill_number": "SP-MT-9001",
                "origin_station": "Guadalupe",
                "shipper": "Local Agent",
                "destination_station": "Avon, CA",
                "consignee": "Refinery",
                "route": "SP",
                "commodity": "EMPTY TANK CAR (LAST CONTAINED LUMBER (LUMBER, SHOOK))",
                "car_reporting_marks": "GATX",
                "car_number": "28415",
                "car_aar_type": "TM",
                "weight_lbs": 0,
            },
            {
                "waybill_number": "WB-STOCK-BAD",
                "origin_station": "Guadalupe",
                "shipper": "Ranch",
                "destination_station": "Guadalupe",
                "consignee": "Ranch",
                "route": "SP",
                "commodity": "Lumber",
                "car_reporting_marks": "SP",
                "car_number": "70100",
                "car_aar_type": "SM",
                "weight_lbs": 0,
            },
            {
                "waybill_number": "WB-REEFER-BAD",
                "origin_station": "Denver, CO",
                "shipper": "Mine",
                "destination_station": "Guadalupe",
                "consignee": "Dealer",
                "route": "DRGW-SP",
                "commodity": "Coal",
                "car_reporting_marks": "PFE",
                "car_number": "41982",
                "car_aar_type": "RS",
                "weight_lbs": 50000,
            },
        ],
        "empty_cars": [],
        "bad_orders": [],
    }

    report = validate_raw_data(layout_data, roster_data, traffic_data)
    fix_codes = {i.fix_code for i in report.issues if i.fix_code}
    msgs = "\n".join(i.message for i in report.issues)
    assert "fix_waybill_commodity" in fix_codes
    assert "fix_empty_tank_lading" in fix_codes
    assert "add_dangerous_empty_stamp" in fix_codes
    assert "Stock-car mismatch" in msgs
    assert "Refrigerator car" in msgs
    assert "identical origin/destination" in msgs
    assert "non-positive lading weight" in msgs

    fixed = autofix_raw_data(layout_data, roster_data, traffic_data)
    applied_codes = {a.fix_code for a in fixed.applied}
    assert {"fix_waybill_commodity", "fix_empty_tank_lading", "add_dangerous_empty_stamp"} <= applied_codes
    assert fixed.traffic["waybills"][0]["commodity"] == "Fuel Oil"
    assert fixed.traffic["waybills"][1]["commodity"] == "EMPTY TANK CAR (LAST CONTAINED PETROLEUM PRODUCTS)"
    assert "DANGEROUS EMPTY" in fixed.traffic["waybills"][1]["stamps"]
