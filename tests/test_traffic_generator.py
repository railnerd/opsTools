import json
import urllib.request
from pathlib import Path
from unittest.mock import patch

import pytest

from opstools.cli import build_parser
from opstools.discovery import SAMPLE_LAYOUT_DIR, load_layout_file, load_roster_file, load_traffic_bundle
from opstools.engine.traffic_generator import (
    generate_bridge_traffic,
    generate_local_traffic,
    merge_traffic_bundles,
)
from opstools.importers.opsig import OpSigIndustry
from opstools.models.layout import Layout, Station, Track, TrackType
from opstools.models.roster import Car
from opstools.models.waybill import EmptyCarRecord, WaybillRecord
from opstools.web import server


def _sample_local_layout() -> Layout:
    return Layout(
        railroad_name="Southern Pacific",
        stations=[
            Station(
                name="Guadalupe",
                tracks=[
                    Track(
                        name="Guadalupe Box Factory",
                        track_type=TrackType.INDUSTRY,
                        commodities_shipped=["Wooden Crates"],
                    ),
                    Track(
                        name="Guadalupe Team Track",
                        track_type=TrackType.TEAM,
                        commodities_received=["Lumber"],
                    ),
                ],
            ),
            Station(
                name="Santa Maria",
                tracks=[
                    Track(
                        name="Santa Maria Packing Shed",
                        track_type=TrackType.INDUSTRY,
                        commodities_received=["Wooden Crates", "Ice"],
                    ),
                ],
            ),
        ],
    )


def test_generate_local_traffic_matches_commodities_and_uses_home_road():
    layout = _sample_local_layout()
    cars = [
        Car(reporting_marks="SP", car_number="94821", aar_type="XM", length=40),
        Car(reporting_marks="PFE", car_number="44102", aar_type="RS", length=40),
    ]
    bundle = generate_local_traffic(layout, cars=cars, count=4, seed=7)
    wbs = bundle["waybills"]
    assert len(wbs) == 4
    for wb in wbs:
        assert wb.waybill_number.startswith("L-")
        assert wb.route == "SP"
        assert wb.origin_station in ("Guadalupe", "Santa Maria")
        assert wb.destination_station in ("Guadalupe", "Santa Maria")
        assert wb.shipper != wb.consignee
        assert wb.commodity == "Wooden Crates"
        assert wb.consignee == "Santa Maria Packing Shed"


def test_generate_bridge_traffic_with_and_without_opsig():
    layout = _sample_local_layout()
    cars = [Car(reporting_marks="UP", car_number="18022", aar_type="XM", length=40)]

    # Fallback without OpSIG records
    fallback = generate_bridge_traffic(layout, opsig_records=None, cars=cars, count=3, seed=11)
    assert len(fallback["waybills"]) == 3
    for wb in fallback["waybills"]:
        assert wb.waybill_number.startswith("B-")
        assert "SP" in wb.route

    # With OpSIG records
    records = [
        OpSigIndustry(
            era="1955",
            industry_name="Oregon Lumber Mill",
            city="Klamath Falls",
            state="OR",
            railroad="GN",
            direction="S",
            commodity="Lumber",
        ),
        OpSigIndustry(
            era="1955",
            industry_name="Southwest Lumber Yard",
            city="Phoenix",
            state="AZ",
            railroad="ATSF",
            direction="R",
            commodity="Lumber",
        ),
    ]
    opsig_bridge = generate_bridge_traffic(layout, opsig_records=records, cars=cars, count=2, seed=5)
    assert len(opsig_bridge["waybills"]) == 2
    for wb in opsig_bridge["waybills"]:
        assert wb.shipper == "Oregon Lumber Mill"
        assert wb.consignee == "Southwest Lumber Yard"
        assert wb.route == "GN-SP-ATSF"


def test_merge_traffic_bundles_concatenates_and_deduplicates_numbers():
    b1 = {
        "waybills": [
            WaybillRecord(
                waybill_number="WB-100",
                origin_station="A",
                shipper="S1",
                destination_station="B",
                consignee="C1",
                route="SP",
                commodity="Lumber",
            )
        ],
        "empty_cars": [
            EmptyCarRecord(
                reporting_marks="SP",
                car_number="1001",
                aar_type="XM",
                home_road="SP",
                home_junction="LA",
                destination_station="Guadalupe",
                billing_station="Santa Maria",
            )
        ],
    }
    b2 = {
        "waybills": [
            WaybillRecord(
                waybill_number="WB-100",
                origin_station="C",
                shipper="S2",
                destination_station="D",
                consignee="C2",
                route="SP-UP",
                commodity="Grain",
            )
        ],
        "empty_cars": [],
    }
    merged = merge_traffic_bundles(b1, b2)
    assert len(merged["waybills"]) == 2
    assert merged["waybills"][0].waybill_number == "WB-100"
    assert merged["waybills"][1].waybill_number == "WB-100-2"
    assert len(merged["empty_cars"]) == 1


def test_cli_traffic_local_bridge_merge_build_and_append(tmp_path):
    parser = build_parser()

    local_yaml = tmp_path / "local.yaml"
    args_local = parser.parse_args(
        [
            "traffic",
            "local",
            "--layout-dir",
            str(SAMPLE_LAYOUT_DIR),
            "--count",
            "3",
            "--seed",
            "1",
            "--yaml-out",
            str(local_yaml),
        ]
    )
    args_local.func(args_local)
    assert local_yaml.exists()
    assert len(load_traffic_bundle(local_yaml)["waybills"]) == 3

    bridge_yaml = tmp_path / "bridge.yaml"
    args_bridge = parser.parse_args(
        [
            "traffic",
            "bridge",
            "--layout-dir",
            str(SAMPLE_LAYOUT_DIR),
            "--count",
            "2",
            "--seed",
            "2",
            "--yaml-out",
            str(bridge_yaml),
        ]
    )
    args_bridge.func(args_bridge)
    assert bridge_yaml.exists()
    assert len(load_traffic_bundle(bridge_yaml)["waybills"]) == 2

    merged_yaml = tmp_path / "merged.yaml"
    args_merge = parser.parse_args(
        ["traffic", "merge", str(local_yaml), str(bridge_yaml), "-o", str(merged_yaml)]
    )
    args_merge.func(args_merge)
    assert len(load_traffic_bundle(merged_yaml)["waybills"]) == 5

    # opsig generate-waybills --append concatenates onto merged_yaml
    args_append = parser.parse_args(
        [
            "opsig",
            "generate-waybills",
            "--layout-dir",
            str(SAMPLE_LAYOUT_DIR),
            "--count",
            "4",
            "--no-empty",
            "--yaml-out",
            str(merged_yaml),
            "--append",
            "-o",
            str(tmp_path / "opsig.html"),
        ]
    )
    args_append.func(args_append)
    assert len(load_traffic_bundle(merged_yaml)["waybills"]) == 9

    # ops traffic build combines opsig + local + bridge in one shot
    built_yaml = tmp_path / "built_traffic.yaml"
    args_build = parser.parse_args(
        [
            "traffic",
            "build",
            "--layout-dir",
            str(SAMPLE_LAYOUT_DIR),
            "--opsig",
            "4",
            "--local",
            "2",
            "--bridge",
            "3",
            "--no-empty",
            "--seed",
            "9",
            "-o",
            str(built_yaml),
        ]
    )
    args_build.func(args_build)
    built = load_traffic_bundle(built_yaml)
    assert len(built["waybills"]) == 9


def test_web_opsig_status_fetch_and_generate_traffic(tmp_path):
    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": str(SAMPLE_LAYOUT_DIR), "layout": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            import threading

            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                with patch("opstools.web.server.resolve_cache_dir", return_value=tmp_path):
                    with urllib.request.urlopen(f"{base_url}/api/opsig/status") as resp:
                        status_data = json.loads(resp.read().decode("utf-8"))
                        assert status_data["ok"] is True
                        assert status_data["using_sample_fallback"] is True

                    def fake_fetch(region="wst", cache_dir=None, force=False):
                        out_file = Path(cache_dir) / f"OpSig{region.upper()}.txt"
                        out_file.write_text(
                            "1955\tCascade Lumber\tBend\tOR\tGN\tS\tLumber\t24\t\tTest\n",
                            encoding="utf-8",
                        )
                        return out_file

                    with patch("opstools.web.server.fetch_opsig_region", side_effect=fake_fetch):
                        req = urllib.request.Request(
                            f"{base_url}/api/opsig/fetch",
                            data=json.dumps({"region": "wst"}).encode("utf-8"),
                            headers={"Content-Type": "application/json"},
                            method="POST",
                        )
                        with urllib.request.urlopen(req) as resp:
                            fetch_data = json.loads(resp.read().decode("utf-8"))
                            assert fetch_data["ok"] is True
                            assert fetch_data["using_sample_fallback"] is False
                            assert fetch_data["total_cached_records"] == 1
                            assert fetch_data["fetched"] == ["wst"]

                # Combined generator endpoint
                gen_req = urllib.request.Request(
                    f"{base_url}/api/editor/generate-traffic",
                    data=json.dumps(
                        {
                            "opsig_mode": "count",
                            "opsig_count": 3,
                            "local_count": 2,
                            "bridge_count": 2,
                            "include_empty": False,
                            "seed": 42,
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(gen_req) as resp:
                    gen_data = json.loads(resp.read().decode("utf-8"))
                    assert gen_data["ok"] is True
                    assert gen_data["counts"]["opsig"] == 3
                    assert gen_data["counts"]["local"] == 2
                    assert gen_data["counts"]["bridge"] == 2
                    assert len(gen_data["waybills"]) == 7
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()
