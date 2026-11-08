from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from opstools.models.switchlist import SwitchListSheet

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates" / "switch_lists"


def get_switch_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render_switch_list(sheet: SwitchListSheet, half_sheet: bool = False) -> str:
    """
    Renders a prototypical conductor switch list.
    If half_sheet is True, renders two 5.5" x 8.5" switch lists on a Letter sheet (Conductor + Engineman copy).
    Otherwise renders full-sheet SP Form 2603.
    """
    env = get_switch_env()
    template_name = "switch_list_half_sheet.html.j2" if half_sheet else "switch_list_sp_style.html.j2"
    template = env.get_template(template_name)
    return template.render(sheet=sheet)
