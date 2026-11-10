import subprocess
import sys
from pathlib import Path


def test_cli_help():
    result = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Model Railroad Operations Tools" in result.stdout
    assert "cards" in result.stdout
    assert "waybills" in result.stdout
    assert "switchlist" in result.stdout


def test_cli_cards_render(tmp_path):
    out_file = tmp_path / "backers.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "cards",
            "backer",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "SP 94821" in content


def test_cli_switchlist_render(tmp_path):
    out_file = tmp_path / "switchlist.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 2603" in content


def test_cli_switchlist_all_packet(tmp_path):
    out_file = tmp_path / "switch_all.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "--all",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "SP Local 501" in content
    assert "SP Local 502" in content
    assert "Guadalupe Yard Switcher" in content


def test_cli_yardlist_render(tmp_path):
    out_file = tmp_path / "yardlist.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "yardlist",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 2605" in content
    assert "GUADALUPE YARD" in content
    assert "Rip Track" in content


def test_cli_float_manifest_render(tmp_path):
    out_file = tmp_path / "float_manifest.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "float-manifest",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 3201" in content
    assert "CAR FLOAT TRANSFER MANIFEST" in content
    assert "China Basin Float Slip" in content
    assert "IDLER CAR REQUIRED" in content

    # Test --all for multi-page packet
    out_all = tmp_path / "float_packet.html"
    res_all = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "float-manifest",
            "--all",
            "--output",
            str(out_all),
        ],
        capture_output=True,
        text=True,
    )
    assert res_all.returncode == 0
    assert out_all.exists()
    content_all = out_all.read_text(encoding="utf-8")
    assert "F-101" in content_all
    assert "F-102" in content_all


def test_cli_mole_sheet_render(tmp_path):
    out_file = tmp_path / "mole_sheet.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "active-staging",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 2610" in content
    assert "STAGING LINEUP" in content
    assert "Active Staging Session Turnover Checklist" in content
    assert "The Mole" in content

    # Test alias 'staging'
    out_alias = tmp_path / "staging_alias.html"
    res_alias = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "staging",
            "--output",
            str(out_alias),
        ],
        capture_output=True,
        text=True,
    )
    assert res_alias.returncode == 0
    assert out_alias.exists()
