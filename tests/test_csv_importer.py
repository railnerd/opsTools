import subprocess
import sys

from opstools.discovery import SAMPLE_LAYOUT_DIR
from opstools.importers.csv_importer import import_roster_csv, import_waybills_csv


def test_import_roster_csv(tmp_path):
    csv_file = tmp_path / "my_roster.csv"
    csv_file.write_text(
        "Road,Number,Type,Length,Description,Color,Built\n"
        "SP,94821,XM,40',Steel Boxcar,Boxcar Red,BLT 4-48\n"
        "PFE,41982,RS,40 ft,Ice Reefer,Orange,BLT 5-37\n",
        encoding="utf-8",
    )
    cars = import_roster_csv(csv_file)
    assert len(cars) == 2
    assert cars[0].full_designation == "SP 94821"
    assert cars[0].length == 40
    assert cars[1].aar_type == "RS"


def test_import_waybills_csv(tmp_path):
    csv_file = tmp_path / "my_waybills.csv"
    csv_file.write_text(
        "Waybill No,Origin Road,From,Shipper,To,Consignee,Route,Commodity,AAR\n"
        "ATSF-201,SANTA FE,Moline IL,Deere Works,Santa Maria CA,Valley Impl,ATSF-SP,Tractors,FM\n",
        encoding="utf-8",
    )
    wbs = import_waybills_csv(csv_file)
    assert len(wbs) == 1
    assert wbs[0].waybill_number == "ATSF-201"
    assert wbs[0].car_aar_type == "FM"
    assert wbs[0].road_style["road_code"] == "022"


def test_cli_csv_roster_and_import(tmp_path):
    out_yaml = tmp_path / "roster.yaml"
    out_html = tmp_path / "cards.html"

    # 1. Convert sample_roster.csv to YAML
    roster_csv = str(SAMPLE_LAYOUT_DIR / "sample_roster.csv")
    res1 = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "import",
            "roster-csv",
            roster_csv,
            "--yaml-out",
            str(out_yaml),
        ],
        capture_output=True,
        text=True,
    )
    assert res1.returncode == 0
    assert out_yaml.exists()

    # 2. Render cards directly from sample_roster.csv
    res2 = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "cards",
            "label",
            "--roster",
            roster_csv,
            "--output",
            str(out_html),
        ],
        capture_output=True,
        text=True,
    )
    assert res2.returncode == 0
    assert out_html.exists()
    assert "SP 94821" in out_html.read_text(encoding="utf-8")
