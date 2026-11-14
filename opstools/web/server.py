import http.server
import socketserver
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import yaml
from jinja2 import Environment, FileSystemLoader

from opstools.models.roster import Car
from opstools.models.layout import Layout
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.renderers.card_renderer import (
    render_sleeve_backers,
    render_sleeve_labels,
    render_prototype_waybills,
    render_micromark_waybills,
    render_micromark_4cycle_waybills,
    render_empty_car_bills,
    render_micromark_empty_car_bills,
    render_bad_orders,
)
from opstools.renderers.switch_list_renderer import (
    render_switch_list,
    render_yard_list,
    render_car_float_manifest,
    render_mole_staging_sheet,
)
from opstools.renderers.dispatch_renderer import (
    render_employee_timetable,
    render_dispatcher_train_sheet,
    render_train_orders_form19,
    render_clearance_form_a,
    render_track_warrant,
)
from opstools.renderers.topology_renderer import render_layout_topology
from opstools.engine.ops_engine import OpsEngine
from opstools.engine.timetable_engine import TimetableEngine
from opstools.discovery import resolve_layout_files

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_TEMPLATE_DIR = BASE_DIR / "templates" / "web"

# Configured paths for the running server instance
CONFIGURED_PATHS = {
    "layout_dir": None,
    "layout": None,
    "roster": None,
    "traffic": None,
}


def load_app_data():
    layout_path, roster_path, traffic_path = resolve_layout_files(
        layout_dir=CONFIGURED_PATHS.get("layout_dir"),
        layout_file=CONFIGURED_PATHS.get("layout"),
        roster_file=CONFIGURED_PATHS.get("roster"),
        traffic_file=CONFIGURED_PATHS.get("traffic"),
    )

    # Support CSV or YAML for roster
    if roster_path.suffix.lower() == ".csv":
        from opstools.importers.csv_importer import import_roster_csv
        cars = import_roster_csv(roster_path)
    else:
        with open(roster_path, "r", encoding="utf-8") as f:
            r_data = yaml.safe_load(f) or {}
        cars = [Car(**item) for item in r_data.get("cars", [])]

    # Support layout YAML
    with open(layout_path, "r", encoding="utf-8") as f:
        l_data = yaml.safe_load(f) or {}
    layout = Layout(**l_data)

    # Support CSV or YAML for traffic / waybills
    if traffic_path.suffix.lower() == ".csv":
        from opstools.importers.csv_importer import import_waybills_csv
        waybills = import_waybills_csv(traffic_path)
        empty_cars = []
        bad_orders = []
    else:
        with open(traffic_path, "r", encoding="utf-8") as f:
            t_data = yaml.safe_load(f) or {}
        waybills = [WaybillRecord(**item) for item in t_data.get("waybills", [])]
        empty_cars = [EmptyCarRecord(**item) for item in t_data.get("empty_cars", [])]
        bad_orders = [BadOrderRecord(**item) for item in t_data.get("bad_orders", [])]

    engine = OpsEngine(
        layout=layout,
        cars=cars,
        waybills=waybills,
        empty_cars=empty_cars,
        bad_orders=bad_orders,
    )
    all_sheets = engine.generate_all_switch_lists()
    primary_sheet = all_sheets[0] if all_sheets else engine.generate_switch_list()
    yard_sheet = engine.generate_yard_list()
    if layout.has_car_float:
        try:
            float_manifest = engine.generate_car_float_manifest()
        except Exception:
            float_manifest = None
    else:
        float_manifest = None
    if layout.has_staging:
        try:
            mole_sheet = engine.generate_mole_staging_sheet()
        except Exception:
            mole_sheet = None
    else:
        mole_sheet = None
    timetable_engine = TimetableEngine(layout)

    return {
        "engine": engine,
        "timetable_engine": timetable_engine,
        "cars": cars,
        "layout": layout,
        "trains": layout.trains,
        "waybills": waybills,
        "empty_cars": empty_cars,
        "bad_orders": bad_orders,
        "sheet": primary_sheet,
        "all_sheets": all_sheets,
        "yard_sheet": yard_sheet,
        "float_manifest": float_manifest,
        "mole_sheet": mole_sheet,
    }


class OpsHttpHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        data = load_app_data()
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path == "":
            path = "/"
        query = parse_qs(parsed.query)

        env = Environment(
            loader=FileSystemLoader(str(WEB_TEMPLATE_DIR)),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True,
        )

        try:
            if path == "/":
                template = env.get_template("index.html.j2")
                html = template.render(**data)
                self._send_html(html)
            elif path in ("/trainmaster", "/tm"):
                template = env.get_template("trainmaster.html.j2")
                html = template.render(**data)
                self._send_html(html)
            elif path == "/conductor":
                train_name = query.get("train", [None])[0]
                if train_name:
                    conductor_sheet = data["engine"].generate_switch_list(train_id=train_name)
                else:
                    conductor_sheet = data["sheet"]
                template = env.get_template("conductor.html.j2")
                html = template.render(sheet=conductor_sheet, trains=data["trains"])
                self._send_html(html)
            elif path == "/print/backers":
                html = render_sleeve_backers(data["cars"])
                self._send_html(html)
            elif path == "/print/labels":
                html = render_sleeve_labels(data["cars"])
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
                if is_duplex:
                    html = render_micromark_4cycle_waybills(target_wbs, double_sided=True)
                elif "4cycle" in path or wb_cycles == "4" or wb_size in ("micromark-4cycle", "4cycle", "4-cycle", "2x3-4cycle"):
                    html = render_micromark_4cycle_waybills(target_wbs)
                elif "micromark" in path or wb_size in ("micromark", "2x3", "mm"):
                    html = render_micromark_waybills(target_wbs)
                else:
                    html = render_prototype_waybills(target_wbs)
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
                    html = render_empty_car_bills(data["empty_cars"])
                self._send_html(html)
            elif path in ("/print/badorders", "/print/bad-orders"):
                html = render_bad_orders(data["bad_orders"])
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
                elif fmt in ("mermaid", "mmd", "text", "txt"):
                    encoded = content.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(encoded)))
                    self.end_headers()
                    self.wfile.write(encoded)
                else:
                    self._send_html(content)
            else:
                self.send_error(404, f"Path not found: {self.path}")
        except Exception as e:
            self.send_error(500, f"Internal error: {e}")

    def _send_html(self, content: str):
        encoded = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        # Clean logging output
        print(f"[opsTools HTTP] {self.address_string()} - {format % args}")


def run_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    layout_dir: str = None,
    layout: str = None,
    roster: str = None,
    traffic: str = None,
):
    CONFIGURED_PATHS["layout_dir"] = layout_dir
    CONFIGURED_PATHS["layout"] = layout
    CONFIGURED_PATHS["roster"] = roster
    CONFIGURED_PATHS["traffic"] = traffic

    server_address = (host, port)
    # Allow address reuse so stopping and restarting doesn't hit TIME_WAIT
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(server_address, OpsHttpHandler) as httpd:
        display_host = "localhost" if host == "0.0.0.0" else host
        print("\n=======================================================")
        print("🚂 opsTools Server Running!")
        if layout_dir:
            print(f"📁 Layout Directory: {layout_dir}")
        if layout:
            print(f"📐 Layout File:      {layout}")
        if roster:
            print(f"📋 Roster File:      {roster}")
        if traffic:
            print(f"📦 Traffic File:     {traffic}")
        print("-------------------------------------------------------")
        print("🖥️  INTERACTIVE SCREENS:")
        print(f"  👉 Web Dashboard:    http://{display_host}:{port}/")
        print(f"  🎖️  TrainMaster:      http://{display_host}:{port}/trainmaster")
        print(f"  📱 Mobile Conductor: http://{display_host}:{port}/conductor")
        print(f"  🗺️  Layout Topology:  http://{display_host}:{port}/topology  (SVG: /topology?format=svg)")
        print("\n⚾ BASEBALL SLEEVE SYSTEM (2.5\" x 3.5\"):")
        print(f"  🏷️  Sleeve Backers:   http://{display_host}:{port}/print/backers")
        print(f"  🔖 Sleeve Labels:    http://{display_host}:{port}/print/labels")
        print(f"  📄 Loaded Waybills:  http://{display_host}:{port}/print/waybills")
        print(f"  📜 Empty Car Slips:  http://{display_host}:{port}/print/empty")
        print(f"  ⚠️  Bad Order Slips:  http://{display_host}:{port}/print/bad-orders")
        print("\n✂️  MICRO-MARK POCKET WAYBILLS (2\" x 3\" SINGLE-MOVE):")
        print(f"  ✂️  Loaded Waybills:  http://{display_host}:{port}/print/waybills-micromark")
        print(f"  📜 Empty Car Slips:  http://{display_host}:{port}/print/empty-micromark")
        print("\n🔄 MICRO-MARK 4-CYCLE WAYBILLS (2\" x 3\" POCKETS):")
        print(f"  🔄 4-Cycle Foldover: http://{display_host}:{port}/print/waybills-4cycle")
        print(f"  🖨️  4-Cycle Duplex:   http://{display_host}:{port}/print/waybills-4cycle-duplex")
        print("\n📝 SCHEDULED OPERATIONS & TIMETABLE:")
        print(f"  📋 Switch Lists:     http://{display_host}:{port}/print/switchlist  /print/switchlist-half")
        print(f"  🏢 Yardmaster:       http://{display_host}:{port}/print/yardlist")
        print(f"  🦔 Active Staging:   http://{display_host}:{port}/print/mole-sheet")
        print(f"  🌊 Marine Car Float: http://{display_host}:{port}/print/float-manifest")
        print(f"  📅 Timetable (ETT):  http://{display_host}:{port}/print/timetable  (Pocket: /print/timetable?half=1)")
        print(f"  📊 Train Sheet:      http://{display_host}:{port}/print/train-sheet")
        print("\n📋 BLANK DISPATCHING & OPERATOR PADS:")
        print(f"  📝 Form 19 Orders:   http://{display_host}:{port}/print/train-orders")
        print(f"  🎫 Clearance Form A: http://{display_host}:{port}/print/clearance")
        print(f"  🛡️  Track Warrant:    http://{display_host}:{port}/print/track-warrant  (Full: /print/track-warrant?full=1)")
        print("=======================================================\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")
            httpd.shutdown()
