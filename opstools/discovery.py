"""
Data discovery and layout directory resolution helpers for opsTools.
"""

from pathlib import Path
from typing import Optional, Tuple

# Fallback root sample_layout directory
REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_LAYOUT_DIR = REPO_ROOT / "sample_layout"


def resolve_layout_dir(dir_path: Optional[str] = None) -> Path:
    """
    Resolves the layout directory to use.
    If dir_path is provided, uses it.
    Otherwise checks:
      1. ./layout.yaml in current working directory -> Path.cwd()
      2. ./sample_layout in current working directory / repo root -> Path("sample_layout")
      3. Packaged sample_layout directory
    """
    if dir_path:
        p = Path(dir_path).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Layout directory not found: {dir_path}")
        return p

    cwd = Path.cwd()
    if (cwd / "layout.yaml").exists() or (cwd / "sample_layout.yaml").exists():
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
        l_path = Path(layout_file).resolve()
    else:
        if (base_dir / "layout.yaml").exists():
            l_path = base_dir / "layout.yaml"
        elif (base_dir / "sample_layout.yaml").exists():
            l_path = base_dir / "sample_layout.yaml"
        else:
            l_path = base_dir / "layout.yaml"

    # 2. Resolve roster file
    if roster_file:
        r_path = Path(roster_file).resolve()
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
        t_path = Path(traffic_file).resolve()
    else:
        if (base_dir / "traffic.yaml").exists():
            t_path = base_dir / "traffic.yaml"
        elif (base_dir / "traffic.csv").exists():
            t_path = base_dir / "traffic.csv"
        elif (base_dir / "sample_traffic.yaml").exists():
            t_path = base_dir / "sample_traffic.yaml"
        else:
            t_path = base_dir / "traffic.yaml"

    return l_path, r_path, t_path
