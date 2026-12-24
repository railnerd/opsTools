import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from opstools.cli import build_parser
from opstools.discovery import SAMPLE_LAYOUT_DIR
from opstools.engine.ops_engine import OpsEngine
from opstools.discovery import load_layout_file, load_roster_file, load_traffic_bundle
from opstools.renderers import pdf_renderer
from opstools.renderers.card_renderer import render_prototype_waybills
from opstools.renderers.pdf_renderer import (
    PDFBackendError,
    detect_pdf_engine,
    export_html_batch_to_pdfs,
    find_chrome_binary,
    render_html_to_pdf,
)
from opstools.renderers.switch_list_renderer import render_switch_list


def _has_live_pdf_engine() -> bool:
    try:
        detect_pdf_engine("auto")
        return True
    except PDFBackendError:
        return False


def test_find_chrome_binary_env_override(tmp_path, monkeypatch):
    fake_chrome = tmp_path / "fake-chrome"
    fake_chrome.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    fake_chrome.chmod(0o755)
    monkeypatch.setenv("OPSTOOLS_CHROME_BIN", str(fake_chrome))
    assert find_chrome_binary() == str(fake_chrome)


def test_find_chrome_binary_none_when_missing(monkeypatch):
    monkeypatch.delenv("OPSTOOLS_CHROME_BIN", raising=False)
    monkeypatch.delenv("CHROME_BIN", raising=False)
    with patch("opstools.renderers.pdf_renderer.shutil.which", return_value=None), patch(
        "opstools.renderers.pdf_renderer._is_executable_file", return_value=None
    ):
        assert find_chrome_binary() is None


def test_detect_pdf_engine_priority_and_errors():
    with patch("opstools.renderers.pdf_renderer.find_chrome_binary", return_value="/usr/bin/chrome"):
        assert detect_pdf_engine("auto") == "chrome"
        assert detect_pdf_engine("chrome") == "chrome"

    with patch("opstools.renderers.pdf_renderer.find_chrome_binary", return_value=None), patch(
        "opstools.renderers.pdf_renderer._is_module_available",
        side_effect=lambda name: name == "playwright",
    ):
        assert detect_pdf_engine("auto") == "playwright"
        assert detect_pdf_engine("playwright") == "playwright"
        with pytest.raises(PDFBackendError):
            detect_pdf_engine("weasyprint")

    with patch("opstools.renderers.pdf_renderer.find_chrome_binary", return_value=None), patch(
        "opstools.renderers.pdf_renderer._is_module_available",
        side_effect=lambda name: name == "weasyprint",
    ):
        assert detect_pdf_engine("auto") == "weasyprint"
        assert detect_pdf_engine("weasyprint") == "weasyprint"
        with pytest.raises(PDFBackendError):
            detect_pdf_engine("playwright")

    with patch("opstools.renderers.pdf_renderer.find_chrome_binary", return_value=None), patch(
        "opstools.renderers.pdf_renderer._is_module_available", return_value=False
    ):
        with pytest.raises(PDFBackendError, match="No headless PDF engine found"):
            detect_pdf_engine("auto")

    with pytest.raises(ValueError, match="Unsupported PDF engine"):
        detect_pdf_engine("ghostscript")


def test_render_html_to_pdf_chrome_mock(tmp_path):
    out_pdf = tmp_path / "nested" / "test.pdf"

    def fake_run(cmd, capture_output, text, timeout, check):
        pdf_arg = [a for a in cmd if a.startswith("--print-to-pdf=")][0]
        target = Path(pdf_arg.split("=", 1)[1])
        target.write_bytes(b"%PDF-1.4\n%fake\n")
        return MagicMock(returncode=0, stderr="")

    with patch("opstools.renderers.pdf_renderer.find_chrome_binary", return_value="/usr/bin/chrome"), patch(
        "opstools.renderers.pdf_renderer.subprocess.run", side_effect=fake_run
    ) as mock_run:
        res = render_html_to_pdf("<html><body>Hello</body></html>", out_pdf, engine="chrome")
        assert res == out_pdf
        assert out_pdf.exists()
        assert out_pdf.read_bytes().startswith(b"%PDF-")
        mock_run.assert_called_once()


def test_render_html_to_pdf_chrome_failure_raises(tmp_path):
    out_pdf = tmp_path / "fail.pdf"
    with patch("opstools.renderers.pdf_renderer.find_chrome_binary", return_value="/usr/bin/chrome"), patch(
        "opstools.renderers.pdf_renderer.subprocess.run",
        return_value=MagicMock(returncode=1, stderr="boom"),
    ):
        with pytest.raises(PDFBackendError, match="Headless Chrome failed"):
            render_html_to_pdf("<html></html>", out_pdf, engine="chrome")


def test_render_html_to_pdf_playwright_mock(tmp_path):
    out_pdf = tmp_path / "pw.pdf"

    class FakePage:
        def goto(self, uri, wait_until, timeout):
            assert uri.startswith("file://")

        def pdf(self, path, prefer_css_page_size, print_background):
            assert prefer_css_page_size is True
            assert print_background is True
            Path(path).write_bytes(b"%PDF-1.4\n%pw\n")

        def close(self):
            pass

    class FakeBrowser:
        def new_page(self):
            return FakePage()

        def close(self):
            pass

    class FakePlaywrightCtx:
        def __enter__(self):
            return types.SimpleNamespace(
                chromium=types.SimpleNamespace(launch=lambda headless=True: FakeBrowser())
            )

        def __exit__(self, exc_type, exc, tb):
            return False

    fake_pw_mod = types.ModuleType("playwright")
    fake_sync_mod = types.ModuleType("playwright.sync_api")
    fake_sync_mod.sync_playwright = lambda: FakePlaywrightCtx()

    with patch.dict(sys.modules, {"playwright": fake_pw_mod, "playwright.sync_api": fake_sync_mod}), patch(
        "opstools.renderers.pdf_renderer._is_module_available",
        side_effect=lambda name: name == "playwright",
    ):
        res = render_html_to_pdf("<html><body>PW</body></html>", out_pdf, engine="playwright")
        assert res == out_pdf
        assert out_pdf.read_bytes().startswith(b"%PDF-")

        batch_out = export_html_batch_to_pdfs(
            [("<html>1</html>", tmp_path / "b1.pdf"), ("<html>2</html>", tmp_path / "b2.pdf")],
            engine="playwright",
        )
        assert len(batch_out) == 2
        assert all(p.read_bytes().startswith(b"%PDF-") for p in batch_out)


def test_render_html_to_pdf_weasyprint_mock(tmp_path):
    out_pdf = tmp_path / "wp.pdf"

    class FakeWPHTML:
        def __init__(self, filename):
            self.filename = filename

        def write_pdf(self, target):
            Path(target).write_bytes(b"%PDF-1.4\n%wp\n")

    fake_wp = types.ModuleType("weasyprint")
    fake_wp.HTML = FakeWPHTML

    with patch.dict(sys.modules, {"weasyprint": fake_wp}), patch(
        "opstools.renderers.pdf_renderer._is_module_available",
        side_effect=lambda name: name == "weasyprint",
    ):
        res = render_html_to_pdf("<html><body>WP</body></html>", out_pdf, engine="weasyprint")
        assert res == out_pdf
        assert out_pdf.read_bytes().startswith(b"%PDF-")


def _fake_render_html_to_pdf(html: str, output_path: Path, engine: str = "auto", timeout: int = 60) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(b"%PDF-1.4\n%mock\n" + html[:40].encode("utf-8", errors="ignore"))
    return output_path


def test_cli_pdf_flags_and_extension_detection(tmp_path):
    parser = build_parser()
    with patch("opstools.cli.render_html_to_pdf", side_effect=_fake_render_html_to_pdf) as mock_pdf:
        # 1. --pdf flag with default filename
        args = parser.parse_args(
            ["switchlist", "--layout-dir", str(SAMPLE_LAYOUT_DIR), "--all", "--out-dir", str(tmp_path), "--pdf"]
        )
        args.func(args)
        assert (tmp_path / "switch_list.pdf").exists()
        assert not (tmp_path / "switch_list.html").exists()

        # 2. -o foo.pdf triggers PDF automatically without --pdf
        args = parser.parse_args(
            ["inventory", "--layout-dir", str(SAMPLE_LAYOUT_DIR), "-o", str(tmp_path / "custom_audit.pdf")]
        )
        args.func(args)
        assert (tmp_path / "custom_audit.pdf").exists()

        # 3. --separate-perishable --pdf produces _standard.pdf and _perishable.pdf
        args = parser.parse_args(
            [
                "waybills",
                "--layout-dir",
                str(SAMPLE_LAYOUT_DIR),
                "--separate-perishable",
                "--out-dir",
                str(tmp_path),
                "--pdf",
            ]
        )
        args.func(args)
        assert (tmp_path / "prototype_waybills_standard.pdf").exists()
        assert (tmp_path / "prototype_waybills_perishable.pdf").exists()
        assert not (tmp_path / "prototype_waybills_standard.html").exists()

        # 4. empty-bills & cards label --pdf
        args = parser.parse_args(
            ["empty-bills", "--layout-dir", str(SAMPLE_LAYOUT_DIR), "--out-dir", str(tmp_path), "--pdf"]
        )
        args.func(args)
        assert (tmp_path / "empty_car_bills.pdf").exists()

        args = parser.parse_args(
            ["cards", "label", "--layout-dir", str(SAMPLE_LAYOUT_DIR), "--out-dir", str(tmp_path), "--pdf"]
        )
        args.func(args)
        assert (tmp_path / "sleeve_labels.pdf").exists()

        assert mock_pdf.call_count >= 5


def test_cli_packet_html_and_pdf_modes(tmp_path):
    parser = build_parser()

    # HTML mode
    html_dir = tmp_path / "html_pkt"
    args_html = parser.parse_args(
        ["packet", "--layout-dir", str(SAMPLE_LAYOUT_DIR), "--section", "ops", "-d", str(html_dir), "--html"]
    )
    args_html.func(args_html)
    assert (html_dir / "01_switch_lists.html").exists()
    assert (html_dir / "03_inventory_audit.html").exists()
    assert (html_dir / "04_pairs_list.html").exists()

    # PDF mode (mocked batch exporter)
    pdf_dir = tmp_path / "pdf_pkt"

    def fake_batch(items, engine="auto", timeout=60):
        return [_fake_render_html_to_pdf(h, p, engine=engine, timeout=timeout) for h, p in items]

    with patch("opstools.cli.export_html_batch_to_pdfs", side_effect=fake_batch):
        args_pdf = parser.parse_args(
            ["packet", "--layout-dir", str(SAMPLE_LAYOUT_DIR), "--section", "all", "-d", str(pdf_dir)]
        )
        args_pdf.func(args_pdf)
        assert (pdf_dir / "01_switch_lists.pdf").exists()
        assert (pdf_dir / "07_waybills_standard.pdf").exists()
        assert (pdf_dir / "13_employee_timetable.pdf").exists()
        assert not (pdf_dir / "15_layout_topology.pdf").exists()


@pytest.mark.skipif(not _has_live_pdf_engine(), reason="No live headless PDF engine installed")
def test_live_headless_pdf_rendering(tmp_path):
    layout = load_layout_file(SAMPLE_LAYOUT_DIR / "layout.yaml")
    cars = load_roster_file(SAMPLE_LAYOUT_DIR / "roster.yaml")
    traffic = load_traffic_bundle(SAMPLE_LAYOUT_DIR / "traffic.yaml")
    engine = OpsEngine(
        layout=layout,
        cars=cars,
        waybills=traffic["waybills"],
        empty_cars=traffic["empty_cars"],
        bad_orders=traffic["bad_orders"],
    )

    sw_html = render_switch_list(engine.generate_all_switch_lists())
    sw_pdf = render_html_to_pdf(sw_html, tmp_path / "live_switch_list.pdf")
    assert sw_pdf.exists()
    assert sw_pdf.read_bytes().startswith(b"%PDF-")
    assert sw_pdf.stat().st_size > 1000

    wb_html = render_prototype_waybills(traffic["waybills"][:9])
    wb_pdf = render_html_to_pdf(wb_html, tmp_path / "live_waybills.pdf")
    assert wb_pdf.exists()
    assert wb_pdf.read_bytes().startswith(b"%PDF-")
    assert wb_pdf.stat().st_size > 1000

    parser = build_parser()
    args = parser.parse_args(
        ["switchlist", "--layout-dir", str(SAMPLE_LAYOUT_DIR), "--all", "--out-dir", str(tmp_path), "--pdf"]
    )
    args.func(args)
    cli_pdf = tmp_path / "switch_list.pdf"
    assert cli_pdf.exists()
    assert cli_pdf.read_bytes().startswith(b"%PDF-")
    assert cli_pdf.stat().st_size > 1000


def test_export_html_batch_chrome_parallel_preserves_order(tmp_path):
    from opstools.renderers import pdf_renderer

    items = [(f"<html>{i}</html>", tmp_path / f"doc_{i}.pdf") for i in range(6)]

    def fake_render(html, pdf_path, engine="auto", timeout=60):
        pdf_path.write_bytes(b"%PDF-1.4\n" + html.encode("utf-8"))
        return pdf_path

    with (
        patch("opstools.renderers.pdf_renderer.detect_pdf_engine", return_value="chrome"),
        patch("opstools.renderers.pdf_renderer.render_html_to_pdf", side_effect=fake_render) as mock_render,
    ):
        written = pdf_renderer.export_html_batch_to_pdfs(items, engine="chrome", max_workers=3)

    assert mock_render.call_count == 6
    assert written == [p for _, p in items]
    for i, p in enumerate(written):
        assert p.read_bytes() == f"%PDF-1.4\n<html>{i}</html>".encode("utf-8")
