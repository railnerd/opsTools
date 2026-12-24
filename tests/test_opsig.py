import subprocess
import sys
from pathlib import Path

from opstools.models.layout import Layout, Station, Track, TrackType
from opstools.models.roster import Car
from opstools.importers.opsig import (
    OpSigIndustry,
    load_opsig_file,
    parse_opsig_tsv,
    search_opsig,
    infer_aar_car_type,
    generate_waybills_from_opsig,
    generate_traffic_from_opsig,
)


SAMPLE_TSV = """\
50\tFruit Growers Supply\tHilt\tCA\tSP\tS\tBox shook, lumber\t2421000\tyes\topsig
53\tChicago Produce Terminal\tChicago\tIL\t*ATSF,CB&Q\tR\tCelery, lettuce, oranges\t\t\topsig
90\tModern Plastics Corp\tEdmonton\tAB\tCN\tS\tPlastic pellets\t\t\tbutts
52\tFictional Model Co\tAnytown\tOH\tMYRR*\tS\tGeneral merchandise\t\t\tuser
"""


def test_parse_opsig_tsv():
    records = parse_opsig_tsv(SAMPLE_TSV)
    assert len(records) == 4

    r0 = records[0]
    assert r0.parsed_year == 1950
    assert r0.industry_name == "Fruit Growers Supply"
    assert r0.station_state == "Hilt, CA"
    assert r0.clean_railroad == "SP"
    assert not r0.is_model_railroad

    r1 = records[1]
    assert r1.clean_railroad == "ATSF"
    assert r1.direction == "R"

    r3 = records[3]
    assert r3.is_model_railroad


def test_search_opsig():
    records = parse_opsig_tsv(SAMPLE_TSV)

    # Prototype only (default) excludes MYRR*
    proto = search_opsig(records)
    assert len(proto) == 3

    # Filter by max_year=1960 excludes 1990 record
    era_50s = search_opsig(records, max_year=1960)
    assert len(era_50s) == 2

    # Filter by commodity and direction
    celery_receivers = search_opsig(records, commodity="celery", direction="R")
    assert len(celery_receivers) == 1
    assert celery_receivers[0].city == "Chicago"


def test_infer_aar_car_type():
    assert infer_aar_car_type("Crated Celery in Ice") == "RS"
    assert infer_aar_car_type("Aviation Gasoline") == "TM"
    assert infer_aar_car_type("Farm Machinery") == "FM"
    assert infer_aar_car_type("Box Shook and Lumber") == "XM"
    assert infer_aar_car_type("Plastic Pellets") == "LO"


def test_generate_waybills_from_opsig():
    records = parse_opsig_tsv(SAMPLE_TSV)
    track = Track(
        name="Packing House Spur",
        track_type=TrackType.INDUSTRY,
        industry_name="Santa Maria Citrus",
        commodities_shipped=["Crated Celery"],
        commodities_received=["Box Shook"],
    )
    station = Station(name="Santa Maria", code="SMA", tracks=[track])
    layout = Layout(railroad_name="Southern Pacific", stations=[station])
    cars = [
        Car(reporting_marks="PFE", car_number="41982", aar_type="RS"),
        Car(reporting_marks="SP", car_number="94821", aar_type="XM"),
    ]

    waybills = generate_waybills_from_opsig(
        layout=layout,
        opsig_records=records,
        cars=cars,
        count=4,
        max_year=1960,
        seed=42,
    )
    assert len(waybills) == 4
    for wb in waybills:
        assert wb.car_aar_type in ("RS", "XM")
        assert "Santa Maria" in wb.origin_station or "Santa Maria" in wb.destination_station

    # Test per-car varied shipment deck generation
    deck_waybills = generate_waybills_from_opsig(
        layout=layout,
        opsig_records=records,
        cars=cars,
        per_car=3,
        max_year=1960,
        seed=42,
    )
    # 2 cars * 3 per car = 6 waybills
    assert len(deck_waybills) == 6
    pfe_bills = [wb for wb in deck_waybills if wb.car_reporting_marks == "PFE"]
    sp_bills = [wb for wb in deck_waybills if wb.car_reporting_marks == "SP"]
    assert len(pfe_bills) == 3
    assert len(sp_bills) == 3
    assert "Deck #1" in pfe_bills[0].waybill_number
    assert "Deck #2" in pfe_bills[1].waybill_number
    assert "Deck #3" in pfe_bills[2].waybill_number

    # Test full traffic generation with empty bills included in the rotation
    traffic = generate_traffic_from_opsig(
        layout=layout,
        opsig_records=records,
        cars=cars,
        per_car=4,
        include_empty=True,
        max_year=1960,
        seed=42,
    )
    # 2 cars * (4 - 1) loaded = 6 loaded waybills
    assert len(traffic["waybills"]) == 6
    # 2 cars * 1 empty bill = 2 empty bills
    assert len(traffic["empty_cars"]) == 2
    for eb in traffic["empty_cars"]:
        assert eb.reporting_marks in ("PFE", "SP")
        assert eb.destination_station
        assert eb.instructions


def test_cli_opsig_commands(tmp_path):
    from opstools.discovery import SAMPLE_LAYOUT_DIR

    sample_db = str(SAMPLE_LAYOUT_DIR / "sample_opsig_db.txt")
    # 1. Test search
    res_search = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "opsig", "search", "--file", sample_db, "--commodity", "Celery"],
        capture_output=True,
        text=True,
    )
    assert res_search.returncode == 0
    assert "Chicago Produce Terminal" in res_search.stdout

    # 2. Test generate-waybills
    out_html = tmp_path / "opsig_wb.html"
    out_yaml = tmp_path / "opsig_traffic.yaml"
    res_gen = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "opsig",
            "generate-waybills",
            "--file",
            sample_db,
            "--count",
            "6",
            "--max-year",
            "1960",
            "--seed",
            "10",
            "--yaml-out",
            str(out_yaml),
            "--output",
            str(out_html),
        ],
        capture_output=True,
        text=True,
    )
    assert res_gen.returncode == 0
    assert out_html.exists()
    assert out_yaml.exists()
    html_text = out_html.read_text(encoding="utf-8")
    assert "FREIGHT WAYBILL" in html_text or "PERISHABLE WAYBILL" in html_text

    # 3. Test generate-waybills with --per-car
    out_deck_yaml = tmp_path / "deck_traffic.yaml"
    out_deck_html = tmp_path / "deck_waybills.html"
    res_deck = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "opsig",
            "generate-waybills",
            "--file",
            sample_db,
            "--per-car",
            "3",
            "--yaml-out",
            str(out_deck_yaml),
            "--output",
            str(out_deck_html),
        ],
        capture_output=True,
        text=True,
    )
    assert res_deck.returncode == 0
    assert out_deck_html.exists()
    assert out_deck_yaml.exists()
    empty_html = tmp_path / "deck_waybills_empty.html"
    assert empty_html.exists()
    empty_content = empty_html.read_text(encoding="utf-8")
    assert "Form 151" in empty_content or "EMPTY CAR" in empty_content
    perishable_html = tmp_path / "deck_waybills_perishable.html"
    assert perishable_html.exists()
    per_content = perishable_html.read_text(encoding="utf-8")
    assert "PERISHABLE" in per_content or "FREIGHT WAYBILL" in per_content


def test_opsig_slotted_dataclass_and_streaming_loader(tmp_path):
    rec = OpSigIndustry(
        era="1953",
        industry_name="Coast Packing",
        city="Santa Maria",
        state="CA",
        railroad="SP",
        direction="S",
        commodity="Celery",
    )
    assert hasattr(OpSigIndustry, "__slots__")
    assert not hasattr(rec, "__dict__")
    assert rec.station_state == "Santa Maria, CA"
    assert rec.parsed_year == 1953

    tsv_file = tmp_path / "opsig_latin1.txt"
    tsv_file.write_bytes("1953\tCafé Mill\tGuadalupe\tCA\tSP\tS\tFlour\t\t\t\n".encode("latin-1"))
    loaded = load_opsig_file(tsv_file)
    assert len(loaded) == 1
    assert loaded[0].industry_name == "Café Mill"


def test_empty_tank_car_uses_freight_waybill_not_empty_bill():
    from opstools.models.layout import Layout, Station, Track, TrackType
    from opstools.models.roster import Car
    from opstools.importers.opsig import generate_traffic_from_opsig

    layout = Layout(
        railroad_name="Southern Pacific",
        stations=[
            Station(
                name="Guadalupe",
                order=1,
                tracks=[
                    Track(
                        name="Oil Spur",
                        track_type=TrackType.INDUSTRY,
                        capacity_cars=2,
                        industry_name="Union Oil",
                        commodities_received=["Fuel Oil"],
                    ),
                    Track(
                        name="Interchange",
                        track_type=TrackType.INTERCHANGE,
                        capacity_cars=4,
                        connecting_railroads=["ATSF"],
                    ),
                ],
            )
        ],
    )
    tank = Car(reporting_marks="GATX", car_number="28415", aar_type="TM", length=38, home_road="GATX")
    opsig_recs = [
        OpSigIndustry(
            era="1953",
            industry_name="Avon Refinery",
            city="Avon",
            state="CA",
            railroad="SP",
            direction="S",
            commodity="Fuel Oil",
        )
    ]

    bundle = generate_traffic_from_opsig(
        layout=layout,
        opsig_records=opsig_recs,
        cars=[tank],
        per_car=3,
        include_empty=True,
        seed=42,
    )
    assert bundle["empty_cars"] == []
    mt_wbs = [w for w in bundle["waybills"] if "EMPTY TANK CAR" in w.commodity]
    assert len(mt_wbs) == 1
    assert "DANGEROUS EMPTY" in mt_wbs[0].stamps
    assert "DANGEROUS EMPTY" in (mt_wbs[0].special_instructions or "")


def test_per_car_max_waybills_limit():
    from opstools.models.layout import Layout, Station, Track, TrackType
    from opstools.models.roster import Car
    from opstools.importers.opsig import generate_traffic_from_opsig

    layout = Layout(
        railroad_name="Southern Pacific",
        stations=[
            Station(
                name="Guadalupe",
                order=1,
                tracks=[
                    Track(
                        name="Cannery Spur",
                        track_type=TrackType.INDUSTRY,
                        capacity_cars=4,
                        industry_name="Guadalupe Cannery",
                        commodities_shipped=["Canned Goods"],
                        commodities_received=["Tin Plate"],
                    )
                ],
            )
        ],
    )
    cars = [
        Car(reporting_marks="SP", car_number=str(94000 + i), aar_type="XM", length=40)
        for i in range(4)
    ]
    opsig_recs = [
        OpSigIndustry(
            era="1953",
            industry_name="Bay Cannery",
            city="Oakland",
            state="CA",
            railroad="SP",
            direction="N",
            commodity="Canned Goods",
        )
    ]

    full = generate_traffic_from_opsig(
        layout=layout,
        opsig_records=opsig_recs,
        cars=cars,
        per_car=4,
        include_empty=True,
        seed=7,
    )
    assert len(full["waybills"]) + len(full["empty_cars"]) == 16

    capped = generate_traffic_from_opsig(
        layout=layout,
        opsig_records=opsig_recs,
        cars=cars,
        per_car=4,
        include_empty=True,
        seed=7,
        max_waybills=5,
    )
    assert len(capped["waybills"]) + len(capped["empty_cars"]) == 5


def test_generate_traffic_memoizes_commodity_lookups():
    from unittest.mock import patch
    from opstools.models.layout import Layout, Station, Track, TrackType
    from opstools.models.roster import Car
    from opstools.importers import opsig as opsig_mod

    layout = Layout(
        railroad_name="Southern Pacific",
        stations=[
            Station(
                name="Guadalupe",
                order=1,
                tracks=[
                    Track(
                        name="Cannery Spur",
                        track_type=TrackType.INDUSTRY,
                        capacity_cars=4,
                        industry_name="Guadalupe Cannery",
                        commodities_shipped=["Canned Goods"],
                    )
                ],
            )
        ],
    )
    cars = [
        Car(reporting_marks="SP", car_number=str(95000 + i), aar_type="XM", length=40)
        for i in range(6)
    ]
    recs = [
        OpSigIndustry(
            era="1953",
            industry_name="Bay Cannery",
            city="Oakland",
            state="CA",
            railroad="SP",
            direction="R",
            commodity="Canned Goods",
        )
    ]

    orig_search = opsig_mod.search_opsig
    with patch("opstools.importers.opsig.search_opsig", wraps=orig_search) as spy_search:
        bundle = opsig_mod.generate_traffic_from_opsig(
            layout=layout,
            opsig_records=recs,
            cars=cars,
            per_car=4,
            include_empty=True,
            seed=11,
        )

    assert len(bundle["waybills"]) == 18
    # 1st call for max_year pool filter + 2 calls for pool_by_dir (S, R) + 1 cached lookup for ("Canned Goods", "R")
    assert spy_search.call_count <= 4


def test_tank_car_never_assigned_lumber_when_no_oil_industry_on_layout():
    from opstools.models.layout import Layout, Station, Track, TrackType
    from opstools.models.roster import Car
    from opstools.importers.opsig import generate_traffic_from_opsig, infer_aar_car_type
    from opstools.models.waybill import is_tank_car_aar

    layout = Layout(
        railroad_name="Southern Pacific",
        stations=[
            Station(
                name="Alameda",
                order=1,
                tracks=[
                    Track(
                        name="Team Track",
                        track_type=TrackType.TEAM,
                        capacity_cars=3,
                        commodities_received=["Lumber"],
                    ),
                    Track(
                        name="Cannery Spur",
                        track_type=TrackType.INDUSTRY,
                        capacity_cars=2,
                        industry_name="Coastline Cannery",
                        commodities_shipped=["Canned Goods"],
                    ),
                ],
            )
        ],
    )
    tank = Car(reporting_marks="GATX", car_number="28415", aar_type="TM", length=38, home_road="GATX")
    recs = [
        OpSigIndustry(
            era="1953",
            industry_name="Booth-Kelly Lumber",
            city="Eugene",
            state="OR",
            railroad="SP",
            direction="S",
            commodity="Lumber, Shook",
        ),
        OpSigIndustry(
            era="1953",
            industry_name="Avon Refinery",
            city="Avon",
            state="CA",
            railroad="SP",
            direction="S",
            commodity="Fuel Oil",
        ),
    ]

    bundle = generate_traffic_from_opsig(
        layout=layout,
        opsig_records=recs,
        cars=[tank],
        per_car=4,
        include_empty=True,
        seed=5,
    )
    assert bundle["empty_cars"] == []
    assert len(bundle["waybills"]) == 4
    for wb in bundle["waybills"]:
        assert "LUMBER" not in wb.commodity.upper()
        assert "CANNED" not in wb.commodity.upper()
    mt_wbs = [w for w in bundle["waybills"] if w.commodity.startswith("EMPTY TANK CAR")]
    assert len(mt_wbs) == 1
    assert is_tank_car_aar(infer_aar_car_type(mt_wbs[0].commodity))
