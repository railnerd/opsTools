# CLI Command Reference

> **Navigation:** [Home](../README.md) &bull; [Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md) &bull; [Car Cards & Printing](CAR_CARDS_AND_PRINTING.md) &bull; [Full Operations Tutorial](TUTORIAL.md)

Every `ops` command works with your own layout directory (`-L` / `--layout-dir`) and automatically writes generated HTML/SVG files into `<layout_dir>/output/` without cluttering the `opsTools` source repository.

---

## Workspace & Output Path Options

| Flag | Meaning |
| :--- | :--- |
| `-L DIR`, `--layout-dir DIR` | Point command at a layout folder containing `layout.yaml`, `trains.yaml`, `roster.yaml`, and `traffic.yaml` |
| `-O DIR`, `--out-dir DIR` | Override output directory (defaults to `<layout_dir>/output`, or `~/Documents/opsTools/output` when running from the source repo; also configurable via `OPSTOOLS_OUTPUT_DIR` or `OPSTOOLS_HOME`) |
| `-o FILE`, `--output FILE` | Custom output filename (or explicit path; `.pdf` extension triggers direct PDF export) |
| `--pdf` | Render output directly to PDF using headless Chrome/Chromium/Edge (or Playwright/WeasyPrint) |
| `--pdf-engine ENGINE` | Force a specific PDF backend (`auto`, `chrome`, `playwright`, `weasyprint`) |
| `--layout`, `--trains`, `--roster`, `--traffic` | Override individual YAML or CSV files |

```bash
# Scaffold a starter workspace, Alameda shelf example, or Southern Pacific sample workspace
ops init my_railroad
ops init --alameda my_shelf_layout
ops init --sample my_sample_railroad
ops init --sample --csv my_sample_railroad

# Export any printable command directly to PDF (no browser print dialog)
ops switchlist --all --pdf
ops waybills --separate-perishable --pdf
ops inventory -o audit.pdf

# Batch-export a complete operating session PDF packet
ops packet                                   # Exports all ops, waybills, and dispatch PDFs to ~/Documents/opsTools/<Layout>_Paperwork_<date>/
ops packet --section ops -d ./session_pdfs   # Export only switch lists, yard, inventory, pairs, float, staging
ops packet --section waybills --card-system micromark-4cycle-duplex
ops packet --html                            # Export HTML files instead of PDFs
```

---

## Car Cards, Waybills & Special Slips

```bash
# 2.5" x 3.5" Gaming Card Sized Waybills & Sleeves
ops cards label                              # 30 Avery Presta 94200 / 5160 labels per sheet
ops cards label --label-position bottom      # Classic bottom label placement
ops waybills                                 # 2.5" x 3.5" loaded waybills (9/sheet)
ops waybills --separate-perishable           # Splits into _standard.html (white) & _perishable.html (pink)
ops waybills --filter standard               # White paper only
ops waybills --filter perishable             # Pink paper only
ops waybills --max-per-car 4                 # Cap waybills printed per car (e.g. 2 or 4)
ops waybills --mow                           # MOW / Company Service non-revenue waybills
ops empty-bills                              # SP Form 151 empty car bills (9/sheet, canary)
ops bad-orders                               # SP Form 156 bad order slips (9/sheet, coral)
ops overlays                                 # Diversion, Hold, Off-Spot, Stop-Off, Clean-Out, Temp Waybill
ops overlays --type diversion                # Filter to one overlay slip type
ops weigh-slips                              # Form 158 Track Scale Weigh Slips (9/sheet)
ops caboose-cards                            # Form C-14 Caboose Assignment / Pool Cards (9/sheet)

# 2.0" x 3.0" Micro-Mark Car Card Pocket System
ops waybills --micromark                     # Single-move 2" x 3" loaded waybills (12/sheet)
ops empty-bills --micromark                  # Single-move 2" x 3" empty car bills (12/sheet)
ops waybills --four-cycle                    # 4-cycle foldover waybills (6/sheet)
ops waybills --four-cycle --double-sided     # 4-cycle duplex waybills (12/sheet, Flip on Long Edge)
ops waybills --four-cycle --destination-shapes  # Square (East) / triangle (West) cycle markers for off-layout destinations
ops calibration                              # 2-page Duplex Alignment & Scale Calibration Sheet
```

---

## Operations, Yardmaster & Audit Reports

```bash
# Conductor Switch Lists (Form 2603)
ops switchlist --train "Local 501"
ops switchlist --all                         # Multi-train crew packet
ops switchlist --all --half-sheet            # 4.25" x 11" timetable half-sheets (2 side-by-side)

# Yard, Inventory, Agent & Staging Reports
ops yardlist --station "Guadalupe"           # Yardmaster's Classification Sheet (Form 2605)
ops inventory                                # Track-by-track roll call & capacity/fouling audit (Form 2608)
ops pairs-list                               # Agent's Shipper-Consignee Pairs List (Form 2612)
ops active-staging                           # Active Staging Lineup ("The Mole", Form 2610)
ops float-manifest --transfer F-101          # Marine Car Float Manifest (Form 3201)
ops float-manifest --all                     # All scheduled marine transfers

# Layout Topology & Track Schematic
ops topology                                 # Interactive HTML schematic + stats
ops topology --format svg -o chart.svg       # Standalone vector SVG
```

---

## Dispatching & Timetables (TT&TO / TWC)

```bash
ops timetable                                # Employee Timetable (ETT No. 154, Letter)
ops timetable --half-sheet                   # 4.25" x 11" pocket timetable half-sheets
ops train-sheet                              # Dispatcher's Train Sheet (SP Form 2611, landscape)
ops train-orders --sheets 2                  # Blank Form 19 Train Order pads (2/sheet)
ops clearance --sheets 1                     # Blank Clearance Card Form A slips (4/sheet)
ops track-warrant --sheets 2                 # GCOR Rule 14 Track Warrants (2/sheet half-page)
ops track-warrant --full-sheet --sheets 1    # Full-page Track Warrants (1/sheet)
```

---

## CSV Spreadsheets, Validation & OpSIG

```bash
# Export workspace to 6 CSV spreadsheets
ops export -L my_railroad --dir my_spreadsheets/

# Convert CSVs back to YAML
ops import layout-csv my_spreadsheets/layout_tracks.csv --yaml-out layout.yaml
ops import trains-csv my_spreadsheets/trains.csv --yaml-out trains.yaml
ops import roster-csv my_spreadsheets/roster.csv --yaml-out roster.yaml
ops import waybills-csv my_spreadsheets/waybills.csv --yaml-out traffic.yaml
ops import empty-csv my_spreadsheets/empty_cars.csv --yaml-out traffic.yaml
ops import bad-orders-csv my_spreadsheets/bad_orders.csv --yaml-out traffic.yaml

# Validate YAML / CSV files
ops validate -L my_railroad
ops validate -L my_railroad --strict
ops validate -L my_railroad --fix            # Auto-fix safe issues (empty tank cars, AAR mismatches, duplicates, missing roster cars) and save YAML

# OpSIG 40,000+ Industry Database
ops opsig fetch --region wst                 # Download West region (or mwc, sth, est, all)
ops opsig search --commodity "Lumber" --direction S --max-year 1960
ops opsig generate-waybills --per-car 4 --max-year 1960 --yaml-out traffic.yaml -o waybills.html
ops opsig generate-waybills --per-car 4 --max-waybills 20 --yaml-out traffic.yaml   # Cap total bills in varied-deck mode
ops opsig generate-waybills --car "PFE 41982" --per-car 4 --yaml-out traffic.yaml --append   # Generate OpSIG deck for a single car
ops opsig generate-waybills --count 6 --yaml-out traffic.yaml --append   # Concatenate onto existing traffic.yaml
```

---

## Session Traffic Generation (OpSIG, Local, Bridge & Merge)

Build `traffic.yaml` by combining off-layout OpSIG shipments, on-layout local moves, and bridge/overhead traffic:

```bash
# 1. On-layout <-> on-layout local shipments
ops traffic local -L my_railroad --count 6 --yaml-out my_railroad/local.yaml

# 2. Off-layout <-> off-layout bridge/overhead shipments (across your home road)
ops traffic bridge -L my_railroad --count 6 --max-year 1960 --yaml-out my_railroad/bridge.yaml

# 3. Concatenate multiple traffic YAML files into one session traffic.yaml
ops traffic merge my_railroad/opsig.yaml my_railroad/local.yaml my_railroad/bridge.yaml -o my_railroad/traffic.yaml

# 4. Or build & concatenate all three in one command (with optional --render-waybills / --pdf)
ops traffic build -L my_railroad --per-car 4 --local 4 --bridge 4 --max-year 1960 -o my_railroad/traffic.yaml
ops traffic build -L my_railroad --opsig 9 --local 4 --bridge 4 --append --render-waybills session_waybills.pdf
```

---

## Web Server (`ops serve`)

```bash
ops serve --port 8000
ops serve -L my_railroad
ops serve --layout my_layout.yaml --roster my_roster.yaml --traffic my_traffic.yaml
```
