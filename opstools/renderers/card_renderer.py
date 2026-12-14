from pathlib import Path
from typing import List, Optional
from jinja2 import Environment, FileSystemLoader

from opstools.models.roster import Car
from opstools.models.waybill import (
    WaybillRecord,
    EmptyCarRecord,
    BadOrderRecord,
    OverlaySlipRecord,
    WeighSlipRecord,
    CabooseCardRecord,
    build_four_cycle_waybills,
)

TEMPLATES_ROOT = Path(__file__).resolve().parent.parent / "templates"
TEMPLATE_DIR = TEMPLATES_ROOT / "cards"
_JINJA_ENV = Environment(
    loader=FileSystemLoader([str(TEMPLATE_DIR), str(TEMPLATES_ROOT)]),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


def get_jinja_env() -> Environment:
    return _JINJA_ENV


def _norm_label_pos(label_position: str) -> str:
    return "bottom" if (label_position or "").strip().lower() == "bottom" else "top"


def render_sleeve_backers(cars: List[Car], label_position: str = "top") -> str:
    """
    Renders 2.5" x 3.5" cardstock backer inserts for baseball card sleeves.
    Prints 9 cards per 8.5" x 11" page (3x3 grid) with cut guidelines.
    """
    env = get_jinja_env()
    template = env.get_template("sleeve_backer.html.j2")
    return template.render(cars=cars, label_position=_norm_label_pos(label_position))


def render_sleeve_labels(cars: List[Car], label_position: str = "top") -> str:
    """
    Renders 1" x 2-5/8" Avery Presta 94200 (or 5160/8160) adhesive labels for clear sleeves (30 per sheet).
    """
    env = get_jinja_env()
    template = env.get_template("sleeve_label.html.j2")
    return template.render(cars=cars, label_position=_norm_label_pos(label_position))


def render_prototype_waybills(
    waybills: List[WaybillRecord],
    size: str = "standard",
    cycles: int = 1,
    double_sided: bool = False,
    label_position: str = "top",
    home_road: Optional[str] = None,
    home_stations: Optional[List[str]] = None,
) -> str:
    """
    Renders prototype AAR freight waybills.
    By default sized for 2.5" x 3.5" baseball card sleeves (3x3 grid, 9 per sheet).
    If size is 'micromark' / '2x3' / 'mm', renders 2" x 3" Micro-Mark sized waybills (4x3 grid, 12 per sheet).
    If size is 'micromark-4cycle' / '4cycle' / '4-cycle' / '2x3-4cycle' or cycles == 4,
    renders 4-cycle foldover Micro-Mark waybills (6 per sheet), or 12/sheet duplex if double_sided=True.
    If size is 'micromark-4cycle-duplex' / '4cycle-duplex' / '4-cycle-duplex' / 'duplex-4cycle',
    renders double-sided 4-cycle duplex sheets (12 per sheet).
    """
    if size and size.lower() in ("micromark-4cycle-duplex", "4cycle-duplex", "4-cycle-duplex", "duplex-4cycle"):
        return render_micromark_4cycle_waybills(waybills, double_sided=True)
    if size and size.lower() in ("micromark-4cycle", "4cycle", "4-cycle", "2x3-4cycle"):
        return render_micromark_4cycle_waybills(waybills, double_sided=double_sided)
    if size and size.lower() in ("micromark", "2x3", "mm"):
        return render_micromark_waybills(waybills, cycles=cycles, double_sided=double_sided)
    if cycles == 4 or double_sided:
        return render_micromark_4cycle_waybills(waybills, double_sided=double_sided)
    env = get_jinja_env()
    template = env.get_template("prototype_waybill.html.j2")
    return template.render(
        waybills=waybills,
        label_position=_norm_label_pos(label_position),
        home_road=home_road,
        home_stations=home_stations,
    )


def render_micromark_waybills(
    waybills: List[WaybillRecord],
    cycles: int = 1,
    double_sided: bool = False,
) -> str:
    """
    Renders Micro-Mark sized AAR freight waybills (2.0" wide x 3.0" tall).
    Prints 12 cards per 8.5" x 11" page (4x3 grid) with cut guidelines, or
    6 4-cycle foldover cards per page (12/sheet duplex when double_sided=True) when cycles == 4.
    """
    if cycles == 4 or double_sided:
        return render_micromark_4cycle_waybills(waybills, double_sided=double_sided)
    env = get_jinja_env()
    template = env.get_template("micromark_waybill.html.j2")
    return template.render(waybills=waybills)


def render_micromark_4cycle_waybills(waybills: List[WaybillRecord], double_sided: bool = False) -> str:
    """
    Renders Micro-Mark 4-cycle freight waybills.
    Foldover mode (double_sided=False): 4.0" x 3.0" unfolded -> 2.0" x 3.0" folded (6 per sheet).
    Duplex mode (double_sided=True): 2.0" x 3.0" 4x3 grid (12 per sheet, front & mirrored back pages).
    """
    env = get_jinja_env()
    template = env.get_template("micromark_4cycle_waybill.html.j2")
    items = build_four_cycle_waybills(waybills)
    return template.render(waybills=waybills, four_cycle_items=items, double_sided=double_sided)


def render_empty_car_bills(
    empty_cars: List[EmptyCarRecord],
    size: str = "standard",
    label_position: str = "top",
) -> str:
    """
    Renders empty car / home route bills on yellow/manila stock.
    By default sized for 2.5" x 3.5" baseball card sleeves (3x3 grid, 9 per sheet).
    If size is 'micromark' / '2x3' / 'mm', renders 2" x 3" Micro-Mark sized bills (4x3 grid, 12 per sheet).
    """
    if size and size.lower() in ("micromark", "2x3", "mm"):
        return render_micromark_empty_car_bills(empty_cars)
    env = get_jinja_env()
    template = env.get_template("empty_car_bill.html.j2")
    return template.render(empty_cars=empty_cars, label_position=_norm_label_pos(label_position))


def render_micromark_empty_car_bills(empty_cars: List[EmptyCarRecord]) -> str:
    """
    Renders Micro-Mark sized SP Form 151 empty car bills (2.0" wide x 3.0" tall).
    Prints 12 cards per 8.5" x 11" page (4x3 grid) with cut guidelines.
    """
    env = get_jinja_env()
    template = env.get_template("micromark_empty_car_bill.html.j2")
    return template.render(empty_cars=empty_cars)


# Backwards compatibility alias
render_empty_car_waybills = render_empty_car_bills


def render_bad_orders(bad_orders: List[BadOrderRecord], label_position: str = "top") -> str:
    """
    Renders bad order slips with red/salmon styling.
    """
    env = get_jinja_env()
    template = env.get_template("bad_order_slip.html.j2")
    return template.render(bad_orders=bad_orders, label_position=_norm_label_pos(label_position))


def render_overlay_slips(overlay_slips: List[OverlaySlipRecord], label_position: str = "top") -> str:
    """
    Renders 2.5" x 3.5" special-action sleeve overlay slips
    (Diversion, Hold, Off-Spot, Stop-Off, Clean-Out) in a 3x3 Letter grid.
    """
    env = get_jinja_env()
    template = env.get_template("overlay_slip.html.j2")
    return template.render(overlay_slips=overlay_slips, label_position=_norm_label_pos(label_position))


def render_weigh_slips(
    weigh_slips: List[WeighSlipRecord],
    label_position: str = "top",
) -> str:
    """
    Renders 2.5" x 3.5" Track Scale Weigh Slips / Scale Tickets (Form 158, 9 per sheet).
    """
    env = get_jinja_env()
    template = env.get_template("weigh_slip.html.j2")
    return template.render(
        weigh_slips=weigh_slips,
        label_position=_norm_label_pos(label_position),
    )


def render_caboose_cards(
    cabooses: List[CabooseCardRecord],
    label_position: str = "top",
) -> str:
    """
    Renders 2.5" x 3.5" Caboose Assignment / Pool Cards (Form C-14, 9 per sheet).
    """
    env = get_jinja_env()
    template = env.get_template("caboose_card.html.j2")
    return template.render(
        cabooses=cabooses,
        label_position=_norm_label_pos(label_position),
    )


def render_duplex_calibration() -> str:
    """
    Renders the 2-page Front/Back Duplex Alignment & Scale Calibration Sheet.
    """
    env = get_jinja_env()
    template = env.get_template("duplex_calibration.html.j2")
    return template.render()
