"""Workspace management, folder browsing, ZIP export, and packet export handlers."""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from opstools.discovery import (
    SAMPLE_LAYOUT_DIR,
    create_user_layout,
    default_packet_dir,
    delete_user_layout,
    get_user_data_root,
    has_layout_file,
    is_inside_repo,
    list_user_layouts,
    load_layout_file,
    load_roster_file,
    load_traffic_bundle,
    resolve_layout_files,
    set_last_active_layout_dir,
)
from opstools.renderers.pdf_renderer import PDFBackendError
from opstools.yaml_utils import yaml_dump


class WorkspaceHandlersMixin:
    """HTTP handler mixin for workspace CRUD, ZIP download, and session packet export."""

    @staticmethod
    def _build_summaries_payload() -> dict:
        """Per-layout stats for the home page cards (keyed by workspace path)."""
        from opstools.web import server as _srv

        summaries = {"__sample__": _srv._summarize_layout_dir_cached(SAMPLE_LAYOUT_DIR)}
        for w in list_user_layouts():
            summaries[str(w["path"])] = _srv._summarize_layout_dir_cached(w["path"])
        active = _srv._get_configured_paths_snapshot().get("layout_dir")
        if active and str(Path(active).resolve()) not in summaries and not is_inside_repo(active):
            summaries[str(Path(active).resolve())] = _srv._summarize_layout_dir_cached(active)
        return {"ok": True, "summaries": summaries}

    @staticmethod
    def _build_workspaces_payload() -> dict:
        from opstools.web import server as _srv

        cfg = _srv._get_configured_paths_snapshot()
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
            active_layout = _srv.load_app_data()["layout"]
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
        from opstools.web import server as _srv

        target = str(body.get("path") or "").strip()
        if not target or target == "__sample__":
            with _srv._CACHE_LOCK:
                _srv.CONFIGURED_PATHS["layout_dir"] = None
                _srv.CONFIGURED_PATHS["layout"] = None
                _srv.CONFIGURED_PATHS["trains"] = None
                _srv.CONFIGURED_PATHS["roster"] = None
                _srv.CONFIGURED_PATHS["traffic"] = None
                _srv._APP_DATA_CACHE["key"] = None
                _srv._APP_DATA_CACHE["data"] = None
            set_last_active_layout_dir(None)
        else:
            p = Path(target).expanduser().resolve()
            if not p.is_dir() or not has_layout_file(p):
                raise ValueError(f"Workspace directory '{target}' does not contain a layout file.")
            with _srv._CACHE_LOCK:
                _srv.CONFIGURED_PATHS["layout_dir"] = str(p)
                _srv.CONFIGURED_PATHS["layout"] = None
                _srv.CONFIGURED_PATHS["trains"] = None
                _srv.CONFIGURED_PATHS["roster"] = None
                _srv.CONFIGURED_PATHS["traffic"] = None
                _srv._APP_DATA_CACHE["key"] = None
                _srv._APP_DATA_CACHE["data"] = None
            set_last_active_layout_dir(p)
        self._send_json(self._build_workspaces_payload())

    def _handle_workspace_create(self, body: dict):
        from opstools.web import server as _srv

        name = str(body.get("name") or "").strip()
        sample = bool(body.get("sample", False))
        template = body.get("template")
        new_dir = create_user_layout(name=name, sample=sample, template=template)
        with _srv._CACHE_LOCK:
            _srv.CONFIGURED_PATHS["layout_dir"] = str(new_dir)
            _srv.CONFIGURED_PATHS["layout"] = None
            _srv.CONFIGURED_PATHS["trains"] = None
            _srv.CONFIGURED_PATHS["roster"] = None
            _srv.CONFIGURED_PATHS["traffic"] = None
            _srv._APP_DATA_CACHE["key"] = None
            _srv._APP_DATA_CACHE["data"] = None
        payload = self._build_workspaces_payload()
        payload["created_path"] = str(new_dir)
        payload["created_name"] = new_dir.name
        self._send_json(payload)

    def _handle_workspace_delete(self, body: dict):
        from opstools.web import server as _srv

        target_path = str(body.get("path") or "").strip()
        confirm_name = str(body.get("confirm_name") or "").strip()
        deleted = delete_user_layout(target_path, confirm_name=confirm_name)

        active_dir = _srv._get_configured_paths_snapshot().get("layout_dir")
        if active_dir and Path(active_dir).expanduser().resolve() == deleted:
            remaining = list_user_layouts()
            next_dir = str(remaining[0]["path"]) if remaining else None
            with _srv._CACHE_LOCK:
                _srv.CONFIGURED_PATHS["layout_dir"] = next_dir
                _srv.CONFIGURED_PATHS["layout"] = None
                _srv.CONFIGURED_PATHS["trains"] = None
                _srv.CONFIGURED_PATHS["roster"] = None
                _srv.CONFIGURED_PATHS["traffic"] = None
            set_last_active_layout_dir(Path(next_dir) if next_dir else None)

        _srv.clear_app_data_cache()
        payload = self._build_workspaces_payload()
        payload["deleted_path"] = str(deleted)
        payload["deleted_name"] = deleted.name
        self._send_json(payload)

    def _handle_workspace_export_zip(self, query: dict):
        """Package a layout's YAML files into a downloadable .zip archive."""
        from opstools.web import server as _srv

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
                zf.writestr(f"{slug}/layout.yaml", yaml_dump(layout_dump))
                zf.writestr(f"{slug}/trains.yaml", yaml_dump({"trains": trains_dump}))
                zf.writestr(
                    f"{slug}/roster.yaml",
                    yaml_dump({"cars": [c.model_dump(exclude_none=True, mode="json") for c in cars]}),
                )
                traffic_payload = {
                    "waybills": [w.model_dump(exclude_none=True, mode="json") for w in traffic["waybills"]],
                    "empty_cars": [e.model_dump(exclude_none=True, mode="json") for e in traffic["empty_cars"]],
                    "bad_orders": [b.model_dump(exclude_none=True, mode="json") for b in traffic["bad_orders"]],
                    "overlay_slips": [o.model_dump(exclude_none=True, mode="json") for o in traffic["overlay_slips"]],
                }
                zf.writestr(f"{slug}/traffic.yaml", yaml_dump(traffic_payload))
        else:
            p = Path(target).expanduser().resolve()
            root = get_user_data_root().resolve()
            cfg_dir = _srv.CONFIGURED_PATHS.get("layout_dir")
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
        from opstools.web import server as _srv

        data = _srv.load_app_data()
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

        items = _srv.build_session_packet_items(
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
                written_files = _srv.export_html_batch_to_pdfs(batch, engine=pdf_engine)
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
