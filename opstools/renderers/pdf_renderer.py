"""Headless HTML-to-PDF rendering for opsTools.

Supports:
1. System Chrome / Chromium / Edge / Brave via ``--headless --print-to-pdf`` (zero extra deps)
2. Playwright Chromium (optional ``pip install 'opstools[pdf]'``)
3. WeasyPrint (optional ``pip install 'opstools[pdf-weasyprint]'``)
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


class PDFBackendError(RuntimeError):
    """Raised when no PDF engine is available or PDF rendering fails."""


SUPPORTED_PDF_ENGINES = ("auto", "chrome", "playwright", "weasyprint")


def _is_executable_file(path_str: Optional[str]) -> Optional[str]:
    if not path_str:
        return None
    p = Path(path_str).expanduser()
    if p.is_file() and os.access(str(p), os.X_OK):
        return str(p)
    return None


def find_chrome_binary() -> Optional[str]:
    """Locate a Chrome/Chromium/Edge/Brave binary capable of headless PDF printing."""
    for env_var in ("OPSTOOLS_CHROME_BIN", "CHROME_BIN"):
        found = _is_executable_file(os.environ.get(env_var))
        if found:
            return found

    for cmd in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "msedge",
        "brave-browser",
        "chrome",
    ):
        which_path = shutil.which(cmd)
        if which_path:
            return which_path

    candidates: List[str] = []
    if sys.platform == "darwin":
        candidates.extend(
            [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            ]
        )
    elif sys.platform.startswith("win"):
        for base_var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(base_var)
            if not base:
                continue
            candidates.extend(
                [
                    str(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"),
                    str(Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                    str(Path(base) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe"),
                ]
            )

    for candidate in candidates:
        found = _is_executable_file(candidate)
        if found:
            return found

    return None


def _is_module_available(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def detect_pdf_engine(preferred: str = "auto") -> str:
    """Resolve which PDF backend will be used, or raise PDFBackendError if unavailable."""
    if preferred not in SUPPORTED_PDF_ENGINES:
        raise ValueError(
            f"Unsupported PDF engine '{preferred}'. Choose from: {', '.join(SUPPORTED_PDF_ENGINES)}"
        )

    if preferred == "auto":
        if find_chrome_binary():
            return "chrome"
        if _is_module_available("playwright"):
            return "playwright"
        if _is_module_available("weasyprint"):
            return "weasyprint"
        raise PDFBackendError(
            "No headless PDF engine found. Install Google Chrome / Chromium / Microsoft Edge, "
            "or install an optional Python backend:\n"
            "  pip install 'opstools[pdf]' && playwright install chromium\n"
            "  # or\n"
            "  pip install 'opstools[pdf-weasyprint]'"
        )

    if preferred == "chrome":
        if not find_chrome_binary():
            raise PDFBackendError(
                "PDF engine 'chrome' requested, but no Chrome/Chromium/Edge/Brave binary was found. "
                "Set OPSTOOLS_CHROME_BIN or install Chrome/Chromium."
            )
        return "chrome"

    if preferred == "playwright":
        if not _is_module_available("playwright"):
            raise PDFBackendError(
                "PDF engine 'playwright' requested, but Playwright is not installed. "
                "Run: pip install 'opstools[pdf]' && playwright install chromium"
            )
        return "playwright"

    # preferred == "weasyprint"
    if not _is_module_available("weasyprint"):
        raise PDFBackendError(
            "PDF engine 'weasyprint' requested, but WeasyPrint is not installed. "
            "Run: pip install 'opstools[pdf-weasyprint]'"
        )
    return "weasyprint"


def _render_with_chrome(
    html_path: Path, pdf_path: Path, chrome_bin: str, timeout: int = 60
) -> Path:
    cmd = [
        chrome_bin,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path.resolve()}",
        html_path.resolve().as_uri(),
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise PDFBackendError(
            f"Headless Chrome timed out after {timeout}s while rendering {pdf_path.name}."
        ) from exc
    except OSError as exc:
        raise PDFBackendError(f"Failed to launch Chrome binary '{chrome_bin}': {exc}") from exc

    if proc.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size == 0:
        stderr = (proc.stderr or "").strip()
        raise PDFBackendError(
            f"Headless Chrome failed to render PDF '{pdf_path}' (exit {proc.returncode})"
            + (f": {stderr}" if stderr else ".")
        )
    return pdf_path


def _render_with_playwright(html_path: Path, pdf_path: Path, timeout: int = 60) -> Path:
    from playwright.sync_api import sync_playwright

    timeout_ms = max(1, int(timeout)) * 1000
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.goto(html_path.resolve().as_uri(), wait_until="load", timeout=timeout_ms)
            page.pdf(
                path=str(pdf_path.resolve()),
                prefer_css_page_size=True,
                print_background=True,
            )
        finally:
            browser.close()

    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise PDFBackendError(f"Playwright failed to create PDF '{pdf_path}'.")
    return pdf_path


def _render_with_weasyprint(html_path: Path, pdf_path: Path) -> Path:
    import weasyprint

    weasyprint.HTML(filename=str(html_path.resolve())).write_pdf(str(pdf_path.resolve()))
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise PDFBackendError(f"WeasyPrint failed to create PDF '{pdf_path}'.")
    return pdf_path


def render_html_file_to_pdf(
    html_path: Path,
    output_path: Path,
    engine: str = "auto",
    timeout: int = 60,
) -> Path:
    """Render an existing HTML file to a PDF at ``output_path``."""
    resolved = detect_pdf_engine(engine)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if resolved == "chrome":
        chrome_bin = find_chrome_binary()
        if not chrome_bin:
            raise PDFBackendError("Chrome binary could not be located.")
        return _render_with_chrome(html_path, output_path, chrome_bin=chrome_bin, timeout=timeout)
    if resolved == "playwright":
        return _render_with_playwright(html_path, output_path, timeout=timeout)
    return _render_with_weasyprint(html_path, output_path)


def render_html_to_pdf(
    html: str,
    output_path: Path,
    engine: str = "auto",
    timeout: int = 60,
) -> Path:
    """Render an HTML string to a PDF file at ``output_path``."""
    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".html", encoding="utf-8", delete=False
        ) as tmp:
            tmp.write(html)
            tmp_path = Path(tmp.name)
        return render_html_file_to_pdf(
            tmp_path, Path(output_path), engine=engine, timeout=timeout
        )
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def export_html_batch_to_pdfs(
    items: Iterable[Tuple[str, Path]],
    engine: str = "auto",
    timeout: int = 60,
    max_workers: int = 4,
) -> List[Path]:
    """Batch-render a sequence of ``(html, pdf_path)`` pairs to PDF files."""
    item_list = [(html, Path(pdf_path)) for html, pdf_path in items]
    if not item_list:
        return []

    resolved = detect_pdf_engine(engine)
    written: List[Path] = []

    if resolved == "playwright":
        from playwright.sync_api import sync_playwright

        timeout_ms = max(1, int(timeout)) * 1000
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                for html, pdf_path in item_list:
                    pdf_path.parent.mkdir(parents=True, exist_ok=True)
                    tmp_path: Optional[Path] = None
                    try:
                        with tempfile.NamedTemporaryFile(
                            mode="w", suffix=".html", encoding="utf-8", delete=False
                        ) as tmp:
                            tmp.write(html)
                            tmp_path = Path(tmp.name)
                        page = browser.new_page()
                        try:
                            page.goto(
                                tmp_path.resolve().as_uri(),
                                wait_until="load",
                                timeout=timeout_ms,
                            )
                            page.pdf(
                                path=str(pdf_path.resolve()),
                                prefer_css_page_size=True,
                                print_background=True,
                            )
                        finally:
                            page.close()
                    finally:
                        if tmp_path is not None:
                            try:
                                tmp_path.unlink(missing_ok=True)
                            except OSError:
                                pass
                    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
                        raise PDFBackendError(f"Playwright failed to create PDF '{pdf_path}'.")
                    written.append(pdf_path)
            finally:
                browser.close()
        return written

    if resolved == "chrome" and len(item_list) > 1 and max_workers > 1:
        workers = min(max_workers, len(item_list))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [
                pool.submit(render_html_to_pdf, html, pdf_path, engine="chrome", timeout=timeout)
                for html, pdf_path in item_list
            ]
            return [fut.result() for fut in futures]

    for html, pdf_path in item_list:
        written.append(
            render_html_to_pdf(html, pdf_path, engine=resolved, timeout=timeout)
        )
    return written
