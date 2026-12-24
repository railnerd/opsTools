from opstools.models.roster import Car
from opstools.models.waybill import (
    WaybillRecord,
    EmptyCarRecord,
    BadOrderRecord,
    OverlaySlipRecord,
    OverlaySlipType,
    default_overlay_slips,
)
from opstools.models.switchlist import (
    SwitchListSheet,
    SwitchMove,
    MoveAction,
    YardListSheet,
    YardTrackStatus,
    YardClassification,
    CarFloatCar,
    CarFloatCut,
    CarFloatManifest,
    MoleCarCut,
    MoleStagingTrack,
    MoleStagingSheet,
)
from opstools.renderers.card_renderer import (
    render_sleeve_labels,
    render_prototype_waybills,
    render_micromark_waybills,
    render_micromark_4cycle_waybills,
    render_empty_car_bills,
    render_empty_car_waybills,
    render_micromark_empty_car_bills,
    render_bad_orders,
    render_overlay_slips,
)
from opstools.renderers.switch_list_renderer import (
    render_switch_list,
    render_yard_list,
    render_car_float_manifest,
    render_mole_staging_sheet,
)


def test_render_sleeve_labels():
    cars = [Car(reporting_marks="UP", car_number="185340", aar_type="XM", length=40)]
    html = render_sleeve_labels(cars)
    assert "UP 185340" in html
    assert "2.625in" in html
    assert "94200" in html


def test_render_prototype_waybills():
    wb = [
        WaybillRecord(
            origin_road="SOUTHERN PACIFIC",
            origin_station="Santa Maria, CA",
            shipper="Citrus Assn",
            destination_station="Chicago, IL",
            consignee="Hammond Co",
            route="SP-UP",
            commodity="Celery",
            car_aar_type="RS",
        ),
        WaybillRecord(
            origin_road="ATCHISON TOPEKA & SANTA FE",
            origin_station="Moline, IL",
            shipper="Deere Works",
            destination_station="Santa Maria, CA",
            consignee="Valley Impl",
            route="ATSF-SP",
            commodity="Tractors",
            car_aar_type="XM",
        ),
    ]
    html = render_prototype_waybills(wb)
    assert "PERISHABLE WAYBILL" in html
    assert "721 SOUTHERN PACIFIC COMPANY 721" in html
    assert "022 SANTA FE RAILWAY 022" in html
    assert "Form 504 Std" in html
    assert "Santa Maria, CA" in html
    assert "Celery" in html
    assert "data:image/svg+xml" in html
    assert "border: 1px dashed #aaa" not in html


def test_render_micromark_waybills():
    wbs = [
        WaybillRecord(
            origin_road="SOUTHERN PACIFIC",
            origin_station="Santa Maria, CA",
            shipper="Citrus Assn",
            destination_station="Chicago, IL",
            consignee="Hammond Co",
            route="SP-UP",
            commodity=f"Celery Lot {i}",
            car_reporting_marks="PFE",
            car_number=f"4198{i}",
            car_aar_type="RS" if i == 0 else "XM",
        )
        for i in range(13)
    ]
    html = render_micromark_waybills(wbs)
    assert 'Micro-Mark Sized Freight Waybills (2" x 3")' in html
    assert "repeat(4, 2.0in)" in html
    assert "repeat(3, 3.0in)" in html
    assert "width: 2.0in;" in html
    assert "height: 3.0in;" in html
    assert "721 SOUTHERN PACIFIC COMPANY 721" in html
    assert "PERISHABLE WAYBILL" in html
    assert "CAR INITIAL" in html
    assert "CAR NUMBER" in html
    assert "PFE" in html
    assert "41980" in html
    assert html.index("CAR INITIAL") < html.index("<span>TO</span><span>STATION</span>")
    assert "Celery Lot 0" in html
    assert "Celery Lot 12" in html
    # 13 waybills batched by 12 per page should produce 2 print pages
    assert html.count('<div class="print-page">') == 2
    assert "const batchSize = 12;" in html
    assert "data:image/svg+xml" in html
    assert "border: 1px dashed #aaa" not in html
    # Size parameter delegation on render_prototype_waybills
    assert render_prototype_waybills(wbs, size="micromark") == html


def test_render_micromark_4cycle_waybills():
    wbs = [
        WaybillRecord(
            waybill_number=f"SP-4C-{i}",
            origin_station="Santa Maria, CA" if i % 2 == 0 else "Guadalupe, CA",
            shipper=f"Grower {i}",
            destination_station="Chicago, IL" if i % 2 == 0 else "Los Angeles, CA",
            destination_track=f"Track {i + 1}",
            consignee=f"Market {i}",
            route="SP - OGDEN - UP",
            commodity=f"Celery Lot {i}",
            car_aar_type="RS" if i == 0 else "XM",
        )
        for i in range(7)
    ]
    html = render_micromark_4cycle_waybills(wbs)
    assert 'Micro-Mark 4-Cycle Waybills (2" x 3" Foldover)' in html
    assert "repeat(2, 4.0in)" in html
    assert "repeat(3, 3.0in)" in html
    assert "transform: rotate(180deg);" in html
    assert "cycle-1" in html
    assert '<span class="cycle-badge cycle-1">1</span>' in html
    assert ">Cycle 1<" not in html
    assert "background: #fcf8c8;" in html
    assert "rgba(247, 236, 120" not in html
    assert "cycle-2" in html
    assert "cycle-3" in html
    assert "cycle-4" in html
    assert "EMPTY — FOR LOADING" in html
    assert "EMPTY — HOME ROUTE" in html
    # 7 waybills batched by 6 foldovers per page should produce 2 print pages
    assert html.count('<div class="print-page">') == 2
    assert "const batchSize = 6;" in html
    assert "data:image/svg+xml" in html
    assert "padding: 0.09in 0.12in;" in html
    assert "font-size: 10pt;" in html
    assert '<span class="quad-label">FROM</span>' in html
    assert "quad-footer" not in html
    assert "border: 1px dashed #888;\n    position: relative;" not in html
    # Helper & parameter delegation checks
    assert render_micromark_waybills(wbs, cycles=4) == html
    assert render_prototype_waybills(wbs, size="4cycle") == html


def test_render_micromark_4cycle_duplex_waybills():
    wbs = [
        WaybillRecord(
            waybill_number=f"SP-4C-{i}",
            origin_station="Santa Maria, CA" if i % 2 == 0 else "Guadalupe, CA",
            shipper=f"Grower {i}",
            destination_station="Chicago, IL" if i % 2 == 0 else "Los Angeles, CA",
            destination_track=f"Track {i + 1}",
            consignee=f"Market {i}",
            route="SP - OGDEN - UP",
            commodity=f"Celery Lot {i}",
            car_aar_type="RS" if i == 0 else "XM",
        )
        for i in range(13)
    ]
    html = render_micromark_4cycle_waybills(wbs, double_sided=True)
    assert 'Micro-Mark 4-Cycle Waybills (2" x 3" Double-Sided Duplex)' in html
    assert "duplex-front-page" in html
    assert "duplex-back-page" in html
    assert html.count('<div class="print-page duplex-page duplex-front-page">') == 2
    assert html.count('<div class="print-page duplex-page duplex-back-page">') == 2
    # Check horizontal row mirroring on the first back page: col 3, col 2, col 1, col 0
    first_back = html.split('<div class="print-page duplex-page duplex-back-page">')[1].split('<!-- Front Page:')[0]
    p3 = first_back.index("WB SP-4C-3")
    p2 = first_back.index("WB SP-4C-2")
    p1 = first_back.index("WB SP-4C-1")
    p0 = first_back.index("WB SP-4C-0")
    assert p3 < p2 < p1 < p0
    assert "--duplex-back-dx" in html
    assert "Back X (mm):" in html
    assert ".print-page.duplex-back-page::before {\n    background-image: none;\n  }" in html
    # Helper & parameter delegation checks
    assert render_micromark_waybills(wbs, cycles=4, double_sided=True) == html
    assert render_prototype_waybills(wbs, size="4cycle-duplex") == html


def test_build_four_cycle_waybills_one_card_per_car():
    from opstools.models.waybill import build_four_cycle_waybills

    wbs = [
        WaybillRecord(
            waybill_number="WB-1A",
            origin_station="Eugene, OR",
            shipper="Booth-Kelly",
            destination_station="Alameda, CA",
            consignee="Bayview Lumber",
            route="SP",
            commodity="Lumber",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
        ),
        WaybillRecord(
            waybill_number="WB-1B",
            origin_station="Alameda, CA",
            shipper="Coastline Cannery",
            destination_station="Chicago, IL",
            consignee="Midwest Grocer",
            route="SP-UP",
            commodity="Canned Tomatoes",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
        ),
        WaybillRecord(
            waybill_number="WB-1C",
            origin_station="Oakland, CA",
            shipper="Steel Co.",
            destination_station="Alameda, CA",
            consignee="Bayview Lumber",
            route="SP",
            commodity="Nails",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
        ),
        WaybillRecord(
            waybill_number="WB-2A",
            origin_station="Avon, CA",
            shipper="Refinery",
            destination_station="Alameda, CA",
            consignee="Acme Oil",
            route="SP",
            commodity="Fuel Oil",
            car_reporting_marks="GATX",
            car_number="84120",
            car_aar_type="TM",
        ),
        WaybillRecord(
            waybill_number="WB-2B",
            origin_station="Richmond, CA",
            shipper="Standard Oil",
            destination_station="Alameda, CA",
            consignee="Acme Oil",
            route="SP",
            commodity="Diesel Fuel",
            car_reporting_marks="GATX",
            car_number="84120",
            car_aar_type="TM",
        ),
        WaybillRecord(
            waybill_number="SP-MT-0001",
            origin_station="Alameda, CA",
            shipper="Local Agent",
            destination_station="Avon, CA",
            consignee="GATX Refinery",
            route="SP",
            commodity="EMPTY TANK CAR (LAST CONTAINED FUEL OIL)",
            car_reporting_marks="GATX",
            car_number="84120",
            car_aar_type="TM",
            weight_lbs=0,
            stamps=["DANGEROUS EMPTY"],
        ),
    ]

    cards = build_four_cycle_waybills(wbs)
    assert len(cards) == 2

    sp_card, gatx_card = cards
    assert sp_card["waybill"].car_number == "94821"
    assert sp_card["cycles"][0].commodity == "Lumber"
    assert sp_card["cycles"][2].commodity == "Canned Tomatoes"

    assert gatx_card["waybill"].car_number == "84120"
    assert gatx_card["cycles"][0].commodity == "Fuel Oil"
    assert gatx_card["cycles"][2].commodity == "Diesel Fuel"
    assert "DANGEROUS EMPTY" in (gatx_card["cycles"][1].special_instructions or "")

    html = render_micromark_4cycle_waybills(wbs)
    assert html.count("WB WB-1A") == 4
    assert html.count("WB WB-2A") == 4
    assert "WB WB-1C" not in html


def test_limit_waybills_per_car():
    from opstools.models.waybill import limit_waybills_per_car

    wbs = [
        WaybillRecord(
            waybill_number=f"WB-{i}",
            origin_station="Eugene, OR",
            shipper="Lumber Co.",
            destination_station="Alameda, CA",
            consignee="Bayview Lumber",
            route="SP",
            commodity=f"Lumber {i}",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
        )
        for i in range(1, 6)
    ]
    ebs = [
        EmptyCarRecord(
            reporting_marks="SP",
            car_number="94821",
            aar_type="XM",
            home_road="SP",
            home_junction="Oakland",
            destination_station="Alameda, CA",
            billing_station="Alameda, CA",
        )
    ]

    w2, e2 = limit_waybills_per_car(wbs, ebs, max_per_car=2)
    assert len(w2) == 1
    assert len(e2) == 1
    assert w2[0].waybill_number == "WB-1"

    w4, e4 = limit_waybills_per_car(wbs, ebs, max_per_car=4)
    assert len(w4) == 3
    assert len(e4) == 1

    wall, eall = limit_waybills_per_car(wbs, ebs, max_per_car=None)
    assert len(wall) == 5
    assert len(eall) == 1


def test_render_micromark_4cycle_duplex_partial_row_alignment():
    import re

    wbs = [
        WaybillRecord(
            waybill_number=f"DUP-{i}",
            origin_station="Santa Maria, CA",
            shipper="Grower",
            destination_station="Chicago, IL",
            consignee="Market",
            route="SP-UP",
            commodity=f"Commodity {i}",
            car_reporting_marks="SP",
            car_number=str(94000 + i),
            car_aar_type="XM",
        )
        for i in range(5)
    ]
    html = render_micromark_4cycle_waybills(wbs, double_sided=True)
    front_block = html.split('<div class="print-page duplex-page duplex-front-page">')[1].split("<!-- Back Page:")[0]
    back_block = html.split('<div class="print-page duplex-page duplex-back-page">')[1].split("<script>")[0]

    front_cells = re.findall(r'class="waybill-duplex-cell ([^"]+)"', front_block)
    back_cells = re.findall(r'class="waybill-duplex-cell ([^"]+)"', back_block)
    assert len(front_cells) == 12
    assert len(back_cells) == 12

    # Row 0 (slots 0..3): front has 0,1,2,3; back has 3,2,1,0
    back_idxs = re.findall(r'class="waybill-duplex-cell (duplex-back|duplex-spacer)[^"]*"(?:[^>]*?data-wb-idx="(\d+)")?', back_block)
    assert back_idxs[0:4] == [("duplex-back", "3"), ("duplex-back", "2"), ("duplex-back", "1"), ("duplex-back", "0")]
    # Row 1 (slots 4..7): front has card 4 at col 0; back MUST have 3 spacers then card 4 at col 3
    assert back_idxs[4:8] == [("duplex-spacer", ""), ("duplex-spacer", ""), ("duplex-spacer", ""), ("duplex-back", "4")]
    # Row 2 (slots 8..11): all spacers
    assert back_idxs[8:12] == [("duplex-spacer", ""), ("duplex-spacer", ""), ("duplex-spacer", ""), ("duplex-spacer", "")]


def test_four_cycle_destination_marker_shapes():
    from opstools.models.waybill import infer_destination_marker_shape

    home = ["Guadalupe", "Santa Maria"]
    assert infer_destination_marker_shape("Chicago, IL", "SP - OGDEN - UP - CNW", home_stations=home) == "square"
    assert infer_destination_marker_shape("Los Angeles, CA", "SP", home_stations=home) == "square"
    assert infer_destination_marker_shape("Eugene, OR", "SP", home_stations=home) == "triangle"
    assert infer_destination_marker_shape("Oakland, CA", "SP", home_stations=home) == "triangle"
    assert infer_destination_marker_shape("Guadalupe, CA", "SP", home_stations=home) is None

    wbs = [
        WaybillRecord(
            waybill_number="SHP-1",
            origin_station="Guadalupe, CA",
            shipper="Grower",
            destination_station="Chicago, IL",
            consignee="Market",
            route="SP-UP",
            commodity="Celery",
            car_reporting_marks="PFE",
            car_number="41982",
            car_aar_type="RS",
        ),
        WaybillRecord(
            waybill_number="SHP-2",
            origin_station="Eugene, OR",
            shipper="Lumber Co.",
            destination_station="Guadalupe, CA",
            consignee="Lumber Yard",
            route="SP",
            commodity="Lumber",
            car_reporting_marks="SP",
            car_number="94821",
            car_aar_type="XM",
        ),
    ]
    html = render_micromark_4cycle_waybills(wbs, home_stations=home, destination_shapes=True)
    assert '<body class="show-cycle-shapes">' in html
    assert "shape-square" in html
    assert "shape-triangle" in html
    assert "toggleCycleShapes" in html
    assert ".quad-header:not(.has-shape) .cycle-badge" in html
    assert '<div class="quad-header">' in html


def test_aar_road_codes_and_freelance_fallback():
    wb_sps = WaybillRecord(
        waybill_number="SP&S-85009",
        origin_road="SP&S LINES",
        origin_station="Portland, OR",
        shipper="Mill",
        destination_station="Guadalupe, CA",
        consignee="Lumber Yard",
        route="SP&S - SP",
        commodity="Lumber",
        car_aar_type="XM",
    )
    assert wb_sps.road_style["road_code"] == "727"

    wb_as = WaybillRecord(
        waybill_number="EStL Connecting/A&S-85001",
        origin_road="EStL Connecting/A&S LINES",
        origin_station="East St. Louis, IL",
        shipper="Terminal",
        destination_station="Guadalupe, CA",
        consignee="Freight House",
        route="A&S - SP",
        commodity="L.C.L. Freight",
        car_aar_type="XM",
    )
    assert wb_as.road_style["road_code"] == "032"

    wb_np = WaybillRecord(
        waybill_number="NP-85008",
        origin_road="NP LINES",
        origin_station="Tacoma, WA",
        shipper="Co.",
        destination_station="Guadalupe, CA",
        consignee="Co.",
        route="NP - SP",
        commodity="Lumber",
        car_aar_type="XM",
    )
    assert wb_np.road_style["road_code"] == "558"

    wb_free = WaybillRecord(
        waybill_number="MY-1001",
        origin_road="My Layout",
        origin_station="My Town, CA",
        shipper="Shipper",
        destination_station="Avon, CA",
        consignee="Consignee",
        route="MY - SP",
        commodity="Merchandise",
        car_aar_type="XM",
    )
    assert wb_free.road_style["road_code"] == ""
    assert wb_free.road_style["full_name"] == "MY LAYOUT"
    html = render_prototype_waybills([wb_free, wb_sps])
    assert "000 MY LAYOUT 000" not in html
    assert "carrier-xs" in html
    assert "fitCarrierNames" in html

    wb_ri = WaybillRecord(
        waybill_number="RI-85002",
        origin_road="RI LINES",
        origin_station="Moline, IL",
        shipper="Works",
        destination_station="Guadalupe, CA",
        consignee="Co.",
        route="RI - SP",
        commodity="Tractors",
        car_aar_type="FM",
    )
    mm_html = render_micromark_waybills([wb_ri])
    assert "carrier-xs" in mm_html
    assert "fitCarrierNames" in mm_html


def test_render_empty_car_bills():
    empty = [
        EmptyCarRecord(
            reporting_marks="PFE",
            car_number="66120",
            aar_type="RS",
            home_road="PFE",
            home_junction="Roseville",
            destination_station="Santa Maria",
            billing_station="Guadalupe",
        )
    ]
    html = render_empty_car_bills(empty)
    assert "EMPTY CAR BILL" in html
    assert "Form 151" in html
    assert "FOR HOME" in html
    assert "FOR LOADING" in html
    assert "Santa Maria" in html
    assert "Guadalupe" in html
    # Also test backwards compatibility alias
    assert render_empty_car_waybills(empty) == html


def test_render_micromark_empty_car_bills():
    empty = [
        EmptyCarRecord(
            reporting_marks="PFE",
            car_number=f"6612{i}",
            aar_type="RS",
            home_road="PFE",
            home_junction="Roseville",
            destination_station="Santa Maria",
            billing_station="Guadalupe",
        )
        for i in range(13)
    ]
    html = render_micromark_empty_car_bills(empty)
    assert 'Micro-Mark Sized Empty Car Bills (2" x 3")' in html
    assert "repeat(4, 2.0in)" in html
    assert "repeat(3, 3.0in)" in html
    assert "width: 2.0in;" in html
    assert "height: 3.0in;" in html
    assert "EMPTY CAR BILL" in html
    assert "CAR INITIAL" in html
    assert "CAR NUMBER" in html
    assert "PFE" in html
    assert "66120" in html
    assert html.index("CAR INITIAL") < html.index("FOR HOME")
    assert "Form 151" in html
    assert "FOR HOME" in html
    assert "FOR LOADING" in html
    # 13 empty car bills batched by 12 per page should produce 2 print pages
    assert html.count('<div class="print-page">') == 2
    # Size parameter delegation on render_empty_car_bills
    assert render_empty_car_bills(empty, size="micromark") == html


def test_render_bad_orders():
    bo = [
        BadOrderRecord(
            reporting_marks="SP",
            car_number="53180",
            defect="Bent brake staff",
            station_set_out="Guadalupe",
        )
    ]
    html = render_bad_orders(bo)
    assert "BAD ORDER" in html
    assert "Bent brake staff" in html
    assert "repeating-linear-gradient" not in html
    assert 'class="problem-rule"' in html


def test_waybill_weight_block_and_rubber_stamps():
    wb_reefer = WaybillRecord(
        origin_station="Santa Maria, CA",
        shipper="Packing House",
        destination_station="Chicago, IL",
        consignee="Produce Terminal",
        route="SP - UP",
        commodity="Crated Celery",
        car_aar_type="RS",
        weight_lbs=42500,
        special_instructions="Do not hump. Re-ice at Ogden.",
    )
    assert wb_reefer.weight_summary == {"net": "42,500", "tare": "54,000", "gross": "96,500"}
    stamp_texts = [s["text"] for s in wb_reefer.effective_stamps]
    assert "PERISHABLE" in stamp_texts
    assert "DO NOT HUMP" in stamp_texts

    wb_scale = WaybillRecord(
        origin_station="Boise, ID",
        shipper="Boise Lumber",
        destination_station="Santa Maria, CA",
        consignee="Lumber Co.",
        route="UP - SP",
        commodity="Pine Lumber",
        car_aar_type="XM",
        weight_lbs=51200,
        tare_lbs=45000,
        weigh_at="Guadalupe",
        stamps=["RUSH"],
    )
    assert wb_scale.weight_summary == {"net": "51,200", "tare": "45,000", "gross": "96,200"}
    scale_stamps = [s["text"] for s in wb_scale.effective_stamps]
    assert scale_stamps == ["RUSH", "WEIGH AT GUADALUPE"]

    # Deterministic per-waybill hand-stamped variation (offsets, angle, opacity)
    s0 = wb_reefer.effective_stamps[0]
    s1 = wb_scale.effective_stamps[0]
    assert -20 <= s0["dx_px"] <= 0
    assert -4 <= s0["dy_px"] <= 12
    assert s0["angle"].endswith("deg")
    assert 0.68 <= float(s0["opacity"]) <= 0.86
    assert wb_reefer.effective_stamps == wb_reefer.effective_stamps
    assert (s0["dx_px"], s0["dy_px"], s0["angle"]) != (s1["dx_px"], s1["dy_px"], s1["angle"])

    html_std = render_prototype_waybills([wb_reefer, wb_scale])
    assert "GROSS" in html_std
    assert "96,500" in html_std
    assert "DO NOT HUMP" in html_std
    assert "WEIGH AT GUADALUPE" in html_std
    assert "Show Rubber Stamps" in html_std
    assert "translate(" in html_std

    html_mm = render_micromark_waybills([wb_reefer, wb_scale])
    assert "GROSS" in html_mm
    assert "96,500" in html_mm
    assert "WEIGH AT GUADALUPE" in html_mm
    assert "Show Rubber Stamps" in html_mm
    assert "translate(" in html_mm


def test_waybill_interchange_stamps_inbound_only():
    wb_in = WaybillRecord(
        waybill_number="ATSF-21940",
        date="OCT 12 1953",
        origin_road="ATCHISON TOPEKA & SANTA FE",
        origin_station="Moline, IL",
        shipper="Deere & Mansur Works",
        destination_station="Santa Maria, CA",
        consignee="Valley Farm Implement Co.",
        route="ATSF - STOCKTON - SP",
        commodity="Agricultural Implements",
        car_aar_type="XM",
    )
    wb_multi = WaybillRecord(
        waybill_number="MP-494",
        date="OCT 10 1953",
        origin_road="MISSOURI PACIFIC",
        origin_station="Behrend, MO",
        shipper="Superior Co.",
        destination_station="Shumala, CA",
        consignee="Carpenter & Green",
        route="MP - MARSH - TP - ELP - SP",
        commodity="Sacks",
        car_aar_type="XM",
    )
    wb_out = WaybillRecord(
        waybill_number="SP-84102",
        date="OCT 14 1953",
        origin_road="SOUTHERN PACIFIC COMPANY",
        origin_station="Santa Maria, CA",
        shipper="Citrus Assn",
        destination_station="Chicago, IL",
        consignee="G. H. Hammond & Co.",
        route="SP - OGDEN - UP - CNW",
        commodity="Crated Celery",
        car_aar_type="RS",
    )
    wb_direct = WaybillRecord(
        waybill_number="SP-84103",
        date="OCT 14 1953",
        origin_road="SOUTHERN PACIFIC COMPANY",
        origin_station="Avon, CA",
        shipper="Tidewater Oil",
        destination_station="Santa Maria, CA",
        consignee="Union Oil",
        route="SP Coast Line Direct",
        commodity="Gasoline",
        car_aar_type="TM",
    )
    wb_explicit = WaybillRecord(
        origin_station="Denver, CO",
        shipper="Co.",
        destination_station="Guadalupe, CA",
        consignee="Co.",
        route="DRGW",
        commodity="Coal",
        interchange_stamps=["OGDEN / UP / OCT 11 1953"],
    )

    stamps_in = wb_in.get_interchange_stamps(home_road="SP")
    assert len(stamps_in) == 1
    assert stamps_in[0]["junction"] == "STOCKTON"
    assert stamps_in[0]["shape_class"] in ("stamp-circle", "stamp-oval")
    assert stamps_in[0]["color_class"] in ("ic-stamp-blue", "ic-stamp-teal", "ic-stamp-indigo")

    stamps_multi = wb_multi.get_interchange_stamps(home_road="SP")
    assert [s["junction"] for s in stamps_multi] == ["MARSH", "ELP"]

    assert wb_out.get_interchange_stamps(home_road="SP") == []
    assert wb_direct.get_interchange_stamps(home_road="SP") == []

    stamps_explicit = wb_explicit.get_interchange_stamps()
    assert len(stamps_explicit) == 1
    assert stamps_explicit[0]["junction"] == "OGDEN"

    html = render_prototype_waybills([wb_in, wb_out], home_road="SP")
    assert "wb-ic-stamp" in html
    assert "STOCKTON" in html
    assert '<span class="ic-jct">OGDEN</span>' not in html


def test_render_overlay_slips():
    slips = default_overlay_slips("Guadalupe")
    assert len(slips) == 6
    html = render_overlay_slips(slips)
    assert "DIVERSION / RECONSIGNMENT" in html
    assert "HOLD CAR ORDER" in html
    assert "OFF-SPOT NOTICE" in html
    assert "STOP-OFF PRIVILEGE" in html
    assert "CLEAN-OUT &amp; CONDITION" in html or "CLEAN-OUT & CONDITION" in html
    assert "TEMPORARY WAYBILL" in html
    assert "Kansas City, MO" in html
    assert "Pre-colored Paper (Plain Background)" in html


def test_label_position_bottom_and_top():
    cars = [Car(reporting_marks="SP", car_number="94821", aar_type="XM", length=40)]
    wb = [
        WaybillRecord(
            origin_station="Oakland, CA",
            shipper="Mill",
            destination_station="Guadalupe, CA",
            consignee="Co.",
            route="SP",
            commodity="Lumber",
            car_aar_type="XM",
        )
    ]
    eb = [
        EmptyCarRecord(
            reporting_marks="SP",
            car_number="94821",
            aar_type="XM",
            home_road="SP",
            home_junction="Bayshore",
            destination_station="Guadalupe",
            billing_station="Santa Maria",
        )
    ]
    bo = [
        BadOrderRecord(
            reporting_marks="SP",
            car_number="94821",
            defect="Flat wheel",
            station_set_out="Guadalupe",
        )
    ]
    slips = default_overlay_slips("Guadalupe")

    for render_fn, arg in (
        (render_sleeve_labels, cars),
        (render_prototype_waybills, wb),
        (render_empty_car_bills, eb),
        (render_bad_orders, bo),
        (render_overlay_slips, slips),
    ):
        html_top = render_fn(arg)
        assert '<body class="label-top">' in html_top
        assert "labelPositionSelect" in html_top

        html_bottom = render_fn(arg, label_position="bottom")
        assert '<body class="">' in html_bottom
        assert "labelPositionSelect" in html_bottom

    lbl_top = render_sleeve_labels(cars, label_position="top")
    assert "label-top-grid" in lbl_top
    assert "40&#39; 50T" in lbl_top or "40' 50T" in lbl_top

    wb_top = render_prototype_waybills(wb, label_position="top")
    assert "CAR INITIAL" in wb_top
    assert "CAR NUMBER" in wb_top
    assert "STOP THIS CAR AT" in wb_top

    eb_top = render_empty_car_bills(eb)
    assert "CAR INITIAL" in eb_top
    assert "CAR NUMBER" in eb_top

    bo_top = render_bad_orders(bo)
    assert "CAR INITIAL" in bo_top
    assert "CAR NUMBER" in bo_top


def test_render_switch_lists():
    move = SwitchMove(
        sequence=1,
        action=MoveAction.SETOUT,
        car_initials="SP",
        car_number="94821",
        car_kind="XM",
        station="Santa Maria",
        track="House Track",
        destination="Santa Maria",
        contents="Lumber",
    )
    sheet = SwitchListSheet(
        train_id="Local 502",
        engine="SP 2788",
        conductor="J. Thompson",
        station="Coast Division",
        moves=[move],
    )
    full_html = render_switch_list(sheet, half_sheet=False)
    assert "FORM 2603" in full_html
    assert "SP 94821" in full_html

    half_html = render_switch_list(sheet, half_sheet=True)
    assert "4.25 x 11" in half_html
    assert "SP 94821" in half_html
    assert "ENGINEMAN COPY" not in half_html

    # Also test multi-train side-by-side batching (2 trains on 1 Letter page)
    sheet2 = SwitchListSheet(
        train_id="Local 504",
        engine="SP 2827",
        conductor="W. R. Davis",
        station="Coast Division",
        moves=[move],
    )
    multi_html = render_switch_list([sheet, sheet2], half_sheet=True)
    assert "Local 502" in multi_html
    assert "Local 504" in multi_html

    # Test full-sheet multi-train packet rendering
    full_multi_html = render_switch_list([sheet, sheet2], half_sheet=False)
    assert "Local 502" in full_multi_html
    assert "Local 504" in full_multi_html
    assert "2 Trains" in full_multi_html


def test_render_yard_list():
    yard_sheet = YardListSheet(
        yard_name="GUADALUPE YARD",
        yardmaster="F. K. Harmon",
        tracks=[
            YardTrackStatus(
                name="Class Yard Track 1",
                track_type="yard",
                capacity=8,
                assignment="Inbound Arrival",
                car_count=2,
            ),
            YardTrackStatus(
                name="Rip Track",
                track_type="yard",
                capacity=3,
                assignment="Bad Order Repairs",
                car_count=1,
            ),
        ],
        classifications=[
            YardClassification(
                sequence=1,
                car_initials="SP",
                car_number="53180",
                car_kind="GS",
                inbound_from="Train Arrival",
                assigned_track="Rip Track",
                outbound_to="Guadalupe Rip Track",
                contents="BAD ORDER",
                block="Rip Track",
                remarks="DEFECT: Hot journal",
            )
        ],
    )
    html = render_yard_list(yard_sheet)
    assert "FORM 2605" in html
    assert "GUADALUPE YARD" in html
    assert "Class Yard Track 1" in html
    assert "SP 53180" in html
    assert "Hot journal" in html


def test_render_car_float_manifest():
    manifest = CarFloatManifest(
        float_name="SP Float No. 18",
        tugboat="Tug 'Sea Wolf'",
        apron_track="China Basin Slip No. 2",
        port_cut=CarFloatCut(
            track_name="Port Track (West)",
            cars=[
                CarFloatCar(
                    position=1,
                    car_initials="SP",
                    car_number="94821",
                    car_kind="XM",
                    contents="Lumber",
                    gross_tons=48.5,
                    destination="Santa Maria",
                )
            ],
            total_tons=48.5,
        ),
        starboard_cut=CarFloatCut(
            track_name="Starboard Track (East)",
            cars=[
                CarFloatCar(
                    position=1,
                    car_initials="PFE",
                    car_number="41982",
                    car_kind="RS",
                    contents="Celery",
                    gross_tons=42.0,
                    destination="Chicago",
                )
            ],
            total_tons=42.0,
        ),
        total_port_tons=48.5,
        total_starboard_tons=42.0,
        weight_delta_tons=6.5,
        is_balanced=True,
        idler_required=True,
    )
    html = render_car_float_manifest(manifest)
    assert "FORM 3201" in html
    assert "SP Float No. 18" in html
    assert "Tug &#39;Sea Wolf&#39;" in html or "Tug 'Sea Wolf'" in html or "Sea Wolf" in html
    assert "China Basin Slip No. 2" in html
    assert "IDLER CAR REQUIRED" in html
    assert "LATERAL BALANCE: SAFE" in html
    assert "SP 94821" in html
    assert "PFE 41982" in html


def test_render_mole_staging_sheet():
    sheet = MoleStagingSheet(
        staging_terminal="Guadalupe Mole",
        mole_operator="Active Staging Yardmaster",
        tracks=[
            MoleStagingTrack(
                track_name="Staging Track 1",
                train_id="SP Local 501",
                direction="WESTBOUND",
                departure_time="07:30 AM",
                engine="SP 2788",
                caboose="SP 1024",
                cars=[
                    MoleCarCut(
                        sequence=1,
                        car_initials="SP",
                        car_number="94821",
                        car_kind="XM",
                        destination_station="Santa Maria",
                        destination_track="Team Track",
                        contents="Lumber",
                        block_name="Santa Maria Block",
                    )
                ],
                total_cars=1,
                total_tonnage=48.0,
            )
        ],
    )
    html = render_mole_staging_sheet(sheet)
    assert "FORM 2610" in html
    assert "Guadalupe Mole" in html
    assert "SP Local 501" in html
    assert "STAGING TRACK 1" in html or "Staging Track 1" in html
    assert "SP 94821" in html
    assert "Active Staging Session Turnover Checklist" in html
    assert "The Mole" in html


def test_inventory_audit_and_render():
    from opstools.models.layout import Layout, Station, Track, TrackType
    from opstools.models.roster import Car
    from opstools.models.waybill import WaybillRecord, EmptyCarRecord, BadOrderRecord
    from opstools.engine.ops_engine import OpsEngine
    from opstools.renderers.switch_list_renderer import render_inventory_sheet

    layout = Layout(
        railroad_name="Southern Pacific",
        stations=[
            Station(
                name="Guadalupe",
                order=1,
                tracks=[
                    Track(name="Packing House Spur", track_type=TrackType.INDUSTRY, capacity_cars=1),
                    Track(name="Passing Siding", track_type=TrackType.SIDING, capacity_cars=5),
                    Track(name="Rip Track", track_type=TrackType.YARD, capacity_cars=3),
                ],
            )
        ],
    )
    cars = [
        Car(reporting_marks="PFE", car_number="41982", aar_type="RS"),
        Car(reporting_marks="PFE", car_number="41983", aar_type="RS"),
        Car(reporting_marks="SP", car_number="53180", aar_type="XM"),
        Car(reporting_marks="SP", car_number="99999", aar_type="XM"),
    ]
    waybills = [
        WaybillRecord(
            origin_station="Los Angeles, CA",
            shipper="Grower",
            destination_station="Guadalupe, CA",
            destination_track="Packing House Spur",
            consignee="Packing Co",
            route="SP",
            commodity="Empty Crates",
            car_reporting_marks="PFE",
            car_number="41982",
            car_aar_type="RS",
        ),
        WaybillRecord(
            origin_station="Los Angeles, CA",
            shipper="Grower",
            destination_station="Guadalupe, CA",
            destination_track="Packing House Spur",
            consignee="Packing Co",
            route="SP",
            commodity="Ice",
            car_reporting_marks="PFE",
            car_number="41983",
            car_aar_type="RS",
        ),
    ]
    empty_cars = [
        EmptyCarRecord(
            reporting_marks="SP",
            car_number="53180",
            aar_type="XM",
            home_road="SP",
            home_junction="Oakland",
            destination_station="Guadalupe",
            destination_track="Passing Siding",
            billing_station="Santa Maria",
        )
    ]
    engine = OpsEngine(layout, cars=cars, waybills=waybills, empty_cars=empty_cars)
    audit = engine.generate_inventory_audit()
    assert audit.total_roster_cars == 4
    assert audit.total_spotted_cars == 3
    assert len(audit.unassigned_cars) == 1
    alert_types = {a.alert_type for a in audit.alerts}
    assert "OVER_CAPACITY" in alert_types
    assert "OFF_SPOT" in alert_types
    assert "SIDING_FOULING" in alert_types

    html = render_inventory_sheet(audit)
    assert "FORM 2608" in html
    assert "Packing House Spur" in html
    assert "OFF-SPOT" in html
    assert "SIDING_FOULING" in html


def test_weigh_at_first_scale_and_weigh_slips():
    from opstools.models.layout import Layout, Station, Track, TrackType
    from opstools.models.waybill import WaybillRecord, build_weigh_slips
    from opstools.models.switchlist import MoveAction
    from opstools.engine.ops_engine import OpsEngine
    from opstools.renderers.card_renderer import render_weigh_slips

    layout = Layout(
        stations=[
            Station(
                name="Guadalupe",
                order=1,
                tracks=[Track(name="Team Track", track_type=TrackType.TEAM, capacity_cars=4)],
            )
        ]
    )
    wb = WaybillRecord(
        waybill_number="A-901",
        origin_station="Los Angeles, CA",
        shipper="Quarry",
        destination_station="Guadalupe, CA",
        consignee="Concrete Co",
        route="SP",
        commodity="Crushed Rock",
        car_reporting_marks="SP",
        car_number="154302",
        car_aar_type="HM",
        weigh_at="Guadalupe",
        weight_lbs=98000,
    )
    engine = OpsEngine(layout, waybills=[wb])
    sheet = engine.generate_switch_list()
    weigh_moves = [m for m in sheet.moves if m.action == MoveAction.MOVE and "Track Scale" in m.track]
    assert len(weigh_moves) == 1
    assert "WEIGH AT FIRST SCALE" in (weigh_moves[0].remarks or "")

    slips = build_weigh_slips([wb])
    assert len(slips) == 1
    html = render_weigh_slips(slips)
    assert "TRACK SCALE WEIGHT" in html
    assert "154302" in html
    assert "98,000" in html


def test_caboose_mow_cut_tank_private_empty_and_pairs_list():
    from opstools.models.layout import Layout, Station, Track, TrackType, Train
    from opstools.models.roster import Car
    from opstools.models.waybill import (
        WaybillRecord,
        EmptyCarRecord,
        OverlaySlipType,
        default_overlay_slips,
        default_mow_waybills,
        build_caboose_cards,
    )
    from opstools.engine.ops_engine import OpsEngine
    from opstools.renderers.card_renderer import (
        render_caboose_cards,
        render_prototype_waybills,
        render_empty_car_bills,
        render_overlay_slips,
    )
    from opstools.renderers.switch_list_renderer import render_pairs_list

    # 1. Temp Waybill overlay slip
    slips = default_overlay_slips()
    assert any(s.slip_type == OverlaySlipType.TEMP_WAYBILL for s in slips)
    ov_html = render_overlay_slips(slips)
    assert "TEMPORARY WAYBILL" in ov_html

    # 2. Caboose cards
    cabooses = [Car(reporting_marks="SP", car_number="1024", aar_type="NE", car_type_desc="C-30-1 Steel Cupola")]
    trains = [Train(name="SP Local 501", caboose="SP 1024", conductor="J. D. Thompson")]
    cab_cards = build_caboose_cards(cabooses, trains)
    cab_html = render_caboose_cards(cab_cards)
    assert "CABOOSE ASSIGNMENT" in cab_html
    assert "SP Local 501" in cab_html
    assert "1024" in cab_html

    # 3. MOW, Multi-Car Cut, and Multi-Compartment Tank waybills
    mow_wbs = default_mow_waybills()
    assert all(w.is_mow for w in mow_wbs)
    wb_html = render_prototype_waybills(mow_wbs)
    assert "COMPANY SERVICE WAYBILL" in wb_html
    assert "MULTI-CAR CUT (3 CARS)" in wb_html
    assert "COMPARTMENTS:" in wb_html

    # 4. Private-owner empty return
    priv_mt = EmptyCarRecord(
        reporting_marks="GATX",
        car_number="84120",
        aar_type="TM",
        home_road="GATX",
        home_junction="El Segundo",
        destination_station="Richmond, CA",
        billing_station="Guadalupe",
        private_owner="General American Tank Car Corp.",
        return_via_route="SP - OAKLAND - ATSF",
    )
    assert priv_mt.is_private_owner
    mt_html = render_empty_car_bills([priv_mt])
    assert "PRIVATE-OWNER EMPTY RETURN" in mt_html
    assert "General American Tank Car Corp." in mt_html
    assert "SP - OAKLAND - ATSF" in mt_html

    # 5. Pairs List / Traffic Matrix
    layout = Layout(stations=[Station(name="Guadalupe", order=1, tracks=[Track(name="MOW Siding", track_type=TrackType.INDUSTRY)])])
    engine = OpsEngine(layout, waybills=mow_wbs)
    pairs_sheet = engine.generate_pairs_list()
    assert pairs_sheet.total_pairs == 2
    pairs_html = render_pairs_list(pairs_sheet)
    assert "FORM 2612" in pairs_html
    assert "Crushed Rock Ballast" in pairs_html
