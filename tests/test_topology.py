import pytest
import threading
import socketserver
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from opstools.models.layout import Layout
from opstools.discovery import SAMPLE_LAYOUT_DIR
from opstools.renderers.topology_renderer import (
    compute_topology_stats,
    generate_topology_mermaid,
    generate_topology_svg,
    render_layout_topology,
)
from opstools.web import server
from opstools.cli import build_parser
import yaml


@pytest.fixture
def sample_layout() -> Layout:
    with open(SAMPLE_LAYOUT_DIR / "sample_layout.yaml", "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return Layout(**data)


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


def test_compute_topology_stats(sample_layout: Layout):
    stats = compute_topology_stats(sample_layout)
    assert stats["station_count"] == 3
    assert stats["total_tracks"] > 10
    assert stats["total_capacity"] > 50
    assert stats["staging_capacity"] == 36  # 3 staging tracks * 12 cars
    assert len(stats["staging_tracks"]) == 3
    assert len(stats["float_tracks"]) == 1
    assert stats["float_capacity"] == 12
    assert "ATSF" in stats["foreign_railroads"]
    assert "SP" in stats["foreign_railroads"]
    assert stats["route_miles"] == pytest.approx(23.7, 0.1)


def test_generate_topology_mermaid(sample_layout: Layout):
    mmd = generate_topology_mermaid(sample_layout)
    assert mmd.startswith("graph LR")
    # Staging mole callout with slanted brackets and mole icon
    assert 'STAGING: West Staging Track 1 (Mole)' in mmd
    assert '[/' in mmd and '/]' in mmd
    assert '🦔' in mmd
    # Car float callout with double brackets and ship icon
    assert 'CAR FLOAT: China Basin Float Slip' in mmd
    assert '[[' in mmd and ']]' in mmd
    assert '🚢' in mmd
    assert '⚠️Idler' in mmd
    # Interchange stadium shape
    assert 'INTERCHANGE: Interchange Track' in mmd
    assert '(["' in mmd
    # Mainline station connections
    assert "STN_0_MAIN ===== STN_1_MAIN" in mmd
    assert "STN_1_MAIN ===== STN_2_MAIN" in mmd


def test_generate_topology_svg(sample_layout: Layout):
    svg = generate_topology_svg(sample_layout)
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    assert 'viewBox="0 0' in svg

    # Strict XML Parsing Validation (Guarantees zero 'Entity not defined' errors)
    tree = ET.fromstring(svg)
    assert tree.tag.endswith("svg")

    # Verify no undefined HTML entities like &bull;
    assert "&bull;" not in svg

    # Station labels
    assert "Guadalupe" in svg
    assert "Santa Maria" in svg
    assert "Surf" in svg
    # Active staging callouts and outer portal connections
    assert "🦔 STAGING:" in svg
    assert "WEST PORTAL" in svg
    assert "EAST PORTAL" in svg
    assert "OFF-LAYOUT STAGING (WEST)" in svg
    assert "OFF-LAYOUT STAGING (EAST)" in svg
    assert 'stroke-dasharray="5,3"' in svg
    # Car float slip callout with idler flatcar warning
    assert "🚢 CAR FLOAT:" in svg
    assert "Idler flatcar reach required" in svg
    # Legend
    assert "Main Track" in svg
    assert "Passing Siding" in svg
    assert "Staging Mole" in svg
    assert "Car Float" in svg

    # Test with special characters (ampersands, quotes) in names
    sample_layout.railroad_name = "Atchison, Topeka & Santa Fe Railway"
    sample_layout.stations[0].name = "Point Conception & Gaviota"
    svg_special = generate_topology_svg(sample_layout)
    tree_special = ET.fromstring(svg_special)
    assert tree_special.tag.endswith("svg")


def test_render_layout_topology_formats(sample_layout: Layout):
    # HTML format
    html = render_layout_topology(sample_layout, format="html")
    assert "<!DOCTYPE html>" in html
    assert "Schematic Track Chart &amp; Layout Topology" in html or "Schematic Track Chart & Layout Topology" in html
    assert "The Mole" in html
    assert "China Basin Float Slip" in html
    assert "<svg" in html
    assert "graph LR" in html

    # SVG format
    svg = render_layout_topology(sample_layout, format="svg")
    assert svg.startswith("<svg")

    # Mermaid format
    mmd = render_layout_topology(sample_layout, format="mermaid")
    assert mmd.startswith("graph LR")


def test_cli_topology_command(tmp_path: Path):
    out_dir = tmp_path / "out"
    parser = build_parser()

    # Test default HTML export
    args = parser.parse_args(["topology", "--out-dir", str(out_dir)])
    args.func(args)
    html_file = out_dir / "layout_topology.html"
    assert html_file.exists()
    assert "<!DOCTYPE html>" in html_file.read_text(encoding="utf-8")

    # Test SVG export
    args_svg = parser.parse_args(["schematic", "--out-dir", str(out_dir), "--format", "svg"])
    args_svg.func(args_svg)
    svg_file = out_dir / "layout_topology.svg"
    assert svg_file.exists()
    assert "<svg" in svg_file.read_text(encoding="utf-8")

    # Test Mermaid export
    args_mmd = parser.parse_args(["track-chart", "--out-dir", str(out_dir), "--format", "mermaid"])
    args_mmd.func(args_mmd)
    mmd_file = out_dir / "layout_topology.mmd"
    assert mmd_file.exists()
    assert "graph LR" in mmd_file.read_text(encoding="utf-8")


def test_web_topology_routes(base_url):
    # GET /topology (HTML)
    with urllib.request.urlopen(base_url + "/topology") as resp:
        assert resp.status == 200
        assert "text/html" in resp.headers.get("Content-Type", "")
        content = resp.read().decode("utf-8")
        assert "Schematic Track Chart &amp; Layout Topology" in content

    # GET /topology?format=svg
    with urllib.request.urlopen(base_url + "/topology?format=svg") as resp:
        assert resp.status == 200
        assert "image/svg+xml" in resp.headers.get("Content-Type", "")
        svg_content = resp.read().decode("utf-8")
        assert svg_content.startswith("<svg")

    # GET /schematic?format=mermaid
    with urllib.request.urlopen(base_url + "/schematic?format=mermaid") as resp:
        assert resp.status == 200
        assert "text/plain" in resp.headers.get("Content-Type", "")
        mmd_content = resp.read().decode("utf-8")
        assert mmd_content.startswith("graph LR")

    # GET /print/topology alias
    with urllib.request.urlopen(base_url + "/print/topology") as resp:
        assert resp.status == 200
        assert "text/html" in resp.headers.get("Content-Type", "")
