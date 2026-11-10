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
