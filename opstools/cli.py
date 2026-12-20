import argparse
import sys
import shutil
from pathlib import Path
from typing import Optional
import yaml

from opstools.models.roster import Car
from opstools.models.layout import Layout
from opstools.models.waybill import (
    WaybillRecord,
    EmptyCarRecord,
    BadOrderRecord,
    default_overlay_slips,
    default_mow_waybills,
    build_weigh_slips,
    build_caboose_cards,
    infer_home_road_code,
)
from opstools.renderers.card_renderer import (
    render_sleeve_backers,
    render_sleeve_labels,
    render_prototype_waybills,
    render_micromark_waybills,
    render_micromark_4cycle_waybills,
    render_empty_car_bills,
    render_micromark_empty_car_bills,
    render_bad_orders,
    render_overlay_slips,
    render_weigh_slips,
    render_caboose_cards,
    render_duplex_calibration,
)
from opstools.renderers.switch_list_renderer import (
    render_switch_list,
    render_yard_list,
    render_car_float_manifest,
    render_mole_staging_sheet,
    render_inventory_sheet,
    render_pairs_list,
)
from opstools.renderers.dispatch_renderer import (
    render_employee_timetable,
    render_dispatcher_train_sheet,
    render_train_orders_form19,
    render_clearance_form_a,
    render_track_warrant,
)
from opstools.renderers.topology_renderer import render_layout_topology
from opstools.renderers.pdf_renderer import (
    render_html_to_pdf,
    export_html_batch_to_pdfs,
    PDFBackendError,
    SUPPORTED_PDF_ENGINES,
)
from opstools.engine.ops_engine import OpsEngine
from opstools.engine.timetable_engine import TimetableEngine
from opstools.engine.traffic_generator import (
    generate_local_traffic,
    generate_bridge_traffic,
    merge_traffic_bundles,
)
from opstools.importers.opsig import (
    OPSIG_URLS,
    fetch_opsig_region,
    load_opsig_file,
    search_opsig,
    generate_traffic_from_opsig,
)
from opstools.discovery import (
    resolve_layout_files,
    resolve_output_file,
    resolve_output_dir,
    resolve_cache_dir,
    load_yaml_file,
    load_layout_file,
    load_roster_file as _shared_load_roster_file,
    load_traffic_bundle,
    SAMPLE_LAYOUT_DIR,
)
from opstools.importers.csv_importer import (
    import_roster_csv,
    import_waybills_csv,
    import_empty_cars_csv,
    import_bad_orders_csv,
    import_trains_csv,
    import_layout_csv,
    export_layout_tracks_csv,
    export_trains_csv,
    export_roster_csv,
    export_waybills_csv,
    export_empty_cars_csv,
    export_bad_orders_csv,
)
from opstools.validator import validate_files

INIT_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates" / "init"
DATA_DIR = SAMPLE_LAYOUT_DIR


def _get_layout(args) -> Optional[Layout]:
    """Helper to lazily load Layout model from resolved layout files if available."""
    try:
        layout_path, _, _ = resolve_layout_files(
            layout_dir=getattr(args, "layout_dir", None),
            layout_file=getattr(args, "layout", None),
        )
        if layout_path.exists():
            return load_layout_file(layout_path)
    except Exception:
        pass
    return None


def _resolve_out(args, default_filename: str, layout: Optional[Layout] = None) -> Path:
    """Helper to resolve destination output path across commands."""
    if layout is None:
        layout = _get_layout(args)
    return resolve_output_file(
        default_filename=default_filename,
        output_arg=getattr(args, "output", None),
        out_dir_arg=getattr(args, "out_dir", None),
        layout_dir_arg=getattr(args, "layout_dir", None),
        layout=layout,
    )


def _write_output(html: str, out: Path, args) -> Path:
    """Write rendered HTML to disk, or render directly to PDF when --pdf / .pdf is requested."""
    wants_pdf = getattr(args, "pdf", False) or out.suffix.lower() == ".pdf"
    if not wants_pdf:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        return out

    if out.suffix.lower() == ".pdf":
        pdf_path = out
    elif getattr(args, "output", None):
        # Explicit .html output path paired with --pdf: write both HTML and sibling PDF
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        pdf_path = out.with_suffix(".pdf")
    else:
        pdf_path = out.with_suffix(".pdf")

    try:
        return render_html_to_pdf(
            html,
            pdf_path,
            engine=getattr(args, "pdf_engine", "auto"),
        )
    except PDFBackendError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


def load_yaml(path: Path):
    return load_yaml_file(path)


def load_roster_file(path: Path):
    return _shared_load_roster_file(path)


def load_waybills_file(path: Path):
    return load_traffic_bundle(path)["waybills"]


def _load_ops_engine(args) -> tuple:
    """Loads resolved layout, roster, and traffic models and constructs an OpsEngine."""
    layout_path, roster_path, traffic_path = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
        traffic_file=args.traffic,
    )
    layout = load_layout_file(layout_path)
    cars = load_roster_file(roster_path)
    traffic = load_traffic_bundle(traffic_path)
    engine = OpsEngine(
        layout=layout,
        cars=cars,
        waybills=traffic["waybills"],
        empty_cars=traffic["empty_cars"],
        bad_orders=traffic["bad_orders"],
    )
    return layout, engine


def _load_opsig_records(file_arg: str = None, cache_dir: Path = None):
    """Loads OpSIG records from a specified file, cached regional files, or built-in sample DB."""
    if file_arg:
        return load_opsig_file(Path(file_arg))

    c_dir = resolve_cache_dir(cache_dir)
    cached_files = sorted(c_dir.glob("OpSig*.txt")) if c_dir.exists() else []
    if cached_files:
        records = []
        for cf in cached_files:
            records.extend(load_opsig_file(cf))
        return records

    return load_opsig_file(DATA_DIR / "sample_opsig_db.txt")


def cmd_init(args):
    target = Path(args.dir)
    target.mkdir(parents=True, exist_ok=True)

    if getattr(args, "sample", False):
        # Populate with rich Southern Pacific Coast Division sample data
        sample_files = [
            ("sample_layout.yaml", "layout.yaml"),
            ("sample_roster.yaml", "roster.yaml"),
            ("sample_roster.csv", "roster.csv"),
            ("sample_traffic.yaml", "traffic.yaml"),
        ]
        for src_name, dst_name in sample_files:
            src = SAMPLE_LAYOUT_DIR / src_name
            dst = target / dst_name
            if not dst.exists() or args.force:
                shutil.copyfile(src, dst)
                print(f"Created: {dst}")
            else:
                print(f"Skipped (already exists): {dst}")
        print(f"\nInitialized opsTools rich sample layout in '{target}'.")
    else:
        # Create a clean, commented starter template for the user's layout
        template_files = ["layout.yaml", "roster.yaml", "traffic.yaml"]
        for tf in template_files:
            src = INIT_TEMPLATES_DIR / tf
            dst = target / tf
            if not dst.exists() or args.force:
                shutil.copyfile(src, dst)
                print(f"Created: {dst}")
            else:
                print(f"Skipped (already exists): {dst}")
        print(f"\nInitialized fresh layout starter templates in '{target}'.")

    print(f"\nInitialized workspace in '{target}'.")

    if getattr(args, "csv", False):
        layout_path, roster_path, traffic_path = resolve_layout_files(layout_dir=str(target))
        layout_obj = load_layout_file(layout_path)
        cars_list = load_roster_file(roster_path)
        traffic_bundle = load_traffic_bundle(traffic_path)
        export_layout_tracks_csv(layout_obj, target / "layout_tracks.csv")
        export_trains_csv(layout_obj.trains, target / "trains.csv")
        export_roster_csv(cars_list, target / "roster.csv")
        export_waybills_csv(traffic_bundle["waybills"], target / "waybills.csv")
        export_empty_cars_csv(traffic_bundle["empty_cars"], target / "empty_cars.csv")
        export_bad_orders_csv(traffic_bundle["bad_orders"], target / "bad_orders.csv")
        print(f"Exported starter CSV spreadsheets (layout_tracks.csv, trains.csv, roster.csv, waybills.csv, empty_cars.csv, bad_orders.csv) to '{target}'.")

    print("\nYou can now run:")
    print(f"  ops validate --layout-dir {target}")
    print(f"  ops switchlist --layout-dir {target} --all")
    print(f"  ops serve --layout-dir {target}")


def cmd_cards_all(args):
    """Render both sleeve backers and labels (or the specific sub-command if selected)."""
    sub = getattr(args, "cards_sub", None)
    if sub == "backer":
        cmd_cards_backer(args)
    elif sub == "label":
        cmd_cards_label(args)
    else:
        cmd_cards_backer(args)
        cmd_cards_label(args)


def cmd_cards_backer(args):
    layout = _get_layout(args)
    _, roster_path, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), roster_file=args.roster)
    cars = load_roster_file(roster_path)
    label_pos = getattr(args, "label_position", "top")
    html = render_sleeve_backers(cars, label_position=label_pos)
    out = _resolve_out(args, "sleeve_backers.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered {len(cars)} sleeve backers to: {written}")


def cmd_cards_label(args):
    layout = _get_layout(args)
    _, roster_path, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), roster_file=args.roster)
    cars = load_roster_file(roster_path)
    label_pos = getattr(args, "label_position", "top")
    html = render_sleeve_labels(cars, label_position=label_pos)
    out = _resolve_out(args, "sleeve_labels.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered {len(cars)} sleeve labels ({label_pos}) to: {written}")


def cmd_waybills(args):
    layout_path, _, traffic_path = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        traffic_file=args.traffic,
    )
    layout = load_layout_file(layout_path) if layout_path.exists() else None
    waybills = load_waybills_file(traffic_path)
    if getattr(args, "mow", False):
        mow_bills = [w for w in waybills if w.is_mow]
        waybills = mow_bills if mow_bills else default_mow_waybills(
            f"{layout.stations[0].name}, CA" if (layout and layout.stations) else "Guadalupe, CA"
        )

    is_double_sided = (
        getattr(args, "double_sided", False)
        or getattr(args, "size", "standard") in ("micromark-4cycle-duplex", "4cycle-duplex")
    )
    is_four_cycle = (
        is_double_sided
        or getattr(args, "four_cycle", False)
        or getattr(args, "cycles", 1) == 4
        or getattr(args, "size", "standard") in ("micromark-4cycle", "4cycle")
    )
    is_micromark = getattr(args, "micromark", False) or getattr(args, "size", "standard") in ("micromark", "2x3")
    if is_double_sided:
        default_filename = "micromark_4cycle_duplex_waybills.html"
        render_fn = lambda wbs: render_micromark_4cycle_waybills(wbs, double_sided=True)
        size_label = 'Micro-Mark 4-cycle double-sided (2"x3") '
    elif is_four_cycle:
        default_filename = "micromark_4cycle_waybills.html"
        render_fn = render_micromark_4cycle_waybills
        size_label = 'Micro-Mark 4-cycle (2"x3") '
    elif is_micromark:
        default_filename = "micromark_waybills.html"
        render_fn = render_micromark_waybills
        size_label = 'Micro-Mark (2"x3") '
    else:
        default_filename = "prototype_waybills.html"
        label_pos = getattr(args, "label_position", "top")
        home_road = infer_home_road_code(layout.railroad_name) if layout else None
        home_stations = [s.name for s in layout.stations] if layout else None
        render_fn = lambda wbs: render_prototype_waybills(
            wbs,
            label_position=label_pos,
            home_road=home_road,
            home_stations=home_stations,
        )
        size_label = "prototype "

    out = _resolve_out(args, default_filename, layout=layout)

    per_out_arg = getattr(args, "perishable_output", None)
    if getattr(args, "separate_perishable", False) or per_out_arg:
        std_wbs = [w for w in waybills if not w.is_perishable]
        per_wbs = [w for w in waybills if w.is_perishable]
        if per_out_arg:
            out_std = out
            out_per = resolve_output_file(
                default_filename=f"{out.stem}_perishable.html",
                output_arg=per_out_arg,
                out_dir_arg=getattr(args, "out_dir", None),
                layout_dir_arg=getattr(args, "layout_dir", None),
                layout=layout,
            )
        else:
            out_std = out.with_name(f"{out.stem}_standard{out.suffix}")
            out_per = out.with_name(f"{out.stem}_perishable{out.suffix}")
        written_std = _write_output(render_fn(std_wbs), out_std, args)
        written_per = _write_output(render_fn(per_wbs), out_per, args)
        print(f"Rendered {len(std_wbs)} standard {size_label}freight waybills (White Paper) to: {written_std}")
        print(f"Rendered {len(per_wbs)} perishable {size_label}reefer waybills (Pink Paper) to: {written_per}")
        return

    wb_filter = getattr(args, "filter", "all")
    if wb_filter == "standard":
        waybills = [w for w in waybills if not w.is_perishable]
    elif wb_filter == "perishable":
        waybills = [w for w in waybills if w.is_perishable]

    html = render_fn(waybills)
    written = _write_output(html, out, args)
    desc = f" ({wb_filter.upper()} only)" if wb_filter != "all" else ""
    print(f"Successfully rendered {len(waybills)} {size_label}waybills{desc} to: {written}")


def cmd_empty_bills(args):
    layout = _get_layout(args)
    _, _, traffic_path = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), traffic_file=args.traffic)
    empty_cars = load_traffic_bundle(traffic_path)["empty_cars"]

    is_micromark = getattr(args, "micromark", False) or getattr(args, "size", "standard") in ("micromark", "2x3")
    default_filename = "micromark_empty_car_bills.html" if is_micromark else "empty_car_bills.html"
    label_pos = getattr(args, "label_position", "top")
    if is_micromark:
        html = render_micromark_empty_car_bills(empty_cars)
    else:
        html = render_empty_car_bills(empty_cars, label_position=label_pos)
    size_label = 'Micro-Mark (2"x3") ' if is_micromark else ""
    out = _resolve_out(args, default_filename, layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered {len(empty_cars)} {size_label}empty car bills to: {written}")


def cmd_bad_orders(args):
    layout = _get_layout(args)
    _, _, traffic_path = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), traffic_file=args.traffic)
    bad_orders = load_traffic_bundle(traffic_path)["bad_orders"]
    html = render_bad_orders(bad_orders, label_position=getattr(args, "label_position", "top"))
    out = _resolve_out(args, "bad_order_slips.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered {len(bad_orders)} bad order slips to: {written}")


def cmd_overlay_slips(args):
    layout = _get_layout(args)
    _, _, traffic_path = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), traffic_file=args.traffic)
    slips = load_traffic_bundle(traffic_path).get("overlay_slips") or []
    if not slips:
        default_stn = layout.stations[0].name if (layout and layout.stations) else "Guadalupe"
        slips = default_overlay_slips(default_stn)
    slip_filter = getattr(args, "type", "all")
    if slip_filter and slip_filter != "all":
        slips = [s for s in slips if (s.slip_type.value if hasattr(s.slip_type, "value") else s.slip_type) == slip_filter]
    html = render_overlay_slips(slips, label_position=getattr(args, "label_position", "top"))
    out = _resolve_out(args, "overlay_slips.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered {len(slips)} sleeve overlay slips to: {written}")


def cmd_weigh_slips(args):
    layout = _get_layout(args)
    _, _, traffic_path = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), traffic_file=args.traffic)
    waybills = load_waybills_file(traffic_path)
    default_stn = layout.stations[0].name if (layout and layout.stations) else "Guadalupe"
    slips = build_weigh_slips(waybills, default_scale_station=default_stn)
    html = render_weigh_slips(slips, label_position=getattr(args, "label_position", "top"))
    out = _resolve_out(args, "weigh_slips.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered {len(slips)} track scale weigh slips to: {written}")


def cmd_caboose_cards(args):
    layout_path, roster_path, _ = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
    )
    layout = load_layout_file(layout_path) if layout_path.exists() else None
    cars = load_roster_file(roster_path) if roster_path.exists() else []
    home_road = infer_home_road_code(layout.railroad_name) if layout else "SP"
    home_term = f"{layout.stations[0].name} Yard" if (layout and layout.stations) else "Guadalupe Yard"
    cards = build_caboose_cards(cars, layout.trains if layout else [], home_road=home_road or "SP", home_terminal=home_term)
    html = render_caboose_cards(cards, label_position=getattr(args, "label_position", "top"))
    out = _resolve_out(args, "caboose_cards.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered {len(cards)} caboose assignment cards to: {written}")


def cmd_pairs_list(args):
    layout, engine = _load_ops_engine(args)
    sheet = engine.generate_pairs_list(date=getattr(args, "date", None))
    html = render_pairs_list(sheet)
    out = _resolve_out(args, "pairs_list.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully generated shipper-consignee pairs list ({sheet.total_pairs} pairs, {sheet.total_waybills} waybills) to: {written}")


def cmd_calibration(args):
    layout = _get_layout(args)
    html = render_duplex_calibration()
    out = _resolve_out(args, "duplex_calibration.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully rendered duplex alignment & scale calibration sheet to: {written}")


def cmd_switchlist(args):
    layout, engine = _load_ops_engine(args)

    out = _resolve_out(args, "switch_list.html", layout=layout)

    if getattr(args, "all", False):
        sheets = engine.generate_all_switch_lists()
        html = render_switch_list(sheets, half_sheet=args.half_sheet)
        written = _write_output(html, out, args)
        total_moves = sum(len(s.moves) for s in sheets)
        print(f"Successfully generated switch list packet ({len(sheets)} trains, {total_moves} moves) to: {written}")
    else:
        sheet = engine.generate_switch_list(
            train_id=args.train,
            engine=args.engine,
            conductor=args.conductor,
        )
        html = render_switch_list(sheet, half_sheet=args.half_sheet)
        written = _write_output(html, out, args)
        print(f"Successfully generated switch list ({len(sheet.moves)} moves) to: {written}")


def cmd_yardlist(args):
    layout, engine = _load_ops_engine(args)

    sheet = engine.generate_yard_list(
        yard_station=args.station,
        yardmaster=args.yardmaster or "F. K. Harmon",
        shift=args.shift or "1st Trick (07:00 - 15:00)",
    )

    html = render_yard_list(sheet)
    out = _resolve_out(args, "yard_list.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully generated yardmaster classification sheet ({len(sheet.classifications)} cuts) to: {written}")


def cmd_inventory(args):
    layout, engine = _load_ops_engine(args)
    sheet = engine.generate_inventory_audit(date=getattr(args, "date", None))
    html = render_inventory_sheet(sheet)
    out = _resolve_out(args, "inventory_audit.html", layout=layout)
    written = _write_output(html, out, args)
    print(
        f"Layout Inventory Audit ({sheet.total_spotted_cars} spotted / "
        f"{sheet.total_roster_cars} roster across {sheet.total_tracks} tracks, "
        f"{len(sheet.alerts)} alerts) -> {written}"
    )
    for alert in sheet.alerts:
        print(f"  [{alert.severity}] {alert.alert_type}: {alert.message}")


def cmd_float_manifest(args):
    layout, engine = _load_ops_engine(args)

    if not layout.has_car_float:
        print(f"Error: No car float track or marine transfer specified in layout '{layout.railroad_name}'.", file=sys.stderr)
        sys.exit(1)

    out = _resolve_out(args, "car_float_manifest.html", layout=layout)

    if getattr(args, "all", False):
        manifests = engine.generate_all_car_float_manifests(date=getattr(args, "date", None))
        html = render_car_float_manifest(manifests)
        written = _write_output(html, out, args)
        print(f"Successfully generated Car Float Packet ({len(manifests)} marine transfers) to: {written}")
        return

    transfer_query = getattr(args, "transfer", None) or getattr(args, "voyage", None)

    manifest = engine.generate_car_float_manifest(
        track_name=args.track,
        transfer=transfer_query,
        float_name=args.float_name if args.float_name != "SP Float No. 18" else None,
        tugboat=args.tugboat if args.tugboat != "Tug 'Sea Wolf'" else None,
        date=getattr(args, "date", None),
        departure_time=args.time if args.time != "08:15 AM" else None,
    )

    html = render_car_float_manifest(manifest)
    written = _write_output(html, out, args)
    transfer_label = f" [Transfer #{manifest.transfer_id}]" if manifest.transfer_id else ""
    print(f"Successfully generated Car Float Manifest ({manifest.float_name} @ {manifest.apron_track}{transfer_label}) to: {written}")


def cmd_mole_sheet(args):
    layout, engine = _load_ops_engine(args)

    if not layout.has_staging:
        print(f"Error: No staging tracks specified in layout '{layout.railroad_name}'.", file=sys.stderr)
        sys.exit(1)

    sheet = engine.generate_mole_staging_sheet(
        staging_station=args.station,
        date=getattr(args, "date", None),
        mole_operator=args.operator or "Active Staging Yardmaster (\"The Mole\")",
    )

    html = render_mole_staging_sheet(sheet)
    out = _resolve_out(args, "active_staging_sheet.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully generated Active Staging Sheet ({len(sheet.tracks)} staging tracks) to: {written}")


def cmd_timetable(args):
    layout_path, _, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), layout_file=args.layout)
    layout = load_layout_file(layout_path)
    engine = TimetableEngine(layout)
    tt = engine.generate_employee_timetable(
        timetable_number=getattr(args, "number", "154"),
        effective_date=getattr(args, "effective", None),
    )
    half = getattr(args, "half_sheet", False)
    html = render_employee_timetable(tt, half_sheet=half)
    out = _resolve_out(args, "employee_timetable.html", layout=layout)
    written = _write_output(html, out, args)
    fmt = "Half-Sheet (4.25x11)" if half else "Full-Sheet"
    print(f"Successfully generated Employee Timetable No. {tt.timetable_number} ({fmt}) to: {written}")


def cmd_train_sheet(args):
    layout_path, _, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), layout_file=args.layout)
    layout = load_layout_file(layout_path)
    engine = TimetableEngine(layout)
    date_str = getattr(args, "date", None)
    dispatcher = getattr(args, "dispatcher", None)
    sheet = engine.generate_dispatcher_train_sheet(date_str=date_str, dispatcher=dispatcher)
    html = render_dispatcher_train_sheet(sheet)
    out = _resolve_out(args, "dispatcher_train_sheet.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully generated Dispatcher's Train Sheet (Form 2611) to: {written}")


def cmd_train_orders(args):
    layout_path, _, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), layout_file=args.layout)
    layout = load_layout_file(layout_path)
    engine = TimetableEngine(layout)
    date_str = getattr(args, "date", "")
    sheets = getattr(args, "sheets", 2)
    order_sheet = engine.generate_form19_order_sheet(date_str=date_str, count_orders=sheets * 2)
    html = render_train_orders_form19(order_sheet)
    out = _resolve_out(args, "train_orders_form19.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully generated {len(order_sheet.orders)} blank Form 19 Train Order slips ({sheets} sheets) to: {written}")


def cmd_clearance(args):
    layout_path, _, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), layout_file=args.layout)
    layout = load_layout_file(layout_path)
    engine = TimetableEngine(layout)
    date_str = getattr(args, "date", None)
    sheets = getattr(args, "sheets", 1)
    clearance_sheet = engine.generate_clearance_card_sheet(date_str=date_str, count_cards=sheets * 4)
    html = render_clearance_form_a(clearance_sheet)
    out = _resolve_out(args, "clearance_form_a.html", layout=layout)
    written = _write_output(html, out, args)
    print(f"Successfully generated {len(clearance_sheet.cards)} blank Clearance Cards Form A ({sheets} sheets) to: {written}")


def cmd_track_warrant(args):
    layout_path, _, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), layout_file=args.layout)
    layout = load_layout_file(layout_path)
    engine = TimetableEngine(layout)
    sheets = getattr(args, "sheets", 1)
    full_sheet = getattr(args, "full_sheet", False)
    warrant_sheet = engine.generate_track_warrant_sheet(sheet_count=sheets, full_sheet=full_sheet)
    html = render_track_warrant(warrant_sheet)
    out = _resolve_out(args, "track_warrants.html", layout=layout)
    written = _write_output(html, out, args)
    mode_str = "Full-Sheet" if full_sheet else "Half-Sheet (2 per page)"
    print(f"Successfully generated {len(warrant_sheet.warrants)} blank Track Warrant forms ({mode_str}, {sheets} sheets) to: {written}")


def cmd_topology(args):
    layout_path, _, _ = resolve_layout_files(layout_dir=getattr(args, "layout_dir", None), layout_file=args.layout)
    layout = load_layout_file(layout_path)
    fmt = getattr(args, "format", "html").lower()
    if getattr(args, "pdf", False) and fmt != "html":
        print(f"Error: --pdf is only supported for HTML topology output (got --format {fmt}).", file=sys.stderr)
        sys.exit(1)
    content = render_layout_topology(layout, format=fmt)

    ext_map = {
        "html": "layout_topology.html",
        "svg": "layout_topology.svg",
        "mermaid": "layout_topology.mmd",
        "mmd": "layout_topology.mmd",
    }
    default_name = ext_map.get(fmt, "layout_topology.html")
    out = _resolve_out(args, default_name, layout=layout)
    if fmt == "html":
        written = _write_output(content, out, args)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        written = out
    print(f"Successfully generated Layout Topology ({fmt.upper()}) to: {written}")



def cmd_opsig_fetch(args):
    regions = list(OPSIG_URLS.keys()) if args.region == "all" else [args.region.lower()]
    cache_dir = resolve_cache_dir(getattr(args, "cache_dir", None))
    for reg in regions:
        print(f"Downloading OpSIG region '{reg.upper()}' from {OPSIG_URLS[reg]}...")
        path = fetch_opsig_region(region=reg, cache_dir=cache_dir, force=args.force)
        records = load_opsig_file(path)
        print(f"  Saved {path} ({len(records)} industries)")


def cmd_opsig_search(args):
    records = _load_opsig_records(args.file, cache_dir=getattr(args, "cache_dir", None))
    matches = search_opsig(
        records,
        commodity=args.commodity,
        state=args.state,
        railroad=args.railroad,
        direction=args.direction,
        max_year=args.max_year,
        min_year=args.min_year,
        prototype_only=not args.include_model_rr,
        limit=args.limit,
    )
    print(f"Found {len(matches)} matching OpSIG industries (out of {len(records)} loaded):\n")
    print(f"{'ERA':<6} {'DIR':<4} {'RR':<8} {'LOCATION':<22} {'INDUSTRY':<32} {'COMMODITY'}")
    print("-" * 105)
    for m in matches:
        loc = f"{m.city}, {m.state}"
        print(f"{m.era:<6} {m.direction or '-':<4} {m.clean_railroad:<8} {loc[:21]:<22} {m.industry_name[:31]:<32} {m.commodity}")


def cmd_opsig_generate(args):
    records = _load_opsig_records(args.file, cache_dir=getattr(args, "cache_dir", None))
    layout_path, roster_path, _ = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
    )

    layout = load_layout_file(layout_path)
    cars = load_roster_file(roster_path)

    if getattr(args, "include_empty", None) is None:
        include_empty = bool(args.per_car and args.per_car >= 2)
    else:
        include_empty = args.include_empty

    traffic = generate_traffic_from_opsig(
        layout=layout,
        opsig_records=records,
        cars=cars,
        count=args.count,
        per_car=args.per_car,
        include_empty=include_empty,
        max_year=args.max_year,
        seed=args.seed,
    )
    waybills = traffic["waybills"]
    empty_cars = traffic["empty_cars"]

    out = _resolve_out(args, "opsig_waybills.html", layout=layout)
    out.parent.mkdir(parents=True, exist_ok=True)

    if args.yaml_out:
        yaml_path = resolve_output_file(
            default_filename=f"{out.stem}.yaml",
            output_arg=args.yaml_out,
            out_dir_arg=getattr(args, "out_dir", None),
            layout_dir_arg=getattr(args, "layout_dir", None),
            layout=layout,
        )
        saved = _save_traffic_bundle_yaml(
            {"waybills": waybills, "empty_cars": empty_cars, "bad_orders": []},
            yaml_path,
            append=getattr(args, "append", False),
        )
        action = "Appended to" if getattr(args, "append", False) else "Saved"
        msg = f"{action} YAML ({len(saved['waybills'])} loaded waybills"
        if saved["empty_cars"]:
            msg += f", {len(saved['empty_cars'])} empty car bills"
        print(f"{msg}): {yaml_path}")

    per_out_arg = getattr(args, "perishable_output", None)
    # Automatically separate perishables if --separate-perishable is passed,
    # or if --perishable-output is explicitly provided,
    # or when generating varied decks per-car!
    separate_per = getattr(args, "separate_perishable", False) or (per_out_arg is not None) or bool(getattr(args, "per_car", None))

    std_wbs = [w for w in waybills if not w.is_perishable]
    per_wbs = [w for w in waybills if w.is_perishable]

    if separate_per and per_wbs:
        if per_out_arg:
            out_per = resolve_output_file(
                default_filename=f"{out.stem}_perishable.html",
                output_arg=per_out_arg,
                out_dir_arg=getattr(args, "out_dir", None),
                layout_dir_arg=getattr(args, "layout_dir", None),
                layout=layout,
            )
            out_std = out
        elif getattr(args, "separate_perishable", False):
            out_std = out.with_name(f"{out.stem}_standard.html")
            out_per = out.with_name(f"{out.stem}_perishable.html")
        else:
            # e.g. --per-car varied decks: standard waybills to `out`, perishables to `_perishable.html`
            out_std = out
            out_per = out.with_name(f"{out.stem}_perishable.html")

        out_std.parent.mkdir(parents=True, exist_ok=True)
        out_per.parent.mkdir(parents=True, exist_ok=True)
        home_road = infer_home_road_code(layout.railroad_name) if layout else None
        home_stations = [s.name for s in layout.stations] if layout else None
        written_std = _write_output(
            render_prototype_waybills(std_wbs, home_road=home_road, home_stations=home_stations),
            out_std,
            args,
        )
        written_per = _write_output(
            render_prototype_waybills(per_wbs, home_road=home_road, home_stations=home_stations),
            out_per,
            args,
        )
        print(f"Rendered {len(std_wbs)} standard freight waybills (White Paper) to: {written_std}")
        print(f"Rendered {len(per_wbs)} perishable reefer waybills (Pink Paper) to: {written_per}")
    else:
        home_road = infer_home_road_code(layout.railroad_name) if layout else None
        home_stations = [s.name for s in layout.stations] if layout else None
        html = render_prototype_waybills(waybills, home_road=home_road, home_stations=home_stations)
        written_out = _write_output(html, out, args)
        print(f"Rendered {len(waybills)} OpSIG prototype waybills to: {written_out}")

    if empty_cars:
        if getattr(args, "empty_output", None):
            empty_out_path = resolve_output_file(
                default_filename=f"{out.stem}_empty.html",
                output_arg=args.empty_output,
                out_dir_arg=getattr(args, "out_dir", None),
                layout_dir_arg=getattr(args, "layout_dir", None),
                layout=layout,
            )
        else:
            empty_out_path = out.with_name(f"{out.stem}_empty{out.suffix}")
        html_empty = render_empty_car_bills(empty_cars)
        written_empty = _write_output(html_empty, empty_out_path, args)
        print(f"Rendered {len(empty_cars)} SP Form 151 Empty Car Bills (Canary Stock) to: {written_empty}")


def _save_traffic_bundle_yaml(bundle: dict, yaml_path: Path, append: bool = False) -> dict:
    """Write (or append to) a traffic.yaml file and return the final merged bundle."""
    final_bundle = bundle
    if append and yaml_path.exists():
        existing = load_traffic_bundle(yaml_path)
        final_bundle = merge_traffic_bundles(existing, bundle)

    yaml_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "waybills": [wb.model_dump(exclude_none=True, mode="json") for wb in (final_bundle.get("waybills") or [])],
        "empty_cars": [eb.model_dump(exclude_none=True, mode="json") for eb in (final_bundle.get("empty_cars") or [])],
        "bad_orders": [bo.model_dump(exclude_none=True, mode="json") for bo in (final_bundle.get("bad_orders") or [])],
    }
    overlay_slips = final_bundle.get("overlay_slips") or []
    if overlay_slips:
        payload["overlay_slips"] = [ov.model_dump(exclude_none=True, mode="json") for ov in overlay_slips]
    with open(yaml_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, sort_keys=False)
    return final_bundle


def cmd_traffic_local(args):
    layout_path, roster_path, _ = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
    )
    layout = load_layout_file(layout_path)
    cars = load_roster_file(roster_path) if roster_path.exists() else []
    bundle = generate_local_traffic(
        layout=layout,
        cars=cars,
        count=args.count,
        seed=args.seed,
    )
    waybills = bundle["waybills"]
    if args.yaml_out:
        yaml_path = resolve_output_file(
            default_filename="local_traffic.yaml",
            output_arg=args.yaml_out,
            out_dir_arg=getattr(args, "out_dir", None),
            layout_dir_arg=getattr(args, "layout_dir", None),
            layout=layout,
        )
        saved = _save_traffic_bundle_yaml(bundle, yaml_path, append=getattr(args, "append", False))
        print(f"Saved {len(waybills)} local waybills (total {len(saved['waybills'])} in file) to YAML: {yaml_path}")

    if args.output or getattr(args, "pdf", False) or not args.yaml_out:
        home_road = infer_home_road_code(layout.railroad_name)
        home_stations = [s.name for s in layout.stations]
        html = render_prototype_waybills(waybills, home_road=home_road, home_stations=home_stations)
        out = _resolve_out(args, "local_waybills.html", layout=layout)
        written = _write_output(html, out, args)
        print(f"Rendered {len(waybills)} local on-layout waybills to: {written}")


def cmd_traffic_bridge(args):
    layout_path, roster_path, _ = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
    )
    layout = load_layout_file(layout_path)
    cars = load_roster_file(roster_path) if roster_path.exists() else []
    records = _load_opsig_records(getattr(args, "file", None), cache_dir=getattr(args, "cache_dir", None))
    bundle = generate_bridge_traffic(
        layout=layout,
        opsig_records=records,
        cars=cars,
        count=args.count,
        max_year=getattr(args, "max_year", None),
        seed=getattr(args, "seed", None),
    )
    waybills = bundle["waybills"]
    if args.yaml_out:
        yaml_path = resolve_output_file(
            default_filename="bridge_traffic.yaml",
            output_arg=args.yaml_out,
            out_dir_arg=getattr(args, "out_dir", None),
            layout_dir_arg=getattr(args, "layout_dir", None),
            layout=layout,
        )
        saved = _save_traffic_bundle_yaml(bundle, yaml_path, append=getattr(args, "append", False))
        print(f"Saved {len(waybills)} bridge waybills (total {len(saved['waybills'])} in file) to YAML: {yaml_path}")

    if args.output or getattr(args, "pdf", False) or not args.yaml_out:
        home_road = infer_home_road_code(layout.railroad_name)
        home_stations = [s.name for s in layout.stations]
        html = render_prototype_waybills(waybills, home_road=home_road, home_stations=home_stations)
        out = _resolve_out(args, "bridge_waybills.html", layout=layout)
        written = _write_output(html, out, args)
        print(f"Rendered {len(waybills)} bridge/overhead waybills to: {written}")


def cmd_traffic_merge(args):
    layout = _get_layout(args)
    bundles = [load_traffic_bundle(Path(f).expanduser().resolve()) for f in args.files]
    merged = merge_traffic_bundles(*bundles)
    yaml_path = resolve_output_file(
        default_filename="traffic_merged.yaml",
        output_arg=args.yaml_out,
        out_dir_arg=getattr(args, "out_dir", None),
        layout_dir_arg=getattr(args, "layout_dir", None),
        layout=layout,
    )
    _save_traffic_bundle_yaml(merged, yaml_path, append=False)
    print(
        f"Merged {len(args.files)} traffic files -> {yaml_path} "
        f"({len(merged['waybills'])} waybills, {len(merged['empty_cars'])} empty bills, {len(merged['bad_orders'])} bad orders)"
    )


def cmd_traffic_build(args):
    layout_path, roster_path, _ = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
    )
    layout = load_layout_file(layout_path)
    cars = load_roster_file(roster_path) if roster_path.exists() else []

    opsig_count = getattr(args, "opsig", 0) or 0
    per_car = getattr(args, "per_car", None)
    local_count = getattr(args, "local", 0) or 0
    bridge_count = getattr(args, "bridge", 0) or 0

    if not per_car and opsig_count == 0 and local_count == 0 and bridge_count == 0:
        opsig_count = 9
        local_count = 4
        bridge_count = 4

    bundles = []
    if getattr(args, "base", None):
        bundles.append(load_traffic_bundle(Path(args.base).expanduser().resolve()))

    records = None
    if per_car or opsig_count > 0 or bridge_count > 0:
        records = _load_opsig_records(getattr(args, "file", None), cache_dir=getattr(args, "cache_dir", None))

    if per_car or opsig_count > 0:
        if getattr(args, "include_empty", None) is None:
            include_empty = bool(per_car and per_car >= 2) or opsig_count > 0
        else:
            include_empty = args.include_empty
        bundles.append(
            generate_traffic_from_opsig(
                layout=layout,
                opsig_records=records,
                cars=cars,
                count=opsig_count or 9,
                per_car=per_car,
                include_empty=include_empty,
                max_year=getattr(args, "max_year", None),
                seed=getattr(args, "seed", None),
            )
        )

    if local_count > 0:
        bundles.append(
            generate_local_traffic(
                layout=layout,
                cars=cars,
                count=local_count,
                seed=getattr(args, "seed", None),
            )
        )

    if bridge_count > 0:
        bundles.append(
            generate_bridge_traffic(
                layout=layout,
                opsig_records=records,
                cars=cars,
                count=bridge_count,
                max_year=getattr(args, "max_year", None),
                seed=getattr(args, "seed", None),
            )
        )

    merged = merge_traffic_bundles(*bundles)
    yaml_path = resolve_output_file(
        default_filename="traffic.yaml",
        output_arg=getattr(args, "yaml_out", None),
        out_dir_arg=getattr(args, "out_dir", None),
        layout_dir_arg=getattr(args, "layout_dir", None),
        layout=layout,
    )
    saved = _save_traffic_bundle_yaml(merged, yaml_path, append=getattr(args, "append", False))
    print(
        f"Built session traffic -> {yaml_path} "
        f"({len(saved['waybills'])} waybills, {len(saved['empty_cars'])} empty bills, {len(saved['bad_orders'])} bad orders)"
    )

    if getattr(args, "render_waybills", None) or getattr(args, "pdf", False):
        home_road = infer_home_road_code(layout.railroad_name)
        home_stations = [s.name for s in layout.stations]
        html = render_prototype_waybills(saved["waybills"], home_road=home_road, home_stations=home_stations)
        out = resolve_output_file(
            default_filename="session_waybills.html",
            output_arg=getattr(args, "render_waybills", None),
            out_dir_arg=getattr(args, "out_dir", None),
            layout_dir_arg=getattr(args, "layout_dir", None),
            layout=layout,
        )
        written = _write_output(html, out, args)
        print(f"Rendered {len(saved['waybills'])} session waybills to: {written}")


def _resolve_yaml_target(args, default_filename: str, explicit_out: Optional[str]) -> Path:
    return resolve_output_file(
        default_filename=default_filename,
        output_arg=explicit_out,
        out_dir_arg=getattr(args, "out_dir", None),
        layout_dir_arg=getattr(args, "layout_dir", None),
    )


def _write_traffic_yaml_section(yaml_out: Path, key: str, items: list, merge: bool = True) -> None:
    payload = {"waybills": [], "empty_cars": [], "bad_orders": []}
    if merge and yaml_out.exists() and yaml_out.suffix.lower() in (".yaml", ".yml"):
        existing = load_yaml_file(yaml_out)
        if isinstance(existing, dict):
            payload.update(existing)
    payload[key] = items
    yaml_out.parent.mkdir(parents=True, exist_ok=True)
    with open(yaml_out, "w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, sort_keys=False)


def cmd_import_roster_csv(args):
    cars = import_roster_csv(Path(args.csv_file))
    yaml_out = _resolve_yaml_target(args, "roster.yaml", args.yaml_out)
    yaml_out.parent.mkdir(parents=True, exist_ok=True)
    payload = {"cars": [c.model_dump(exclude_none=True) for c in cars]}
    with open(yaml_out, "w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, sort_keys=False)
    print(f"Imported {len(cars)} cars from CSV to YAML: {yaml_out}")


def cmd_import_waybills_csv(args):
    waybills = import_waybills_csv(Path(args.csv_file))
    yaml_out = _resolve_yaml_target(args, "traffic.yaml", args.yaml_out)
    _write_traffic_yaml_section(
        yaml_out,
        "waybills",
        [wb.model_dump(exclude_none=True) for wb in waybills],
        merge=not getattr(args, "replace", False),
    )
    print(f"Imported {len(waybills)} waybills from CSV to YAML: {yaml_out}")


def cmd_import_empty_csv(args):
    empty_cars = import_empty_cars_csv(Path(args.csv_file))
    yaml_out = _resolve_yaml_target(args, "traffic.yaml", args.yaml_out)
    _write_traffic_yaml_section(
        yaml_out,
        "empty_cars",
        [eb.model_dump(exclude_none=True) for eb in empty_cars],
        merge=not getattr(args, "replace", False),
    )
    print(f"Imported {len(empty_cars)} empty car bills from CSV to YAML: {yaml_out}")


def cmd_import_bad_orders_csv(args):
    bad_orders = import_bad_orders_csv(Path(args.csv_file))
    yaml_out = _resolve_yaml_target(args, "traffic.yaml", args.yaml_out)
    _write_traffic_yaml_section(
        yaml_out,
        "bad_orders",
        [bo.model_dump(exclude_none=True) for bo in bad_orders],
        merge=not getattr(args, "replace", False),
    )
    print(f"Imported {len(bad_orders)} bad order slips from CSV to YAML: {yaml_out}")


def cmd_import_layout_csv(args):
    yaml_out = _resolve_yaml_target(args, "layout.yaml", args.yaml_out)
    base_layout = None
    if yaml_out.exists() and yaml_out.suffix.lower() in (".yaml", ".yml"):
        try:
            base_layout = Layout(**load_yaml_file(yaml_out))
        except Exception:
            base_layout = None
    trains_csv = Path(args.trains_csv) if getattr(args, "trains_csv", None) else None
    layout = import_layout_csv(Path(args.csv_file), trains_path=trains_csv, base_layout=base_layout)
    yaml_out.parent.mkdir(parents=True, exist_ok=True)
    with open(yaml_out, "w", encoding="utf-8") as f:
        yaml.safe_dump(layout.model_dump(exclude_none=True, mode="json"), f, sort_keys=False)
    print(f"Imported {len(layout.stations)} stations from CSV to YAML: {yaml_out}")


def cmd_import_trains_csv(args):
    trains = import_trains_csv(Path(args.csv_file))
    yaml_out = _resolve_yaml_target(args, "layout.yaml", args.yaml_out)
    if yaml_out.exists() and yaml_out.suffix.lower() in (".yaml", ".yml"):
        layout = Layout(**load_yaml_file(yaml_out))
        layout.trains = trains
    else:
        layout = Layout(trains=trains)
    yaml_out.parent.mkdir(parents=True, exist_ok=True)
    with open(yaml_out, "w", encoding="utf-8") as f:
        yaml.safe_dump(layout.model_dump(exclude_none=True, mode="json"), f, sort_keys=False)
    print(f"Imported {len(trains)} trains from CSV to YAML: {yaml_out}")


def cmd_export_csv(args):
    layout_path, roster_path, traffic_path = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
        traffic_file=args.traffic,
    )
    layout = load_layout_file(layout_path)
    cars = load_roster_file(roster_path)
    traffic = load_traffic_bundle(traffic_path)

    if getattr(args, "dir", None):
        dest_dir = Path(args.dir).expanduser().resolve()
    else:
        dest_dir = resolve_output_dir(
            out_dir=getattr(args, "out_dir", None),
            layout_dir=getattr(args, "layout_dir", None),
            layout=layout,
        )
    dest_dir.mkdir(parents=True, exist_ok=True)

    export_layout_tracks_csv(layout, dest_dir / "layout_tracks.csv")
    export_trains_csv(layout.trains, dest_dir / "trains.csv")
    export_roster_csv(cars, dest_dir / "roster.csv")
    export_waybills_csv(traffic["waybills"], dest_dir / "waybills.csv")
    export_empty_cars_csv(traffic["empty_cars"], dest_dir / "empty_cars.csv")
    export_bad_orders_csv(traffic["bad_orders"], dest_dir / "bad_orders.csv")
    print(f"Exported 6 CSV spreadsheets to: {dest_dir}")


def cmd_validate(args):
    layout_path, roster_path, traffic_path = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
        traffic_file=args.traffic,
    )
    report = validate_files(layout_path, roster_path, traffic_path)
    if getattr(args, "json", False):
        print(report.model_dump_json(indent=2))
    else:
        print("opsTools Configuration Check")
        print(f"  Layout:  {layout_path}")
        print(f"  Roster:  {roster_path}")
        print(f"  Traffic: {traffic_path}")
        s = report.summary
        print(
            f"  Summary: {s.get('stations', 0)} stations, {s.get('tracks', 0)} tracks, "
            f"{s.get('trains', 0)} trains, {s.get('cars', 0)} cars, "
            f"{s.get('waybills', 0)} waybills, {s.get('empty_cars', 0)} empty slips, "
            f"{s.get('bad_orders', 0)} bad orders"
        )
        print(f"  Result:  {report.error_count} error(s), {report.warning_count} warning(s)")
        for issue in report.issues:
            tag = "ERROR" if issue.severity == "error" else "WARN"
            print(f"\n  [{tag}] ({issue.file} @ {issue.location}) {issue.message}")
            if issue.suggestion:
                print(f"         Fix: {issue.suggestion}")

    if not report.is_valid or (getattr(args, "strict", False) and report.warning_count > 0):
        sys.exit(1)


def cmd_serve(args):
    from opstools.web.server import run_server
    run_server(
        host=args.host,
        port=args.port,
        layout_dir=args.layout_dir,
        layout=args.layout,
        roster=args.roster,
        traffic=args.traffic,
    )


def cmd_packet(args):
    """Batch-export a complete operating session packet (PDFs by default, or HTML with --html)."""
    layout_path, roster_path, traffic_path = resolve_layout_files(
        layout_dir=getattr(args, "layout_dir", None),
        layout_file=args.layout,
        roster_file=args.roster,
        traffic_file=args.traffic,
    )
    layout = load_layout_file(layout_path)
    cars = load_roster_file(roster_path)
    traffic = load_traffic_bundle(traffic_path)
    engine = OpsEngine(
        layout=layout,
        cars=cars,
        waybills=traffic["waybills"],
        empty_cars=traffic["empty_cars"],
        bad_orders=traffic["bad_orders"],
    )

    if getattr(args, "dir", None):
        dest_dir = Path(args.dir).expanduser().resolve()
    else:
        dest_dir = (
            resolve_output_dir(
                out_dir=getattr(args, "out_dir", None),
                layout_dir=getattr(args, "layout_dir", None),
                layout=layout,
            )
            / "packet"
        )
    dest_dir.mkdir(parents=True, exist_ok=True)

    section = getattr(args, "section", "all")
    card_system = getattr(args, "card_system", "gaming")
    label_pos = getattr(args, "label_position", "top")
    half_sheet = getattr(args, "half_sheet", False)
    html_only = getattr(args, "html", False)

    items = []  # list of (label, stem, html)

    if section in ("all", "ops"):
        sheets = engine.generate_all_switch_lists()
        if sheets:
            items.append(
                ("Switch Lists (All Trains)", "01_switch_lists", render_switch_list(sheets, half_sheet=half_sheet))
            )
        try:
            yard_sheet = engine.generate_yard_list()
            items.append(("Yardmaster Classification Sheet", "02_yard_list", render_yard_list(yard_sheet)))
        except Exception:
            pass
        inv_sheet = engine.generate_inventory_audit()
        items.append(("Layout Car Inventory Audit", "03_inventory_audit", render_inventory_sheet(inv_sheet)))
        pairs_sheet = engine.generate_pairs_list()
        items.append(("Shipper-Consignee Pairs List", "04_pairs_list", render_pairs_list(pairs_sheet)))
        if layout.has_car_float:
            manifests = engine.generate_all_car_float_manifests()
            if manifests:
                items.append(("Marine Car Float Manifests", "05_car_float_manifests", render_car_float_manifest(manifests)))
        if layout.has_staging:
            mole_sheet = engine.generate_mole_staging_sheet()
            items.append(("Active Staging Sheet (The Mole)", "06_active_staging_sheet", render_mole_staging_sheet(mole_sheet)))

    if section in ("all", "waybills"):
        waybills = traffic["waybills"]
        empty_cars = traffic["empty_cars"]
        bad_orders = traffic["bad_orders"]
        std_wbs = [w for w in waybills if not w.is_perishable]
        per_wbs = [w for w in waybills if w.is_perishable]
        home_road = infer_home_road_code(layout.railroad_name)
        home_stations = [s.name for s in layout.stations]

        def _render_wbs(wbs):
            if card_system == "micromark-4cycle-duplex":
                return render_micromark_4cycle_waybills(wbs, double_sided=True)
            if card_system == "micromark-4cycle":
                return render_micromark_4cycle_waybills(wbs, double_sided=False)
            if card_system == "micromark":
                return render_micromark_waybills(wbs)
            return render_prototype_waybills(
                wbs,
                label_position=label_pos,
                home_road=home_road,
                home_stations=home_stations,
            )

        if std_wbs:
            items.append(("Standard Freight Waybills", "07_waybills_standard", _render_wbs(std_wbs)))
        if per_wbs:
            items.append(("Perishable Reefer Waybills", "08_waybills_perishable", _render_wbs(per_wbs)))
        if empty_cars:
            if card_system.startswith("micromark"):
                mt_html = render_micromark_empty_car_bills(empty_cars)
            else:
                mt_html = render_empty_car_bills(empty_cars, label_position=label_pos)
            items.append(("Empty Car Bills", "09_empty_car_bills", mt_html))
        if bad_orders:
            items.append(("Bad Order Slips", "10_bad_order_slips", render_bad_orders(bad_orders, label_position=label_pos)))
        if section == "waybills" and card_system == "gaming" and cars:
            items.append(("Sleeve Backer Cards", "11_sleeve_backers", render_sleeve_backers(cars, label_position=label_pos)))
            items.append(("Sleeve Labels", "12_sleeve_labels", render_sleeve_labels(cars, label_position=label_pos)))

    if section in ("all", "dispatch"):
        tt_engine = TimetableEngine(layout)
        tt = tt_engine.generate_employee_timetable()
        items.append(("Employee Timetable", "13_employee_timetable", render_employee_timetable(tt, half_sheet=half_sheet)))
        ts = tt_engine.generate_dispatcher_train_sheet()
        items.append(("Dispatcher's Train Sheet", "14_dispatcher_train_sheet", render_dispatcher_train_sheet(ts)))
        items.append(("Layout Topology Schematic", "15_layout_topology", render_layout_topology(layout, format="html")))

    if not items:
        print("No documents matched the selected packet section and layout data.")
        return

    if html_only:
        written_files = []
        for _, stem, html in items:
            out_path = dest_dir / f"{stem}.html"
            out_path.write_text(html, encoding="utf-8")
            written_files.append(out_path)
    else:
        batch = [(html, dest_dir / f"{stem}.pdf") for _, stem, html in items]
        try:
            written_files = export_html_batch_to_pdfs(
                batch,
                engine=getattr(args, "pdf_engine", "auto"),
            )
        except PDFBackendError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)

    fmt_label = "HTML" if html_only else "PDF"
    print(f"Exported {len(written_files)} {fmt_label} packet document(s) to: {dest_dir}")
    for (label, _, _), path in zip(items, written_files):
        size_kb = path.stat().st_size / 1024.0
        print(f"  - {path.name:<32} ({size_kb:6.1f} KB)  {label}")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ops",
        description="Model Railroad Operations Tools (Gaming Card Sized Waybills & Switch Lists)",
    )
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # Common parent parser for layout directory & file options
    p_layout_opts = argparse.ArgumentParser(add_help=False)
    p_layout_opts.add_argument("--layout-dir", "-L", help="Path to layout directory (containing layout.yaml, roster.yaml, traffic.yaml)")
    p_layout_opts.add_argument("--layout", "-l", help="Override path to layout YAML")
    p_layout_opts.add_argument("--roster", "-r", help="Override path to roster YAML or CSV")
    p_layout_opts.add_argument("--traffic", "-t", help="Override path to traffic YAML or CSV")
    p_layout_opts.add_argument("--out-dir", "-O", "--output-dir", dest="out_dir", help="Directory where generated output files should be saved (defaults to <layout_dir>/output or ~/.opstools/output)")

    # Common parent parser for headless PDF export
    p_pdf_opts = argparse.ArgumentParser(add_help=False)
    p_pdf_opts.add_argument(
        "--pdf",
        action="store_true",
        help="Render output directly to PDF using a headless browser/PDF engine (no browser print dialog)",
    )
    p_pdf_opts.add_argument(
        "--pdf-engine",
        choices=list(SUPPORTED_PDF_ENGINES),
        default="auto",
        help="Headless PDF engine to use with --pdf (default: auto)",
    )

    # init
    p_init = subparsers.add_parser("init", help="Initialize sample config files")
    p_init.add_argument("dir", nargs="?", default=".", help="Directory to initialize (default: current directory)")
    p_init.add_argument("--sample", "-s", action="store_true", help="Initialize with rich pre-filled sample layout data instead of clean starter templates")
    p_init.add_argument("--csv", action="store_true", help="Also generate starter CSV spreadsheet templates alongside YAML files")
    p_init.add_argument("--force", "-f", action="store_true", help="Overwrite existing files")
    p_init.set_defaults(func=cmd_init)

    # cards
    p_cards = subparsers.add_parser("cards", parents=[p_layout_opts, p_pdf_opts], help="Generate car card sleeve backers or labels")
    p_cards.set_defaults(func=cmd_cards_all)
    cards_subs = p_cards.add_subparsers(dest="cards_sub")

    p_backer = cards_subs.add_parser("backer", parents=[p_layout_opts, p_pdf_opts], help="Render 2.5x3.5 sleeve backer cards")
    p_backer.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label clearance position: 'top' (default, later style) or 'bottom' (classic)")
    p_backer.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/sleeve_backers.html)")
    p_backer.set_defaults(func=cmd_cards_backer)

    p_label = cards_subs.add_parser("label", parents=[p_layout_opts, p_pdf_opts], help="Render Avery Presta 94200 (1x2-5/8) sleeve labels")
    p_label.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label placement: 'top' (default, later style) or 'bottom' (classic)")
    p_label.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/sleeve_labels.html)")
    p_label.set_defaults(func=cmd_cards_label)

    # waybills
    p_wb = subparsers.add_parser("waybills", parents=[p_layout_opts, p_pdf_opts], help="Render prototype freight waybills")
    p_wb.add_argument("--size", choices=["standard", "2.5x3.5", "micromark", "2x3", "micromark-4cycle", "4cycle", "micromark-4cycle-duplex", "4cycle-duplex"], default="standard", help="Waybill card size: 'standard' (2.5x3.5 sleeve, 9/sheet), 'micromark' (2x3 Micro-Mark pocket, 12/sheet), 'micromark-4cycle' / '4cycle' (2x3 foldover, 6/sheet), or '4cycle-duplex' (2x3 duplex, 12/sheet)")
    p_wb.add_argument("--micromark", "-m", action="store_true", help="Render 2x3 inch Micro-Mark sized waybills (12 per sheet)")
    p_wb.add_argument("--cycles", type=int, choices=[1, 4], default=1, help="Number of waybill cycles per card: 1 (single-move) or 4 (4-cycle foldover Micro-Mark waybill)")
    p_wb.add_argument("--four-cycle", "--4cycle", "-4", dest="four_cycle", action="store_true", help="Render 4-cycle foldover Micro-Mark waybills (4.0x3.0 unfolded -> 2.0x3.0 folded, 6 per sheet)")
    p_wb.add_argument("--double-sided", "--duplex", "-d", dest="double_sided", action="store_true", help="Format 4-cycle Micro-Mark waybills for double-sided (duplex, flip on long edge) printing (12 cards per sheet, front & mirrored back pages)")
    p_wb.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label clearance position for 2.5x3.5 sleeve waybills: 'top' (default, later style) or 'bottom' (classic)")
    p_wb.add_argument("--filter", choices=["all", "standard", "perishable"], default="all", help="Filter waybills by paper type: standard (white paper) or perishable (pink paper)")
    p_wb.add_argument("--mow", action="store_true", help="Render MOW / Company Service non-revenue waybills")
    p_wb.add_argument("--separate-perishable", action="store_true", help="Separate waybills into two print files: _standard.html (white paper) and _perishable.html (pink paper)")
    p_wb.add_argument("--perishable-output", help="Optional path to save rendered perishable reefer waybills (defaults to <output_stem>_perishable.html when separating)")
    p_wb.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/prototype_waybills.html, micromark_waybills.html, micromark_4cycle_waybills.html, or micromark_4cycle_duplex_waybills.html)")
    p_wb.set_defaults(func=cmd_waybills)

    # empty-bills
    p_mt = subparsers.add_parser("empty-bills", parents=[p_layout_opts, p_pdf_opts], help="Render empty car / home route bills")
    p_mt.add_argument("--size", choices=["standard", "2.5x3.5", "micromark", "2x3"], default="standard", help="Empty car bill size: 'standard' (2.5x3.5 sleeve, 9/sheet) or 'micromark' (2x3 Micro-Mark pocket, 12/sheet)")
    p_mt.add_argument("--micromark", "-m", action="store_true", help="Render 2x3 inch Micro-Mark sized empty car bills (12 per sheet)")
    p_mt.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label clearance position for 2.5x3.5 empty bills: 'top' (default, later style) or 'bottom' (classic)")
    p_mt.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/empty_car_bills.html or micromark_empty_car_bills.html)")
    p_mt.set_defaults(func=cmd_empty_bills)

    # bad-orders
    p_bo = subparsers.add_parser("bad-orders", parents=[p_layout_opts, p_pdf_opts], help="Render bad order overlay slips")
    p_bo.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label clearance position: 'top' (default, later style) or 'bottom' (classic)")
    p_bo.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/bad_order_slips.html)")
    p_bo.set_defaults(func=cmd_bad_orders)

    # overlays / overlay-slips / slips
    p_ov = subparsers.add_parser(
        "overlays",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["overlay-slips", "slips"],
        help="Render Diversion, Hold, Off-Spot, Stop-Off, and Clean-Out sleeve overlay slips",
    )
    p_ov.add_argument(
        "--type",
        choices=["all", "diversion", "hold", "off_spot", "stop_off", "clean_out"],
        default="all",
        help="Filter overlay slips by type (default: all)",
    )
    p_ov.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label clearance position: 'top' (default, later style) or 'bottom' (classic)")
    p_ov.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/overlay_slips.html)")
    p_ov.set_defaults(func=cmd_overlay_slips)

    # switchlist
    p_sw = subparsers.add_parser("switchlist", parents=[p_layout_opts, p_pdf_opts], help="Generate prototypical train switch list")
    p_sw.add_argument("--train", help="Train ID name (or search query for configured train)")
    p_sw.add_argument("--all", "-a", action="store_true", help="Generate switch lists for all scheduled trains in layout config as a packet")
    p_sw.add_argument("--engine", help="Engine number and type")
    p_sw.add_argument("--conductor", help="Conductor name")
    p_sw.add_argument("--half-sheet", action="store_true", help="Format as 4.25x11 tall & narrow timetable half-sheets (2 per page)")
    p_sw.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/switch_list.html)")
    p_sw.set_defaults(func=cmd_switchlist)

    # yardlist
    p_yd = subparsers.add_parser("yardlist", parents=[p_layout_opts, p_pdf_opts], help="Generate prototypical Yardmaster's Classification Sheet (Form 2605)")
    p_yd.add_argument("--station", "-s", help="Yard station name (default: first yard terminal, e.g. 'Guadalupe')")
    p_yd.add_argument("--yardmaster", help="Yardmaster name on duty")
    p_yd.add_argument("--shift", help="Operating shift / trick (default: '1st Trick (07:00 - 15:00)')")
    p_yd.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/yard_list.html)")
    p_yd.set_defaults(func=cmd_yardlist)

    # float-manifest
    p_float = subparsers.add_parser("float-manifest", parents=[p_layout_opts, p_pdf_opts], help="Generate prototypical Marine Car Float Transfer Manifest (Form 3201)")
    p_float.add_argument("--transfer", "--voyage", help="Scheduled marine transfer ID (e.g. 'F-101') or name")
    p_float.add_argument("--all", "-a", action="store_true", help="Generate manifests for all scheduled marine transfers as a packet")
    p_float.add_argument("--track", help="Car float track/slip name (defaults to first CAR_FLOAT track)")
    p_float.add_argument("--float-name", default="SP Float No. 18", help="Name or number of barge")
    p_float.add_argument("--tugboat", default="Tug 'Sea Wolf'", help="Name of assigned tugboat")
    p_float.add_argument("--date", default=None, help="Manifest date (default: layout session_date)")
    p_float.add_argument("--time", default="08:15 AM", help="Departure or arrival time")
    p_float.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/car_float_manifest.html)")
    p_float.set_defaults(func=cmd_float_manifest)

    # active-staging / staging (tribute to John Armstrong's classic 1978 concept "The Mole")
    p_staging = subparsers.add_parser(
        "active-staging",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["staging", "mole-sheet"],
        help="Generate active staging yardmaster lineup & turnover sheet (Form 2610, aka 'The Mole')",
    )
    p_staging.add_argument("--station", "-s", help="Filter by staging station name")
    p_staging.add_argument("--operator", default="Active Staging Yardmaster (\"The Mole\")", help="Staging operator title")
    p_staging.add_argument("--date", default=None, help="Operating session date (default: layout session_date)")
    p_staging.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/active_staging_sheet.html)")
    p_staging.set_defaults(func=cmd_mole_sheet)

    # inventory / audit
    p_inv = subparsers.add_parser(
        "inventory",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["audit"],
        help="Track-by-track car inventory roll call and capacity/fouling audit (Form 2608)",
    )
    p_inv.add_argument("--date", default=None, help="Operating session date (default: layout session_date)")
    p_inv.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/inventory_audit.html)")
    p_inv.set_defaults(func=cmd_inventory)

    # weigh-slips / scale-tickets
    p_ws = subparsers.add_parser(
        "weigh-slips",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["scale-tickets", "weigh"],
        help="Render Track Scale Weigh Slips / Scale Tickets (Form 158, 2.5x3.5)",
    )
    p_ws.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label clearance position: 'top' (default) or 'bottom'")
    p_ws.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/weigh_slips.html)")
    p_ws.set_defaults(func=cmd_weigh_slips)

    # caboose-cards / cabooses
    p_cab = subparsers.add_parser(
        "caboose-cards",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["cabooses"],
        help="Render 2.5x3.5 Caboose Assignment & Pool Cards (Form C-14)",
    )
    p_cab.add_argument("--label-position", choices=["bottom", "top"], default="top", help="Sleeve label clearance position: 'top' (default) or 'bottom'")
    p_cab.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/caboose_cards.html)")
    p_cab.set_defaults(func=cmd_caboose_cards)

    # pairs-list / traffic-matrix
    p_pairs = subparsers.add_parser(
        "pairs-list",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["traffic-matrix"],
        help="Generate Agent's Shipper-Consignee Pairs List & Traffic Matrix (Form 2612)",
    )
    p_pairs.add_argument("--date", default=None, help="Operating session date (default: layout session_date)")
    p_pairs.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/pairs_list.html)")
    p_pairs.set_defaults(func=cmd_pairs_list)

    # calibration / duplex-calibration
    p_cal = subparsers.add_parser(
        "calibration",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["duplex-calibration"],
        help="Render 2-page Duplex Alignment & Scale Calibration Sheet (Letter)",
    )
    p_cal.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/duplex_calibration.html)")
    p_cal.set_defaults(func=cmd_calibration)

    # timetable / ett
    p_tt = subparsers.add_parser(
        "timetable",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["ett"],
        help="Generate prototypical Employee Timetable (ETT No. 154) schedule matrix",
    )
    p_tt.add_argument("--number", default="154", help="Timetable number (default: 154)")
    p_tt.add_argument("--effective", help="Effective date string")
    p_tt.add_argument("--half-sheet", action="store_true", help="Format as 4.25x11 timetable narrow half-sheet (2 per page)")
    p_tt.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/employee_timetable.html)")
    p_tt.set_defaults(func=cmd_timetable)

    # train-sheet / dispatcher
    p_ts = subparsers.add_parser(
        "train-sheet",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["dispatcher"],
        help="Generate prototypical Dispatcher's Train Sheet (SP Form 2611 ledger)",
    )
    p_ts.add_argument("--date", default=None, help="Operating session date (default: layout session_date)")
    p_ts.add_argument("--dispatcher", default=None, help="Dispatcher name on duty (default: layout chief_dispatcher)")
    p_ts.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/dispatcher_train_sheet.html)")
    p_ts.set_defaults(func=cmd_train_sheet)

    # train-orders / form19
    p_to = subparsers.add_parser(
        "train-orders",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["form19"],
        help="Generate blank Form 19 Train Order operator pads (2 per sheet)",
    )
    p_to.add_argument("--sheets", type=int, default=2, help="Number of 2-order sheets to generate (default: 2)")
    p_to.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/train_orders_form19.html)")
    p_to.set_defaults(func=cmd_train_orders)

    # clearance / form-a
    p_cl = subparsers.add_parser(
        "clearance",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["form-a"],
        help="Generate blank Clearance Card (Form A) operator slips (4 per sheet)",
    )
    p_cl.add_argument("--date", default=None, help="Date string on cards (default: layout session_date)")
    p_cl.add_argument("--sheets", type=int, default=1, help="Number of 4-card sheets to generate (default: 1)")
    p_cl.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/clearance_form_a.html)")
    p_cl.set_defaults(func=cmd_clearance)

    # track-warrant / twc / warrant
    p_tw = subparsers.add_parser(
        "track-warrant",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["twc", "warrant"],
        help="Generate blank Track Warrant forms (GCOR Rule 14 / Form 1714)",
    )
    p_tw.add_argument("--sheets", "-n", type=int, default=1, help="Number of pages to generate (default: 1)")
    p_tw.add_argument("--full-sheet", action="store_true", help="Format as 1 full-page warrant per Letter sheet instead of 2 half-sheets")
    p_tw.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/track_warrants.html)")
    p_tw.set_defaults(func=cmd_track_warrant)

    # topology / schematic / track-chart / map
    p_topo = subparsers.add_parser(
        "topology",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["schematic", "track-chart", "map"],
        help="Generate schematic track chart and topology diagram (HTML, SVG, or Mermaid)",
    )
    p_topo.add_argument("--format", "-f", choices=["html", "svg", "mermaid", "mmd"], default="html", help="Output format (default: html)")
    p_topo.add_argument("--output", "-o", default=None, help="Output file path (default: <out-dir>/layout_topology.<ext>)")
    p_topo.set_defaults(func=cmd_topology)

    # opsig
    p_opsig = subparsers.add_parser("opsig", help="Import, search, and generate waybills from the OpSIG Industry Database")
    opsig_subs = p_opsig.add_subparsers(dest="opsig_sub")

    p_fetch = opsig_subs.add_parser("fetch", help="Download regional OpSIG Industry Database files from opsig.org")
    p_fetch.add_argument("--region", choices=["wst", "mwc", "sth", "est", "all"], default="wst", help="Region to download (default: wst)")
    p_fetch.add_argument("--cache-dir", default=None, help="Directory to store downloaded files (default: ~/.opstools/cache)")
    p_fetch.add_argument("--force", "-f", action="store_true", help="Re-download even if cached")
    p_fetch.set_defaults(func=cmd_opsig_fetch)

    p_search = opsig_subs.add_parser("search", help="Search OpSIG Industry Database records")
    p_search.add_argument("--file", help="Path to custom OpSIG TSV file (uses cache or built-in sample if omitted)")
    p_search.add_argument("--cache-dir", default=None, help="Directory where OpSIG database files are cached")
    p_search.add_argument("--commodity", "-c", help="Filter by commodity keyword (e.g. 'Lumber', 'Celery')")
    p_search.add_argument("--state", "-s", help="Filter by 2-letter state/province code (e.g. 'CA', 'IL')")
    p_search.add_argument("--railroad", "-r", help="Filter by serving railroad (e.g. 'SP', 'UP', 'PRR')")
    p_search.add_argument("--direction", "-d", choices=["S", "R", "s", "r"], help="Filter by S (ships) or R (receives)")
    p_search.add_argument("--max-year", type=int, help="Maximum observation year (e.g. 1960)")
    p_search.add_argument("--min-year", type=int, help="Minimum observation year (e.g. 1940)")
    p_search.add_argument("--include-model-rr", action="store_true", help="Include model railroad listings (marked with *)")
    p_search.add_argument("--limit", "-n", type=int, default=25, help="Max records to display (default: 25)")
    p_search.set_defaults(func=cmd_opsig_search)

    p_gen = opsig_subs.add_parser("generate-waybills", parents=[p_layout_opts, p_pdf_opts], help="Auto-generate waybills pairing layout industries with OpSIG off-layout industries")
    p_gen.add_argument("--file", help="Path to OpSIG TSV file (uses cache or built-in sample if omitted)")
    p_gen.add_argument("--cache-dir", default=None, help="Directory where OpSIG database files are cached")
    p_gen.add_argument("--count", "-n", type=int, default=9, help="Number of waybills to generate when not using --per-car (default: 9)")
    p_gen.add_argument("--per-car", "--deck-per-car", type=int, help="Generate a varied shipment deck of N prototype waybills for every car in roster")
    p_gen.add_argument("--max-year", type=int, help="Maximum era year for OpSIG industries (e.g. 1960)")
    p_gen.add_argument("--seed", type=int, help="Random seed for reproducible generation")
    p_gen.add_argument("--yaml-out", help="Optional path to save generated waybills as YAML traffic file")
    p_gen.add_argument("--append", action="store_true", help="Append generated waybills/empties onto an existing --yaml-out file instead of overwriting")
    p_gen.add_argument("--empty-output", help="Optional path to save rendered SP Form 151 Empty Car Bills HTML (defaults to <output_stem>_empty.html)")
    p_gen.add_argument("--perishable-output", help="Optional path to save rendered Perishable Reefer Waybills HTML (defaults to <output_stem>_perishable.html when separating or when using --per-car)")
    p_gen.add_argument("--include-empty", dest="include_empty", action="store_true", default=None, help="Include SP Form 151 Empty Car Bills in the generated session deck (default: True when using --per-car)")
    p_gen.add_argument("--no-empty", dest="include_empty", action="store_false", help="Do not generate empty car bills; generate all loaded waybills")
    p_gen.add_argument("--separate-perishable", action="store_true", help="Separate loaded waybills into _standard.html (white paper) and _perishable.html (pink paper)")
    p_gen.add_argument("--output", "-o", default=None, help="Output HTML path (default: <out-dir>/opsig_waybills.html)")
    p_gen.set_defaults(func=cmd_opsig_generate)

    # traffic (local, bridge, merge, build)
    p_traffic = subparsers.add_parser("traffic", help="Generate local, bridge/overhead, and combined session traffic bundles")
    traffic_subs = p_traffic.add_subparsers(dest="traffic_sub")

    p_tr_local = traffic_subs.add_parser("local", parents=[p_layout_opts, p_pdf_opts], help="Generate on-layout <-> on-layout local freight waybills")
    p_tr_local.add_argument("--count", "-n", type=int, default=6, help="Number of local waybills to generate (default: 6)")
    p_tr_local.add_argument("--seed", type=int, help="Random seed for reproducible generation")
    p_tr_local.add_argument("--yaml-out", help="Optional path to save generated local waybills as YAML")
    p_tr_local.add_argument("--append", action="store_true", help="Append onto existing --yaml-out file instead of overwriting")
    p_tr_local.add_argument("--output", "-o", default=None, help="Output HTML/PDF path (default: <out-dir>/local_waybills.html)")
    p_tr_local.set_defaults(func=cmd_traffic_local)

    p_tr_bridge = traffic_subs.add_parser("bridge", parents=[p_layout_opts, p_pdf_opts], help="Generate off-layout <-> off-layout bridge/overhead freight waybills")
    p_tr_bridge.add_argument("--count", "-n", type=int, default=6, help="Number of bridge waybills to generate (default: 6)")
    p_tr_bridge.add_argument("--file", help="Path to OpSIG TSV file (uses cache or built-in sample if omitted)")
    p_tr_bridge.add_argument("--cache-dir", default=None, help="Directory where OpSIG database files are cached")
    p_tr_bridge.add_argument("--max-year", type=int, help="Maximum era year for OpSIG industries (e.g. 1960)")
    p_tr_bridge.add_argument("--seed", type=int, help="Random seed for reproducible generation")
    p_tr_bridge.add_argument("--yaml-out", help="Optional path to save generated bridge waybills as YAML")
    p_tr_bridge.add_argument("--append", action="store_true", help="Append onto existing --yaml-out file instead of overwriting")
    p_tr_bridge.add_argument("--output", "-o", default=None, help="Output HTML/PDF path (default: <out-dir>/bridge_waybills.html)")
    p_tr_bridge.set_defaults(func=cmd_traffic_bridge)

    p_tr_merge = traffic_subs.add_parser("merge", parents=[p_layout_opts], aliases=["concat"], help="Concatenate multiple traffic YAML files into one session traffic.yaml")
    p_tr_merge.add_argument("files", nargs="+", help="Two or more traffic YAML files to concatenate")
    p_tr_merge.add_argument("--yaml-out", "-o", default=None, help="Merged output YAML path (default: <out-dir>/traffic_merged.yaml)")
    p_tr_merge.set_defaults(func=cmd_traffic_merge)

    p_tr_build = traffic_subs.add_parser("build", parents=[p_layout_opts, p_pdf_opts], aliases=["session"], help="Generate and concatenate OpSIG, local, and bridge traffic into one session traffic.yaml")
    p_tr_build.add_argument("--opsig", type=int, default=0, help="Number of OpSIG off-layout <-> on-layout waybills (when not using --per-car)")
    p_tr_build.add_argument("--per-car", "--deck-per-car", type=int, default=None, help="Generate a varied N-card OpSIG deck per car")
    p_tr_build.add_argument("--local", type=int, default=0, help="Number of on-layout local waybills to include")
    p_tr_build.add_argument("--bridge", type=int, default=0, help="Number of bridge/overhead waybills to include")
    p_tr_build.add_argument("--include-empty", dest="include_empty", action="store_true", default=None, help="Include SP Form 151 Empty Car Bills")
    p_tr_build.add_argument("--no-empty", dest="include_empty", action="store_false", help="Do not generate empty car bills")
    p_tr_build.add_argument("--base", default=None, help="Optional existing traffic YAML file to prepend")
    p_tr_build.add_argument("--file", help="Path to OpSIG TSV file (uses cache or built-in sample if omitted)")
    p_tr_build.add_argument("--cache-dir", default=None, help="Directory where OpSIG database files are cached")
    p_tr_build.add_argument("--max-year", type=int, help="Maximum era year for OpSIG industries (e.g. 1960)")
    p_tr_build.add_argument("--seed", type=int, help="Random seed for reproducible generation")
    p_tr_build.add_argument("--yaml-out", "-o", default=None, help="Output YAML path (default: <out-dir>/traffic.yaml)")
    p_tr_build.add_argument("--append", action="store_true", help="Append onto existing --yaml-out file instead of overwriting")
    p_tr_build.add_argument("--render-waybills", default=None, help="Optional HTML/PDF path to also render the combined waybills")
    p_tr_build.set_defaults(func=cmd_traffic_build)

    # packet / export-pdf / pdf-packet
    p_pkt = subparsers.add_parser(
        "packet",
        parents=[p_layout_opts, p_pdf_opts],
        aliases=["export-pdf", "pdf-packet"],
        help="Batch-export a complete operating session paperwork packet to PDF (or HTML with --html)",
    )
    p_pkt.add_argument("--dir", "-d", default=None, help="Destination directory (defaults to <out-dir>/packet)")
    p_pkt.add_argument(
        "--section",
        "--only",
        dest="section",
        choices=["all", "ops", "waybills", "dispatch"],
        default="all",
        help="Subset of paperwork to export (default: all)",
    )
    p_pkt.add_argument(
        "--card-system",
        choices=["gaming", "micromark", "micromark-4cycle", "micromark-4cycle-duplex"],
        default="gaming",
        help="Waybill card system for exported waybills (default: gaming)",
    )
    p_pkt.add_argument(
        "--label-position",
        choices=["top", "bottom"],
        default="top",
        help="Sleeve label clearance position for 2.5x3.5 cards (default: top)",
    )
    p_pkt.add_argument("--half-sheet", action="store_true", help="Use 4.25x11 half-sheet format for switch lists and timetable")
    p_pkt.add_argument("--html", action="store_true", help="Export HTML files instead of PDFs")
    p_pkt.set_defaults(func=cmd_packet)

    # serve
    p_srv = subparsers.add_parser("serve", parents=[p_layout_opts], help="Launch local web application & mobile conductor screen")
    p_srv.add_argument("--port", "-p", type=int, default=8000, help="Port to listen on (default 8000)")
    p_srv.add_argument("--host", default="0.0.0.0", help="Host binding (default 0.0.0.0)")
    p_srv.set_defaults(func=cmd_serve)

    # validate / check / doctor
    p_val = subparsers.add_parser(
        "validate",
        parents=[p_layout_opts],
        aliases=["check", "doctor"],
        help="Validate layout, roster, and traffic configuration files with fix hints",
    )
    p_val.add_argument("--strict", action="store_true", help="Exit with non-zero code if any warnings are found")
    p_val.add_argument("--json", action="store_true", help="Output validation report as JSON")
    p_val.set_defaults(func=cmd_validate)

    # export
    p_exp = subparsers.add_parser(
        "export",
        parents=[p_layout_opts],
        help="Export layout, trains, roster, waybills, empty bills, and bad orders as CSV spreadsheets",
    )
    p_exp.add_argument("format", nargs="?", choices=["csv"], default="csv", help="Export format (csv)")
    p_exp.add_argument("--dir", "-d", default=None, help="Directory to write CSV spreadsheets into (defaults to <out-dir>)")
    p_exp.set_defaults(func=cmd_export_csv)

    # import
    p_imp = subparsers.add_parser("import", help="Import layout, trains, roster, or traffic from CSV spreadsheets")
    imp_subs = p_imp.add_subparsers(dest="import_sub")

    p_imp_r = imp_subs.add_parser("roster-csv", parents=[p_layout_opts], help="Convert a CSV rolling stock roster into YAML")
    p_imp_r.add_argument("csv_file", help="Path to input CSV roster file")
    p_imp_r.add_argument("--yaml-out", "-o", default=None, help="Output YAML path (default: <out-dir>/roster.yaml)")
    p_imp_r.set_defaults(func=cmd_import_roster_csv)

    p_imp_w = imp_subs.add_parser("waybills-csv", parents=[p_layout_opts], help="Convert a CSV waybills spreadsheet into YAML")
    p_imp_w.add_argument("csv_file", help="Path to input CSV waybills file")
    p_imp_w.add_argument("--yaml-out", "-o", default=None, help="Output YAML path (default: <out-dir>/traffic.yaml)")
    p_imp_w.add_argument("--replace", action="store_true", help="Clear existing empty_cars/bad_orders when writing traffic.yaml")
    p_imp_w.set_defaults(func=cmd_import_waybills_csv)

    p_imp_e = imp_subs.add_parser("empty-csv", parents=[p_layout_opts], help="Convert a CSV empty car bills spreadsheet into traffic YAML")
    p_imp_e.add_argument("csv_file", help="Path to input CSV empty cars file")
    p_imp_e.add_argument("--yaml-out", "-o", default=None, help="Output YAML path (default: <out-dir>/traffic.yaml)")
    p_imp_e.add_argument("--replace", action="store_true", help="Clear other sections when writing traffic.yaml")
    p_imp_e.set_defaults(func=cmd_import_empty_csv)

    p_imp_b = imp_subs.add_parser("bad-orders-csv", parents=[p_layout_opts], help="Convert a CSV bad order slips spreadsheet into traffic YAML")
    p_imp_b.add_argument("csv_file", help="Path to input CSV bad orders file")
    p_imp_b.add_argument("--yaml-out", "-o", default=None, help="Output YAML path (default: <out-dir>/traffic.yaml)")
    p_imp_b.add_argument("--replace", action="store_true", help="Clear other sections when writing traffic.yaml")
    p_imp_b.set_defaults(func=cmd_import_bad_orders_csv)

    p_imp_l = imp_subs.add_parser("layout-csv", parents=[p_layout_opts], help="Convert a CSV stations & tracks spreadsheet into layout YAML")
    p_imp_l.add_argument("csv_file", help="Path to input CSV layout_tracks file")
    p_imp_l.add_argument("--trains-csv", default=None, help="Optional CSV file containing scheduled trains")
    p_imp_l.add_argument("--yaml-out", "-o", default=None, help="Output YAML path (default: <out-dir>/layout.yaml)")
    p_imp_l.set_defaults(func=cmd_import_layout_csv)

    p_imp_t = imp_subs.add_parser("trains-csv", parents=[p_layout_opts], help="Convert a CSV scheduled trains spreadsheet into layout YAML")
    p_imp_t.add_argument("csv_file", help="Path to input CSV trains file")
    p_imp_t.add_argument("--yaml-out", "-o", default=None, help="Output YAML path (default: <out-dir>/layout.yaml)")
    p_imp_t.set_defaults(func=cmd_import_trains_csv)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
