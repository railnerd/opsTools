import json
import threading
import urllib.request

import yaml

from opstools.cli import build_parser
from opstools.discovery import load_layout_file, resolve_trains_file
from opstools.validator import validate_files
from opstools.web import server


def test_init_creates_separate_trains_yaml(tmp_path):
    parser = build_parser()

    clean_dir = tmp_path / "clean_ws"
    args_clean = parser.parse_args(["init", str(clean_dir)])
    args_clean.func(args_clean)
    assert (clean_dir / "layout.yaml").exists()
    assert (clean_dir / "trains.yaml").exists()
    assert (clean_dir / "roster.yaml").exists()
    assert (clean_dir / "traffic.yaml").exists()

    layout_raw = yaml.safe_load((clean_dir / "layout.yaml").read_text(encoding="utf-8"))
    trains_raw = yaml.safe_load((clean_dir / "trains.yaml").read_text(encoding="utf-8"))
    assert "trains" not in layout_raw
    assert len(trains_raw["trains"]) >= 1

    sample_dir = tmp_path / "sample_ws"
    args_sample = parser.parse_args(["init", "--sample", str(sample_dir)])
    args_sample.func(args_sample)
    assert (sample_dir / "layout.yaml").exists()
    assert (sample_dir / "trains.yaml").exists()
    sample_layout_raw = yaml.safe_load((sample_dir / "layout.yaml").read_text(encoding="utf-8"))
    sample_trains_raw = yaml.safe_load((sample_dir / "trains.yaml").read_text(encoding="utf-8"))
    assert "trains" not in sample_layout_raw
    assert len(sample_trains_raw["trains"]) >= 2


def test_load_layout_file_trains_yaml_override_and_legacy_fallback(tmp_path):
    # 1. Separate trains.yaml alongside layout.yaml
    ws = tmp_path / "ws"
    ws.mkdir()
    layout_path = ws / "layout.yaml"
    layout_path.write_text(
        "railroad_name: Split RR\nstations:\n  - name: Alpha\n    tracks: []\n",
        encoding="utf-8",
    )
    trains_path = ws / "trains.yaml"
    trains_path.write_text(
        "trains:\n  - name: Job 1\n    stations: [Alpha]\n",
        encoding="utf-8",
    )
    loaded = load_layout_file(layout_path)
    assert len(loaded.trains) == 1
    assert loaded.trains[0].name == "Job 1"

    # 2. Explicit alternate trains file override
    alt_trains = ws / "trains_club.yaml"
    alt_trains.write_text(
        "trains:\n  - name: Club Train A\n    stations: [Alpha]\n  - name: Club Train B\n    stations: [Alpha]\n",
        encoding="utf-8",
    )
    loaded_alt = load_layout_file(layout_path, trains_file=alt_trains)
    assert [t.name for t in loaded_alt.trains] == ["Club Train A", "Club Train B"]

    # 3. Legacy fallback: inline trains inside layout.yaml when no trains.yaml exists
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    legacy_layout = legacy / "layout.yaml"
    legacy_layout.write_text(
        "railroad_name: Legacy RR\nstations:\n  - name: Beta\n    tracks: []\ntrains:\n  - name: Legacy Job\n    stations: [Beta]\n",
        encoding="utf-8",
    )
    assert resolve_trains_file(legacy_layout) is None
    loaded_legacy = load_layout_file(legacy_layout)
    assert [t.name for t in loaded_legacy.trains] == ["Legacy Job"]


def test_validate_files_checks_separate_trains_yaml(tmp_path):
    ws = tmp_path / "val_ws"
    ws.mkdir()
    l_path = ws / "layout.yaml"
    tr_path = ws / "trains.yaml"
    r_path = ws / "roster.yaml"
    t_path = ws / "traffic.yaml"

    l_path.write_text("railroad_name: Test\nstations:\n  - name: Yard\n    tracks: []\n", encoding="utf-8")
    r_path.write_text("cars: []\n", encoding="utf-8")
    t_path.write_text("waybills: []\nempty_cars: []\nbad_orders: []\n", encoding="utf-8")
    tr_path.write_text("trains:\n  - name: Bad Train\n    stations: [MissingStation]\n", encoding="utf-8")

    report = validate_files(l_path, r_path, t_path)
    assert any("MissingStation" in issue.message for issue in report.issues)

    # Syntax error in trains.yaml reports file='trains'
    tr_path.write_text("trains:\n\t- name: TabError\n", encoding="utf-8")
    bad_report = validate_files(l_path, r_path, t_path)
    assert not bad_report.is_valid
    assert any(issue.file == "trains" for issue in bad_report.issues)


def test_web_editor_saves_and_exports_separate_trains_yaml(tmp_path):
    ws = tmp_path / "web_ws"
    parser = build_parser()
    args = parser.parse_args(["init", str(ws)])
    args.func(args)

    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": str(ws), "layout": None, "trains": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                with urllib.request.urlopen(f"{base_url}/export/trains.yaml") as resp:
                    exported = yaml.safe_load(resp.read().decode("utf-8"))
                    assert "trains" in exported
                    assert len(exported["trains"]) >= 1

                layout_obj = load_layout_file(ws / "layout.yaml")
                payload = {
                    "layout": {
                        **layout_obj.model_dump(exclude_none=True, mode="json"),
                        "trains": [{"name": "Updated Turn", "stations": ["Valley Yard"]}],
                    },
                    "cars": [],
                    "waybills": [],
                    "empty_cars": [],
                    "bad_orders": [],
                }
                req = urllib.request.Request(
                    f"{base_url}/api/editor/save",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                    assert res["ok"] is True
                    assert "trains" in res["saved_paths"]

                saved_layout = yaml.safe_load((ws / "layout.yaml").read_text(encoding="utf-8"))
                saved_trains = yaml.safe_load((ws / "trains.yaml").read_text(encoding="utf-8"))
                assert "trains" not in saved_layout
                assert [t["name"] for t in saved_trains["trains"]] == ["Updated Turn"]
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()
