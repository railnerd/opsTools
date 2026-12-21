"""
Data discovery, layout directory resolution, and output path helpers for opsTools.
"""

import datetime
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

# Fallback root sample_layout directory and repository root
REPO_ROOT = Path(__file__).resolve().parent.parent
_BUNDLED_SAMPLE_LAYOUT = Path(__file__).resolve().parent / "sample_layout"
SAMPLE_LAYOUT_DIR = _BUNDLED_SAMPLE_LAYOUT if _BUNDLED_SAMPLE_LAYOUT.exists() else (REPO_ROOT / "sample_layout")
INIT_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates" / "init"
ALAMEDA_EXAMPLE_DIR = Path(__file__).resolve().parent / "templates" / "examples" / "alameda_shelf"


_WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}


def _resolve_documents_dir() -> Optional[Path]:
    """
    Locate the user's Documents directory across macOS, Windows, and Linux.

    - Windows: queries Shell32 CSIDL_PERSONAL (handles localized & OneDrive-redirected
      Documents folders), then checks ~/OneDrive/Documents and ~/Documents.
    - Linux: checks XDG_DOCUMENTS_DIR, ~/.config/user-dirs.dirs, and ~/Documents.
    - macOS / other POSIX: checks ~/Documents.
    """
    home = Path.home()

    if sys.platform.startswith("win"):
        try:
            import ctypes
            import ctypes.wintypes

            buf = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
            # CSIDL_PERSONAL = 5 (My Documents), SHGFP_TYPE_CURRENT = 0
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                win_docs = Path(buf.value)
                if win_docs.is_dir():
                    return win_docs
        except Exception:
            pass
        for candidate in (home / "OneDrive" / "Documents", home / "Documents"):
            if candidate.is_dir():
                return candidate
        return None

    if sys.platform.startswith("linux"):
        xdg_env = os.environ.get("XDG_DOCUMENTS_DIR")
        if xdg_env:
            p = Path(os.path.expandvars(xdg_env)).expanduser()
            if p.is_dir():
                return p
        xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME") or (home / ".config")) / "user-dirs.dirs"
        if xdg_cfg.is_file():
            try:
                for line in xdg_cfg.read_text(encoding="utf-8", errors="replace").splitlines():
                    m = re.match(r'^\s*XDG_DOCUMENTS_DIR\s*=\s*"?([^"\n]+)"?\s*$', line)
                    if m:
                        raw = m.group(1).replace("$HOME", str(home))
                        p = Path(os.path.expandvars(raw)).expanduser()
                        if p.is_dir():
                            return p
            except OSError:
                pass
        docs_dir = home / "Documents"
        return docs_dir if docs_dir.is_dir() else None

    docs_dir = home / "Documents"
    return docs_dir if docs_dir.is_dir() else None


def get_user_data_root() -> Path:
    """
    Returns the default root directory for user-created opsTools layouts and outputs.

    Priority:
    1. OPSTOOLS_HOME environment variable (if set).
    2. <Documents>/opsTools (across macOS, Windows, and Linux).
    3. ~/.opstools fallback (e.g. headless Linux servers without a Documents folder).
    """
    env_home = os.environ.get("OPSTOOLS_HOME")
    if env_home:
        return Path(env_home).expanduser().resolve()
    docs_dir = _resolve_documents_dir()
    if docs_dir is not None:
        return (docs_dir / "opsTools").resolve()
    return (Path.home() / ".opstools").resolve()


USER_DEFAULT_OUTPUT_DIR = get_user_data_root() / "output"


def get_default_workspace_dir() -> Path:
    """Default workspace directory for browser-created edits when no -L was given."""
    return get_user_data_root() / "default_railroad"


def has_layout_file(directory: Path) -> bool:
    """Returns True if the directory contains a recognized layout YAML or CSV file."""
    return any(
        (directory / fname).exists()
        for fname in ("layout.yaml", "sample_layout.yaml", "layout_tracks.csv", "layout.csv")
    )


def list_user_layouts() -> List[Dict[str, object]]:
    """Lists user railroad workspaces stored inside get_user_data_root()."""
    root = get_user_data_root()
    if not root.exists():
        return []
    layouts: List[Dict[str, object]] = []
    for entry in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir():
            continue
        if entry.name.startswith(".") or entry.name.lower() == "output":
            continue
        if has_layout_file(entry):
            layouts.append(
                {
                    "name": entry.name,
                    "path": str(entry.resolve()),
                    "is_sample": False,
                }
            )
    return layouts


def _active_layout_marker_path() -> Path:
    return get_user_data_root() / ".active_layout"


def get_last_active_layout_dir() -> Optional[Path]:
    """Returns the last selected user layout directory if it still exists and has a layout."""
    marker = _active_layout_marker_path()
    if not marker.exists():
        return None
    try:
        raw = marker.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not raw or raw == "__sample__":
        return None
    candidate = Path(raw).expanduser().resolve()
    if candidate.is_dir() and has_layout_file(candidate):
        return candidate
    return None


def set_last_active_layout_dir(path: Optional[Path]) -> None:
    """Persists the last selected workspace directory (or '__sample__' for built-in sample)."""
    root = get_user_data_root()
    root.mkdir(parents=True, exist_ok=True)
    marker = _active_layout_marker_path()
    value = "__sample__" if path is None else str(Path(path).expanduser().resolve())
    marker.write_text(value, encoding="utf-8")


def create_user_layout(
    name: str,
    sample: bool = False,
    template: Optional[str] = None,
) -> Path:
    """Create a new railroad workspace folder inside get_user_data_root()."""
    raw_name = (name or "").strip()
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", raw_name).strip("_.")
    if not safe_name:
        raise ValueError("Please enter a valid railroad name (letters or numbers).")
    if safe_name.split(".")[0].upper() in _WINDOWS_RESERVED_NAMES:
        safe_name = f"rr_{safe_name}"

    target = (get_user_data_root() / safe_name).resolve()
    if target.exists() and has_layout_file(target):
        raise FileExistsError(f"A railroad workspace named '{safe_name}' already exists at {target}.")

    mode = (template or ("sample" if sample else "starter")).strip().lower()
    target.mkdir(parents=True, exist_ok=True)
    if mode == "blank":
        import yaml

        (target / "layout.yaml").write_text(
            yaml.safe_dump(
                {
                    "railroad_name": raw_name,
                    "era": "1950s",
                    "session_date": "OCTOBER 15, 1953",
                    "division_name": "",
                    "chief_dispatcher": "",
                    "stations": [],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        (target / "trains.yaml").write_text(yaml.safe_dump({"trains": []}, sort_keys=False), encoding="utf-8")
        (target / "roster.yaml").write_text(yaml.safe_dump({"cars": []}, sort_keys=False), encoding="utf-8")
        (target / "traffic.yaml").write_text(
            yaml.safe_dump({"waybills": [], "empty_cars": [], "bad_orders": []}, sort_keys=False),
            encoding="utf-8",
        )
    elif mode in ("alameda", "shelf", "alameda_shelf"):
        for fname in ("layout.yaml", "trains.yaml", "roster.yaml", "traffic.yaml"):
            shutil.copyfile(ALAMEDA_EXAMPLE_DIR / fname, target / fname)
    elif mode == "sample":
        import yaml

        raw_layout = yaml.safe_load((SAMPLE_LAYOUT_DIR / "sample_layout.yaml").read_text(encoding="utf-8")) or {}
        trains_list = raw_layout.pop("trains", []) if isinstance(raw_layout, dict) else []
        (target / "layout.yaml").write_text(yaml.safe_dump(raw_layout, sort_keys=False), encoding="utf-8")
        (target / "trains.yaml").write_text(yaml.safe_dump({"trains": trains_list}, sort_keys=False), encoding="utf-8")
        for src_name, dst_name in (
            ("sample_roster.yaml", "roster.yaml"),
            ("sample_traffic.yaml", "traffic.yaml"),
        ):
            shutil.copyfile(SAMPLE_LAYOUT_DIR / src_name, target / dst_name)
    else:
        for fname in ("layout.yaml", "trains.yaml", "roster.yaml", "traffic.yaml"):
            shutil.copyfile(INIT_TEMPLATES_DIR / fname, target / fname)
        # Personalize railroad_name in starter layout.yaml
        import yaml

        layout_file = target / "layout.yaml"
        data = yaml.safe_load(layout_file.read_text(encoding="utf-8")) or {}
        if isinstance(data, dict):
            data["railroad_name"] = raw_name
            layout_file.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

    set_last_active_layout_dir(target)
    return target


def is_inside_repo(path: Union[str, Path]) -> bool:
    """
    Returns True if the given path is inside the opsTools source repository.
    Used to prevent commands from polluting the source tree with generated output.
    """
    try:
        p = Path(path).resolve()
        p.relative_to(REPO_ROOT)
        return True
    except (ValueError, RuntimeError):
        return False


def resolve_layout_dir(dir_path: Optional[str] = None) -> Path:
    """
    Resolves the layout directory to use.
    If dir_path is provided, uses it (expanding ~ user paths).
    Otherwise checks:
      1. ./layout.yaml in current working directory -> Path.cwd()
      2. ./sample_layout in current working directory / repo root -> Path("sample_layout")
      3. Packaged sample_layout directory
    """
    if dir_path:
        p = Path(dir_path).expanduser().resolve()
        if not p.exists():
            raise FileNotFoundError(f"Layout directory not found: {dir_path}")
        return p

    cwd = Path.cwd()
    if (
        (cwd / "layout.yaml").exists()
        or (cwd / "sample_layout.yaml").exists()
        or (cwd / "layout_tracks.csv").exists()
        or (cwd / "layout.csv").exists()
    ):
        return cwd

    cwd_sample = cwd / "sample_layout"
    if cwd_sample.exists() and cwd_sample.is_dir():
        return cwd_sample

    if SAMPLE_LAYOUT_DIR.exists():
        return SAMPLE_LAYOUT_DIR

    return cwd


def resolve_layout_files(
    layout_dir: Optional[str] = None,
    layout_file: Optional[str] = None,
    roster_file: Optional[str] = None,
    traffic_file: Optional[str] = None,
) -> Tuple[Path, Path, Path]:
    """
    Resolves the trio of files (layout, roster, traffic).
    Allows specific file overrides, but defaults each from layout_dir.
    Looks for standard names ('layout.yaml', 'roster.yaml'/'roster.csv', 'traffic.yaml')
    as well as prefixed names ('sample_layout.yaml', 'sample_roster.yaml', 'sample_traffic.yaml').
    """
    base_dir = resolve_layout_dir(layout_dir)

    # 1. Resolve layout file
    if layout_file:
        l_path = Path(layout_file).expanduser().resolve()
    else:
        if (base_dir / "layout.yaml").exists():
            l_path = base_dir / "layout.yaml"
        elif (base_dir / "layout_tracks.csv").exists():
            l_path = base_dir / "layout_tracks.csv"
        elif (base_dir / "layout.csv").exists():
            l_path = base_dir / "layout.csv"
        elif (base_dir / "sample_layout.yaml").exists():
            l_path = base_dir / "sample_layout.yaml"
        else:
            l_path = base_dir / "layout.yaml"

    # 2. Resolve roster file
    if roster_file:
        r_path = Path(roster_file).expanduser().resolve()
    else:
        if (base_dir / "roster.yaml").exists():
            r_path = base_dir / "roster.yaml"
        elif (base_dir / "roster.csv").exists():
            r_path = base_dir / "roster.csv"
        elif (base_dir / "sample_roster.yaml").exists():
            r_path = base_dir / "sample_roster.yaml"
        elif (base_dir / "sample_roster.csv").exists():
            r_path = base_dir / "sample_roster.csv"
        else:
            r_path = base_dir / "roster.yaml"

    # 3. Resolve traffic file
    if traffic_file:
        t_path = Path(traffic_file).expanduser().resolve()
    else:
        if (base_dir / "traffic.yaml").exists():
            t_path = base_dir / "traffic.yaml"
        elif (base_dir / "traffic.csv").exists():
            t_path = base_dir / "traffic.csv"
        elif (base_dir / "waybills.csv").exists():
            t_path = base_dir / "waybills.csv"
        elif (base_dir / "sample_traffic.yaml").exists():
            t_path = base_dir / "sample_traffic.yaml"
        else:
            t_path = base_dir / "traffic.yaml"

    return l_path, r_path, t_path


def resolve_output_dir(
    out_dir: Optional[Union[str, Path]] = None,
    layout_dir: Optional[Union[str, Path]] = None,
    layout: Optional[object] = None,
    create: bool = True,
) -> Path:
    """
    Resolves the directory where generated paperwork documents should be saved.

    Priority order:
    1. Explicit out_dir passed via CLI (--out-dir / -O / --output-dir).
    2. OPSTOOLS_OUTPUT_DIR environment variable.
    3. output_dir specified in the layout model/config (resolved relative to layout_dir if relative).
    4. If layout_dir was provided or resolved outside the source repository:
       `<layout_dir> / "output"`
    5. If current working directory is outside the source repository:
       `<cwd> / "output"`
    6. Default fallback (when running directly in the source repository without an external layout):
       `~/Documents/opsTools/output` or `~/.opstools/output` (strictly preventing output from generating into the source tree).
    """
    # 1. Explicit CLI out_dir
    if out_dir:
        p = Path(out_dir).expanduser().resolve()
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    # 2. Environment variable
    env_out = os.environ.get("OPSTOOLS_OUTPUT_DIR") or os.environ.get("OPS_OUTPUT_DIR")
    if env_out:
        p = Path(env_out).expanduser().resolve()
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    # 3. Layout config attribute (layout.output_dir)
    layout_out_dir = getattr(layout, "output_dir", None) if layout else None
    if layout_out_dir:
        p = Path(layout_out_dir).expanduser()
        if not p.is_absolute():
            base = resolve_layout_dir(str(layout_dir) if layout_dir else None)
            p = base / p
        p = p.resolve()
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    # 4. If layout_dir was explicitly passed or resolved outside the source repo
    if layout_dir:
        base = Path(layout_dir).expanduser().resolve()
        if not is_inside_repo(base):
            p = base / "output"
            if create:
                p.mkdir(parents=True, exist_ok=True)
            return p

    cwd = Path.cwd().resolve()
    # 5. If current working directory is outside the repo
    if not is_inside_repo(cwd):
        p = cwd / "output"
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    # 6. Fallback outside the source tree: ~/Documents/opsTools/output (or ~/.opstools/output)
    fallback = (get_user_data_root() / "output").resolve()
    if create:
        fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def default_packet_dir(
    layout: Optional[object] = None,
    date_str: Optional[str] = None,
) -> Path:
    """
    Returns a flat, dated paperwork folder directly under get_user_data_root(),
    e.g. ``~/Documents/opsTools/Southern_Pacific_Paperwork_2026-12-20``.
    Does not create the directory on disk.
    """
    raw_name = getattr(layout, "railroad_name", None) or "OpsTools"
    slug = re.sub(r"[^A-Za-z0-9]+", "_", str(raw_name)).strip("_") or "OpsTools"
    if len(slug) > 48:
        slug = slug[:48].rstrip("_")
    stamp = date_str or datetime.date.today().isoformat()
    return (get_user_data_root() / f"{slug}_Paperwork_{stamp}").resolve()


def resolve_output_file(
    default_filename: str,
    output_arg: Optional[Union[str, Path]] = None,
    out_dir_arg: Optional[Union[str, Path]] = None,
    layout_dir_arg: Optional[Union[str, Path]] = None,
    layout: Optional[object] = None,
) -> Path:
    """
    Resolves the final destination file Path for a generated output document.

    - If output_arg is provided:
        - If it has parent directory components (e.g. 'custom/foo.html' or '/tmp/foo.html'):
          uses Path(output_arg).expanduser().resolve().
        - If it is just a plain filename (e.g. 'custom.html'):
          places it inside the resolved output directory.
    - If output_arg is None (or empty):
        - Places default_filename inside the resolved output directory.
    """
    out_dir = resolve_output_dir(
        out_dir=out_dir_arg,
        layout_dir=layout_dir_arg,
        layout=layout,
    )

    if output_arg:
        p = Path(output_arg).expanduser()
        if len(p.parts) > 1:
            dest = p.resolve()
            dest.parent.mkdir(parents=True, exist_ok=True)
            return dest
        else:
            dest = out_dir / p.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            return dest

    dest = out_dir / default_filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


def resolve_cache_dir(cache_dir_arg: Optional[Union[str, Path]] = None) -> Path:
    """
    Resolves the cache directory for OpSIG database downloads.
    Avoids writing into the opsTools source repository.
    """
    if cache_dir_arg:
        p = Path(cache_dir_arg).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    # If an existing .opsig_cache exists outside repo, use it
    local_cache = Path.cwd() / ".opsig_cache"
    if local_cache.exists() and not is_inside_repo(local_cache):
        return local_cache.resolve()

    user_cache = (Path.home() / ".opstools" / "cache").resolve()
    user_cache.mkdir(parents=True, exist_ok=True)
    return user_cache


def load_yaml_file(path: Path) -> dict:
    """Loads a YAML file as a dictionary, returning {} if empty."""
    import yaml

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def resolve_trains_file(
    layout_path: Path,
    trains_file: Optional[Union[str, Path]] = None,
) -> Optional[Path]:
    """
    Resolves an optional separate trains YAML/CSV file for the given layout_path.
    Returns None if no separate trains file exists (legacy inline trains in layout.yaml).
    """
    if trains_file:
        return Path(trains_file).expanduser().resolve()

    base_dir = layout_path.parent
    candidates = [base_dir / "trains.yaml", base_dir / "trains.yml"]
    if layout_path.name.startswith("sample_"):
        candidates.append(base_dir / "sample_trains.yaml")
    if layout_path.suffix.lower() == ".csv":
        candidates.append(base_dir / "trains.csv")

    for cand in candidates:
        if cand.exists():
            return cand
    return None


def load_trains_file(path: Path) -> list:
    """Loads Train models from either YAML (dict with 'trains:' or bare list) or CSV."""
    from opstools.models.layout import Train

    if path.suffix.lower() == ".csv":
        from opstools.importers.csv_importer import import_trains_csv

        return import_trains_csv(path)

    import yaml

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    if raw is None:
        return []
    if isinstance(raw, list):
        raw_trains = raw
    elif isinstance(raw, dict):
        raw_trains = raw.get("trains", [])
    else:
        raise ValueError(f"Invalid trains YAML structure in {path}: expected mapping or list.")
    return [Train(**t) for t in raw_trains]


def load_layout_file(path: Path, trains_file: Optional[Union[str, Path]] = None):
    """Loads a Layout model from YAML or CSV, overlaying sibling/explicit trains file if present."""
    from opstools.models.layout import Layout

    if path.suffix.lower() == ".csv":
        from opstools.importers.csv_importer import import_layout_csv

        t_path = resolve_trains_file(path, trains_file)
        if t_path is not None and t_path.exists() and t_path.suffix.lower() == ".csv":
            return import_layout_csv(path, trains_path=t_path)
        layout = import_layout_csv(path, trains_path=None)
        if t_path is not None and t_path.exists():
            layout.trains = load_trains_file(t_path)
        return layout

    layout = Layout(**load_yaml_file(path))
    t_path = resolve_trains_file(path, trains_file)
    if t_path is not None and t_path.exists():
        layout.trains = load_trains_file(t_path)
    return layout


def load_roster_file(path: Path) -> list:
    """Loads rolling stock Car models from either YAML or CSV."""
    from opstools.models.roster import Car

    if path.suffix.lower() == ".csv":
        from opstools.importers.csv_importer import import_roster_csv

        return import_roster_csv(path)
    data = load_yaml_file(path)
    return [Car(**item) for item in data.get("cars", [])]


def load_traffic_bundle(path: Path) -> dict:
    """
    Loads waybills, empty_cars, bad_orders, and overlay_slips from either YAML or CSV
    (automatically loading sibling empty_cars.csv and bad_orders.csv when traffic is CSV).
    """
    from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord, OverlaySlipRecord

    if path.suffix.lower() == ".csv":
        from opstools.importers.csv_importer import (
            import_waybills_csv,
            import_empty_cars_csv,
            import_bad_orders_csv,
        )

        waybills = import_waybills_csv(path)
        empty_csv = path.parent / "empty_cars.csv"
        bo_csv = path.parent / "bad_orders.csv"
        empty_cars = import_empty_cars_csv(empty_csv) if empty_csv.exists() else []
        bad_orders = import_bad_orders_csv(bo_csv) if bo_csv.exists() else []
        return {
            "waybills": waybills,
            "empty_cars": empty_cars,
            "bad_orders": bad_orders,
            "overlay_slips": [],
        }

    data = load_yaml_file(path)
    return {
        "waybills": [WaybillRecord(**item) for item in data.get("waybills", [])],
        "empty_cars": [EmptyCarRecord(**item) for item in data.get("empty_cars", [])],
        "bad_orders": [BadOrderRecord(**item) for item in data.get("bad_orders", [])],
        "overlay_slips": [OverlaySlipRecord(**item) for item in data.get("overlay_slips", [])],
    }


def summarize_layout_dir(directory: Union[str, Path, None]) -> Dict[str, object]:
    """
    Cheap, failure-tolerant summary of a layout folder for the web home page.
    Returns railroad name, era, and station/train/car/waybill counts plus last-modified time.
    """
    import datetime as _dt

    summary: Dict[str, object] = {"ok": False}
    try:
        l_path, r_path, t_path = resolve_layout_files(layout_dir=str(directory) if directory else None)
        layout = load_layout_file(l_path)
        cars = load_roster_file(r_path) if r_path.exists() else []
        bundle = load_traffic_bundle(t_path) if t_path.exists() else {}
        mtimes = [
            p.stat().st_mtime
            for p in l_path.parent.iterdir()
            if p.is_file() and p.suffix.lower() in (".yaml", ".yml", ".csv")
        ]
        summary.update(
            {
                "ok": True,
                "railroad_name": getattr(layout, "railroad_name", "") or "",
                "era": getattr(layout, "era", "") or "",
                "stations": len(layout.stations),
                "trains": len(getattr(layout, "trains", []) or []),
                "cars": len(cars),
                "waybills": len((bundle or {}).get("waybills", []) or []),
                "modified": _dt.datetime.fromtimestamp(max(mtimes)).strftime("%Y-%m-%d") if mtimes else "",
            }
        )
    except Exception as exc:  # a broken layout should still show up as a card
        summary["error"] = str(exc)[:200]
    return summary
