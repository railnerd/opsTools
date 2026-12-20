import json
import threading
import urllib.request
from pathlib import Path

from opstools.discovery import (
    create_user_layout,
    get_default_workspace_dir,
    get_last_active_layout_dir,
    get_user_data_root,
    list_user_layouts,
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

    listed = list_user_layouts()
    assert [item["name"] for item in listed] == ["Coast_Line_Branch", "SP_Demo"]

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
