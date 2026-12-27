import http.server
import io
import json
import re
import shutil
import subprocess
import sys
import threading
import zipfile
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, parse_qs
import yaml
from jinja2 import Environment, FileSystemLoader

from opstools.models.roster import Car, AAR_DESIGNATIONS
from opstools.models.layout import Layout, TrackType
from opstools.models.waybill import (
    WaybillRecord,
    EmptyCarRecord,
    BadOrderRecord,
    default_overlay_slips,
    default_mow_waybills,
    build_weigh_slips,
    build_caboose_cards,
    limit_waybills_per_car,
    RAILROAD_WAYBILL_STYLES,
    infer_home_road_code,
)
from opstools.renderers.card_renderer import (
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
from opstools.renderers.packet_builder import build_session_packet_items
from opstools.renderers.pdf_renderer import export_html_batch_to_pdfs, PDFBackendError
from opstools.engine.ops_engine import OpsEngine
from opstools.engine.timetable_engine import TimetableEngine
from opstools.discovery import (
    SAMPLE_LAYOUT_DIR,
    create_user_layout,
    delete_user_layout,
    default_packet_dir,
    get_default_workspace_dir,
    get_last_active_layout_dir,
    get_user_data_root,
    has_layout_file,
    is_inside_repo,
    list_user_layouts,
    load_layout_file,
    load_roster_file,
    load_traffic_bundle,
    resolve_cache_dir,
    resolve_layout_files,
    summarize_layout_dir,
    resolve_trains_file,
    set_last_active_layout_dir,
)
from opstools.validator import autofix_raw_data, validate_files, validate_models, validate_raw_data
from opstools.importers.csv_importer import (
    bad_orders_to_csv_text,
    empty_cars_to_csv_text,
    import_bad_orders_csv_text,
    import_empty_cars_csv_text,
    import_layout_csv_text,
    import_roster_csv_text,
    import_trains_csv_text,
    import_waybills_csv_text,
    layout_tracks_to_csv_text,
    roster_to_csv_text,
    trains_to_csv_text,
    waybills_to_csv_text,
)
from opstools.importers.opsig import (
    OPSIG_URLS,
    fetch_opsig_region,
    load_opsig_file,
    generate_traffic_from_opsig,
)
from opstools.engine.traffic_generator import (
    generate_local_traffic,
    generate_bridge_traffic,
    merge_traffic_bundles,
)

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_TEMPLATE_DIR = BASE_DIR / "templates" / "web"

WEB_JINJA_ENV = Environment(
    loader=FileSystemLoader(str(WEB_TEMPLATE_DIR)),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)

# Configured paths for the running server instance
CONFIGURED_PATHS = {
    "layout_dir": None,
    "layout": None,
    "trains": None,
    "roster": None,
    "traffic": None,
}

MAX_JSON_BODY_BYTES = 10 * 1024 * 1024  # 10 MB cap on API JSON payloads

_CACHE_LOCK = threading.Lock()
_APP_DATA_CACHE = {"key": None, "data": None}
_OPSIG_RECORDS_CACHE = {"key": None, "records": None}
_OPSIG_STATUS_CACHE = {"key": None, "status": None}
_SUMMARY_CACHE = {}


def _get_configured_paths_snapshot() -> dict:
    with _CACHE_LOCK:
        return dict(CONFIGURED_PATHS)


class _LazyAppData(dict):
    """Thread-safe dict that computes and caches derived sheets only on first access."""

    def __init__(self, initial, factories):
        super().__init__(initial)
        self._factories = dict(factories)
        self._lock = threading.RLock()

    def __contains__(self, key):
        return super().__contains__(key) or key in self._factories

    def __getitem__(self, key):
        if super().__contains__(key):
            return super().__getitem__(key)
        if key in self._factories:
            with self._lock:
                if not super().__contains__(key):
                    super().__setitem__(key, self._factories[key]())
                return super().__getitem__(key)
        raise KeyError(key)

    def get(self, key, default=None):
        if key in self:
            return self[key]
        return default

    def is_materialized(self, key: str) -> bool:
        return super().__contains__(key)


def clear_app_data_cache() -> None:
    """Clears the cached parsed layout/roster/traffic bundle, OpSIG caches, and workspace summaries."""
    with _CACHE_LOCK:
        _APP_DATA_CACHE["key"] = None
        _APP_DATA_CACHE["data"] = None
        _OPSIG_RECORDS_CACHE["key"] = None
        _OPSIG_RECORDS_CACHE["records"] = None
        _OPSIG_STATUS_CACHE["key"] = None
        _OPSIG_STATUS_CACHE["status"] = None
        _SUMMARY_CACHE.clear()


def _file_sig(path: Path):
    try:
        st = path.stat()
        return (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return (str(path), None, None)


def _build_cache_key(
    layout_path: Path,
    roster_path: Path,
    traffic_path: Path,
    trains_path: Optional[Path] = None,
):
    sigs = [_file_sig(layout_path), _file_sig(roster_path), _file_sig(traffic_path)]
    if trains_path is not None:
        sigs.append(_file_sig(trains_path))
    if layout_path.suffix.lower() == ".csv":
        sigs.append(_file_sig(layout_path.parent / "trains.csv"))
    if traffic_path.suffix.lower() == ".csv":
        sigs.append(_file_sig(traffic_path.parent / "empty_cars.csv"))
        sigs.append(_file_sig(traffic_path.parent / "bad_orders.csv"))
    return tuple(sigs)


def resolve_writable_paths():
    """
    Determines where Web Editor saves should write layout.yaml, trains.yaml,
    roster.yaml, and traffic.yaml without dirtying the bundled example layouts in the git repo.
    """
    cfg = _get_configured_paths_snapshot()
    l_path, r_path, t_path = resolve_layout_files(
        layout_dir=cfg.get("layout_dir"),
        layout_file=cfg.get("layout"),
        roster_file=cfg.get("roster"),
        traffic_file=cfg.get("traffic"),
    )

    if (
        cfg.get("layout_dir") is None
        and (is_inside_repo(l_path) or is_inside_repo(r_path) or is_inside_repo(t_path))
    ):
        ws_dir = get_default_workspace_dir()  # created lazily on first save
        return (
            ws_dir / "layout.yaml",
            ws_dir / "trains.yaml",
            ws_dir / "roster.yaml",
            ws_dir / "traffic.yaml",
            True,
        )

    def _to_yaml_path(p: Path, default_name: str) -> Path:
        if p.suffix.lower() in (".yaml", ".yml"):
            return p
        return p.parent / default_name

    l_out = _to_yaml_path(l_path, "layout.yaml")
    explicit_trains = cfg.get("trains")
    if explicit_trains and Path(explicit_trains).suffix.lower() in (".yaml", ".yml"):
        tr_out = Path(explicit_trains).expanduser().resolve()
    else:
        tr_out = l_out.parent / "trains.yaml"

    return (
        l_out,
        tr_out,
        _to_yaml_path(r_path, "roster.yaml"),
        _to_yaml_path(t_path, "traffic.yaml"),
        False,
    )


def _load_opsig_records_for_web():
    cache_dir = resolve_cache_dir(None)
    cached_files = sorted(cache_dir.glob("OpSig*.txt")) if cache_dir.exists() else []
    target_files = cached_files if cached_files else [SAMPLE_LAYOUT_DIR / "sample_opsig_db.txt"]
    cache_key = tuple(_file_sig(f) for f in target_files)

    with _CACHE_LOCK:
        if _OPSIG_RECORDS_CACHE["key"] == cache_key and _OPSIG_RECORDS_CACHE["records"] is not None:
            return _OPSIG_RECORDS_CACHE["records"]

    records = []
    for f in target_files:
        records.extend(load_opsig_file(f))

    with _CACHE_LOCK:
        _OPSIG_RECORDS_CACHE["key"] = cache_key
        _OPSIG_RECORDS_CACHE["records"] = records
    return records


def _get_opsig_cache_status() -> dict:
    cache_dir = resolve_cache_dir(None)
    target_paths = [(reg_key, cache_dir / f"OpSig{reg_key.upper()}.txt") for reg_key in OPSIG_URLS]
    cache_key = (str(cache_dir), tuple(_file_sig(fp) for _, fp in target_paths))

    with _CACHE_LOCK:
        if _OPSIG_STATUS_CACHE["key"] == cache_key and _OPSIG_STATUS_CACHE["status"] is not None:
            return _OPSIG_STATUS_CACHE["status"]

    regions = {}
    total_records = 0
    for reg_key, fpath in target_paths:
        fname = fpath.name
        count = 0
        cached = fpath.exists()
        if cached:
            try:
                with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        stripped = line.strip()
                        if stripped and not stripped.startswith("#"):
                            count += 1
            except OSError:
                count = 0
        regions[reg_key] = {
            "cached": cached,
            "filename": fname,
            "records": count,
        }
        total_records += count
    status = {
        "ok": True,
        "cache_dir": str(cache_dir),
        "using_sample_fallback": total_records == 0,
        "total_cached_records": total_records,
        "regions": regions,
    }
    with _CACHE_LOCK:
        _OPSIG_STATUS_CACHE["key"] = cache_key
        _OPSIG_STATUS_CACHE["status"] = status
    return status


_SUMMARY_WATCHED_FILES = (
    "layout.yaml",
    "trains.yaml",
    "roster.yaml",
    "traffic.yaml",
    "sample_layout.yaml",
    "sample_roster.yaml",
    "sample_traffic.yaml",
    "layout_tracks.csv",
    "layout.csv",
    "trains.csv",
    "roster.csv",
    "waybills.csv",
)


def _summarize_layout_dir_cached(directory) -> dict:
    dir_path = Path(directory).resolve()
    key_str = str(dir_path)
    sig = tuple(_file_sig(dir_path / fn) for fn in _SUMMARY_WATCHED_FILES)
    with _CACHE_LOCK:
        cached = _SUMMARY_CACHE.get(key_str)
        if cached is not None and cached[0] == sig:
            return cached[1]
    summary = summarize_layout_dir(dir_path)
    with _CACHE_LOCK:
        _SUMMARY_CACHE[key_str] = (sig, summary)
    return summary


def load_app_data():
    cfg = _get_configured_paths_snapshot()
    layout_path, roster_path, traffic_path = resolve_layout_files(
        layout_dir=cfg.get("layout_dir"),
        layout_file=cfg.get("layout"),
        roster_file=cfg.get("roster"),
        traffic_file=cfg.get("traffic"),
    )
    trains_path = resolve_trains_file(layout_path, cfg.get("trains"))
    cache_key = _build_cache_key(layout_path, roster_path, traffic_path, trains_path=trains_path)
    with _CACHE_LOCK:
        if _APP_DATA_CACHE["key"] == cache_key and _APP_DATA_CACHE["data"] is not None:
            return _APP_DATA_CACHE["data"]

    cars = load_roster_file(roster_path)
    layout = load_layout_file(layout_path, trains_file=cfg.get("trains"))
    traffic = load_traffic_bundle(traffic_path)
    waybills = traffic["waybills"]
    empty_cars = traffic["empty_cars"]
    bad_orders = traffic["bad_orders"]
    default_stn = layout.stations[0].name if layout.stations else "Guadalupe"
    overlay_slips = traffic.get("overlay_slips") or default_overlay_slips(default_stn)

    engine = OpsEngine(
        layout=layout,
        cars=cars,
        waybills=waybills,
        empty_cars=empty_cars,
        bad_orders=bad_orders,
    )
    def _make_sheet():
        sheets = result["all_sheets"]
        return sheets[0] if sheets else engine.generate_switch_list()

    def _make_float_manifest():
        if not layout.has_car_float:
            return None
        try:
            return engine.generate_car_float_manifest()
        except Exception:
            return None

    def _make_mole_sheet():
        if not layout.has_staging:
            return None
        try:
            return engine.generate_mole_staging_sheet()
        except Exception:
            return None

    result = _LazyAppData(
        {
            "engine": engine,
            "cars": cars,
            "layout": layout,
            "trains": layout.trains,
            "waybills": waybills,
            "empty_cars": empty_cars,
            "bad_orders": bad_orders,
            "overlay_slips": overlay_slips,
            "home_road": infer_home_road_code(layout.railroad_name),
            "home_stations": [s.name for s in layout.stations],
            "paths": {
                "layout": str(layout_path),
                "trains": str(trains_path) if trains_path else str(layout_path.parent / "trains.yaml"),
                "roster": str(roster_path),
                "traffic": str(traffic_path),
            },
        },
        factories={
            "all_sheets": engine.generate_all_switch_lists,
            "sheet": _make_sheet,
            "yard_sheet": engine.generate_yard_list,
            "float_manifest": _make_float_manifest,
            "mole_sheet": _make_mole_sheet,
            "timetable_engine": lambda: TimetableEngine(layout),
            "validation": lambda: validate_models(layout, cars, waybills, empty_cars, bad_orders),
        },
    )
    with _CACHE_LOCK:
        _APP_DATA_CACHE["key"] = cache_key
        _APP_DATA_CACHE["data"] = result
    return result


class OpsHttpHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path == "":
            path = "/"
        if path == "/favicon.ico":
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        query = parse_qs(parsed.query)
        env = WEB_JINJA_ENV

        try:
            if path in ("/", "/api/workspaces", "/api/workspaces/summaries", "/api/workspaces/export-zip"):
                data = {}
            else:
                data = load_app_data()

            if path == "/":
                self._send_html(self._with_nav(env.get_template("home.html.j2").render(), path))
            elif path in ("/waybills", "/print", "/paperwork"):
                template = env.get_template("waybills.html.j2")
                html = template.render(**data)
                self._send_html(self._with_nav(html, "/waybills"))
            elif path in ("/switchlists", "/ops"):
                template = env.get_template("switchlists.html.j2")
                html = template.render(**data)
                self._send_html(self._with_nav(html, "/switchlists"))
            elif path == "/dispatch":
                template = env.get_template("dispatch.html.j2")
                html = template.render(**data)
                self._send_html(self._with_nav(html, "/dispatch"))
            elif path in ("/help", "/guide"):
                template = env.get_template("help.html.j2")
                html = template.render(**data, aar_designations=AAR_DESIGNATIONS)
                self._send_html(self._with_nav(html, "/help"))
            elif path == "/api/workspaces/summaries":
                self._send_json(self._build_summaries_payload())
            elif path == "/api/workspaces/export-zip":
                if not self._is_loopback_client():
                    self._send_json(
                        {"ok": False, "error": "This action is only allowed from localhost."},
                        status=403,
                    )
                    return
                self._handle_workspace_export_zip(query)
            elif path in ("/editor", "/builder", "/setup"):
                self._serve_editor(env, data)
            elif path in ("/simulator", "/sleeve-simulator", "/docs/simulator"):
                template = env.get_template("simulator.html.j2")
                html = template.render(**data)
                self._send_html(self._with_nav(html, "/simulator"))
            elif path == "/api/validate":
                l_path = Path(data["paths"]["layout"])
                r_path = Path(data["paths"]["roster"])
                t_path = Path(data["paths"]["traffic"])
                report = validate_files(l_path, r_path, t_path)
                self._send_json(report.model_dump(mode="json"))
            elif path == "/api/inventory":
                audit = data["engine"].generate_inventory_audit()
                self._send_json(audit.model_dump(mode="json"))
            elif path == "/api/opsig/status":
                self._send_json(_get_opsig_cache_status())
            elif path == "/api/workspaces":
                self._send_json(self._build_workspaces_payload())
            elif path.startswith("/export/"):
                filename = path[len("/export/"):]
                self._handle_export(filename, data)
            elif path == "/print/labels":
                label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                html = render_sleeve_labels(data["cars"], label_position=label_pos)
                self._send_html(html)
            elif path in (
                "/print/waybills",
                "/print/waybills-micromark",
                "/print/micromark-waybills",
                "/waybills-micromark",
                "/micromark-waybills",
                "/print/waybills-4cycle",
                "/print/waybills-micromark-4cycle",
                "/print/micromark-4cycle",
                "/waybills-4cycle",
                "/print/waybills-4cycle-duplex",
                "/print/waybills-duplex",
                "/waybills-4cycle-duplex",
            ):
                wb_filter = query.get("filter", [None])[0]
                if wb_filter == "standard":
                    target_wbs = [w for w in data["waybills"] if not w.is_perishable]
                elif wb_filter == "perishable":
                    target_wbs = [w for w in data["waybills"] if w.is_perishable]
                else:
                    target_wbs = data["waybills"]
                wb_cycles = query.get("cycles", ["1"])[0]
                wb_size = query.get("size", ["standard"])[0].lower()
                is_duplex = (
                    "duplex" in path
                    or query.get("duplex", ["0"])[0].lower() in ("1", "true", "yes")
                    or query.get("double_sided", ["0"])[0].lower() in ("1", "true", "yes")
                    or wb_size in ("micromark-4cycle-duplex", "4cycle-duplex", "4-cycle-duplex", "duplex-4cycle")
                )
                included_empty = data["empty_cars"] if wb_filter is None else []
                raw_per_car = query.get("per_car", ["4"])[0].strip().lower()
                if raw_per_car in ("all", "0", "none", "unlimited"):
                    max_per_car = None
                else:
                    try:
                        max_per_car = max(1, int(raw_per_car))
                    except ValueError:
                        max_per_car = 4

                home_stations = [s.name for s in data["layout"].stations]
                destination_shapes = query.get("shapes", ["0"])[0].lower() in ("1", "true", "yes")
                if is_duplex:
                    html = render_micromark_4cycle_waybills(
                        target_wbs, double_sided=True, home_stations=home_stations, destination_shapes=destination_shapes
                    )
                elif "4cycle" in path or wb_cycles == "4" or wb_size in ("micromark-4cycle", "4cycle", "4-cycle", "2x3-4cycle"):
                    html = render_micromark_4cycle_waybills(
                        target_wbs, home_stations=home_stations, destination_shapes=destination_shapes
                    )
                elif "micromark" in path or wb_size in ("micromark", "2x3", "mm"):
                    limited_wbs, limited_ebs = limit_waybills_per_car(target_wbs, included_empty, max_per_car=max_per_car)
                    html = render_micromark_waybills(limited_wbs, empty_cars=limited_ebs)
                else:
                    limited_wbs, limited_ebs = limit_waybills_per_car(target_wbs, included_empty, max_per_car=max_per_car)
                    label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                    home_road = infer_home_road_code(data["layout"].railroad_name)
                    home_stations = [s.name for s in data["layout"].stations]
                    html = render_prototype_waybills(
                        limited_wbs,
                        label_position=label_pos,
                        home_road=home_road,
                        home_stations=home_stations,
                        empty_cars=limited_ebs,
                    )
                self._send_html(html)
            elif path in (
                "/print/empty",
                "/print/empty-bills",
                "/print/empty-micromark",
                "/print/empty-bills-micromark",
                "/print/micromark-empty",
                "/print/micromark-empty-bills",
                "/empty-micromark",
                "/empty-bills-micromark",
            ):
                eb_size = query.get("size", ["standard"])[0].lower()
                if "micromark" in path or eb_size in ("micromark", "2x3", "mm"):
                    html = render_micromark_empty_car_bills(data["empty_cars"])
                else:
                    label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                    html = render_empty_car_bills(data["empty_cars"], label_position=label_pos)
                self._send_html(html)
            elif path in ("/print/badorders", "/print/bad-orders"):
                label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                html = render_bad_orders(data["bad_orders"], label_position=label_pos)
                self._send_html(html)
            elif path in ("/print/overlays", "/print/overlay-slips", "/overlays"):
                slip_type = query.get("type", ["all"])[0].lower()
                label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                slips = data["overlay_slips"]
                if slip_type != "all":
                    slips = [
                        s for s in slips
                        if (s.slip_type.value if hasattr(s.slip_type, "value") else s.slip_type) == slip_type
                    ]
                html = render_overlay_slips(slips, label_position=label_pos)
                self._send_html(html)
            elif path in ("/print/weigh-slips", "/weigh-slips"):
                label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                default_stn = data["layout"].stations[0].name if data["layout"].stations else "Guadalupe"
                slips = build_weigh_slips(data["waybills"], default_scale_station=default_stn)
                html = render_weigh_slips(slips, label_position=label_pos)
                self._send_html(html)
            elif path in ("/print/caboose-cards", "/caboose-cards"):
                label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                home_road = infer_home_road_code(data["layout"].railroad_name) or "SP"
                home_term = f"{data['layout'].stations[0].name} Yard" if data["layout"].stations else "Guadalupe Yard"
                cards = build_caboose_cards(data["cars"], data["trains"], home_road=home_road, home_terminal=home_term)
                html = render_caboose_cards(cards, label_position=label_pos)
                self._send_html(html)
            elif path in ("/print/mow-waybills", "/mow-waybills"):
                label_pos = query.get("label_position", query.get("label", ["top"]))[0].lower()
                mow_bills = [w for w in data["waybills"] if w.is_mow]
                if not mow_bills:
                    home_stn = f"{data['layout'].stations[0].name}, CA" if data["layout"].stations else "Guadalupe, CA"
                    mow_bills = default_mow_waybills(home_stn)
                home_road = infer_home_road_code(data["layout"].railroad_name)
                home_stations = [s.name for s in data["layout"].stations]
                html = render_prototype_waybills(
                    mow_bills,
                    label_position=label_pos,
                    home_road=home_road,
                    home_stations=home_stations,
                )
                self._send_html(html)
            elif path in ("/print/duplex-calibration", "/duplex-calibration", "/print/calibration", "/calibration"):
                html = render_duplex_calibration()
                self._send_html(html)
            elif path in ("/print/switchlist", "/switchlist"):
                is_all = query.get("all", ["false"])[0].lower() in ("true", "1")
                train_name = query.get("train", [None])[0]
                if is_all:
                    target_sheets = data["all_sheets"]
                elif train_name:
                    target_sheets = [data["engine"].generate_switch_list(train_id=train_name)]
                else:
                    target_sheets = data["all_sheets"] if len(data["all_sheets"]) > 1 else [data["sheet"]]
                html = render_switch_list(target_sheets, half_sheet=False)
                self._send_html(html)
            elif path in ("/print/switchlist-half", "/switchlist-half"):
                is_all = query.get("all", ["false"])[0].lower() in ("true", "1")
                train_name = query.get("train", [None])[0]
                if is_all:
                    target_sheets = data["all_sheets"]
                elif train_name:
                    target_sheets = [data["engine"].generate_switch_list(train_id=train_name)]
                else:
                    target_sheets = data["all_sheets"] if len(data["all_sheets"]) > 1 else [data["sheet"]]
                html = render_switch_list(target_sheets, half_sheet=True)
                self._send_html(html)
            elif path in ("/print/yardlist", "/yardlist"):
                stn_name = query.get("station", [None])[0]
                if stn_name:
                    yard_sheet = data["engine"].generate_yard_list(yard_station=stn_name)
                else:
                    yard_sheet = data["yard_sheet"]
                html = render_yard_list(yard_sheet)
                self._send_html(html)
            elif path in ("/print/inventory", "/inventory"):
                audit = data["engine"].generate_inventory_audit()
                html = render_inventory_sheet(audit)
                self._send_html(html)
            elif path in ("/print/pairs-list", "/pairs-list"):
                pairs_sheet = data["engine"].generate_pairs_list()
                html = render_pairs_list(pairs_sheet)
                self._send_html(html)
            elif path in ("/print/float-manifest", "/float-manifest"):
                if not data["layout"].has_car_float:
                    self.send_error(404, "No car float track or marine transfer specified on this layout")
                    return
                trk_name = query.get("track", [None])[0]
                manifest = data["engine"].generate_car_float_manifest(track_name=trk_name)
                html = render_car_float_manifest(manifest)
                self._send_html(html)
            elif path in ("/print/mole-sheet", "/mole-sheet", "/print/active-staging", "/active-staging", "/print/staging", "/staging"):
                if not data["layout"].has_staging:
                    self.send_error(404, "No staging tracks specified on this layout")
                    return
                stn_name = query.get("station", [None])[0]
                mole_sheet = data["engine"].generate_mole_staging_sheet(staging_station=stn_name)
                html = render_mole_staging_sheet(mole_sheet)
                self._send_html(html)
            elif path in ("/print/timetable", "/timetable", "/print/ett", "/ett"):
                is_half = query.get("half", ["false"])[0].lower() in ("true", "1")
                tt = data["timetable_engine"].generate_employee_timetable()
                html = render_employee_timetable(tt, half_sheet=is_half)
                self._send_html(html)
            elif path in ("/print/train-sheet", "/train-sheet", "/print/dispatcher", "/dispatcher"):
                sheet = data["timetable_engine"].generate_dispatcher_train_sheet()
                html = render_dispatcher_train_sheet(sheet)
                self._send_html(html)
            elif path in ("/print/train-orders", "/train-orders", "/print/form19", "/form19"):
                sheet = data["timetable_engine"].generate_form19_order_sheet()
                html = render_train_orders_form19(sheet)
                self._send_html(html)
            elif path in ("/print/clearance", "/clearance", "/print/form-a", "/form-a"):
                sheet = data["timetable_engine"].generate_clearance_card_sheet()
                html = render_clearance_form_a(sheet)
                self._send_html(html)
            elif path in ("/print/track-warrant", "/track-warrant", "/print/twc", "/twc", "/print/warrant", "/warrant"):
                is_full = query.get("full", ["false"])[0].lower() in ("true", "1")
                sheet = data["timetable_engine"].generate_track_warrant_sheet(sheet_count=1, full_sheet=is_full)
                html = render_track_warrant(sheet)
                self._send_html(html)
            elif path in ("/print/topology", "/topology", "/schematic", "/track-chart"):
                fmt = query.get("format", ["html"])[0].lower()
                content = render_layout_topology(data["layout"], format=fmt)
                if fmt == "svg":
                    encoded = content.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
                    self.send_header("Content-Length", str(len(encoded)))
                    self.end_headers()
                    self.wfile.write(encoded)
                else:
                    self._send_html(self._with_nav(content, "/topology") if path in ("/topology", "/schematic", "/track-chart") else content)
            else:
                self.send_error(404, f"Path not found: {self.path}")
        except Exception as e:
            self.send_error(500, f"Internal error: {e}")

    def _serve_editor(self, env: Environment, data: dict):
        layout_dict = data["layout"].model_dump(exclude_none=True, mode="json")
        cars_list = [c.model_dump(exclude_none=True, mode="json") for c in data["cars"]]
        wb_list = [w.model_dump(exclude_none=True, mode="json") for w in data["waybills"]]
        eb_list = [e.model_dump(exclude_none=True, mode="json") for e in data["empty_cars"]]
        bo_list = [b.model_dump(exclude_none=True, mode="json") for b in data["bad_orders"]]
        validation = data["validation"]
        writable_l, writable_tr, writable_r, writable_t, is_sandbox_ws = resolve_writable_paths()
        initial_state = {
            "layout": layout_dict,
            "cars": cars_list,
            "waybills": wb_list,
            "empty_cars": eb_list,
            "bad_orders": bo_list,
            "validation": validation.model_dump(mode="json"),
            "paths": data["paths"],
            "save_targets": {
                "layout": str(writable_l),
                "roster": str(writable_r),
                "traffic": str(writable_t),
                "using_user_workspace": is_sandbox_ws,
            },
        }
        initial_state_json = json.dumps(initial_state).replace("</", "<\\/")
        aar_designations_json = json.dumps(AAR_DESIGNATIONS).replace("</", "<\\/")
        template = env.get_template("editor.html.j2")
        html = template.render(
            **data,
            aar_designations=AAR_DESIGNATIONS,
            aar_designations_json=aar_designations_json,
            railroad_styles=RAILROAD_WAYBILL_STYLES,
            track_types=[t.value for t in TrackType],
            initial_state_json=initial_state_json,
        )
        self._send_html(self._with_nav(html, "/editor"))

    def _handle_export(self, filename: str, data: dict):
        layout = data["layout"]
        cars = data["cars"]
        waybills = data["waybills"]
        empty_cars = data["empty_cars"]
        bad_orders = data["bad_orders"]

        if filename == "layout.yaml":
            layout_dump = layout.model_dump(exclude_none=True, mode="json")
            layout_dump.pop("trains", None)
            content = yaml.safe_dump(layout_dump, sort_keys=False)
            self._send_download(content, filename, "text/yaml; charset=utf-8")
        elif filename == "trains.yaml":
            content = yaml.safe_dump(
                {"trains": [t.model_dump(exclude_none=True, mode="json") for t in layout.trains]},
                sort_keys=False,
            )
            self._send_download(content, filename, "text/yaml; charset=utf-8")
        elif filename == "roster.yaml":
            content = yaml.safe_dump({"cars": [c.model_dump(exclude_none=True, mode="json") for c in cars]}, sort_keys=False)
            self._send_download(content, filename, "text/yaml; charset=utf-8")
        elif filename == "traffic.yaml":
            payload = {
                "waybills": [w.model_dump(exclude_none=True, mode="json") for w in waybills],
                "empty_cars": [e.model_dump(exclude_none=True, mode="json") for e in empty_cars],
                "bad_orders": [b.model_dump(exclude_none=True, mode="json") for b in bad_orders],
            }
            content = yaml.safe_dump(payload, sort_keys=False)
            self._send_download(content, filename, "text/yaml; charset=utf-8")
        elif filename == "layout_tracks.csv":
            self._send_download(layout_tracks_to_csv_text(layout), filename, "text/csv; charset=utf-8")
        elif filename == "trains.csv":
            self._send_download(trains_to_csv_text(layout.trains), filename, "text/csv; charset=utf-8")
        elif filename == "roster.csv":
            self._send_download(roster_to_csv_text(cars), filename, "text/csv; charset=utf-8")
        elif filename == "waybills.csv":
            self._send_download(waybills_to_csv_text(waybills), filename, "text/csv; charset=utf-8")
        elif filename == "empty_cars.csv":
            self._send_download(empty_cars_to_csv_text(empty_cars), filename, "text/csv; charset=utf-8")
        elif filename == "bad_orders.csv":
            self._send_download(bad_orders_to_csv_text(bad_orders), filename, "text/csv; charset=utf-8")
        else:
            self.send_error(404, f"Unknown export file: {filename}")

    def _is_loopback_client(self) -> bool:
        client_ip = (self.client_address[0] if self.client_address else "") or ""
        return client_ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def do_POST(self):
        if not self._is_loopback_client():
            self._send_json(
                {"ok": False, "error": "This action is only allowed from localhost."},
                status=403,
            )
            return
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        try:
            body = self._read_json_body()
        except ValueError as exc:
            self._send_json({"ok": False, "error": str(exc)}, status=400)
            return

        try:
            if path == "/api/editor/validate":
                report = self._validate_editor_payload(body)
                self._send_json({"ok": True, "validation": report.model_dump(mode="json")})
            elif path == "/api/editor/autofix":
                self._handle_editor_autofix(body)
            elif path == "/api/editor/save":
                self._handle_editor_save(body)
            elif path == "/api/editor/generate-opsig":
                self._handle_editor_opsig(body)
            elif path == "/api/editor/generate-traffic":
                self._handle_editor_traffic(body)
            elif path == "/api/opsig/fetch":
                self._handle_opsig_fetch(body)
            elif path == "/api/workspaces/select":
                self._handle_workspace_select(body)
            elif path == "/api/workspaces/create":
                self._handle_workspace_create(body)
            elif path == "/api/workspaces/delete":
                self._handle_workspace_delete(body)
            elif path == "/api/browse-folder":
                self._handle_browse_folder(body)
            elif path == "/api/export/packet":
                self._handle_export_packet(body)
            elif path == "/api/editor/import-csv":
                self._handle_editor_import_csv(body)
            else:
                self._send_json({"ok": False, "error": f"Unknown endpoint: {path}"}, status=404)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, status=400)

    def _read_json_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length < 0 or length > MAX_JSON_BODY_BYTES:
            raise ValueError(f"Request body exceeds maximum allowed size ({MAX_JSON_BODY_BYTES} bytes).")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid JSON request body: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ValueError("JSON request body must be an object.")
        return parsed

    @staticmethod
    def _validate_editor_payload(body: dict):
        layout_dict = body.get("layout") or {}
        roster_dict = {"cars": body.get("cars") or []}
        traffic_dict = {
            "waybills": body.get("waybills") or [],
            "empty_cars": body.get("empty_cars") or [],
            "bad_orders": body.get("bad_orders") or [],
        }
        return validate_raw_data(layout_dict, roster_dict, traffic_dict)

    def _handle_editor_autofix(self, body: dict):
        layout_dict = body.get("layout") or {}
        roster_dict = {"cars": body.get("cars") or []}
        traffic_dict = {
            "waybills": body.get("waybills") or [],
            "empty_cars": body.get("empty_cars") or [],
            "bad_orders": body.get("bad_orders") or [],
        }
        res = autofix_raw_data(
            layout_dict,
            roster_dict,
            traffic_dict,
            fix_code=body.get("fix_code"),
            target_section=body.get("target_section"),
            target_index=body.get("target_index"),
        )
        self._send_json(
            {
                "ok": True,
                "applied": [a.model_dump(mode="json") for a in res.applied],
                "layout": res.layout,
                "cars": res.roster.get("cars", []),
                "waybills": res.traffic.get("waybills", []),
                "empty_cars": res.traffic.get("empty_cars", []),
                "bad_orders": res.traffic.get("bad_orders", []),
                "validation": res.validation.model_dump(mode="json"),
            }
        )

    def _handle_editor_save(self, body: dict):
        report = self._validate_editor_payload(body)
        if not report.is_valid:
            self._send_json(
                {
                    "ok": False,
                    "error": "Validation errors must be resolved before saving.",
                    "validation": report.model_dump(mode="json"),
                },
                status=400,
            )
            return

        layout_obj = Layout(**(body.get("layout") or {}))
        cars_objs = [Car(**c) for c in (body.get("cars") or [])]
        wb_objs = [WaybillRecord(**w) for w in (body.get("waybills") or [])]
        eb_objs = [EmptyCarRecord(**e) for e in (body.get("empty_cars") or [])]
        bo_objs = [BadOrderRecord(**b) for b in (body.get("bad_orders") or [])]

        l_out, tr_out, r_out, t_out, used_user_ws = resolve_writable_paths()
        l_out.parent.mkdir(parents=True, exist_ok=True)
        tr_out.parent.mkdir(parents=True, exist_ok=True)
        r_out.parent.mkdir(parents=True, exist_ok=True)
        t_out.parent.mkdir(parents=True, exist_ok=True)

        layout_dump = layout_obj.model_dump(exclude_none=True, mode="json")
        trains_dump = layout_dump.pop("trains", [])
        l_out.write_text(yaml.safe_dump(layout_dump, sort_keys=False), encoding="utf-8")
        tr_out.write_text(yaml.safe_dump({"trains": trains_dump}, sort_keys=False), encoding="utf-8")
        r_out.write_text(
            yaml.safe_dump({"cars": [c.model_dump(exclude_none=True, mode="json") for c in cars_objs]}, sort_keys=False),
            encoding="utf-8",
        )
        existing_overlay_slips = []
        if "overlay_slips" in body:
            existing_overlay_slips = body.get("overlay_slips") or []
        elif t_out.exists():
            try:
                existing_overlay_slips = [
                    o.model_dump(exclude_none=True, mode="json")
                    for o in (load_traffic_bundle(t_out).get("overlay_slips") or [])
                ]
            except Exception:
                existing_overlay_slips = []

        traffic_payload = {
            "waybills": [w.model_dump(exclude_none=True, mode="json") for w in wb_objs],
            "empty_cars": [e.model_dump(exclude_none=True, mode="json") for e in eb_objs],
            "bad_orders": [b.model_dump(exclude_none=True, mode="json") for b in bo_objs],
        }
        if existing_overlay_slips:
            traffic_payload["overlay_slips"] = existing_overlay_slips
        t_out.write_text(yaml.safe_dump(traffic_payload, sort_keys=False), encoding="utf-8")

        with _CACHE_LOCK:
            if used_user_ws:
                CONFIGURED_PATHS["layout_dir"] = str(l_out.parent)
                CONFIGURED_PATHS["layout"] = None
                CONFIGURED_PATHS["trains"] = None
                CONFIGURED_PATHS["roster"] = None
                CONFIGURED_PATHS["traffic"] = None
                set_last_active_layout_dir(l_out.parent)
            else:
                if CONFIGURED_PATHS.get("layout") is not None:
                    CONFIGURED_PATHS["layout"] = str(l_out)
                if CONFIGURED_PATHS.get("trains") is not None:
                    CONFIGURED_PATHS["trains"] = str(tr_out)
                if CONFIGURED_PATHS.get("roster") is not None:
                    CONFIGURED_PATHS["roster"] = str(r_out)
                if CONFIGURED_PATHS.get("traffic") is not None:
                    CONFIGURED_PATHS["traffic"] = str(t_out)
            _APP_DATA_CACHE["key"] = None
            _APP_DATA_CACHE["data"] = None

        self._send_json(
            {
                "ok": True,
                "validation": report.model_dump(mode="json"),
                "saved_paths": {
                    "layout": str(l_out),
                    "trains": str(tr_out),
                    "roster": str(r_out),
                    "traffic": str(t_out),
                    "using_user_workspace": used_user_ws,
                },
            }
        )

    def _handle_editor_opsig(self, body: dict):
        data = load_app_data()
        layout_obj = Layout(**body["layout"]) if body.get("layout") else data["layout"]
        cars_objs = [Car(**c) for c in body["cars"]] if isinstance(body.get("cars"), list) else data["cars"]
        per_car = body.get("per_car")
        raw_max_wb = body.get("max_waybills")
        max_waybills = int(raw_max_wb) if raw_max_wb not in (None, "") and int(raw_max_wb) > 0 else None
        count = int(body.get("count") or 9)
        max_year = body.get("max_year")
        include_empty = bool(body.get("include_empty", True))
        seed = body.get("seed")

        records = _load_opsig_records_for_web()
        generated = generate_traffic_from_opsig(
            layout=layout_obj,
            opsig_records=records,
            cars=cars_objs,
            count=count,
            per_car=int(per_car) if per_car else None,
            include_empty=include_empty,
            max_year=int(max_year) if max_year else None,
            seed=int(seed) if seed is not None else None,
            max_waybills=max_waybills,
        )
        self._send_json(
            {
                "ok": True,
                "waybills": [w.model_dump(exclude_none=True, mode="json") for w in generated["waybills"]],
                "empty_cars": [e.model_dump(exclude_none=True, mode="json") for e in generated["empty_cars"]],
            }
        )

    def _handle_opsig_fetch(self, body: dict):
        region = str(body.get("region") or "wst").strip().lower()
        force = bool(body.get("force", False))
        targets = list(OPSIG_URLS.keys()) if region == "all" else [region]
        invalid = [r for r in targets if r not in OPSIG_URLS]
        if invalid:
            raise ValueError(f"Unknown OpSIG region(s): {', '.join(invalid)}")
        cache_dir = resolve_cache_dir(None)
        for reg in targets:
            fetch_opsig_region(region=reg, cache_dir=cache_dir, force=force)
        status = _get_opsig_cache_status()
        status["fetched"] = targets
        self._send_json(status)

    def _handle_editor_traffic(self, body: dict):
        data = load_app_data()
        layout_obj = Layout(**body["layout"]) if body.get("layout") else data["layout"]
        cars_objs = [Car(**c) for c in body["cars"]] if isinstance(body.get("cars"), list) else data["cars"]

        opsig_mode = str(body.get("opsig_mode") or "per_car").strip().lower()
        per_car = body.get("per_car")
        raw_max_wb = body.get("max_waybills")
        max_waybills = int(raw_max_wb) if raw_max_wb not in (None, "") and int(raw_max_wb) > 0 else None
        opsig_count = int(body.get("opsig_count") or body.get("count") or 9)
        local_count = int(body.get("local_count") or 0)
        bridge_count = int(body.get("bridge_count") or 0)
        max_year = body.get("max_year")
        include_empty = bool(body.get("include_empty", True))
        seed = body.get("seed")

        records = _load_opsig_records_for_web() if (opsig_mode != "none" or bridge_count > 0) else []
        bundles = []
        counts = {"opsig": 0, "local": 0, "bridge": 0, "empty": 0}

        if opsig_mode != "none":
            opsig_bundle = generate_traffic_from_opsig(
                layout=layout_obj,
                opsig_records=records,
                cars=cars_objs,
                count=opsig_count,
                per_car=int(per_car) if (opsig_mode == "per_car" and per_car) else None,
                include_empty=include_empty,
                max_year=int(max_year) if max_year else None,
                seed=int(seed) if seed is not None else None,
                max_waybills=max_waybills if opsig_mode == "per_car" else None,
            )
            counts["opsig"] = len(opsig_bundle["waybills"])
            counts["empty"] = len(opsig_bundle["empty_cars"])
            bundles.append(opsig_bundle)

        if local_count > 0:
            local_bundle = generate_local_traffic(
                layout=layout_obj,
                cars=cars_objs,
                count=local_count,
                seed=int(seed) if seed is not None else None,
            )
            counts["local"] = len(local_bundle["waybills"])
            bundles.append(local_bundle)

        if bridge_count > 0:
            bridge_bundle = generate_bridge_traffic(
                layout=layout_obj,
                opsig_records=records,
                cars=cars_objs,
                count=bridge_count,
                max_year=int(max_year) if max_year else None,
                seed=int(seed) if seed is not None else None,
            )
            counts["bridge"] = len(bridge_bundle["waybills"])
            bundles.append(bridge_bundle)

        merged = merge_traffic_bundles(*bundles)
        self._send_json(
            {
                "ok": True,
                "waybills": [w.model_dump(exclude_none=True, mode="json") for w in merged["waybills"]],
                "empty_cars": [e.model_dump(exclude_none=True, mode="json") for e in merged["empty_cars"]],
                "counts": counts,
            }
        )

    @staticmethod
    def _build_summaries_payload() -> dict:
        """Per-layout stats for the home page cards (keyed by workspace path)."""
        summaries = {"__sample__": _summarize_layout_dir_cached(SAMPLE_LAYOUT_DIR)}
        for w in list_user_layouts():
            summaries[str(w["path"])] = _summarize_layout_dir_cached(w["path"])
        active = _get_configured_paths_snapshot().get("layout_dir")
        if active and str(Path(active).resolve()) not in summaries and not is_inside_repo(active):
            summaries[str(Path(active).resolve())] = _summarize_layout_dir_cached(active)
        return {"ok": True, "summaries": summaries}

    @staticmethod
    def _with_nav(html: str, path: str) -> str:
        """Inject the shared top navigation bar right after the opening <body> tag."""
        import html as _html
        import re as _re

        try:
            app_data = load_app_data()
            layout_name = app_data["layout"].railroad_name
            report = app_data["validation"]
        except Exception:
            layout_name = ""
            report = None
        items = [
            ("/editor", "Editor"),
            ("/waybills", "Waybills"),
            ("/switchlists", "Switch Lists"),
            ("/dispatch", "Dispatch"),
            ("/topology", "Topology"),
            ("/simulator", "Sleeve Simulator"),
        ]
        links = "".join(
            f'<a href="{href}"{" class=active" if href == path else ""}>{label}</a>' for href, label in items
        )
        brand_cls = "brand active" if path == "/" else "brand"
        doctor_badge = ""
        if report is not None:
            total_issues = (report.error_count or 0) + (report.warning_count or 0)
            if total_issues > 0:
                doc_cls = "opsnav-doctor err" if report.error_count > 0 else "opsnav-doctor warn"
                doc_title = f"{report.error_count} error(s), {report.warning_count} warning(s) — open Config Doctor"
                doctor_badge = (
                    f'<a class="{doc_cls}" href="/editor?doctor=1" title="{_html.escape(doc_title)}">'
                    f'&#9888; {total_issues} issue{"s" if total_issues != 1 else ""}</a>'
                )
        help_cls = "opsnav-help active" if path == "/help" else "opsnav-help"
        help_link = f'<a class="{help_cls}" href="/help" title="Quick guide, AAR codes &amp; printing tips">? Help</a>'
        active = (
            f'<a class="opsnav-layout" href="/" title="Switch layout">{_html.escape(layout_name)} &#9662;</a>'
            if layout_name
            else ""
        )
        nav = (
            "<style>.opsnav{display:flex;align-items:center;gap:.25rem;flex-wrap:wrap;background:#0b1220;"
            "padding:.35rem .9rem;font:600 13px -apple-system,Segoe UI,Roboto,sans-serif;border-bottom:1px solid #1e293b}"
            ".opsnav .brand{color:#f8fafc;font-size:13px;font-weight:800;margin-right:.8rem;text-decoration:none;letter-spacing:.3px}"
            ".opsnav a{color:#cbd5e1;text-decoration:none;padding:.3rem .65rem;border-radius:5px}"
            ".opsnav a:hover{background:#1e293b;color:#fff}.opsnav a.active{background:#2563eb;color:#fff}"
            ".opsnav .sp{flex:1}.opsnav a.opsnav-layout{border:1px solid #334155;color:#e2e8f0}"
            ".opsnav a.opsnav-doctor{font-size:12px;padding:.25rem .55rem;border-radius:999px;font-weight:700}"
            ".opsnav a.opsnav-doctor.err{background:#991b1b;color:#fff;border:1px solid #ef4444}"
            ".opsnav a.opsnav-doctor.err:hover{background:#b91c1c}"
            ".opsnav a.opsnav-doctor.warn{background:#92400e;color:#fef3c7;border:1px solid #f59e0b}"
            ".opsnav a.opsnav-doctor.warn:hover{background:#b45309}"
            ".opsnav a.opsnav-help{color:#94a3b8;font-weight:600}"
            ".ops-page-header{background:#fff;border-bottom:1px solid #e2e8f0}"
            ".ops-page-header-inner{max-width:1280px;margin:0 auto;padding:1rem 1.5rem;display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap}"
            ".ops-page-title{font-size:1.35rem;font-weight:800;margin:0;color:#0f172a;letter-spacing:-.01em;line-height:1.2}"
            ".ops-page-sub{font-size:.85rem;color:#64748b;margin-top:.2rem}"
            ".ops-page-actions{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}"
            ".ops-btn{padding:.45rem .85rem;border-radius:6px;font-size:.82rem;font-weight:600;border:1px solid #cbd5e1;background:#fff;color:#0f172a;text-decoration:none;cursor:pointer;display:inline-flex;align-items:center;gap:.35rem}"
            ".ops-btn:hover{background:#f1f5f9}"
            ".ops-btn-primary{background:#1e3a8a;border-color:#1e3a8a;color:#fff}.ops-btn-primary:hover{background:#1e40af}"
            ".ops-btn-success{background:#15803d;border-color:#15803d;color:#fff}.ops-btn-success:hover{background:#166534}"
            "@media (prefers-color-scheme:dark){"
            ".ops-page-header{background:#1e293b;border-bottom-color:#334155}"
            ".ops-page-title{color:#f8fafc}.ops-page-sub{color:#94a3b8}"
            ".ops-btn{background:#0f172a;border-color:#334155;color:#f1f5f9}.ops-btn:hover{background:#334155}"
            ".ops-btn-primary{background:#2563eb;border-color:#3b82f6;color:#fff}.ops-btn-primary:hover{background:#1d4ed8}"
            ".ops-btn-success{background:#16a34a;border-color:#22c55e;color:#fff}.ops-btn-success:hover{background:#15803d}"
            "}"
            "@media print{.opsnav,.ops-page-header{display:none!important}}</style>"
            f'<nav class="opsnav"><a class="{brand_cls}" href="/" title="Your Layouts">OpsTools</a>{links}<span class="sp"></span>{doctor_badge}{help_link}{active}</nav>'
        )
        return _re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + nav, html, count=1)

    @staticmethod
    def _build_workspaces_payload() -> dict:
        cfg = _get_configured_paths_snapshot()
        l_path, _, _ = resolve_layout_files(
            layout_dir=cfg.get("layout_dir"),
            layout_file=cfg.get("layout"),
            roster_file=cfg.get("roster"),
            traffic_file=cfg.get("traffic"),
        )
        active_dir = str(l_path.parent.resolve())
        active_is_sample = is_inside_repo(l_path)
        user_layouts = list_user_layouts()
        workspaces = [
            {
                "name": "Built-in Sample (Southern Pacific)",
                "path": "__sample__",
                "is_sample": True,
            },
            *user_layouts,
        ]
        # Include externally passed -L layout if it isn't in user_data_root or repo sample
        if not active_is_sample and not any(w["path"] == active_dir for w in user_layouts):
            workspaces.append(
                {
                    "name": Path(active_dir).name,
                    "path": active_dir,
                    "is_sample": False,
                }
            )
        try:
            active_layout = load_app_data()["layout"]
        except Exception:
            active_layout = None
        default_out = default_packet_dir(active_layout)
        return {
            "ok": True,
            "root": str(get_user_data_root()),
            "default_output_dir": str(default_out),
            "active_path": "__sample__" if active_is_sample else active_dir,
            "active_is_sample": active_is_sample,
            "workspaces": workspaces,
        }

    def _handle_workspace_select(self, body: dict):
        target = str(body.get("path") or "").strip()
        if not target or target == "__sample__":
            with _CACHE_LOCK:
                CONFIGURED_PATHS["layout_dir"] = None
                CONFIGURED_PATHS["layout"] = None
                CONFIGURED_PATHS["trains"] = None
                CONFIGURED_PATHS["roster"] = None
                CONFIGURED_PATHS["traffic"] = None
                _APP_DATA_CACHE["key"] = None
                _APP_DATA_CACHE["data"] = None
            set_last_active_layout_dir(None)
        else:
            p = Path(target).expanduser().resolve()
            if not p.is_dir() or not has_layout_file(p):
                raise ValueError(f"Workspace directory '{target}' does not contain a layout file.")
            with _CACHE_LOCK:
                CONFIGURED_PATHS["layout_dir"] = str(p)
                CONFIGURED_PATHS["layout"] = None
                CONFIGURED_PATHS["trains"] = None
                CONFIGURED_PATHS["roster"] = None
                CONFIGURED_PATHS["traffic"] = None
                _APP_DATA_CACHE["key"] = None
                _APP_DATA_CACHE["data"] = None
            set_last_active_layout_dir(p)
        self._send_json(self._build_workspaces_payload())

    def _handle_workspace_create(self, body: dict):
        name = str(body.get("name") or "").strip()
        sample = bool(body.get("sample", False))
        template = body.get("template")
        new_dir = create_user_layout(name=name, sample=sample, template=template)
        with _CACHE_LOCK:
            CONFIGURED_PATHS["layout_dir"] = str(new_dir)
            CONFIGURED_PATHS["layout"] = None
            CONFIGURED_PATHS["trains"] = None
            CONFIGURED_PATHS["roster"] = None
            CONFIGURED_PATHS["traffic"] = None
            _APP_DATA_CACHE["key"] = None
            _APP_DATA_CACHE["data"] = None
        payload = self._build_workspaces_payload()
        payload["created_path"] = str(new_dir)
        payload["created_name"] = new_dir.name
        self._send_json(payload)

    def _handle_workspace_delete(self, body: dict):
        target_path = str(body.get("path") or "").strip()
        confirm_name = str(body.get("confirm_name") or "").strip()
        deleted = delete_user_layout(target_path, confirm_name=confirm_name)

        active_dir = _get_configured_paths_snapshot().get("layout_dir")
        if active_dir and Path(active_dir).expanduser().resolve() == deleted:
            remaining = list_user_layouts()
            next_dir = str(remaining[0]["path"]) if remaining else None
            with _CACHE_LOCK:
                CONFIGURED_PATHS["layout_dir"] = next_dir
                CONFIGURED_PATHS["layout"] = None
                CONFIGURED_PATHS["trains"] = None
                CONFIGURED_PATHS["roster"] = None
                CONFIGURED_PATHS["traffic"] = None
            set_last_active_layout_dir(Path(next_dir) if next_dir else None)

        clear_app_data_cache()
        payload = self._build_workspaces_payload()
        payload["deleted_path"] = str(deleted)
        payload["deleted_name"] = deleted.name
        self._send_json(payload)

    def _handle_workspace_export_zip(self, query: dict):
        """Package a layout's YAML files into a downloadable .zip archive."""
        target = str((query.get("path") or [""])[0] or "").strip()
        buf = io.BytesIO()

        if not target or target == "__sample__":
            l_path, r_path, t_path = resolve_layout_files(layout_dir=str(SAMPLE_LAYOUT_DIR))
            layout = load_layout_file(l_path)
            cars = load_roster_file(r_path)
            traffic = load_traffic_bundle(t_path)
            layout_dump = layout.model_dump(exclude_none=True, mode="json")
            trains_dump = layout_dump.pop("trains", [])
            slug = "southern_pacific_sample"
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr(f"{slug}/layout.yaml", yaml.safe_dump(layout_dump, sort_keys=False))
                zf.writestr(f"{slug}/trains.yaml", yaml.safe_dump({"trains": trains_dump}, sort_keys=False))
                zf.writestr(
                    f"{slug}/roster.yaml",
                    yaml.safe_dump({"cars": [c.model_dump(exclude_none=True, mode="json") for c in cars]}, sort_keys=False),
                )
                traffic_payload = {
                    "waybills": [w.model_dump(exclude_none=True, mode="json") for w in traffic["waybills"]],
                    "empty_cars": [e.model_dump(exclude_none=True, mode="json") for e in traffic["empty_cars"]],
                    "bad_orders": [b.model_dump(exclude_none=True, mode="json") for b in traffic["bad_orders"]],
                    "overlay_slips": [o.model_dump(exclude_none=True, mode="json") for o in traffic["overlay_slips"]],
                }
                zf.writestr(f"{slug}/traffic.yaml", yaml.safe_dump(traffic_payload, sort_keys=False))
        else:
            p = Path(target).expanduser().resolve()
            root = get_user_data_root().resolve()
            cfg_dir = CONFIGURED_PATHS.get("layout_dir")
            cfg_resolved = Path(cfg_dir).expanduser().resolve() if cfg_dir else None
            allowed = (p == root or root in p.parents) or (cfg_resolved is not None and p == cfg_resolved)
            if not allowed or not p.is_dir() or not has_layout_file(p):
                self._send_json({"ok": False, "error": "Invalid or unauthorized layout directory."}, status=403)
                return

            slug = re.sub(r"[^A-Za-z0-9._-]+", "_", p.name).strip("_.") or "layout"
            yaml_files = sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() in (".yaml", ".yml"))
            if not yaml_files:
                yaml_files = sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() == ".csv")
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for f in yaml_files:
                    zf.write(f, arcname=f"{slug}/{f.name}")

        zip_bytes = buf.getvalue()
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="{slug}.zip"')
        self.send_header("Content-Length", str(len(zip_bytes)))
        self.end_headers()
        self.wfile.write(zip_bytes)

    def _handle_browse_folder(self, body: dict):
        """Open a native OS folder chooser on the local machine (macOS/Windows/Linux)."""
        initial = str(body.get("initial_dir") or "").strip()
        prompt = "".join(c for c in str(body.get("prompt") or "Select Output Folder for opsTools Packet") if c not in "\"'`$\\")[:120]
        try:
            if sys.platform == "darwin":
                script = f'POSIX path of (choose folder with prompt "{prompt}")'
                proc = subprocess.run(
                    ["osascript", "-e", script],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=False,
                )
                if proc.returncode != 0:
                    stderr = (proc.stderr or "").lower()
                    if "cancel" in stderr or "-128" in stderr:
                        self._send_json({"ok": True, "cancelled": True})
                        return
                    self._send_json({"ok": False, "error": proc.stderr.strip() or "Folder picker failed."})
                    return
                selected = proc.stdout.strip().rstrip("/") or "/"
                self._send_json({"ok": True, "path": selected})
                return

            if sys.platform.startswith("win"):
                ps_cmd = (
                    "Add-Type -AssemblyName System.Windows.Forms; "
                    "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
                    f"$f.Description = '{prompt}'; "
                    "if ($f.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $f.SelectedPath }"
                )
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=False,
                )
                selected = proc.stdout.strip()
                if not selected:
                    self._send_json({"ok": True, "cancelled": True})
                    return
                self._send_json({"ok": True, "path": selected})
                return

            # Linux: zenity or kdialog
            if shutil.which("zenity"):
                cmd = ["zenity", "--file-selection", "--directory", f"--title={prompt}"]
                if initial:
                    cmd.append(f"--filename={initial}/")
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
                if proc.returncode != 0:
                    self._send_json({"ok": True, "cancelled": True})
                    return
                self._send_json({"ok": True, "path": proc.stdout.strip()})
                return
            if shutil.which("kdialog"):
                cmd = ["kdialog", "--getexistingdirectory", initial or str(Path.home())]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
                if proc.returncode != 0:
                    self._send_json({"ok": True, "cancelled": True})
                    return
                self._send_json({"ok": True, "path": proc.stdout.strip()})
                return

            self._send_json(
                {
                    "ok": False,
                    "unsupported": True,
                    "error": "No native folder dialog found on this system. Please type or paste a folder path.",
                }
            )
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)})

    def _handle_export_packet(self, body: dict):
        data = load_app_data()
        layout = data["layout"]
        section = str(body.get("section") or "all").strip().lower()
        card_system = str(body.get("card_system") or "gaming").strip().lower()
        fmt = str(body.get("format") or "pdf").strip().lower()
        label_pos = str(body.get("label_position") or "top").strip().lower()
        half_sheet = bool(body.get("half_sheet", False))
        pdf_engine = str(body.get("pdf_engine") or "auto").strip().lower()
        raw_per_car = body.get("max_per_car")
        if raw_per_car is None:
            raw_per_car = body.get("per_car")
        raw_per_car_str = str(raw_per_car).strip().lower() if raw_per_car is not None else ""
        if raw_per_car_str in ("", "all", "0", "none", "unlimited"):
            max_per_car = None
        else:
            try:
                max_per_car = max(1, int(raw_per_car_str))
            except ValueError:
                max_per_car = None
        destination_shapes = bool(body.get("destination_shapes", False))

        raw_out = str(body.get("output_dir") or "").strip()
        if raw_out:
            dest_dir = Path(raw_out).expanduser().resolve()
        else:
            dest_dir = default_packet_dir(layout)

        items = build_session_packet_items(
            layout=layout,
            cars=data["cars"],
            waybills=data["waybills"],
            empty_cars=data["empty_cars"],
            bad_orders=data["bad_orders"],
            section=section,
            card_system=card_system,
            label_position=label_pos,
            half_sheet=half_sheet,
            max_per_car=max_per_car,
            destination_shapes=destination_shapes,
        )
        if not items:
            raise ValueError("No documents matched the selected section and layout data.")

        dest_dir.mkdir(parents=True, exist_ok=True)
        written_files = []
        if fmt == "html":
            for _, stem, html in items:
                out_path = dest_dir / f"{stem}.html"
                out_path.write_text(html, encoding="utf-8")
                written_files.append(out_path)
        else:
            batch = [(html, dest_dir / f"{stem}.pdf") for _, stem, html in items]
            try:
                written_files = export_html_batch_to_pdfs(batch, engine=pdf_engine)
            except PDFBackendError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
                return

        self._send_json(
            {
                "ok": True,
                "output_dir": str(dest_dir),
                "format": fmt,
                "files": [
                    {
                        "name": path.name,
                        "label": label,
                        "size_kb": round(path.stat().st_size / 1024.0, 1),
                    }
                    for (label, _, _), path in zip(items, written_files)
                ],
            }
        )

    def _handle_editor_import_csv(self, body: dict):
        kind = (body.get("kind") or "").strip().lower()
        csv_text = body.get("csv_text") or ""
        if not csv_text.strip():
            raise ValueError("CSV text is empty.")

        if kind in ("roster", "cars"):
            items = [c.model_dump(exclude_none=True, mode="json") for c in import_roster_csv_text(csv_text)]
            self._send_json({"ok": True, "kind": "roster", "items": items})
        elif kind == "waybills":
            items = [w.model_dump(exclude_none=True, mode="json") for w in import_waybills_csv_text(csv_text)]
            self._send_json({"ok": True, "kind": "waybills", "items": items})
        elif kind == "empty_cars":
            items = [e.model_dump(exclude_none=True, mode="json") for e in import_empty_cars_csv_text(csv_text)]
            self._send_json({"ok": True, "kind": "empty_cars", "items": items})
        elif kind == "bad_orders":
            items = [b.model_dump(exclude_none=True, mode="json") for b in import_bad_orders_csv_text(csv_text)]
            self._send_json({"ok": True, "kind": "bad_orders", "items": items})
        elif kind == "trains":
            items = [t.model_dump(exclude_none=True, mode="json") for t in import_trains_csv_text(csv_text)]
            self._send_json({"ok": True, "kind": "trains", "items": items})
        elif kind in ("layout_tracks", "layout"):
            layout_obj = import_layout_csv_text(csv_text)
            self._send_json(
                {
                    "ok": True,
                    "kind": "layout_tracks",
                    "layout": layout_obj.model_dump(exclude_none=True, mode="json"),
                }
            )
        else:
            raise ValueError(f"Unsupported CSV import kind: {kind}")

    def _send_html(self, content: str):
        encoded = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_json(self, payload: dict, status: int = 200):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_download(self, content: str, filename: str, content_type: str):
        encoded = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        # Clean logging output (avoid slow reverse DNS via address_string())
        print(f"[opsTools HTTP] {self.client_address[0]} - {format % args}")


class ThreadingOpsServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def run_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    layout_dir: str = None,
    layout: str = None,
    trains: str = None,
    roster: str = None,
    traffic: str = None,
):
    if not any([layout_dir, layout, trains, roster, traffic]):
        cwd = Path.cwd()
        cwd_has_layout = any(
            (cwd / fn).exists()
            for fn in ("layout.yaml", "sample_layout.yaml", "layout_tracks.csv", "layout.csv")
        )
        if not cwd_has_layout:
            last_dir = get_last_active_layout_dir()
            if last_dir is not None:
                layout_dir = str(last_dir)

    CONFIGURED_PATHS["layout_dir"] = layout_dir
    CONFIGURED_PATHS["layout"] = layout
    CONFIGURED_PATHS["trains"] = trains
    CONFIGURED_PATHS["roster"] = roster
    CONFIGURED_PATHS["traffic"] = traffic
    clear_app_data_cache()

    server_address = (host, port)
    with ThreadingOpsServer(server_address, OpsHttpHandler) as httpd:
        display_host = "localhost" if host == "0.0.0.0" else host
        print("\n=======================================================")
        print("OpsTools Server Running!")
        print(f"Workspaces Root:  {get_user_data_root()}")
        if layout_dir:
            print(f"Layout Directory: {layout_dir}")
        if layout:
            print(f"Layout File:      {layout}")
        if trains:
            print(f"Trains File:      {trains}")
        if roster:
            print(f"Roster File:      {roster}")
        if traffic:
            print(f"Traffic File:     {traffic}")
        print("-------------------------------------------------------")
        print("INTERACTIVE SCREENS:")
        print(f"  Layouts Home:     http://{display_host}:{port}/")
        print(f"  Editor:           http://{display_host}:{port}/editor")
        print(f"  Waybills:         http://{display_host}:{port}/waybills")
        print(f"  Switch Lists:     http://{display_host}:{port}/switchlists")
        print(f"  Dispatch:         http://{display_host}:{port}/dispatch")
        print(f"  Layout Topology:  http://{display_host}:{port}/topology  (SVG: /topology?format=svg)")
        print(f"  Sleeve Simulator: http://{display_host}:{port}/simulator")
        print("\nGAMING CARD SIZED WAYBILLS (2.5\" x 3.5\"):")
        print(f"  Sleeve Labels:    http://{display_host}:{port}/print/labels")
        print(f"  All Waybills:     http://{display_host}:{port}/print/waybills")
        print(f"  Empty Car Bills:  http://{display_host}:{port}/print/empty")
        print(f"  Bad Order Slips:  http://{display_host}:{port}/print/bad-orders")
        print(f"  Overlay Slips:    http://{display_host}:{port}/print/overlays")
        print(f"  Weigh Slips:      http://{display_host}:{port}/print/weigh-slips")
        print(f"  Caboose Cards:    http://{display_host}:{port}/print/caboose-cards")
        print(f"  MOW Waybills:     http://{display_host}:{port}/print/mow-waybills")
        print("\nMICRO-MARK POCKET WAYBILLS (2\" x 3\" SINGLE-MOVE):")
        print(f"  All Waybills:     http://{display_host}:{port}/print/waybills-micromark")
        print(f"  Empty Car Bills:  http://{display_host}:{port}/print/empty-micromark")
        print("\nMICRO-MARK 4-CYCLE WAYBILLS (2\" x 3\" POCKETS):")
        print(f"  4-Cycle Foldover: http://{display_host}:{port}/print/waybills-4cycle")
        print(f"  4-Cycle Duplex:   http://{display_host}:{port}/print/waybills-4cycle-duplex")
        print(f"  Calibration:      http://{display_host}:{port}/print/duplex-calibration")
        print("\nSCHEDULED OPERATIONS & TIMETABLE:")
        print(f"  Switch Lists:     http://{display_host}:{port}/print/switchlist  /print/switchlist-half")
        print(f"  Yardmaster:       http://{display_host}:{port}/print/yardlist")
        print(f"  Car Inventory:    http://{display_host}:{port}/print/inventory")
        print(f"  Pairs List:       http://{display_host}:{port}/print/pairs-list")
        print(f"  Active Staging:   http://{display_host}:{port}/print/mole-sheet")
        print(f"  Marine Car Float: http://{display_host}:{port}/print/float-manifest")
        print(f"  Timetable (ETT):  http://{display_host}:{port}/print/timetable  (Pocket: /print/timetable?half=1)")
        print(f"  Train Sheet:      http://{display_host}:{port}/print/train-sheet")
        print("\nBLANK DISPATCHING & OPERATOR PADS:")
        print(f"  Form 19 Orders:   http://{display_host}:{port}/print/train-orders")
        print(f"  Clearance Form A: http://{display_host}:{port}/print/clearance")
        print(f"  Track Warrant:    http://{display_host}:{port}/print/track-warrant  (Full: /print/track-warrant?full=1)")
        print("=======================================================\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")
            httpd.shutdown()
