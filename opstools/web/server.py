import http.server
import socketserver
from pathlib import Path
from typing import Optional
import yaml
from jinja2 import Environment, FileSystemLoader

from opstools.models.roster import Car
from opstools.models.layout import Layout
from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
from opstools.renderers.card_renderer import (
    render_sleeve_backers,
    render_sleeve_labels,
    render_prototype_waybills,
    render_empty_car_waybills,
    render_bad_orders,
)
from opstools.renderers.switch_list_renderer import render_switch_list
from opstools.engine.ops_engine import OpsEngine

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WEB_TEMPLATE_DIR = BASE_DIR / "templates" / "web"


def load_app_data():
    with open(DATA_DIR / "sample_roster.yaml", "r", encoding="utf-8") as f:
        r_data = yaml.safe_load(f)
    with open(DATA_DIR / "sample_layout.yaml", "r", encoding="utf-8") as f:
        l_data = yaml.safe_load(f)
    with open(DATA_DIR / "sample_traffic.yaml", "r", encoding="utf-8") as f:
        t_data = yaml.safe_load(f)

    cars = [Car(**item) for item in r_data.get("cars", [])]
    layout = Layout(**l_data)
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
    sheet = engine.generate_switch_list()

    return {
        "cars": cars,
        "layout": layout,
        "waybills": waybills,
        "empty_cars": empty_cars,
        "bad_orders": bad_orders,
        "sheet": sheet,
    }


class OpsHttpHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        data = load_app_data()
        path = self.path.split("?")[0].rstrip("/")
        if path == "":
            path = "/"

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
            elif path == "/conductor":
                template = env.get_template("conductor.html.j2")
                html = template.render(sheet=data["sheet"])
                self._send_html(html)
            elif path == "/print/backers":
                html = render_sleeve_backers(data["cars"])
                self._send_html(html)
            elif path == "/print/labels":
                html = render_sleeve_labels(data["cars"])
                self._send_html(html)
            elif path == "/print/waybills":
                html = render_prototype_waybills(data["waybills"])
                self._send_html(html)
            elif path == "/print/empty":
                html = render_empty_car_waybills(data["empty_cars"])
                self._send_html(html)
            elif path == "/print/badorders":
                html = render_bad_orders(data["bad_orders"])
                self._send_html(html)
            elif path == "/print/switchlist":
                html = render_switch_list(data["sheet"], half_sheet=False)
                self._send_html(html)
            elif path == "/print/switchlist-half":
                html = render_switch_list(data["sheet"], half_sheet=True)
                self._send_html(html)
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


def run_server(host: str = "0.0.0.0", port: int = 8000):
    server_address = (host, port)
    # Allow address reuse so stopping and restarting doesn't hit TIME_WAIT
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(server_address, OpsHttpHandler) as httpd:
        display_host = "localhost" if host == "0.0.0.0" else host
        print(f"\n=======================================================")
        print(f"🚂 opsTools Server Running!")
        print(f"👉 Web Dashboard:    http://{display_host}:{port}/")
        print(f"📱 Mobile Conductor: http://{display_host}:{port}/conductor")
        print(f"🖨️  Print Backers:    http://{display_host}:{port}/print/backers")
        print(f"🖨️  Print Waybills:   http://{display_host}:{port}/print/waybills")
        print(f"🖨️  Print Switchlist: http://{display_host}:{port}/print/switchlist")
        print(f"=======================================================\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")
            httpd.shutdown()
