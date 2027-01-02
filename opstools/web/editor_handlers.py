"""Visual Editor, YAML/CSV export, validation/autofix, and traffic generation handlers."""

from __future__ import annotations

import json
from jinja2 import Environment

from opstools.discovery import load_traffic_bundle, set_last_active_layout_dir
from opstools.engine.traffic_generator import (
    generate_bridge_traffic,
    generate_local_traffic,
    merge_traffic_bundles,
)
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
from opstools.importers.opsig import OPSIG_URLS, generate_traffic_from_opsig
from opstools.models.layout import Layout, TrackType
from opstools.models.roster import AAR_DESIGNATIONS, Car
from opstools.models.waybill import (
    RAILROAD_WAYBILL_STYLES,
    BadOrderRecord,
    EmptyCarRecord,
    WaybillRecord,
)
from opstools.validator import autofix_raw_data, validate_raw_data
from opstools.yaml_utils import yaml_dump


class EditorHandlersMixin:
    """HTTP handler mixin for the visual editor, exports, validation, and traffic generation."""

    def _serve_editor(self, env: Environment, data: dict):
        from opstools.web import server as _srv

        layout_dict = data["layout"].model_dump(exclude_none=True, mode="json")
        cars_list = [c.model_dump(exclude_none=True, mode="json") for c in data["cars"]]
        wb_list = [w.model_dump(exclude_none=True, mode="json") for w in data["waybills"]]
        eb_list = [e.model_dump(exclude_none=True, mode="json") for e in data["empty_cars"]]
        bo_list = [b.model_dump(exclude_none=True, mode="json") for b in data["bad_orders"]]
        validation = data["validation"]
        writable_l, writable_tr, writable_r, writable_t, is_sandbox_ws = _srv.resolve_writable_paths()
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
            content = yaml_dump(layout_dump)
            self._send_download(content, filename, "text/yaml; charset=utf-8")
        elif filename == "trains.yaml":
            content = yaml_dump(
                {"trains": [t.model_dump(exclude_none=True, mode="json") for t in layout.trains]},
            )
            self._send_download(content, filename, "text/yaml; charset=utf-8")
        elif filename == "roster.yaml":
            content = yaml_dump({"cars": [c.model_dump(exclude_none=True, mode="json") for c in cars]})
            self._send_download(content, filename, "text/yaml; charset=utf-8")
        elif filename == "traffic.yaml":
            payload = {
                "waybills": [w.model_dump(exclude_none=True, mode="json") for w in waybills],
                "empty_cars": [e.model_dump(exclude_none=True, mode="json") for e in empty_cars],
                "bad_orders": [b.model_dump(exclude_none=True, mode="json") for b in bad_orders],
            }
            content = yaml_dump(payload)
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
        from opstools.web import server as _srv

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

        l_out, tr_out, r_out, t_out, used_user_ws = _srv.resolve_writable_paths()
        l_out.parent.mkdir(parents=True, exist_ok=True)
        tr_out.parent.mkdir(parents=True, exist_ok=True)
        r_out.parent.mkdir(parents=True, exist_ok=True)
        t_out.parent.mkdir(parents=True, exist_ok=True)

        layout_dump = layout_obj.model_dump(exclude_none=True, mode="json")
        trains_dump = layout_dump.pop("trains", [])
        l_out.write_text(yaml_dump(layout_dump), encoding="utf-8")
        tr_out.write_text(yaml_dump({"trains": trains_dump}), encoding="utf-8")
        r_out.write_text(
            yaml_dump({"cars": [c.model_dump(exclude_none=True, mode="json") for c in cars_objs]}),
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
        t_out.write_text(yaml_dump(traffic_payload), encoding="utf-8")

        with _srv._CACHE_LOCK:
            if used_user_ws:
                _srv.CONFIGURED_PATHS["layout_dir"] = str(l_out.parent)
                _srv.CONFIGURED_PATHS["layout"] = None
                _srv.CONFIGURED_PATHS["trains"] = None
                _srv.CONFIGURED_PATHS["roster"] = None
                _srv.CONFIGURED_PATHS["traffic"] = None
                set_last_active_layout_dir(l_out.parent)
            else:
                if _srv.CONFIGURED_PATHS.get("layout") is not None:
                    _srv.CONFIGURED_PATHS["layout"] = str(l_out)
                if _srv.CONFIGURED_PATHS.get("trains") is not None:
                    _srv.CONFIGURED_PATHS["trains"] = str(tr_out)
                if _srv.CONFIGURED_PATHS.get("roster") is not None:
                    _srv.CONFIGURED_PATHS["roster"] = str(r_out)
                if _srv.CONFIGURED_PATHS.get("traffic") is not None:
                    _srv.CONFIGURED_PATHS["traffic"] = str(t_out)
            _srv._APP_DATA_CACHE["key"] = None
            _srv._APP_DATA_CACHE["data"] = None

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
        from opstools.web import server as _srv

        data = _srv.load_app_data()
        layout_obj = Layout(**body["layout"]) if body.get("layout") else data["layout"]
        cars_objs = [Car(**c) for c in body["cars"]] if isinstance(body.get("cars"), list) else data["cars"]
        per_car = body.get("per_car")
        raw_max_wb = body.get("max_waybills")
        max_waybills = int(raw_max_wb) if raw_max_wb not in (None, "") and int(raw_max_wb) > 0 else None
        count = int(body.get("count") or 9)
        max_year = body.get("max_year")
        include_empty = bool(body.get("include_empty", True))
        seed = body.get("seed")

        records = _srv._load_opsig_records_for_web()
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
        from opstools.web import server as _srv

        region = str(body.get("region") or "wst").strip().lower()
        force = bool(body.get("force", False))
        targets = list(OPSIG_URLS.keys()) if region == "all" else [region]
        invalid = [r for r in targets if r not in OPSIG_URLS]
        if invalid:
            raise ValueError(f"Unknown OpSIG region(s): {', '.join(invalid)}")
        cache_dir = _srv.resolve_cache_dir(None)
        for reg in targets:
            _srv.fetch_opsig_region(region=reg, cache_dir=cache_dir, force=force)
        status = _srv._get_opsig_cache_status()
        status["fetched"] = targets
        self._send_json(status)

    def _handle_editor_traffic(self, body: dict):
        from opstools.web import server as _srv

        data = _srv.load_app_data()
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

        records = _srv._load_opsig_records_for_web() if (opsig_mode != "none" or bridge_count > 0) else []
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
