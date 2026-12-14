# opsTools 🚂

**Model Railroad Operations Tools** featuring **Tony Thompson "Baseball Card" Sleeves (2.5" x 3.5")**, Prototypical Waybills, and Conductor Switch Lists.

---

## Overview

`opsTools` is an operations toolkit designed for model railroaders. Inspired by Tony Thompson's operational system (popularized on his blog *Modeling the SP* and articles in *Model Railroader* / *Railroad Model Craftsman*), this system uses standard **2.5" x 3.5" clear baseball-card collector sleeves** (such as Ultra-PRO) as car cards.

### Core Features

- **Baseball Card Sleeves (2.5" x 3.5")**:
  - **Sleeve Backers**: Full 2.5" x 3.5" cardstock backer cards containing car specifications with a high-contrast car ID block (defaults to **Top / Below Heading** placement, with `--label-position bottom` / `?label=bottom` for classic bottom placement).
  - **Clear Sleeve Adhesive Labels**: 1" x 2-5/8" adhesive strips designed for direct application to sleeve exteriors, formatted to fit **Avery Presta 94200** (as well as 5160/8160) 30-label sheets. Defaults to **Top / Below Heading** 2-row grid (`CAR INITIAL | CAR NUMBER` + `AAR CLASS | LENGTH/CAPY`) so overlay slips and waybills align cleanly, with a classic bottom single-line mode (`SP 94821 [XM]`) also selectable.
  - **Precision 3x3 Grid (Letter Sheet)**: Formatted for 8.5" x 11" paper (9 cards per sheet) with hairline cut guidelines.
- **Micro-Mark Car Card Pocket System (2" x 3")**:
  - **Single Cycle Waybills (12/Sheet)**: Compact 2.0" wide x 3.0" tall prototype loaded waybills formatted in a 4x3 grid (12 per Letter sheet) with top `CAR INITIAL` / `CAR NUMBER` boxes and white/pink paper filtering.
  - **Empty Car Bills (12/Sheet)**: Compact 2.0" x 3.0" SP Form 151 empty car bills formatted in a 4x3 grid for canary yellow paper stock, with top `CAR INITIAL` / `CAR NUMBER` boxes.
  - **4-Cycle Foldover Waybills (6/Sheet)**: Single-sided 4.0" x 3.0" cards (Cycles 1–2 on left, inverted Cycles 3–4 on right) with numeric `1`–`4` badges, stacked field labels, multi-line `LADING`, and opaque canary empty quadrants that fold vertically along a center score line to fit 2.0" x 3.0" Micro-Mark pockets.
  - **4-Cycle Double-Sided Duplex Waybills (12/Sheet)**: True 2.0" x 3.0" double-sided 4-cycle waybills (4x3 grid) with Cycles 1–2 on the front page and horizontally mirrored Cycles 3–4 on the back page for **"Flip on Long Edge"** duplex printing.
- **Prototypical Paperwork**:
  - **Loaded Freight Waybill**: Modeled after authentic open-sided prototype AAR / Southern Pacific Form C.S. 102 (`721 SOUTHERN PACIFIC COMPANY 721`) with multi-railroad accounting codes (`022 SANTA FE`, `802 UNION PACIFIC`, `840 WESTERN PACIFIC`, `620 PENNSYLVANIA`, `540 NEW YORK CENTRAL`, `195 BURLINGTON`, `310 GREAT NORTHERN`), 50/50 station grid, **Gross / Tare / Net** weight block, simulated **handling rubber stamps** (`PERISHABLE`, `WEIGH`, `DANGEROUS`, `DO NOT HUMP`, `RUSH`), **circular/oval inbound interchange stamps** in blue/teal/indigo ink, and authentic **pink paper stock** for perishable reefer (`RS`/`RP`) waybills. Defaults to Top / Below Heading `CAR INITIAL | CAR NUMBER` target boxes (or bottom clearance zone in classic mode).
  - **Empty Car Waybills**: Modeled after **Southern Pacific Form 151 (EMPTY CAR BILL)** on canary yellow stock with framed top `CAR INITIAL | CAR NUMBER` and `AAR CLASS | LENGTH / CAPY` target boxes and distinct **FOR HOME** and **FOR LOADING** routing sections.
  - **Bad Order Overlays**: Modeled after **Southern Pacific Form 156 (BAD ORDER CAR BILL)** on coral/salmon stock, featuring framed top `CAR INITIAL | CAR NUMBER` target boxes and authentic handwriting fonts (`Homemade Apple`, `Rock Salt`, `Permanent Marker`) matched consistently to individual car inspectors who sign each report.
  - **Sleeve Overlay Slips (`ops overlays`)**: 2.5" x 3.5" Diversion / Reconsignment, Hold Car Order, Off-Spot Notice, Stop-Off Privilege, and Clean-Out & Condition slips that slide in front of the primary waybill.
- **Prototypical Switch Lists**:
  - Modeled after **Southern Pacific Form 2603 (Conductor's Switch List)**.
  - Available as **Full-Sheet** and **Tall & Narrow Timetable Half-Sheet (4.25" x 11", 2 side-by-side per Letter page)** designed to slip directly inside an Employee Timetable or coat pocket.
  - Step-by-step sequential actions: Set Out, Pick Up, Hold, Off-Spot, and Runaround.
- **Prototypical Dispatching & Timetable Paperwork (TT&TO / TWC)**:
  - **Employee Timetable (ETT No. 154)**: Standard schedule matrix (Westward / Eastward columns, station mileposts, siding capacities in 40ft cars, station telegraph & facility codes, special operating rules), available in Letter full-sheet and 4.25" x 11" tall & narrow timetable half-sheets.
  - **Dispatcher's Train Sheet (SP Form 2611)**: Prototypical landscape master dispatching ledger for recording locomotive power, crew roster, initial terminal departure, caboose, tonnage, and station-by-station arrival/departure OS (Order of Station) logs.
  - **Blank Form 19 Train Order Pads**: Prototypical 8.5" x 5.5" operator pads (2 per Letter page, one center cut) with authentic telegraph shorthand headers, blank fill lines, and ruled longhand body for operators copying train orders in real time. Includes toggle for pre-colored yellow/onion-skin paper.
  - **Blank Clearance Card (Form A)**: Prototypical 4.25" x 5.5" operator clearance slips (4 per Letter page) authorizing trains to depart train-order stations.
  - **Track Warrant Control Form (GCOR Rule 14)**: Modern-era (post-1980s) radio dispatching form — *not* period-correct for the sample 1953 layout; use it for modern or DTC/TWC-era layouts with 17 standard operating checkboxes (proceed, work between, hold main track, clear main track, restricted speed, switch positions, and clear reports). Formatted as 8.5" x 5.5" half-sheet pads (2 per Letter page) or full-sheet forms with pre-colored yellow paper toggle.
- **Interchanges & Off-Layout Staging**:
  - Dedicated support for `interchange` and `staging` gateway tracks (see [STAGING_GUIDE.md](docs/STAGING_GUIDE.md)), plus specialized marine `car_float` barges (see [CAR_FLOATS.md](docs/CAR_FLOATS.md)).
  - Automatic gateway routing via `connecting_railroads` and `junction_name` on train switch lists.
- **Layout Topology & Track Schematic (`ops topology` / `/topology`)**:
  - Condensed profile SVG track chart computed from layout YAML with route statistics, Mermaid diagram export, and highlighted callouts for Active Staging Moles and Marine Car Float slips.
- **OpSIG Industry Database Integration**:
  - Built-in downloader, search tool, and automatic waybill generator for the 40,000+ industry [OpSIG Industry Database](https://www.opsig.org/resources/industryDB).
- **Local Web Application (`OpsTools`), TrainMaster Dashboard & Mobile Conductor**:
  - Interactive dashboard with a 1:1 **Virtual Baseball Card Sleeve Simulator** (stacking Prototypical Standard & Perishable Waybills, Empty Car Bill, Bad Order Slip, and Overlay Slip behind a toggleable clear sleeve label for alignment checks).
  - One-click print links for all documents.
  - **TrainMaster Master Operating Dashboard** (`/trainmaster` or `/tm`) for layout owners and session supervisors, monitoring live train progress, yard inventory, car float trim, and bad-order rip-track holds.
  - Touch-friendly **Mobile Conductor Mode** (`/conductor`) with large check targets, progress tracking, and vibration feedback for phones and tablets.
- **Authentic Typography**:
  - Prototypical typewriter text rendered using Google Fonts (`Special Elite`), with personalized handwriting fonts (`Homemade Apple`, `Rock Salt`, `Permanent Marker`) on bad order slips.

---

## Quick Start

### 1. Installation

Activate your Python virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

> 📦 **See [INSTALL.md](docs/INSTALL.md)** for global `pipx` / `uv` setup, Windows PowerShell activation, and direct GitHub installation without cloning.

### 2. Scaffold a New Layout

Initialize clean, commented starter templates in a new directory:

```bash
# Initialize a fresh blank slate in my_railroad/
ops init my_railroad

# Or initialize with rich pre-filled Southern Pacific sample data:
ops init --sample my_sample_railroad

# Include starter CSV spreadsheets (Excel / Numbers / Google Sheets):
ops init --sample --csv my_sample_railroad
```

This creates:
- `layout.yaml`: Stations, on-layout tracks (industries, team tracks, yards, passing sidings), spot capacities, and scheduled trains.
- `roster.yaml`: Freight cars, reporting marks, AAR types, lengths, colors, and notes.
- `traffic.yaml`: Loaded shipments, empty car distributions, and bad order defects.

You can then run all commands against that directory with `--layout-dir` (or `-L`), without needing to pass individual file paths!
Generated paperwork automatically saves into `<layout_dir>/output/`, completely keeping your source tree clean.

### Output Paths & Safe Directory Defaults (`--out-dir` / `-O`)

`opsTools` prevents output files from cluttering your source code tree:
- **Automatic Layout Output**: When targeting a layout directory (`-L my_railroad`), paperwork is automatically saved in `my_railroad/output/`.
- **Dedicated Output Directory (`--out-dir` / `-O`)**: Direct generated paperwork to any directory:
  ```bash
  ops switchlist -L my_railroad -O ~/Documents/Operations --all
  ops waybills -L my_railroad -O ~/Documents/Operations --separate-perishable
  ```
- **Layout Config (`output_dir`)**: Specify `output_dir: "output"` or a custom path directly in your `layout.yaml`.
- **Environment Variable**: Set `export OPSTOOLS_OUTPUT_DIR=~/Desktop/ops_output`.
- **Custom Filename (`--output` / `-o`)**: Provide a filename like `-o local501.html` (saved inside the active output directory) or an explicit path like `-o /tmp/test.html`.
- **Source Repository Safety**: If commands are run inside the opsTools source repository without a custom layout directory or output flag, output safely defaults to `~/.opstools/output/` rather than polluting git.

> 📖 **See [TUTORIAL.md](docs/TUTORIAL.md)** for the full reference guide on configuring **on-layout** and **off-layout** industries, **interchanges**, **off-layout staging**, and the **OpSIG Industry Database** — or start with **[SHELF_LAYOUT_TUTORIAL.md](docs/SHELF_LAYOUT_TUTORIAL.md)** for a focused **1' × 8' small shelf switching layout** walkthrough (and [CAR_FLOATS.md](docs/CAR_FLOATS.md) for marine car float operations).


---

## CLI Usage

### Generate Car Card Sleeve Backers (2.5" x 3.5")
```bash
ops cards backer --output output/sleeve_backers.html
```

### Generate Sleeve Adhesive Labels (Avery Presta 94200 / 5160, 1" x 2-5/8")
```bash
# Default: Top / Below Heading placement (add --label-position bottom for classic bottom style)
ops cards label --output output/sleeve_labels.html
```

### Generate Prototype Loaded Waybills
```bash
# Print all 2.5" x 3.5" baseball-sleeve waybills together (9 per sheet)
ops waybills --output output/prototype_waybills.html

# Separate into distinct print files for white paper vs physical pink paper (perishables):
ops waybills --separate-perishable --output output/prototype_waybills.html
# (Produces prototype_waybills_standard.html and prototype_waybills_perishable.html)

# Or generate a specific paper stock subset directly:
ops waybills --filter standard --output output/waybills_white.html
ops waybills --filter perishable --output output/waybills_pink.html

# Micro-Mark car card pocket size (2.0" x 3.0" single-move, 12 per sheet in 4x3 grid)
ops waybills --micromark --output output/micromark_waybills.html

# Micro-Mark 4-cycle foldover waybills (4.0" x 3.0" -> 2.0" x 3.0", 6 per sheet)
ops waybills --four-cycle --output output/micromark_4cycle_waybills.html

# Micro-Mark 4-cycle double-sided duplex waybills (2.0" x 3.0", 12 per sheet, Flip on Long Edge)
ops waybills --four-cycle --double-sided --output output/micromark_4cycle_duplex_waybills.html
```

### Generate Empty Car Bills (SP Form 151 Canary Stock)
```bash
# Baseball card sleeve size (2.5" x 3.5", 9 per sheet)
ops empty-bills --output output/empty_car_bills.html

# Micro-Mark car card pocket size (2.0" x 3.0", 12 per sheet)
ops empty-bills --micromark --output output/micromark_empty_car_bills.html
```

### Generate Bad Order Slips (SP Form 156 Coral Stock)
```bash
ops bad-orders --output output/bad_order_slips.html
```

### Generate Sleeve Overlay Slips (Diversion, Hold, Off-Spot, Stop-Off, Clean-Out)
```bash
ops overlays --output output/overlay_slips.html
```

### Generate Conductor Switch Lists
Full-sheet Form 2603 (individual train or multi-train crew packet):
```bash
# Specific scheduled train
ops switchlist --train "Local 501" --output output/switch_list.html

# All scheduled trains as a multi-page crew packet
ops switchlist --all --output output/switch_lists_all.html
```

Tall & narrow timetable half-sheet (4.25" x 11", 2 per Letter page to slip inside timetables):
```bash
# All trains batch-printed side-by-side
ops switchlist --all --half-sheet --output output/switch_lists_half.html
```

### Generate Yardmaster Classification Sheet (SP Form 2605)
Prototypical yard track inventory, capacities, and sequential car cut classification sheet:
```bash
ops yardlist --station "Guadalupe" --output output/yard_list.html
```

### Generate Marine Car Float Manifest (Form 3201)
Prototypical marine car float barge transfer slip with Port/Starboard track balancing and idler flatcar reach instructions:
```bash
# Specific scheduled marine transfer
ops float-manifest --transfer F-101 --output output/manifest_f101.html

# Multi-page packet for all scheduled marine transfers across the session
ops float-manifest --all --output output/car_float_packet.html
```

### Generate Active Staging Yardmaster Sheet (Form 2610)
Active staging yardmaster lineup sheet with head-end to caboose train blocking and session sleeve turnover checklist (paying homage to John Armstrong's classic 1978 concept of *"The Mole"*):
```bash
# Primary command
ops active-staging --output output/active_staging_sheet.html

# Short aliases: ops staging or ops mole-sheet
ops staging
```

For full details on prototypical staging design, why waybills never reference staging yards, and traditional multi-track vs. active staging, see [STAGING_GUIDE.md](docs/STAGING_GUIDE.md). Also see [CAR_FLOATS.md](docs/CAR_FLOATS.md) for marine barge transfer paperwork.

### Generate Layout Topology & Track Schematic
Generate a schematic track chart, route summary, or Mermaid diagram from your layout YAML:
```bash
# Interactive HTML schematic page
ops topology --output output/layout_topology.html

# Vector SVG or Mermaid diagram source
ops topology --format svg --output output/layout_topology.svg
ops topology --format mermaid --output output/layout_topology.mmd

# Short aliases: ops schematic, ops track-chart, ops map
ops schematic
```

### Prototypical Dispatching & Timetable Paperwork (TT&TO)

#### 1. Employee Timetable (ETT No. 154)
Generate standard Westward/Eastward schedule matrix with station mileposts, siding capacities, facilities, and special rules:
```bash
# Standard Letter full-sheet
ops timetable --output output/employee_timetable.html

# Tall & narrow half-sheet (4.25" x 11", 2 side-by-side per page to slip into timetable binders)
ops timetable --half-sheet --output output/employee_timetable_half.html

# Short alias: ops ett
ops ett
```

#### 2. Dispatcher's Train Sheet (SP Form 2611)
Master landscape dispatcher ledger for logging train crews, power, caboose, tonnage, and station-by-station arrival/departure OS records:
```bash
ops train-sheet --output output/dispatcher_train_sheet.html

# Short alias: ops dispatcher
ops dispatcher
```

#### 3. Blank Form 19 Train Order Pads
Prototypical 8.5" x 5.5" blank pads (2 per Letter page, one center cut) with telegraph shorthand headers and ruled lines for operators to copy train orders dictated by the dispatcher:
```bash
# Generate 2 sheets (4 pads)
ops train-orders --sheets 2 --output output/train_orders_form19.html

# Short alias: ops form19
ops form19
```

#### 4. Blank Clearance Cards (Form A)
Prototypical blank clearance slips (4 per Letter page) authorizing trains to depart train-order stations:
```bash
# Generate 1 sheet (4 cards)
ops clearance --sheets 1 --output output/clearance_form_a.html

# Short alias: ops form-a
ops form-a
```

#### 5. Track Warrant Forms (GCOR Rule 14, modern era)
Track Warrant Control (TWC) forms for modern-era layouts (the sample layout is 1953 TT&TO, where Form 19 / Form A apply instead) featuring 17 standard operating checkboxes, clear limits, and dispatcher authorization fields:
```bash
# Half-sheet pads (2 per Letter page, 8.5" x 5.5", standard for conductor clipboards)
ops track-warrant --sheets 2 --output output/track_warrants.html

# Roomy full-sheet format (1 per Letter page, 8.5" x 11")
ops track-warrant --full-sheet --sheets 1 --output output/track_warrants_full.html

# Short aliases: ops twc or ops warrant
ops twc
```

### Full Spreadsheet (CSV) Import & Export
Manage your entire layout, trains, roster, waybills, empty bills, and bad orders in Excel, Apple Numbers, or Google Sheets—either converting back to YAML or passing `.csv` files directly to commands like `--layout`, `--roster`, and `--traffic`:
```bash
# Export an existing workspace to 6 ready-to-edit CSV spreadsheets
ops export --layout-dir my_railroad --dir my_spreadsheets/

# Convert CSV spreadsheets into YAML files (sibling traffic sections merge cleanly)
ops import layout-csv my_spreadsheets/layout_tracks.csv --trains-csv my_spreadsheets/trains.csv --yaml-out my_layout.yaml
ops import trains-csv my_spreadsheets/trains.csv --yaml-out my_layout.yaml
ops import roster-csv my_spreadsheets/roster.csv --yaml-out my_roster.yaml
ops import waybills-csv my_spreadsheets/waybills.csv --yaml-out my_traffic.yaml
ops import empty-csv my_spreadsheets/empty_cars.csv --yaml-out my_traffic.yaml
ops import bad-orders-csv my_spreadsheets/bad_orders.csv --yaml-out my_traffic.yaml

# Or render cards, waybills, and switch lists directly from CSV files
ops cards backer --roster my_spreadsheets/roster.csv --output output/sleeve_backers.html
ops switchlist --layout my_spreadsheets/layout_tracks.csv --roster my_spreadsheets/roster.csv --traffic my_spreadsheets/waybills.csv --all
```

### Configuration Validator / Doctor (`ops validate`)
Check YAML/CSV files for syntax errors (including exact line numbers and tab warnings), invalid fields, missing cars, or mismatched station/track names with plain-English fix hints:
```bash
ops validate --layout-dir my_railroad
ops validate --layout-dir my_railroad --strict   # treat warnings as errors
ops validate --layout-dir my_railroad --json     # machine-readable report
```

### OpSIG Industry Database Integration
Download, search, and auto-generate waybills from the 40,000+ industry [OpSIG Industry Database](https://www.opsig.org/resources/industryDB):
```bash
# Download regional database (wst, mwc, sth, est, or all)
ops opsig fetch --region wst

# Search prototype shippers/receivers by commodity, state, railroad, and era
ops opsig search --commodity "Lumber" --direction S --max-year 1960

# Auto-pair your on-layout industries with OpSIG off-layout industries
ops opsig generate-waybills --count 9 --max-year 1960 --yaml-out output/opsig_traffic.yaml --output output/opsig_waybills.html

# Auto-generate a varied shipment deck for every car (e.g. 3 loaded + 1 Form 151 empty per car)
# automatically separated into 3 print jobs for physical colored paper stock:
# 1. White paper (standard freight waybills) -> output/varied_waybills.html
# 2. Pink paper (perishable reefer waybills) -> output/varied_perishable_waybills.html
# 3. Canary yellow paper (SP Form 151 empty car bills) -> output/varied_empty_bills.html
ops opsig generate-waybills --per-car 4 --max-year 1960 --yaml-out output/varied_decks.yaml --output output/varied_waybills.html --empty-output output/varied_empty_bills.html --perishable-output output/varied_perishable_waybills.html
```


---

## Local Web App, TrainMaster & Mobile Conductor

Launch the local web server:

```bash
# Launch with default sample data
ops serve --port 8000

# Launch pointing to your layout directory:
ops serve --layout-dir my_railroad/

# Or launch with individual custom file overrides:
ops serve --layout my_layout.yaml --roster my_roster.yaml --traffic my_traffic.yaml
```

Then open in your browser:
- **Web Dashboard (`OpsTools`)**: [http://localhost:8000](http://localhost:8000) — Roster summary, interactive 1:1 Virtual Baseball Card Sleeve alignment simulator, and print actions segregated into five workflow sections:
  1. **Baseball Card Sleeve System (2.5" x 3.5")** — Backers, Avery 94200 labels (default Top / Below Heading or classic Bottom), AAR loaded waybills (white/pink), Form 151 empty bills, Form 156 bad order slips, and Sleeve Overlay Slips.
  2. **Micro-Mark Pocket Waybills (2" x 3" Single-Move)** — Micro-Mark Single Cycle Waybills (12/sheet) and Form 151 empty bills (with top `CAR INITIAL` / `CAR NUMBER`).
  3. **Micro-Mark 4-Cycle Waybills (2" x 3" Pockets)** — Foldover (6/sheet) and Double-Sided Duplex (12/sheet) rotating waybills.
  4. **Scheduled Operations & Train Crew Documents** — Switch lists, yard lists, active staging sheets, car float manifests, Employee Timetable, Dispatcher's Train Sheet, and layout topology.
  5. **Blank Dispatching & Operator Forms (Pad Slips)** — Form 19 Train Orders, Clearance Card Form A, and Track Warrants.
- **Visual Layout & Traffic Editor**: [http://localhost:8000/editor](http://localhost:8000/editor) — Point-and-click forms and tables to add/edit stations, tracks/industries, scheduled trains, freight cars, loaded waybills, empty car bills, and bad orders, plus one-click OpSIG generation, Config Doctor validation, CSV import, and YAML/CSV download/save.
- **TrainMaster Master Dashboard**: [http://localhost:8000/trainmaster](http://localhost:8000/trainmaster) (or `/tm`) — Fleet-wide train switching completion, yard occupancy, car float trim, and bad order rip-track supervision.
- **Mobile Conductor View**: [http://localhost:8000/conductor](http://localhost:8000/conductor) — Touch-friendly digital clipboard for train crews operating along the layout with live progress tracking and station filters!
- **Layout Topology & Track Schematic**: [http://localhost:8000/topology](http://localhost:8000/topology) — Condensed profile SVG track chart, route statistics, and Mermaid code export (`/topology?format=svg`, `/topology?format=mermaid`).

---

## Physical Supplies & Sleeve Assembly

`opsTools` is designed around standard, easily sourced trading card and office supplies:

| Component | Recommended Supply | Dimensions / Specs | Notes |
| :--- | :--- | :--- | :--- |
| **Car Card Sleeves** | **Ultra-PRO** or **BCW** standard clear card sleeves | 2.5" x 3.5" (standard trading card size) | Soft "penny sleeves" or premium clear deck protector sleeves. |
| **Sleeve Labels** | **Avery Presta 94200** (or **Avery 5160 / 8160**) | 1" x 2-5/8" (30 per sheet, 3 x 10) | **Glossy Clear** labels (e.g., Avery 94200 Clear / 18660) are recommended for a seamless look on clear sleeves. Defaults to Top / Below Heading 2-row grid; bottom classic mode also supported. |
| **Card Backers** | 65 lb to 110 lb white cardstock | 8.5" x 11" (9 cards per sheet, 3 x 3) | Slipped permanently into the sleeve behind inserted waybills. |
| **Prototype Waybills (Sleeves)** | 20–24 lb bond paper or 65 lb cardstock | 8.5" x 11" (9 bills per sheet, 3 x 3) | Slipped into 2.5" x 3.5" sleeves in decks of 3–5 varied prototype shipments per car; bottom clear area leaves car marks visible. |
| **Micro-Mark Pocket Waybills (2" x 3")** | 20–24 lb bond paper or 65 lb cardstock | 8.5" x 11" (12 single-move bills per sheet, 4 x 3) | Sized for standard 2" x 3" Micro-Mark car card pockets (`--micromark`); also available for Form 151 empty bills (`ops empty-bills --micromark`). |
| **Micro-Mark 4-Cycle Waybills** | 65–80 lb cover cardstock (or 24 lb for foldover) | Foldover: 4.0" x 3.0" (6/sheet); Duplex: 2.0" x 3.0" (12/sheet) | Four-shipment rotating cards for 2" x 3" pockets: Foldover cuts & folds vertically (`--four-cycle`), or Duplex prints front & mirrored back (`--four-cycle --double-sided`). |
| **Empty Car Bills** | Canary / Yellow 20–24 lb paper or cardstock | 8.5" x 11" (SP Form 151) | Slipped into the sleeve when car moves empty under car service rules. |
| **Bad Order Slips** | Coral / Pink / Salmon paper or cardstock | 8.5" x 11" (SP Form 156) | Slipped into the sleeve when a car needs mechanical repairs. |
| **Employee Timetable** | 20–24 lb bond or cardstock | 8.5" x 11" (Full or 4.25" x 11" half-sheet) | Carried by train crews and operators for schedule authority and siding lengths. |
| **Dispatcher's Train Sheet** | 24–28 lb ledger or standard Letter (Landscape) | 8.5" x 11" (SP Form 2611) | Kept on the dispatcher desk to log station OS times, locomotive power, and crew rosters. |
| **Form 19 Train Orders** | Canary / Yellow lightweight onion-skin or 20 lb paper | 8.5" x 5.5" (2 per 8.5" x 11" sheet) | Blank pads for station operators to copy train orders dictated by dispatcher. |
| **Clearance Card Form A** | Buff / Manila or white 20–24 lb paper or cardstock | 4.25" x 5.5" (4 per 8.5" x 11" sheet) | Delivered with train orders to authorize departure from train-order stations. |
| **Track Warrant Pads** | Canary / Yellow 20–24 lb paper or cardstock | 8.5" x 5.5" (2 per 8.5" x 11" sheet) or Full 8.5" x 11" | GCOR Rule 14 Track Warrant Control (TWC) forms for radio dispatching. |

---

## Printing Tips

1. Open any generated HTML file in **Google Chrome**, **Safari**, or **Firefox**.
2. Press **Cmd + P** (macOS) or **Ctrl + P** (Windows).
3. In print settings:
   - Paper size: **Letter (8.5" x 11")**
   - Margins: **None** or **Default** (CSS provides exact inch margins)
   - Scale: **100% / Actual Size** (do not select "Fit to printable area" to avoid scaling Avery label grids)
   - Options: **Enable "Background graphics"** (to print colored bands, manila tints, and badges)
4. **Sleeve Labels on Avery Sheets**:
   - Die-cut borders are hidden by default when printing so no outlines print on pre-cut Avery stock.
   - To test-print alignment on plain paper first, check the **"Print with Alignment Outlines"** box in the toolbar before printing.
5. **Printing on Physical Pre-Colored Paper (Monochrome / Color Ink Saver)**:
   - When feeding physical canary yellow paper (for empty bills), coral/salmon paper (for bad orders), or pink paper (for perishable waybills) into your printer:
   - Check the **"Pre-colored Paper (Plain Background)"** box in the top toolbar. This suppresses HTML background color fills so your printer only prints crisp black typewriter typography and lines without wasting color ink or toner.
   - On waybills, use the top toolbar filter buttons (`All`, `White Paper`, `Pink Paper`) or `--separate-perishable` to route standard vs perishable loads to separate paper trays.
6. **Borderless dispatching forms** (Form 19, Form A, Track Warrant, timetable and switch-list half-sheets) print edge-to-edge with `@page` margin 0, so only the center dashed line(s) need cutting (1 cut for 2-up sheets, 2 for Form A). Choose a "no margins" / borderless paper size in your print dialog if your printer supports it; otherwise text may clip within the printer's unprintable edge (~0.25").
7. **Double-Sided Micro-Mark 4-Cycle Waybills (`/print/waybills-4cycle-duplex` / `--double-sided`)**: Print two-sided with **Binding / Flip on Long Edge** (portrait) enabled and **100% / Actual Size** scaling. Cycles 1–2 print on front pages and Cycles 3–4 are pre-mirrored horizontally on back pages so each 2.0" x 3.0" card registers front-to-back when cut.
8. Cut along the dashed hairline borders for backers, waybills, and slips. Cards slip directly into standard 2.5" x 3.5" baseball card collector sleeves or 2.0" x 3.0" Micro-Mark car card pockets!

---

## Roadmap & Next Steps

See [**`TODO.md`**](TODO.md) for planned future capabilities, including:
- **Operating Session Turnover & State Tracking (`ops session`)**: Advancing active waybills in varied decks, persistent car location tracking, layout inventory audits, and bad-order hold management.
- **Digital Integrations**: Micro-QR codes on Avery sleeve labels for instant phone scanning at the layout, direct headless PDF generation (`--pdf`), and two-way JMRI OperationsPro sync.

---

## Running Tests

```bash
source .venv/bin/activate
pytest -v
```
