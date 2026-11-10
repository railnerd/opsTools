from pathlib import Path
from typing import List, Optional, Union
from jinja2 import Environment, FileSystemLoader

from opstools.models.switchlist import SwitchListSheet, YardListSheet

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates" / "switch_lists"


def get_switch_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )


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
