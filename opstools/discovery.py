"""
Data discovery, layout directory resolution, and output path helpers for opsTools.
"""

import os
from pathlib import Path
from typing import Optional, Tuple, Union

# Fallback root sample_layout directory and repository root
REPO_ROOT = Path(__file__).resolve().parent.parent
_BUNDLED_SAMPLE_LAYOUT = Path(__file__).resolve().parent / "sample_layout"
SAMPLE_LAYOUT_DIR = _BUNDLED_SAMPLE_LAYOUT if _BUNDLED_SAMPLE_LAYOUT.exists() else (REPO_ROOT / "sample_layout")
USER_DEFAULT_OUTPUT_DIR = Path.home() / ".opstools" / "output"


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
       `~/.opstools/output` (strictly preventing output from generating into the source tree).
    """
    # 1. Explicit CLI out_dir
    if out_dir:
        p = Path(out_dir).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    # 2. Environment variable
    env_out = os.environ.get("OPSTOOLS_OUTPUT_DIR") or os.environ.get("OPS_OUTPUT_DIR")
    if env_out:
        p = Path(env_out).expanduser().resolve()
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
        p.mkdir(parents=True, exist_ok=True)
        return p

    # 4. If layout_dir was explicitly passed or resolved outside the source repo
    if layout_dir:
        base = Path(layout_dir).expanduser().resolve()
        if not is_inside_repo(base):
            p = base / "output"
            p.mkdir(parents=True, exist_ok=True)
            return p

    cwd = Path.cwd().resolve()
    # 5. If current working directory is outside the repo
    if not is_inside_repo(cwd):
        p = cwd / "output"
        p.mkdir(parents=True, exist_ok=True)
        return p

    # 6. Fallback outside the source tree: ~/.opstools/output
    fallback = USER_DEFAULT_OUTPUT_DIR.resolve()
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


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


def load_layout_file(path: Path):
    """Loads a Layout model from either YAML or CSV (plus sibling trains.csv if present)."""
    from opstools.models.layout import Layout

    if path.suffix.lower() == ".csv":
        from opstools.importers.csv_importer import import_layout_csv

        trains_csv = path.parent / "trains.csv"
        return import_layout_csv(path, trains_path=trains_csv if trains_csv.exists() else None)
    return Layout(**load_yaml_file(path))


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
