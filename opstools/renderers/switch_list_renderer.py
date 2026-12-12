from pathlib import Path
from typing import List, Union
from jinja2 import Environment, FileSystemLoader

from opstools.models.switchlist import (
    SwitchListSheet,
    YardListSheet,
    CarFloatManifest,
    MoleStagingSheet,
    LayoutInventorySheet,
    PairsListSheet,
)

TEMPLATES_ROOT = Path(__file__).resolve().parent.parent / "templates"
TEMPLATE_DIR = TEMPLATES_ROOT / "switch_lists"
_JINJA_ENV = Environment(
    loader=FileSystemLoader([str(TEMPLATES_ROOT), str(TEMPLATE_DIR)]),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


def get_switch_env() -> Environment:
    return _JINJA_ENV


def render_switch_list(
    sheet: Union[SwitchListSheet, List[SwitchListSheet]],
    half_sheet: bool = False,
) -> str:
    """
    Renders a prototypical conductor switch list.
    If half_sheet is True, renders tall & narrow 4.25" x 11" timetable switch lists (up to 2 trains side-by-side per Letter sheet).
    Otherwise renders full-sheet SP Form 2603.
    """
    env = get_switch_env()
    sheets = sheet if isinstance(sheet, list) else [sheet]
    primary_sheet = sheets[0]
    if half_sheet:
        template = env.get_template("switch_list_half_sheet.html.j2")
        return template.render(sheet=primary_sheet, sheets=sheets)
    else:
        template = env.get_template("switch_list_sp_style.html.j2")
        return template.render(sheet=primary_sheet, sheets=sheets)


def render_yard_list(sheet: YardListSheet) -> str:
    """
    Renders a prototypical Yardmaster's Report & Classification Sheet (SP Form 2605).
    """
    env = get_switch_env()
    template = env.get_template("switch_list_yard.html.j2")
    return template.render(sheet=sheet)


def render_car_float_manifest(manifest: Union[CarFloatManifest, List[CarFloatManifest]]) -> str:
    """
    Renders a prototypical Marine Car Float Transfer Manifest (Form 3201).
    Supports a single manifest or a multi-page packet for all scheduled marine transfers.
    """
    env = get_switch_env()
    manifests = manifest if isinstance(manifest, list) else [manifest]
    primary_manifest = manifests[0]
    template = env.get_template("marine/car_float_manifest.html.j2")
    return template.render(manifest=primary_manifest, manifests=manifests)


def render_mole_staging_sheet(sheet: MoleStagingSheet) -> str:
    """
    Renders a prototypical Active Staging Yardmaster & Lineup Sheet (Form 2610).
    """
    env = get_switch_env()
    template = env.get_template("staging/mole_staging_sheet.html.j2")
    return template.render(sheet=sheet)


def render_inventory_sheet(sheet: LayoutInventorySheet) -> str:
    """
    Renders a track-by-track Layout Car Inventory & Capacity Audit sheet (Form 2608).
    """
    env = get_switch_env()
    template = env.get_template("switch_lists/layout_inventory.html.j2")
    return template.render(sheet=sheet)


def render_pairs_list(sheet: PairsListSheet) -> str:
    """
    Renders an Agent's Shipper-Consignee Pairs List & Traffic Matrix (Form 2612).
    """
    env = get_switch_env()
    template = env.get_template("switch_lists/pairs_list.html.j2")
    return template.render(sheet=sheet)
