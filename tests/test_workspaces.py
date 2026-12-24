import json
import threading
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch

from opstools.discovery import (
    create_user_layout,
    default_packet_dir,
    get_default_workspace_dir,
    get_last_active_layout_dir,
    get_user_data_root,
    list_user_layouts,
    resolve_output_dir,
    set_last_active_layout_dir,
)
from opstools.web import server


def test_get_user_data_root_prefers_documents_and_env(tmp_path, monkeypatch):
    # 1. Explicit OPSTOOLS_HOME wins
    custom = tmp_path / "custom_ops_home"
    monkeypatch.setenv("OPSTOOLS_HOME", str(custom))
    assert get_user_data_root() == custom.resolve()

    # 2. ~/Documents/opsTools when ~/Documents exists (using Path.home for Windows/macOS/Linux parity)
    monkeypatch.delenv("OPSTOOLS_HOME", raising=False)
    monkeypatch.setattr("opstools.discovery.sys.platform", "darwin")
    fake_home = tmp_path / "home_with_docs"
    (fake_home / "Documents").mkdir(parents=True)
    monkeypatch.setattr(Path, "home", lambda: fake_home)
    assert get_user_data_root() == (fake_home / "Documents" / "opsTools").resolve()
    assert get_default_workspace_dir() == (fake_home / "Documents" / "opsTools" / "default_railroad").resolve()

    # 3. ~/.opstools fallback when ~/Documents does not exist
    fake_home_no_docs = tmp_path / "home_no_docs"
    fake_home_no_docs.mkdir()
    monkeypatch.setattr(Path, "home", lambda: fake_home_no_docs)
    assert get_user_data_root() == (fake_home_no_docs / ".opstools").resolve()


def test_cross_platform_documents_linux_and_windows(tmp_path, monkeypatch):
    monkeypatch.delenv("OPSTOOLS_HOME", raising=False)

    # Linux: XDG_DOCUMENTS_DIR env var and ~/.config/user-dirs.dirs
    monkeypatch.setattr("opstools.discovery.sys.platform", "linux")
    linux_home = tmp_path / "linux_home"
    linux_home.mkdir()
    xdg_docs = linux_home / "MyDocs"
    xdg_docs.mkdir()
    monkeypatch.setattr(Path, "home", lambda: linux_home)
    monkeypatch.setenv("XDG_DOCUMENTS_DIR", str(xdg_docs))
    assert get_user_data_root() == (xdg_docs / "opsTools").resolve()

    monkeypatch.delenv("XDG_DOCUMENTS_DIR", raising=False)
    cfg_dir = linux_home / ".config"
    cfg_dir.mkdir()
    (cfg_dir / "user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/MyDocs"\n', encoding="utf-8")
    assert get_user_data_root() == (xdg_docs / "opsTools").resolve()

    # Windows: OneDrive/Documents fallback & reserved device name guard
    monkeypatch.setattr("opstools.discovery.sys.platform", "win32")
    win_home = tmp_path / "win_home"
    (win_home / "OneDrive" / "Documents").mkdir(parents=True)
    monkeypatch.setattr(Path, "home", lambda: win_home)
    assert get_user_data_root() == (win_home / "OneDrive" / "Documents" / "opsTools").resolve()

    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path / "ws_root"))
    reserved_dir = create_user_layout("CON", sample=False)
    assert reserved_dir.name == "rr_CON"


def test_create_list_and_remember_user_layouts(tmp_path, monkeypatch):
    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path))

    # Create starter layout
    p1 = create_user_layout("Coast Line Branch", sample=False)
    assert p1 == (tmp_path / "Coast_Line_Branch").resolve()
    assert (p1 / "layout.yaml").exists()
    assert (p1 / "roster.yaml").exists()
    assert (p1 / "traffic.yaml").exists()
    assert "Coast Line Branch" in (p1 / "layout.yaml").read_text(encoding="utf-8")
    assert get_last_active_layout_dir() == p1

    # Create sample-based layout
    p2 = create_user_layout("SP Demo", sample=True)
    assert p2 == (tmp_path / "SP_Demo").resolve()
    assert get_last_active_layout_dir() == p2

    # Create truly blank layout
    import yaml
    p3 = create_user_layout("Empty RR", template="blank")
    assert p3 == (tmp_path / "Empty_RR").resolve()
    l_blank = yaml.safe_load((p3 / "layout.yaml").read_text(encoding="utf-8"))
    tr_blank = yaml.safe_load((p3 / "trains.yaml").read_text(encoding="utf-8"))
    r_blank = yaml.safe_load((p3 / "roster.yaml").read_text(encoding="utf-8"))
    t_blank = yaml.safe_load((p3 / "traffic.yaml").read_text(encoding="utf-8"))
    assert l_blank["railroad_name"] == "Empty RR"
    assert l_blank["stations"] == []
    assert tr_blank["trains"] == []
    assert r_blank["cars"] == []
    assert t_blank["waybills"] == []

    # Create precooked Alameda shelf layout and validate it cleanly
    from opstools.cli import build_parser
    from opstools.discovery import load_layout_file
    from opstools.validator import validate_files

    p4 = create_user_layout("Alameda Lead", template="alameda")
    assert p4 == (tmp_path / "Alameda_Lead").resolve()
    alameda_layout = load_layout_file(p4 / "layout.yaml")
    assert alameda_layout.railroad_name == "Alameda Lead"
    assert len(alameda_layout.trains) == 1
    report = validate_files(p4 / "layout.yaml", p4 / "roster.yaml", p4 / "traffic.yaml")
    assert report.is_valid is True
    assert report.error_count == 0

    cli_alameda = tmp_path / "cli_alameda"
    args_al = build_parser().parse_args(["init", "--alameda", str(cli_alameda)])
    args_al.func(args_al)
    assert (cli_alameda / "layout.yaml").exists()
    assert (cli_alameda / "trains.yaml").exists()

    listed = list_user_layouts()
    assert [item["name"] for item in listed] == [
        "Alameda_Lead",
        "cli_alameda",
        "Coast_Line_Branch",
        "Empty_RR",
        "SP_Demo",
    ]

    # Switch active marker back to built-in sample
    set_last_active_layout_dir(None)
    assert get_last_active_layout_dir() is None


def test_web_workspace_apis_create_and_select(tmp_path, monkeypatch):
    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path))
    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": None, "layout": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                # 1. Initial GET /api/workspaces -> built-in sample active
                with urllib.request.urlopen(f"{base_url}/api/workspaces") as resp:
                    initial = json.loads(resp.read().decode("utf-8"))
                    assert initial["ok"] is True
                    assert initial["root"] == str(tmp_path.resolve())
                    assert initial["active_is_sample"] is True

                # 2. POST /api/workspaces/create -> creates folder in OPSTOOLS_HOME and activates it
                create_req = urllib.request.Request(
                    f"{base_url}/api/workspaces/create",
                    data=json.dumps({"name": "Cascade Division", "sample": False}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(create_req) as resp:
                    created = json.loads(resp.read().decode("utf-8"))
                    assert created["ok"] is True
                    assert created["created_name"] == "Cascade_Division"
                    assert created["active_is_sample"] is False
                    assert (tmp_path / "Cascade_Division" / "layout.yaml").exists()

                # 3. POST /api/workspaces/select -> switch back to __sample__
                sel_req = urllib.request.Request(
                    f"{base_url}/api/workspaces/select",
                    data=json.dumps({"path": "__sample__"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(sel_req) as resp:
                    selected = json.loads(resp.read().decode("utf-8"))
                    assert selected["ok"] is True
                    assert selected["active_is_sample"] is True
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_on_demand_output_dir_and_web_packet_export(tmp_path, monkeypatch):
    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path))
    monkeypatch.delenv("OPSTOOLS_OUTPUT_DIR", raising=False)
    monkeypatch.delenv("OPS_OUTPUT_DIR", raising=False)

    # 1. create=False must NOT create the directory on disk
    nonexistent_out = resolve_output_dir(out_dir=str(tmp_path / "never_created"), create=False)
    assert not nonexistent_out.exists()

    # default_packet_dir places dated layout packet directly in OPSTOOLS_HOME without creating it
    from opstools.models.layout import Layout

    pkt_dir = default_packet_dir(Layout(railroad_name="Southern Pacific - Alameda Lead"), date_str="2026-12-20")
    assert pkt_dir == (tmp_path / "Southern_Pacific_Alameda_Lead_Paperwork_2026-12-20").resolve()
    assert not pkt_dir.exists()

    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": None, "layout": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                # 2. /api/browse-folder mocked
                with patch(
                    "opstools.web.server.subprocess.run",
                    return_value=MagicMock(returncode=0, stdout=str(tmp_path / "chosen_dir") + "\n", stderr=""),
                ), patch("opstools.web.server.shutil.which", return_value="/usr/bin/zenity"):
                    browse_req = urllib.request.Request(
                        f"{base_url}/api/browse-folder",
                        data=json.dumps({}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(browse_req) as resp:
                        bdata = json.loads(resp.read().decode("utf-8"))
                        assert bdata["ok"] is True
                        assert bdata["path"] == str(tmp_path / "chosen_dir")

                # 3. /api/export/packet (HTML mode) creates chosen folder on demand
                html_out = tmp_path / "custom_packet_html"
                assert not html_out.exists()
                exp_html_req = urllib.request.Request(
                    f"{base_url}/api/export/packet",
                    data=json.dumps(
                        {"output_dir": str(html_out), "section": "ops", "format": "html"}
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(exp_html_req) as resp:
                    edata = json.loads(resp.read().decode("utf-8"))
                    assert edata["ok"] is True
                    assert edata["output_dir"] == str(html_out.resolve())
                    assert html_out.exists()
                    assert any(f["name"] == "01_switch_lists.html" for f in edata["files"])
                    assert (html_out / "01_switch_lists.html").exists()

                # 4. /api/export/packet (PDF mode with mocked batch renderer)
                pdf_out = tmp_path / "custom_packet_pdf"

                def fake_pdf_batch(items, engine="auto", timeout=60):
                    written = []
                    for _, p in items:
                        p.parent.mkdir(parents=True, exist_ok=True)
                        p.write_bytes(b"%PDF-1.4\n%mock\n")
                        written.append(p)
                    return written

                with patch("opstools.web.server.export_html_batch_to_pdfs", side_effect=fake_pdf_batch):
                    exp_pdf_req = urllib.request.Request(
                        f"{base_url}/api/export/packet",
                        data=json.dumps(
                            {"output_dir": str(pdf_out), "section": "dispatch", "format": "pdf"}
                        ).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(exp_pdf_req) as resp:
                        pdata = json.loads(resp.read().decode("utf-8"))
                        assert pdata["ok"] is True
                        assert any(f["name"] == "13_employee_timetable.pdf" for f in pdata["files"])
                        assert (pdf_out / "13_employee_timetable.pdf").read_bytes().startswith(b"%PDF-")
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_workspace_export_zip(tmp_path, monkeypatch):
    import io
    import pytest
    import urllib.error
    import urllib.parse
    import zipfile

    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path))
    created_dir = create_user_layout("Pacific Coast", template="starter")

    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": None, "layout": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                # 1. Sample layout ZIP export
                with urllib.request.urlopen(f"{base_url}/api/workspaces/export-zip?path=__sample__") as resp:
                    assert resp.status == 200
                    assert resp.headers.get("Content-Type") == "application/zip"
                    assert "southern_pacific_sample.zip" in resp.headers.get("Content-Disposition", "")
                    with zipfile.ZipFile(io.BytesIO(resp.read())) as zf:
                        names = set(zf.namelist())
                        assert "southern_pacific_sample/layout.yaml" in names
                        assert "southern_pacific_sample/trains.yaml" in names
                        assert "southern_pacific_sample/roster.yaml" in names
                        assert "southern_pacific_sample/traffic.yaml" in names

                # 2. User layout ZIP export
                q = urllib.parse.urlencode({"path": str(created_dir)})
                with urllib.request.urlopen(f"{base_url}/api/workspaces/export-zip?{q}") as resp:
                    assert resp.status == 200
                    assert resp.headers.get("Content-Type") == "application/zip"
                    assert "Pacific_Coast.zip" in resp.headers.get("Content-Disposition", "")
                    with zipfile.ZipFile(io.BytesIO(resp.read())) as zf:
                        names = set(zf.namelist())
                        assert "Pacific_Coast/layout.yaml" in names
                        assert "Pacific_Coast/trains.yaml" in names
                        assert "Pacific_Coast/roster.yaml" in names
                        assert "Pacific_Coast/traffic.yaml" in names

                # 3. Unauthorized / non-layout directory is rejected with 403
                bad_dir = tmp_path.parent
                q_bad = urllib.parse.urlencode({"path": str(bad_dir)})
                with pytest.raises(urllib.error.HTTPError) as exc_info:
                    urllib.request.urlopen(f"{base_url}/api/workspaces/export-zip?{q_bad}")
                assert exc_info.value.code == 403
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_workspace_delete_safety_and_api(tmp_path, monkeypatch):
    import pytest
    from opstools.discovery import create_user_layout, delete_user_layout, SAMPLE_LAYOUT_DIR

    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path))
    ws_dir = create_user_layout("Delete Me", template="starter")
    assert ws_dir.exists()

    # 1. Wrong confirmation name, __sample__, repo path, and external path are rejected
    with pytest.raises(ValueError):
        delete_user_layout(ws_dir, confirm_name="Wrong Name")
    assert ws_dir.exists()

    with pytest.raises(ValueError):
        delete_user_layout("__sample__", confirm_name="__sample__")

    with pytest.raises(ValueError):
        delete_user_layout(SAMPLE_LAYOUT_DIR, confirm_name=SAMPLE_LAYOUT_DIR.name)

    ext_dir = tmp_path.parent / "external_layout_guard"
    ext_dir.mkdir(exist_ok=True)
    (ext_dir / "layout.yaml").write_text("railroad_name: External\nstations: []\n", encoding="utf-8")
    try:
        with pytest.raises(ValueError):
            delete_user_layout(ext_dir, confirm_name=ext_dir.name)
        assert ext_dir.exists()
    finally:
        import shutil
        shutil.rmtree(ext_dir, ignore_errors=True)

    # 2. Web UI & POST /api/workspaces/delete
    old_paths = dict(server.CONFIGURED_PATHS)
    try:
        server.CONFIGURED_PATHS.update(
            {"layout_dir": str(ws_dir), "layout": None, "trains": None, "roster": None, "traffic": None}
        )
        server.clear_app_data_cache()
        with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                with urllib.request.urlopen(f"{base_url}/") as resp:
                    home_html = resp.read().decode("utf-8")
                assert "delete-modal" in home_html
                assert "delete-confirm-input" in home_html
                assert "openDeleteFromBtn" in home_html

                # Mismatched confirmation returns 400 and preserves directory
                bad_req = urllib.request.Request(
                    f"{base_url}/api/workspaces/delete",
                    data=json.dumps({"path": str(ws_dir), "confirm_name": "nope"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with pytest.raises(urllib.error.HTTPError) as exc_info:
                    urllib.request.urlopen(bad_req)
                assert exc_info.value.code == 400
                assert ws_dir.exists()

                # Exact folder name deletes workspace and falls back cleanly to __sample__
                ok_req = urllib.request.Request(
                    f"{base_url}/api/workspaces/delete",
                    data=json.dumps({"path": str(ws_dir), "confirm_name": ws_dir.name}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(ok_req) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                assert res["ok"] is True
                assert res["deleted_name"] == ws_dir.name
                assert res["active_is_sample"] is True
                assert not ws_dir.exists()
            finally:
                httpd.shutdown()
    finally:
        server.CONFIGURED_PATHS.update(old_paths)
        server.clear_app_data_cache()


def test_copy_example_renames_railroad_and_keeps_examples_below(tmp_path, monkeypatch):
    import yaml
    from opstools.discovery import create_user_layout

    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path))

    alameda_copy = create_user_layout("My Alameda Copy", template="alameda")
    alameda_data = yaml.safe_load((alameda_copy / "layout.yaml").read_text(encoding="utf-8"))
    assert alameda_data["railroad_name"] == "My Alameda Copy"

    sp_copy = create_user_layout("My SP Copy", template="sample")
    sp_data = yaml.safe_load((sp_copy / "layout.yaml").read_text(encoding="utf-8"))
    assert sp_data["railroad_name"] == "My SP Copy"

    with server.ThreadingOpsServer(("127.0.0.1", 0), server.OpsHttpHandler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as resp:
                home_html = resp.read().decode("utf-8")
            assert "Copy Example Layout" in home_html
            assert "allWs.filter(function (w) { return !w.is_sample; })" in home_html
        finally:
            httpd.shutdown()
