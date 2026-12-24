from pathlib import Path
from opstools.discovery import (
    get_user_data_root,
    is_inside_repo,
    resolve_layout_dir,
    resolve_output_dir,
    resolve_output_file,
    resolve_cache_dir,
    REPO_ROOT,
    SAMPLE_LAYOUT_DIR,
)
from opstools.models.layout import Layout


def test_is_inside_repo():
    assert is_inside_repo(REPO_ROOT) is True
    assert is_inside_repo(SAMPLE_LAYOUT_DIR) is True
    assert is_inside_repo(REPO_ROOT / "opstools") is True
    assert is_inside_repo(Path.home() / "external_folder_xyz") is False


def test_resolve_output_dir_explicit(tmp_path):
    custom_dir = tmp_path / "custom_out"
    res = resolve_output_dir(out_dir=str(custom_dir))
    assert res == custom_dir.resolve()
    assert custom_dir.exists()


def test_resolve_output_dir_env_var(tmp_path, monkeypatch):
    env_dir = tmp_path / "env_out"
    monkeypatch.setenv("OPSTOOLS_OUTPUT_DIR", str(env_dir))
    res = resolve_output_dir()
    assert res == env_dir.resolve()
    assert env_dir.exists()


def test_resolve_output_dir_layout_config(tmp_path):
    layout_dir = tmp_path / "my_layout"
    layout_dir.mkdir()
    layout = Layout(railroad_name="Test RR", output_dir="custom_paperwork")
    res = resolve_output_dir(layout_dir=layout_dir, layout=layout)
    assert res == (layout_dir / "custom_paperwork").resolve()
    assert (layout_dir / "custom_paperwork").exists()


def test_resolve_output_dir_layout_dir_default(tmp_path):
    layout_dir = tmp_path / "my_layout"
    layout_dir.mkdir()
    res = resolve_output_dir(layout_dir=layout_dir)
    assert res == (layout_dir / "output").resolve()
    assert (layout_dir / "output").exists()


def test_resolve_output_dir_repo_fallback(tmp_path, monkeypatch):
    # When running inside the opsTools source repository without custom args,
    # it must fall back outside the source tree (~/Documents/opsTools/output or ~/.opstools/output)!
    monkeypatch.setenv("OPSTOOLS_HOME", str(tmp_path))
    monkeypatch.delenv("OPSTOOLS_OUTPUT_DIR", raising=False)
    monkeypatch.delenv("OPS_OUTPUT_DIR", raising=False)
    res = resolve_output_dir(layout_dir=SAMPLE_LAYOUT_DIR)
    assert not is_inside_repo(res)
    assert res == (tmp_path / "output").resolve()


def test_resolve_output_file(tmp_path, monkeypatch):
    custom_dir = tmp_path / "out"

    # 1. Bare filename with out_dir
    f1 = resolve_output_file("default.html", output_arg="custom.html", out_dir_arg=custom_dir)
    assert f1 == custom_dir / "custom.html"

    # 2. None output_arg uses default_filename in out_dir
    f2 = resolve_output_file("default.html", output_arg=None, out_dir_arg=custom_dir)
    assert f2 == custom_dir / "default.html"

    # 3. Path with directory components uses that path directly without creating fallback output/
    home_dir = tmp_path / "opstools_home"
    monkeypatch.setenv("OPSTOOLS_HOME", str(home_dir))
    explicit_path = tmp_path / "another_dir" / "specific.html"
    f3 = resolve_output_file("default.html", output_arg=str(explicit_path))
    assert f3 == explicit_path.resolve()
    assert (tmp_path / "another_dir").exists()
    assert not (home_dir / "output").exists()


def test_resolve_cache_dir_no_repo_pollution(tmp_path):
    # Explicit cache dir
    c1 = resolve_cache_dir(str(tmp_path / "my_cache"))
    assert c1 == (tmp_path / "my_cache").resolve()

    # Default fallback outside repo
    c2 = resolve_cache_dir()
    assert not is_inside_repo(c2)
    assert c2 == (Path.home() / ".opstools" / "cache").resolve()


def test_resolve_layout_dir_tilde_expansion(tmp_path, monkeypatch):
    # Simulate user home directory
    fake_home = tmp_path / "fake_home"
    fake_home.mkdir()
    fake_layout = fake_home / "TestLayout"
    fake_layout.mkdir()
    (fake_layout / "layout.yaml").write_text("railroad_name: Test", encoding="utf-8")

    monkeypatch.setenv("HOME", str(fake_home))
    resolved = resolve_layout_dir("~/TestLayout")
    assert resolved == fake_layout.resolve()
