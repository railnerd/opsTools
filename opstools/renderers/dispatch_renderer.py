from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from opstools.models.timetable import (
    EmployeeTimetable,
    DispatcherTrainSheet,
    Form19OrderSheet,
    ClearanceCardSheet,
    TrackWarrantSheet,
)

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
_JINJA_ENV = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


def _get_jinja_env() -> Environment:
    return _JINJA_ENV


def render_employee_timetable(timetable: EmployeeTimetable, half_sheet: bool = False) -> str:
    """
    Renders an Employee Timetable (ETT No. 154) as HTML.
    Supports standard Letter and narrow 4.25" x 11" timetable half-sheet format.
    """
    env = _get_jinja_env()
    template = env.get_template("dispatch/employee_timetable.html.j2")
    return template.render(timetable=timetable, half_sheet=half_sheet)


def render_dispatcher_train_sheet(sheet: DispatcherTrainSheet) -> str:
    """
    Renders the Dispatcher's Train Sheet (SP Form 2611) as HTML.
    """
    env = _get_jinja_env()
    template = env.get_template("dispatch/dispatcher_train_sheet.html.j2")
    return template.render(sheet=sheet)


def render_train_orders_form19(sheet: Form19OrderSheet) -> str:
    """
    Renders blank Form 19 Train Order pads (2 per Letter page).
    """
    env = _get_jinja_env()
    template = env.get_template("dispatch/train_order_form19.html.j2")
    return template.render(sheet=sheet)


def render_clearance_form_a(sheet: ClearanceCardSheet) -> str:
    """
    Renders blank Clearance Card (Form A) slips (4 per Letter page).
    """
    env = _get_jinja_env()
    template = env.get_template("dispatch/clearance_form_a.html.j2")
    return template.render(sheet=sheet)


def render_track_warrant(sheet: TrackWarrantSheet) -> str:
    """
    Renders blank Track Warrant forms (GCOR Rule 14).
    Supports 2-up half-sheets (8.5" x 5.5") and 1-up full sheets (8.5" x 11").
    """
    env = _get_jinja_env()
    template = env.get_template("dispatch/track_warrant.html.j2")
    return template.render(sheet=sheet)

