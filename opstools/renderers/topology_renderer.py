"""
Layout Topology and Schematic Track Chart Renderer for opsTools.
Produces prototypical railroad schematic track charts (SVG), interactive HTML dashboards,
and standard Mermaid graph diagrams calling out Staging Yards ('The Mole') and Marine Car Floats.
"""

from typing import List, Dict, Any
from jinja2 import Environment, FileSystemLoader
from pathlib import Path

from opstools.models.layout import Layout, TrackType

TEMPLATES_ROOT = Path(__file__).resolve().parent.parent / "templates"
TEMPLATE_DIR = TEMPLATES_ROOT / "topology"
_JINJA_ENV = Environment(
    loader=FileSystemLoader([str(TEMPLATES_ROOT), str(TEMPLATE_DIR)]),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


def get_topology_env() -> Environment:
    return _JINJA_ENV


def compute_topology_stats(layout: Layout) -> Dict[str, Any]:
    """Computes operational and physical statistics for the layout topology."""
    total_tracks = 0
    total_capacity = 0
    staging_tracks = []
    staging_capacity = 0
    float_tracks = []
    float_capacity = 0
    interchange_tracks = []
    yard_tracks = []
    industry_tracks = []
    siding_tracks = []

    foreign_railroads = set()
    commodities_received = set()
    commodities_shipped = set()

    for stn in layout.stations:
        for trk in stn.tracks:
            total_tracks += 1
            cap = trk.capacity_cars or 0
            total_capacity += cap
            t_type = trk.track_type.value if hasattr(trk.track_type, "value") else str(trk.track_type)

            for rr in trk.connecting_railroads:
                foreign_railroads.add(rr)
            for cr in trk.commodities_received:
                commodities_received.add(cr)
            for cs in trk.commodities_shipped:
                commodities_shipped.add(cs)

            if t_type == "staging":
                staging_tracks.append((stn, trk))
                staging_capacity += cap
            elif t_type == "car_float":
                float_tracks.append((stn, trk))
                float_capacity += cap
            elif t_type == "interchange":
                interchange_tracks.append((stn, trk))
            elif t_type == "yard":
                yard_tracks.append((stn, trk))
            elif t_type == "siding":
                siding_tracks.append((stn, trk))
            else:
                industry_tracks.append((stn, trk))

    mps = [s.milepost for s in layout.stations if s.milepost is not None]
    line_miles = (max(mps) - min(mps)) if len(mps) >= 2 else 0.0

    return {
        "station_count": len(layout.stations),
        "total_tracks": total_tracks,
        "total_capacity_cars": total_capacity,
        "total_capacity": total_capacity,
        "staging_tracks_count": len(staging_tracks),
        "staging_capacity_cars": staging_capacity,
        "staging_capacity": staging_capacity,
        "staging_tracks": staging_tracks,
        "float_tracks_count": len(float_tracks),
        "float_capacity_cars": float_capacity,
        "float_capacity": float_capacity,
        "float_tracks": float_tracks,
        "interchange_tracks_count": len(interchange_tracks),
        "interchange_tracks": interchange_tracks,
        "yard_tracks_count": len(yard_tracks),
        "industry_tracks_count": len(industry_tracks),
        "siding_tracks_count": len(siding_tracks),
        "foreign_railroads": sorted(list(foreign_railroads)),
        "commodities_received": sorted(list(commodities_received)),
        "commodities_shipped": sorted(list(commodities_shipped)),
        "line_miles": round(line_miles, 1),
        "route_miles": round(line_miles, 1),
        "marine_transfers_count": len(layout.marine_transfers),
    }


def generate_topology_mermaid(layout: Layout) -> str:
    """
    Generates standard Mermaid flowchart syntax (graph LR) representing
    the layout's mainline topology, passing sidings, industry spurs,
    with prominent callouts for Active Staging Yards and Marine Car Floats.
    """
    lines = [
        "graph LR",
        "  %% opsTools Layout Topology Diagram",
        f"  %% Railroad: {layout.railroad_name}",
        "  classDef mainTrack fill:#1e3a8a,stroke:#60a5fa,stroke-width:3px,color:#fff,font-weight:bold;",
        "  classDef sidingTrack fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#e2e8f0;",
        "  classDef stagingTrack fill:#450a0a,stroke:#f87171,stroke-width:2px,color:#fee2e2,font-weight:bold;",
        "  classDef floatTrack fill:#042f2e,stroke:#2dd4bf,stroke-width:2px,color:#ccfbf1,font-weight:bold;",
        "  classDef yardTrack fill:#334155,stroke:#94a3b8,stroke-width:1px,color:#f8fafc;",
        "  classDef interchangeTrack fill:#451a03,stroke:#fbbf24,stroke-width:2px,color:#fef3c7,font-weight:bold;",
        "  classDef industryTrack fill:#064e3b,stroke:#34d399,stroke-width:1px,color:#ecfdf5;",
    ]

    stn_nodes = []
    sorted_stns = sorted(layout.stations, key=lambda s: (s.order, s.milepost or 0.0))

    for idx, stn in enumerate(sorted_stns):
        stn_id = f"STN_{idx}"
        code_str = f" [{stn.code}]" if stn.code else ""
        mp_str = f" - MP {stn.milepost:.1f}" if stn.milepost is not None else ""
        lines.append(f'  subgraph {stn_id} ["{stn.name}{code_str}{mp_str}"]')
        lines.append("    direction TB")

        main_id = f"{stn_id}_MAIN"
        to_flag = " 🚩TO" if stn.train_order_office else ""
        fac_str = f" ({''.join(stn.facilities)})" if stn.facilities else ""
        lines.append(f'    {main_id}["══ Mainline{to_flag}{fac_str} ══"]:::mainTrack')
        stn_nodes.append(main_id)

        for t_idx, trk in enumerate(stn.tracks):
            t_id = f"{stn_id}_T{t_idx}"
            cap_str = f" ({trk.capacity_cars} cars)"
            t_type = trk.track_type.value if hasattr(trk.track_type, "value") else str(trk.track_type)

            if t_type == "staging":
                rrs = f" [{', '.join(trk.connecting_railroads)}]" if trk.connecting_railroads else ""
                lines.append(f'    {t_id}[/"🦔 STAGING: {trk.name}{rrs}{cap_str}"/]:::stagingTrack')
                lines.append(f"    {main_id} -.-> {t_id}")
            elif t_type == "car_float":
                rrs = f" [{', '.join(trk.connecting_railroads)}]" if trk.connecting_railroads else ""
                idler = " ⚠️Idler" if trk.idler_required else ""
                lines.append(f'    {t_id}[["🚢 CAR FLOAT: {trk.name}{rrs}{idler}{cap_str}"]]:::floatTrack')
                lines.append(f"    {main_id} === {t_id}")
            elif t_type == "interchange":
                rrs = f" [{', '.join(trk.connecting_railroads)}]" if trk.connecting_railroads else ""
                lines.append(f'    {t_id}(["🔄 INTERCHANGE: {trk.name}{rrs}{cap_str}"]):::interchangeTrack')
                lines.append(f"    {main_id} --- {t_id}")
            elif t_type == "siding":
                lines.append(f'    {t_id}["⏸️ Siding: {trk.name}{cap_str}"]:::sidingTrack')
                lines.append(f"    {main_id} === {t_id}")
            elif t_type == "yard":
                lines.append(f'    {t_id}["🏢 Yard: {trk.name}{cap_str}"]:::yardTrack')
                lines.append(f"    {main_id} --- {t_id}")
            else:
                ind_label = f" ({trk.industry_name})" if trk.industry_name else ""
                icon = "📦" if t_type == "team" else "🏭"
                lines.append(f'    {t_id}["{icon} {trk.name}{ind_label}{cap_str}"]:::industryTrack')
                lines.append(f"    {main_id} --- {t_id}")

        lines.append("  end")

    # Connect mainlines along the route
    for i in range(len(stn_nodes) - 1):
        lines.append(f"  {stn_nodes[i]} ===== {stn_nodes[i+1]}")

    return "\n".join(lines)


def _xml_esc(val: Any) -> str:
    """Escapes strings for strict XML/SVG compliance."""
    if val is None:
        return ""
    return (
        str(val)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def generate_topology_svg(layout: Layout) -> str:
    """
    Generates a crisp, responsive SVG schematic track chart of the layout,
    complete with station mileposts, turnouts, passing sidings, industry spurs,
    and distinct highlighted callouts for Staging Yards and Marine Car Floats.
    Staging yards are rendered on the outer ends of the schematic track chart,
    connecting directly to the ends of the mainline tracks via dashed portal leads.
    """
    sorted_stns = sorted(layout.stations, key=lambda s: (s.order, s.milepost or 0.0))
    stn_count = max(len(sorted_stns), 1)

    # Categorize staging tracks: West, East, or intermediate
    west_stagings: List[Tuple[int, Track]] = []
    east_stagings: List[Tuple[int, Track]] = []
    mid_stagings: List[Tuple[int, Track]] = []

    for idx, stn in enumerate(sorted_stns):
        for trk in stn.tracks:
            if trk.track_type == TrackType.STAGING:
                name_lower = trk.name.lower()
                if "west" in name_lower:
                    west_stagings.append((idx, trk))
                elif "east" in name_lower:
                    east_stagings.append((idx, trk))
                elif idx == 0:
                    west_stagings.append((idx, trk))
                elif idx == len(sorted_stns) - 1:
                    east_stagings.append((idx, trk))
                else:
                    mid_stagings.append((idx, trk))

    stn_width = 460
    margin_left = 280 if west_stagings else 90
    margin_right = 280 if east_stagings else 90
    svg_width = margin_left + (stn_count * stn_width) + margin_right
    svg_height = 740

    main_y = 370
    siding_y = 310

    elements: List[str] = []

    # Background canvas
    elements.append(f'<rect width="{svg_width}" height="{svg_height}" fill="#0f172a" rx="12"/>')
    # Grid lines / milepost backdrop
    elements.append(f'<line x1="{margin_left}" y1="80" x2="{svg_width - margin_right}" y2="80" stroke="#334155" stroke-dasharray="4,4" stroke-width="1"/>')
    elements.append(f'<text x="{margin_left}" y="65" fill="#94a3b8" font-family="monospace" font-size="11" font-weight="bold">CONDENSED PROFILE &amp; SCHEMATIC TRACK CHART &#8226; {_xml_esc(layout.railroad_name.upper())}</text>')

    # Main track continuous line
    main_start_x = margin_left
    main_end_x = margin_left + (stn_count * stn_width)

    if not west_stagings:
        main_start_x -= 30
        elements.append(f'<text x="{main_start_x - 10}" y="{main_y + 4}" fill="#60a5fa" font-family="sans-serif" font-size="11" font-weight="bold" text-anchor="end">WEST</text>')
    if not east_stagings:
        main_end_x += 30
        elements.append(f'<text x="{main_end_x + 10}" y="{main_y + 4}" fill="#60a5fa" font-family="sans-serif" font-size="11" font-weight="bold" text-anchor="start">EAST</text>')

    elements.append(f'<line x1="{main_start_x}" y1="{main_y}" x2="{main_end_x}" y2="{main_y}" stroke="#60a5fa" stroke-width="5" stroke-linecap="round"/>')

    # Render West Staging Yards on the outside (West End)
    if west_stagings:
        box_w = 190
        box_h = 32
        box_x = 25
        track_pitch = 42
        n_west = len(west_stagings)
        total_h = ((n_west - 1) * track_pitch) + box_h
        start_sy = round(main_y - (total_h / 2))

        # West staging header
        elements.append(f'<text x="{box_x + (box_w // 2)}" y="{start_sy - 12}" fill="#fca5a5" font-family="monospace" font-size="9.5" font-weight="bold" text-anchor="middle">◀ OFF-LAYOUT STAGING (WEST)</text>')

        # Portal stop and label at the end of the mainline track
        elements.append(f'<line x1="{main_start_x}" y1="{main_y - 12}" x2="{main_start_x}" y2="{main_y + 12}" stroke="#f87171" stroke-width="2.5"/>')
        elements.append(f'<circle cx="{main_start_x}" cy="{main_y}" r="4.5" fill="#ef4444" stroke="#ffffff" stroke-width="1.5"/>')
        elements.append(f'<text x="{main_start_x - 6}" y="{main_y + 24}" fill="#f87171" font-family="monospace" font-size="9" font-weight="bold" text-anchor="end">WEST PORTAL</text>')

        for s_idx, (_, stg) in enumerate(west_stagings):
            sy = start_sy + (s_idx * track_pitch)
            trk_center_y = sy + 16

            # Horizontal stub entering box
            elements.append(f'<line x1="{box_x + box_w}" y1="{trk_center_y}" x2="{box_x + box_w + 14}" y2="{trk_center_y}" stroke="#ef4444" stroke-width="2"/>')
            # Dashed connecting lead line from end of mainline track to staging track stub
            elements.append(f'<line x1="{main_start_x}" y1="{main_y}" x2="{box_x + box_w + 14}" y2="{trk_center_y}" stroke="#ef4444" stroke-width="2" stroke-dasharray="5,3"/>')

            # Staging box
            elements.append(f'<rect x="{box_x}" y="{sy}" width="{box_w}" height="{box_h}" rx="4" fill="#450a0a" stroke="#ef4444" stroke-width="1.8"/>')
            rrs = f" [{', '.join(stg.connecting_railroads)}]" if stg.connecting_railroads else ""
            elements.append(f'<text x="{box_x + 8}" y="{sy + 15}" fill="#fca5a5" font-family="sans-serif" font-size="10" font-weight="bold">🦔 STAGING: {_xml_esc(stg.name[:16])}</text>')
            elements.append(f'<text x="{box_x + 8}" y="{sy + 26}" fill="#fecaca" font-family="sans-serif" font-size="8.5">Cap: {stg.capacity_cars} cars{_xml_esc(rrs)}</text>')

    # Render East Staging Yards on the outside (East End)
    if east_stagings:
        box_w = 190
        box_h = 32
        box_x = main_end_x + 65
        track_pitch = 42
        n_east = len(east_stagings)
        total_h = ((n_east - 1) * track_pitch) + box_h
        start_sy = round(main_y - (total_h / 2))

        # East staging header
        elements.append(f'<text x="{box_x + (box_w // 2)}" y="{start_sy - 12}" fill="#fca5a5" font-family="monospace" font-size="9.5" font-weight="bold" text-anchor="middle">OFF-LAYOUT STAGING (EAST) ▶</text>')

        # Portal stop and label at the end of the mainline track
        elements.append(f'<line x1="{main_end_x}" y1="{main_y - 12}" x2="{main_end_x}" y2="{main_y + 12}" stroke="#f87171" stroke-width="2.5"/>')
        elements.append(f'<circle cx="{main_end_x}" cy="{main_y}" r="4.5" fill="#ef4444" stroke="#ffffff" stroke-width="1.5"/>')
        elements.append(f'<text x="{main_end_x + 6}" y="{main_y + 24}" fill="#f87171" font-family="monospace" font-size="9" font-weight="bold" text-anchor="start">EAST PORTAL</text>')

        for s_idx, (_, stg) in enumerate(east_stagings):
            sy = start_sy + (s_idx * track_pitch)
            trk_center_y = sy + 16

            # Horizontal stub entering box
            elements.append(f'<line x1="{box_x - 14}" y1="{trk_center_y}" x2="{box_x}" y2="{trk_center_y}" stroke="#ef4444" stroke-width="2"/>')
            # Dashed connecting lead line from end of mainline track to staging track stub
            elements.append(f'<line x1="{main_end_x}" y1="{main_y}" x2="{box_x - 14}" y2="{trk_center_y}" stroke="#ef4444" stroke-width="2" stroke-dasharray="5,3"/>')

            # Staging box
            elements.append(f'<rect x="{box_x}" y="{sy}" width="{box_w}" height="{box_h}" rx="4" fill="#450a0a" stroke="#ef4444" stroke-width="1.8"/>')
            rrs = f" [{', '.join(stg.connecting_railroads)}]" if stg.connecting_railroads else ""
            elements.append(f'<text x="{box_x + 8}" y="{sy + 15}" fill="#fca5a5" font-family="sans-serif" font-size="10" font-weight="bold">🦔 STAGING: {_xml_esc(stg.name[:16])}</text>')
            elements.append(f'<text x="{box_x + 8}" y="{sy + 26}" fill="#fecaca" font-family="sans-serif" font-size="8.5">Cap: {stg.capacity_cars} cars{_xml_esc(rrs)}</text>')

    # Render Stations along the layout
    for idx, stn in enumerate(sorted_stns):
        stn_x = margin_left + (idx * stn_width) + (stn_width // 2)

        # Station centerline
        elements.append(f'<line x1="{stn_x}" y1="85" x2="{stn_x}" y2="{svg_height - 90}" stroke="#1e293b" stroke-width="1.5" stroke-dasharray="2,3"/>')

        # Station Header Box
        elements.append(f'<rect x="{stn_x - 115}" y="85" width="230" height="65" rx="6" fill="#1e293b" stroke="#3b82f6" stroke-width="1.5"/>')
        code_badge = f"[{stn.code}]" if stn.code else ""
        elements.append(f'<text x="{stn_x}" y="108" fill="#ffffff" font-family="sans-serif" font-size="14" font-weight="bold" text-anchor="middle">{_xml_esc(stn.name)} {_xml_esc(code_badge)}</text>')

        mp_text = f"MP {stn.milepost:.1f}" if stn.milepost is not None else f"Station #{stn.order}"
        to_text = " &#8226; 🚩 Open TO Office" if stn.train_order_office else ""
        elements.append(f'<text x="{stn_x}" y="126" fill="#94a3b8" font-family="sans-serif" font-size="10" text-anchor="middle">{_xml_esc(mp_text)}{to_text}</text>')

        if stn.facilities:
            fac_str = " ".join(stn.facilities)
            elements.append(f'<text x="{stn_x}" y="142" fill="#38bdf8" font-family="monospace" font-size="10" font-weight="bold" text-anchor="middle">FACILITIES: {_xml_esc(fac_str)}</text>')

        # Mainline station post marker
        elements.append(f'<circle cx="{stn_x}" cy="{main_y}" r="6" fill="#1e3a8a" stroke="#ffffff" stroke-width="2"/>')

        # Categorize station tracks
        sidings = [t for t in stn.tracks if t.track_type == TrackType.SIDING]
        floats = [t for t in stn.tracks if t.track_type == TrackType.CAR_FLOAT]
        interchanges = [t for t in stn.tracks if t.track_type == TrackType.INTERCHANGE]
        yards = [t for t in stn.tracks if t.track_type == TrackType.YARD]
        industries = [t for t in stn.tracks if t.track_type in (TrackType.INDUSTRY, TrackType.TEAM)]
        stn_mids = [t for (s_i, t) in mid_stagings if s_i == idx]

        # 1. Passing Siding (Along Centerline immediately parallel to Mainline)
        if sidings:
            s = sidings[0]
            sw_start = stn_x - 140
            sw_end = stn_x + 140
            elements.append(f'<line x1="{sw_start + 25}" y1="{siding_y}" x2="{sw_end - 25}" y2="{siding_y}" stroke="#38bdf8" stroke-width="3"/>')
            elements.append(f'<line x1="{sw_start}" y1="{main_y}" x2="{sw_start + 25}" y2="{siding_y}" stroke="#38bdf8" stroke-width="2.5"/>')
            elements.append(f'<line x1="{sw_end - 25}" y1="{siding_y}" x2="{sw_end}" y2="{main_y}" stroke="#38bdf8" stroke-width="2.5"/>')
            elements.append(f'<text x="{stn_x}" y="{siding_y - 8}" fill="#7dd3fc" font-family="sans-serif" font-size="10" font-weight="bold" text-anchor="middle">{_xml_esc(s.name)} ({s.capacity_cars} cars)</text>')

        # 2. Intermediate Staging (if any at non-end stations)
        for s_idx, stg in enumerate(stn_mids):
            sy = 165 + (s_idx * 38)
            box_w = 190
            box_x = stn_x + 15
            elements.append(f'<line x1="{stn_x + 20}" y1="{main_y}" x2="{box_x}" y2="{sy + 16}" stroke="#f87171" stroke-width="1.8" stroke-dasharray="4,3"/>')
            elements.append(f'<rect x="{box_x}" y="{sy}" width="{box_w}" height="32" rx="4" fill="#450a0a" stroke="#ef4444" stroke-width="1.8"/>')
            rrs = f" [{', '.join(stg.connecting_railroads)}]" if stg.connecting_railroads else ""
            elements.append(f'<text x="{box_x + 8}" y="{sy + 15}" fill="#fca5a5" font-family="sans-serif" font-size="10" font-weight="bold">🦔 STAGING: {_xml_esc(stg.name[:16])}</text>')
            elements.append(f'<text x="{box_x + 8}" y="{sy + 26}" fill="#fecaca" font-family="sans-serif" font-size="8.5">Cap: {stg.capacity_cars} cars{_xml_esc(rrs)}</text>')

        # 3. Classification Yard Tracks (Above Mainline)
        if yards:
            yard_w = 190
            yard_x = (stn_x + 12) if sidings else (stn_x - (yard_w // 2))
            yard_y = 165
            y_cap = sum(y.capacity_cars or 0 for y in yards)
            yard_box_h = 32 + (len(yards) * 16) if len(yards) <= 3 else 36

            lead_from_x = (stn_x + 20) if sidings else (stn_x - 30)
            elements.append(f'<line x1="{lead_from_x}" y1="{main_y}" x2="{yard_x + 15}" y2="{yard_y + yard_box_h}" stroke="#64748b" stroke-width="1.8"/>')
            elements.append(f'<rect x="{yard_x}" y="{yard_y}" width="{yard_w}" height="{yard_box_h}" rx="4" fill="#1e293b" stroke="#64748b" stroke-width="1.5"/>')
            elements.append(f'<text x="{yard_x + 8}" y="{yard_y + 15}" fill="#cbd5e1" font-family="sans-serif" font-size="10" font-weight="bold">🏢 YARD: {len(yards)} Tracks ({y_cap} cars)</text>')
            if len(yards) <= 3:
                for y_idx, yk in enumerate(yards):
                    yy = yard_y + 30 + (y_idx * 16)
                    elements.append(f'<text x="{yard_x + 12}" y="{yy}" fill="#94a3b8" font-family="sans-serif" font-size="8.5">&#8226; {_xml_esc(yk.name[:18])} ({yk.capacity_cars}c)</text>')
            else:
                elements.append(f'<text x="{yard_x + 8}" y="{yard_y + 27}" fill="#94a3b8" font-family="sans-serif" font-size="8.5">Class &amp; Repair Tracks</text>')

        # 4. Marine Car Floats (Water / Bay - Left Side below Mainline)
        float_start_y = 420
        for f_idx, flt in enumerate(floats):
            fy = float_start_y + (f_idx * 70)
            box_w = 195
            box_x = (stn_x - box_w - 12) if (interchanges or industries) else (stn_x - (box_w // 2))
            elements.append(f'<line x1="{stn_x - 20}" y1="{main_y}" x2="{box_x + box_w}" y2="{fy + 25}" stroke="#2dd4bf" stroke-width="2.2"/>')
            elements.append(f'<rect x="{box_x}" y="{fy}" width="{box_w}" height="58" rx="5" fill="#042f2e" stroke="#14b8a6" stroke-width="2"/>')
            elements.append(f'<path d="M {box_x + 8} {fy + 50} Q {box_x + 15} {fy + 46} {box_x + 22} {fy + 50} T {box_x + 36} {fy + 50} T {box_x + 50} {fy + 50}" stroke="#0d9488" fill="none" stroke-width="1.5"/>')
            elements.append(f'<text x="{box_x + 10}" y="{fy + 16}" fill="#2dd4bf" font-family="sans-serif" font-size="10.5" font-weight="bold">🚢 CAR FLOAT: {_xml_esc(flt.name[:16])}</text>')
            rrs = f"RRs: {', '.join(flt.connecting_railroads)}" if flt.connecting_railroads else "Foreign Barge Connection"
            elements.append(f'<text x="{box_x + 10}" y="{fy + 31}" fill="#99f6e4" font-family="sans-serif" font-size="9">Cap: {flt.capacity_cars} cars &#8226; {_xml_esc(rrs)}</text>')
            idler_str = "⚠️ Idler flatcar reach required" if flt.idler_required else "Direct float bridge apron"
            elements.append(f'<text x="{box_x + 10}" y="{fy + 44}" fill="#fef08a" font-family="sans-serif" font-size="8.5">{idler_str}</text>')

        # 5. Interchanges (Right Side below Mainline)
        ic_start_y = 420
        for i_idx, ic in enumerate(interchanges):
            iy = ic_start_y + (i_idx * 34)
            ic_w = 190
            ic_x = (stn_x + 12) if floats else (stn_x - (ic_w // 2) if not industries else stn_x + 12)
            elements.append(f'<line x1="{stn_x + 20}" y1="{main_y}" x2="{ic_x}" y2="{iy + 13}" stroke="#f59e0b" stroke-width="1.8"/>')
            rrs = f" ({', '.join(ic.connecting_railroads)})" if ic.connecting_railroads else ""
            elements.append(f'<rect x="{ic_x}" y="{iy}" width="{ic_w}" height="26" rx="3" fill="#451a03" stroke="#d97706" stroke-width="1.2"/>')
            elements.append(f'<text x="{ic_x + 8}" y="{iy + 17}" fill="#fef3c7" font-family="sans-serif" font-size="9" font-weight="bold">🔄 {_xml_esc(ic.name[:14])}{_xml_esc(rrs)} [{ic.capacity_cars}c]</text>')

        # 6. Online Industries & Team Tracks (Right Side below Mainline, under Interchanges)
        ind_start_y = ic_start_y + (len(interchanges) * 34)
        for ind_idx, ind in enumerate(industries[:5]):
            iy = ind_start_y + (ind_idx * 26)
            if iy > (svg_height - 100):
                break
            ind_w = 190
            ind_x = (stn_x + 12) if floats else (stn_x + 10)
            elements.append(f'<line x1="{stn_x + 20}" y1="{main_y}" x2="{ind_x + 15}" y2="{iy + 8}" stroke="#10b981" stroke-width="1.5"/>')
            elements.append(f'<line x1="{ind_x + ind_w - 10}" y1="{iy + 2}" x2="{ind_x + ind_w - 10}" y2="{iy + 14}" stroke="#ef4444" stroke-width="2"/>')
            elements.append(f'<text x="{ind_x + 20}" y="{iy + 11}" fill="#a7f3d0" font-family="sans-serif" font-size="8.5">🏭 {_xml_esc(ind.name[:18])} ({ind.capacity_cars}c)</text>')

    # Legend at bottom right
    leg_x = svg_width - 340
    leg_y = svg_height - 70
    elements.append(f'<rect x="{leg_x}" y="{leg_y}" width="{310}" height="55" rx="5" fill="#1e293b" stroke="#475569" stroke-width="1"/>')
    elements.append(f'<line x1="{leg_x + 10}" y1="{leg_y + 16}" x2="{leg_x + 35}" y2="{leg_y + 16}" stroke="#60a5fa" stroke-width="4"/>')
    elements.append(f'<text x="{leg_x + 42}" y="{leg_y + 19}" fill="#e2e8f0" font-family="sans-serif" font-size="9.5">Main Track</text>')
    elements.append(f'<line x1="{leg_x + 10}" y1="{leg_y + 38}" x2="{leg_x + 35}" y2="{leg_y + 38}" stroke="#38bdf8" stroke-width="3"/>')
    elements.append(f'<text x="{leg_x + 42}" y="{leg_y + 41}" fill="#e2e8f0" font-family="sans-serif" font-size="9.5">Passing Siding</text>')

    elements.append(f'<rect x="{leg_x + 120}" y="{leg_y + 10}" width="12" height="12" fill="#ef4444" rx="2"/>')
    elements.append(f'<text x="{leg_x + 138}" y="{leg_y + 19}" fill="#fca5a5" font-family="sans-serif" font-size="9.5" font-weight="bold">🦔 Staging Mole</text>')

    elements.append(f'<rect x="{leg_x + 120}" y="{leg_y + 32}" width="12" height="12" fill="#14b8a6" rx="2"/>')
    elements.append(f'<text x="{leg_x + 138}" y="{leg_y + 41}" fill="#2dd4bf" font-family="sans-serif" font-size="9.5" font-weight="bold">🚢 Car Float</text>')

    elements.append(f'<rect x="{leg_x + 225}" y="{leg_y + 10}" width="12" height="12" fill="#f59e0b" rx="2"/>')
    elements.append(f'<text x="{leg_x + 242}" y="{leg_y + 19}" fill="#fef3c7" font-family="sans-serif" font-size="9.5">🔄 Interchange</text>')
    elements.append(f'<rect x="{leg_x + 225}" y="{leg_y + 32}" width="12" height="12" fill="#10b981" rx="2"/>')
    elements.append(f'<text x="{leg_x + 242}" y="{leg_y + 41}" fill="#a7f3d0" font-family="sans-serif" font-size="9.5">🏭 Industry</text>')

    body = "\n  ".join(elements)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_width} {svg_height}" width="100%" height="auto" class="topology-svg">\n  {body}\n</svg>'

    # Legend at bottom right
    leg_x = svg_width - 340
    leg_y = svg_height - 70
    elements.append(f'<rect x="{leg_x}" y="{leg_y}" width="{310}" height="55" rx="5" fill="#1e293b" stroke="#475569" stroke-width="1"/>')
    elements.append(f'<line x1="{leg_x + 10}" y1="{leg_y + 16}" x2="{leg_x + 35}" y2="{leg_y + 16}" stroke="#60a5fa" stroke-width="4"/>')
    elements.append(f'<text x="{leg_x + 42}" y="{leg_y + 19}" fill="#e2e8f0" font-family="sans-serif" font-size="9.5">Main Track</text>')
    elements.append(f'<line x1="{leg_x + 10}" y1="{leg_y + 38}" x2="{leg_x + 35}" y2="{leg_y + 38}" stroke="#38bdf8" stroke-width="3"/>')
    elements.append(f'<text x="{leg_x + 42}" y="{leg_y + 41}" fill="#e2e8f0" font-family="sans-serif" font-size="9.5">Passing Siding</text>')

    elements.append(f'<rect x="{leg_x + 120}" y="{leg_y + 10}" width="12" height="12" fill="#ef4444" rx="2"/>')
    elements.append(f'<text x="{leg_x + 138}" y="{leg_y + 19}" fill="#fca5a5" font-family="sans-serif" font-size="9.5" font-weight="bold">🦔 Staging Mole</text>')

    elements.append(f'<rect x="{leg_x + 120}" y="{leg_y + 32}" width="12" height="12" fill="#14b8a6" rx="2"/>')
    elements.append(f'<text x="{leg_x + 138}" y="{leg_y + 41}" fill="#2dd4bf" font-family="sans-serif" font-size="9.5" font-weight="bold">🚢 Car Float</text>')

    elements.append(f'<rect x="{leg_x + 225}" y="{leg_y + 10}" width="12" height="12" fill="#f59e0b" rx="2"/>')
    elements.append(f'<text x="{leg_x + 242}" y="{leg_y + 19}" fill="#fef3c7" font-family="sans-serif" font-size="9.5">🔄 Interchange</text>')
    elements.append(f'<rect x="{leg_x + 225}" y="{leg_y + 32}" width="12" height="12" fill="#10b981" rx="2"/>')
    elements.append(f'<text x="{leg_x + 242}" y="{leg_y + 41}" fill="#a7f3d0" font-family="sans-serif" font-size="9.5">🏭 Industry</text>')

    body = "\n  ".join(elements)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_width} {svg_height}" width="100%" height="auto" class="topology-svg">\n  {body}\n</svg>'


def render_layout_topology_html(layout: Layout) -> str:
    """
    Renders a standalone interactive HTML page containing the layout topology,
    condensed profile schematic track chart (SVG), Mermaid graph export,
    and comprehensive track roll call cards.
    """
    env = get_topology_env()
    stats = compute_topology_stats(layout)
    svg_chart = generate_topology_svg(layout)
    mermaid_code = generate_topology_mermaid(layout)
    sorted_stns = sorted(layout.stations, key=lambda s: (s.order, s.milepost or 0.0))

    template = env.get_template("layout_topology.html.j2")
    return template.render(
        layout=layout,
        stats=stats,
        svg_chart=svg_chart,
        mermaid_code=mermaid_code,
        stations=sorted_stns,
    )


def render_layout_topology(layout: Layout, format: str = "html") -> str:
    """
    Primary entry point to render the layout topology in requested format.
    - 'html': Full responsive HTML dashboard with SVG schematic, statistics, and station breakdown.
    - 'svg': Standalone vector SVG schematic track chart.
    - 'mermaid' / 'mmd': Raw Mermaid graph code.
    """
    fmt = format.lower()
    if fmt in ("mermaid", "mmd"):
        return generate_topology_mermaid(layout)
    elif fmt == "svg":
        return generate_topology_svg(layout)
    else:
        return render_layout_topology_html(layout)
