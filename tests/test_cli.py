from pathlib import Path
import subprocess
import sys


def test_cli_help():
    result = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Model Railroad Operations Tools" in result.stdout
    assert "cards" in result.stdout
    assert "waybills" in result.stdout
    assert "switchlist" in result.stdout


def test_cli_init_clean_and_sample(tmp_path):
    # 1. Clean init with minimal template
    p_clean = tmp_path / "clean_layout"
    res1 = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "init", str(p_clean)],
        capture_output=True,
        text=True,
    )
    assert res1.returncode == 0
    assert (p_clean / "layout.yaml").exists()
    assert (p_clean / "roster.yaml").exists()
    assert (p_clean / "traffic.yaml").exists()
    assert "My Model Railroad" in (p_clean / "layout.yaml").read_text(encoding="utf-8")

    # Verify document generation with --layout-dir
    out_sw = p_clean / "sw.html"
    res_sw = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "--layout-dir",
            str(p_clean),
            "--all",
            "-o",
            str(out_sw),
        ],
        capture_output=True,
        text=True,
    )
    assert res_sw.returncode == 0
    assert out_sw.exists()
    assert "Valley Yard" in out_sw.read_text(encoding="utf-8")

    # 2. Sample init with rich sample data
    p_sample = tmp_path / "sp_sample"
    res2 = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "init", "--sample", str(p_sample)],
        capture_output=True,
        text=True,
    )
    assert res2.returncode == 0
    assert (p_sample / "layout.yaml").exists()
    assert "Guadalupe" in (p_sample / "layout.yaml").read_text(encoding="utf-8")


def test_cli_cards_render(tmp_path):
    out_file = tmp_path / "backers.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "cards",
            "backer",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "SP 94821" in content

    # Test top-level cards command rendering both backers and labels
    out_dir = tmp_path / "cards_out"
    res_all = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "cards",
            "--out-dir",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert res_all.returncode == 0
    assert (out_dir / "sleeve_backers.html").exists()
    assert (out_dir / "sleeve_labels.html").exists()


def test_cli_switchlist_render(tmp_path):
    out_file = tmp_path / "switchlist.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 2603" in content


def test_cli_switchlist_all_packet(tmp_path):
    out_file = tmp_path / "switch_all.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "--all",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "SP Local 501" in content
    assert "SP Local 502" in content
    assert "Guadalupe Yard Switcher" in content


def test_cli_yardlist_render(tmp_path):
    out_file = tmp_path / "yardlist.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "yardlist",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 2605" in content
    assert "GUADALUPE YARD" in content
    assert "Rip Track" in content


def test_cli_float_manifest_render(tmp_path):
    out_file = tmp_path / "float_manifest.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "float-manifest",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 3201" in content
    assert "CAR FLOAT TRANSFER MANIFEST" in content
    assert "China Basin Float Slip" in content
    assert "IDLER CAR REQUIRED" in content

    # Test --all for multi-page packet
    out_all = tmp_path / "float_packet.html"
    res_all = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "float-manifest",
            "--all",
            "--output",
            str(out_all),
        ],
        capture_output=True,
        text=True,
    )
    assert res_all.returncode == 0
    assert out_all.exists()
    content_all = out_all.read_text(encoding="utf-8")
    assert "F-101" in content_all
    assert "F-102" in content_all


def test_cli_mole_sheet_render(tmp_path):
    out_file = tmp_path / "mole_sheet.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "active-staging",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 2610" in content
    assert "STAGING LINEUP" in content
    assert "Active Staging Session Turnover Checklist" in content
    assert "The Mole" in content

    # Test alias 'staging'
    out_alias = tmp_path / "staging_alias.html"
    res_alias = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "staging",
            "--output",
            str(out_alias),
        ],
        capture_output=True,
        text=True,
    )
    assert res_alias.returncode == 0
    assert out_alias.exists()


def test_cli_waybills_filtering_and_separation(tmp_path):
    # 1. Test --separate-perishable
    out_base = tmp_path / "wbs.html"
    res_sep = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--separate-perishable",
            "--output",
            str(out_base),
        ],
        capture_output=True,
        text=True,
    )
    assert res_sep.returncode == 0
    out_std = tmp_path / "wbs_standard.html"
    out_per = tmp_path / "wbs_perishable.html"
    assert out_std.exists()
    assert out_per.exists()
    std_text = out_std.read_text(encoding="utf-8")
    per_text = out_per.read_text(encoding="utf-8")
    assert "FREIGHT WAYBILL" in std_text
    assert "PERISHABLE WAYBILL" in per_text

    # 2. Test --filter standard
    out_filt_std = tmp_path / "wbs_only_std.html"
    res_filt_std = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--filter",
            "standard",
            "--output",
            str(out_filt_std),
        ],
        capture_output=True,
        text=True,
    )
    assert res_filt_std.returncode == 0
    assert out_filt_std.exists()

    # 3. Test --filter perishable
    out_filt_per = tmp_path / "wbs_only_per.html"
    res_filt_per = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--filter",
            "perishable",
            "--output",
            str(out_filt_per),
        ],
        capture_output=True,
        text=True,
    )
    assert res_filt_per.returncode == 0
    assert out_filt_per.exists()

    # 4. Test --micromark
    out_mm = tmp_path / "mm_wbs.html"
    res_mm = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--micromark",
            "--output",
            str(out_mm),
        ],
        capture_output=True,
        text=True,
    )
    assert res_mm.returncode == 0
    assert out_mm.exists()
    mm_text = out_mm.read_text(encoding="utf-8")
    assert "repeat(4, 2.0in)" in mm_text
    assert 'Micro-Mark Sized Freight Waybills (2" x 3")' in mm_text

    # 5. Test --size micromark --separate-perishable (default filename micromark_waybills_*.html)
    mm_sep_dir = tmp_path / "mm_sep"
    res_mm_sep = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--size",
            "micromark",
            "--separate-perishable",
            "--out-dir",
            str(mm_sep_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert res_mm_sep.returncode == 0
    mm_std = mm_sep_dir / "micromark_waybills_standard.html"
    mm_per = mm_sep_dir / "micromark_waybills_perishable.html"
    assert mm_std.exists()
    assert mm_per.exists()
    assert "repeat(4, 2.0in)" in mm_std.read_text(encoding="utf-8")
    assert "PERISHABLE WAYBILL" in mm_per.read_text(encoding="utf-8")

    # 6. Test --four-cycle
    out_4c = tmp_path / "mm_4cycle.html"
    res_4c = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--four-cycle",
            "--output",
            str(out_4c),
        ],
        capture_output=True,
        text=True,
    )
    assert res_4c.returncode == 0
    assert out_4c.exists()
    fc_text = out_4c.read_text(encoding="utf-8")
    assert 'Micro-Mark 4-Cycle Waybills (2" x 3" Foldover)' in fc_text
    assert "repeat(2, 4.0in)" in fc_text
    assert "cycle-1" in fc_text
    assert "cycle-4" in fc_text

    # 7. Test --cycles 4 --separate-perishable (default filename micromark_4cycle_waybills_*.html)
    fc_sep_dir = tmp_path / "fc_sep"
    res_fc_sep = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--cycles",
            "4",
            "--separate-perishable",
            "--out-dir",
            str(fc_sep_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert res_fc_sep.returncode == 0
    fc_std = fc_sep_dir / "micromark_4cycle_waybills_standard.html"
    fc_per = fc_sep_dir / "micromark_4cycle_waybills_perishable.html"
    assert fc_std.exists()
    assert fc_per.exists()
    assert "repeat(2, 4.0in)" in fc_std.read_text(encoding="utf-8")
    assert 'data-perishable="true"' in fc_per.read_text(encoding="utf-8")

    # 8. Test --four-cycle --double-sided
    out_duplex = tmp_path / "mm_4c_duplex.html"
    res_duplex = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--four-cycle",
            "--double-sided",
            "--output",
            str(out_duplex),
        ],
        capture_output=True,
        text=True,
    )
    assert res_duplex.returncode == 0
    assert out_duplex.exists()
    duplex_text = out_duplex.read_text(encoding="utf-8")
    assert 'Micro-Mark 4-Cycle Waybills (2" x 3" Double-Sided Duplex)' in duplex_text
    assert "duplex-front-page" in duplex_text
    assert "duplex-back-page" in duplex_text

    # 9. Test --duplex --separate-perishable (default filename micromark_4cycle_duplex_waybills_*.html)
    dup_sep_dir = tmp_path / "dup_sep"
    res_dup_sep = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "--duplex",
            "--separate-perishable",
            "--out-dir",
            str(dup_sep_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert res_dup_sep.returncode == 0
    dup_std = dup_sep_dir / "micromark_4cycle_duplex_waybills_standard.html"
    dup_per = dup_sep_dir / "micromark_4cycle_duplex_waybills_perishable.html"
    assert dup_std.exists()
    assert dup_per.exists()
    assert "duplex-back-page" in dup_std.read_text(encoding="utf-8")
    assert 'data-perishable="true"' in dup_per.read_text(encoding="utf-8")


def test_cli_empty_bills_render(tmp_path):
    out_std = tmp_path / "empty_std.html"
    res_std = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "empty-bills",
            "--output",
            str(out_std),
        ],
        capture_output=True,
        text=True,
    )
    assert res_std.returncode == 0
    assert out_std.exists()
    assert "EMPTY CAR BILL" in out_std.read_text(encoding="utf-8")

    out_mm = tmp_path / "empty_mm.html"
    res_mm = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "empty-bills",
            "--micromark",
            "--output",
            str(out_mm),
        ],
        capture_output=True,
        text=True,
    )
    assert res_mm.returncode == 0
    assert out_mm.exists()
    mm_text = out_mm.read_text(encoding="utf-8")
    assert "repeat(4, 2.0in)" in mm_text
    assert 'Micro-Mark Sized Empty Car Bills (2" x 3")' in mm_text

    mm_dir = tmp_path / "empty_mm_dir"
    res_dir = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "empty-bills",
            "--size",
            "micromark",
            "--out-dir",
            str(mm_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert res_dir.returncode == 0
    default_mm_out = mm_dir / "micromark_empty_car_bills.html"
    assert default_mm_out.exists()
    assert "repeat(4, 2.0in)" in default_mm_out.read_text(encoding="utf-8")


def test_cli_timetable_render(tmp_path):
    out_file = tmp_path / "ett.html"
    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "timetable",
            "--half-sheet",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "TIMETABLE No. 154" in content
    assert "GUADALUPE" in content or "Guadalupe" in content


def test_cli_train_sheet_render(tmp_path):
    out_file = tmp_path / "train_sheet.html"
    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "train-sheet",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 2611" in content
    assert "RECORD OF MOVEMENT OF TRAINS" in content


def test_cli_train_orders_render(tmp_path):
    out_file = tmp_path / "form19.html"
    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "train-orders",
            "--sheets",
            "2",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "FORM 19" in content
    assert "TRAIN ORDER NO." in content


def test_cli_clearance_render(tmp_path):
    out_file = tmp_path / "clearance.html"
    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "clearance",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "CLEARANCE CARD (FORM A)" in content


def test_cli_track_warrant_render(tmp_path):
    out_file = tmp_path / "track_warrant.html"
    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "track-warrant",
            "--sheets",
            "1",
            "--output",
            str(out_file),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "TRACK WARRANT" in content
    assert "GCOR RULE 14" in content
    assert "half-page" in content

    # Test full-sheet mode
    out_full = tmp_path / "warrant_full.html"
    res_full = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "warrant",
            "--full-sheet",
            "--output",
            str(out_full),
        ],
        capture_output=True,
        text=True,
    )
    assert res_full.returncode == 0
    assert out_full.exists()
    content_full = out_full.read_text(encoding="utf-8")
    assert "full-page" in content_full


def test_cli_output_dir_and_no_source_tree_pollution(tmp_path):
    # 1. Initialize a layout in tmp_path
    p_layout = tmp_path / "test_rr"
    subprocess.run(
        [sys.executable, "-m", "opstools.cli", "init", "--sample", str(p_layout)],
        capture_output=True,
        text=True,
        check=True,
    )

    # 2. Run switchlist pointing to layout with --layout-dir without -o or -O
    # It must default to <layout_dir>/output/switch_list.html
    res_sw = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "--layout-dir",
            str(p_layout),
            "--all",
        ],
        capture_output=True,
        text=True,
    )
    assert res_sw.returncode == 0
    default_sw = p_layout / "output" / "switch_list.html"
    assert default_sw.exists()
    # Ensure source tree output directory was NOT created
    assert not Path("output").exists()

    # 3. Test explicit --out-dir / -O
    custom_out = tmp_path / "custom_printouts"
    res_out = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "--layout-dir",
            str(p_layout),
            "--out-dir",
            str(custom_out),
            "--all",
        ],
        capture_output=True,
        text=True,
    )
    assert res_out.returncode == 0
    assert (custom_out / "switch_list.html").exists()

    # 4. Test explicit -O combined with bare filename -o
    res_bare_o = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "switchlist",
            "-L",
            str(p_layout),
            "-O",
            str(custom_out),
            "-o",
            "my_switch_list.html",
            "--all",
        ],
        capture_output=True,
        text=True,
    )
    assert res_bare_o.returncode == 0
    assert (custom_out / "my_switch_list.html").exists()

    # 5. Test separation of waybills into specified output directory
    res_wb = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "waybills",
            "-L",
            str(p_layout),
            "-O",
            str(custom_out),
            "--separate-perishable",
        ],
        capture_output=True,
        text=True,
    )
    assert res_wb.returncode == 0
    assert (custom_out / "prototype_waybills_standard.html").exists()
    assert (custom_out / "prototype_waybills_perishable.html").exists()

    # 6. Verify source tree is still clean (no output/ directory created in repo root)
    assert not Path("output").exists()


def test_cli_float_manifest_error_when_no_car_float(tmp_path):
    p_layout = tmp_path / "inland_layout"
    p_layout.mkdir()
    (p_layout / "layout.yaml").write_text(
        """
railroad_name: "Inland Shortline"
session_date: "MAY 10, 1956"
stations:
  - name: "Valley"
    tracks:
      - name: "Team Track"
        track_type: "team"
        capacity_cars: 4
""",
        encoding="utf-8",
    )
    (p_layout / "roster.yaml").write_text("cars: []\n", encoding="utf-8")
    (p_layout / "traffic.yaml").write_text("waybills: []\n", encoding="utf-8")

    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "float-manifest",
            "-L",
            str(p_layout),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode != 0
    assert "No car float track or marine transfer specified" in res.stderr


def test_cli_mole_sheet_error_when_no_staging(tmp_path):
    p_layout = tmp_path / "inland_layout"
    p_layout.mkdir()
    (p_layout / "layout.yaml").write_text(
        """
railroad_name: "Inland Shortline"
session_date: "MAY 10, 1956"
stations:
  - name: "Valley"
    tracks:
      - name: "Team Track"
        track_type: "team"
        capacity_cars: 4
""",
        encoding="utf-8",
    )
    (p_layout / "roster.yaml").write_text("cars: []\n", encoding="utf-8")
    (p_layout / "traffic.yaml").write_text("waybills: []\n", encoding="utf-8")

    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "opstools.cli",
            "mole-sheet",
            "-L",
            str(p_layout),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode != 0
    assert "No staging tracks specified" in res.stderr


def test_cli_overlay_slips_render(tmp_path):
    out_all = tmp_path / "overlays_all.html"
    res_all = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "overlays", "--output", str(out_all)],
        capture_output=True,
        text=True,
    )
    assert res_all.returncode == 0, res_all.stderr
    html_all = out_all.read_text(encoding="utf-8")
    assert "DIVERSION / RECONSIGNMENT" in html_all
    assert "HOLD CAR ORDER" in html_all
    assert "OFF-SPOT NOTICE" in html_all

    out_div = tmp_path / "overlays_div.html"
    res_div = subprocess.run(
        [sys.executable, "-m", "opstools.cli", "overlays", "--type", "diversion", "--output", str(out_div)],
        capture_output=True,
        text=True,
    )
    assert res_div.returncode == 0, res_div.stderr
    html_div = out_div.read_text(encoding="utf-8")
    assert "DIVERSION / RECONSIGNMENT" in html_div
    assert "HOLD CAR ORDER" not in html_div


def test_cli_inventory_weigh_caboose_pairs_and_mow(tmp_path):
    for subcmd, out_name, marker in [
        (["inventory"], "inv.html", "FORM 2608"),
        (["weigh-slips"], "weigh.html", "TRACK SCALE WEIGHT"),
        (["caboose-cards"], "cab.html", "CABOOSE ASSIGNMENT"),
        (["pairs-list"], "pairs.html", "FORM 2612"),
        (["calibration"], "cal.html", "DUPLEX"),
        (["waybills", "--mow"], "mow.html", "COMPANY SERVICE WAYBILL"),
    ]:
        out_path = tmp_path / out_name
        res = subprocess.run(
            [sys.executable, "-m", "opstools.cli", *subcmd, "--output", str(out_path)],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, f"{subcmd} failed: {res.stderr}"
        assert out_path.exists()
        assert marker in out_path.read_text(encoding="utf-8")



