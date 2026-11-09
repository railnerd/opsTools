# opsTools 🚂

**Model Railroad Operations Tools** featuring **Tony Thompson "Baseball Card" Sleeves (2.5" x 3.5")**, Prototypical Waybills, and Conductor Switch Lists.

---

## Overview

`opsTools` is an operations toolkit designed for model railroaders. Inspired by Tony Thompson's operational system (popularized on his blog *Modeling the SP* and articles in *Model Railroader* / *Railroad Model Craftsman*), this system uses standard **2.5" x 3.5" clear baseball-card collector sleeves** (such as Ultra-PRO) as car cards.

### Core Features

- **Baseball Card Sleeves (2.5" x 3.5")**:
  - **Sleeve Backers**: Full 2.5" x 3.5" cardstock backer cards containing car specifications with a high-contrast car ID block in the lower 0.75" band.
  - **Bottom Adhesive Labels**: 2.5" x 0.75" adhesive strips designed for direct application to sleeve exteriors.
  - **Precision 3x3 Grid (Letter Sheet)**: Formatted for 8.5" x 11" paper (9 cards per sheet) with hairline cut guidelines.
- **Prototypical Paperwork**:
  - **Loaded Freight Waybill**: High-legibility AAR standard format with multi-railroad vintage typography, AAR accounting road codes (`730 — SOUTHERN PACIFIC`, `022 — SANTA FE RAILWAY`, `802 — UNION PACIFIC R.R.`, `840 — WESTERN PACIFIC R.R.`, `620 — PENNSYLVANIA R.R.`, `540 — NEW YORK CENTRAL`, `195 — BURLINGTON ROUTE`, `310 — GREAT NORTHERN RY.`), and authentic **pink paper stock** for perishable reefer (`RS`/`RP`) waybills.
  - **Empty Car Waybills**: Traditional yellow/manila stock empty car slip bills and home route routing under Car Service Rules.
  - **Bad Order Overlays**: Red/salmon slip overlays inserted in front of car paperwork to signal repairs needed at rip tracks.
- **Prototypical Switch Lists**:
  - Modeled after **Southern Pacific Form 2603 (Conductor's Switch List)**.
  - Available as **Full-Sheet** and **Tall & Narrow Timetable Half-Sheet (4.25" x 11", 2 side-by-side per Letter page)** designed to slip directly inside an Employee Timetable or coat pocket.
  - Step-by-step sequential actions: Set Out, Pick Up, Hold, Off-Spot, and Runaround.
- **Interchanges & Off-Layout Staging**:
  - Dedicated support for `interchange` and `staging` gateway tracks (plus specialized marine `car_float` barges—see [CAR_FLOATS.md](CAR_FLOATS.md)).
  - Automatic gateway routing via `connecting_railroads` and `junction_name` on train switch lists.
- **OpSIG Industry Database Integration**:
  - Built-in downloader, search tool, and automatic waybill generator for the 40,000+ industry [OpSIG Industry Database](https://www.opsig.org/resources/industryDB).
- **Local Web Application & Mobile Conductor Screen**:
  - Interactive dashboard with Virtual Baseball Card Sleeve Preview.
  - One-click print links for all documents.
  - Touch-friendly **Mobile Conductor Mode** (`/conductor`) with large check targets, progress tracking, and vibration feedback for phones and tablets.

---

## Quick Start

### 1. Installation

Activate your Python virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2. Scaffold a New Layout

Initialize sample configuration files in your current directory:

```bash
ops init
```

This creates:
- `sample_roster.yaml` & `sample_roster.csv`: Freight cars, reporting marks, AAR types, lengths, colors, and notes (in both YAML and spreadsheet CSV formats).
- `sample_layout.yaml`: Stations, tracks (industry spurs, team tracks, yard tracks, interchanges, and staging), and spot capacities.
- `sample_traffic.yaml`: Loaded shipments, empty car distributions, and bad order defects.

> 📖 **See [TUTORIAL.md](TUTORIAL.md)** for a complete step-by-step guide on configuring **on-layout** and **off-layout** industries, **interchanges**, **off-layout staging**, and the **OpSIG Industry Database** (and [CAR_FLOATS.md](CAR_FLOATS.md) for marine car float operations).


---

## CLI Usage

### Generate Car Card Sleeve Backers (2.5" x 3.5")
```bash
ops cards backer --output output/sleeve_backers.html
```

### Generate Sleeve Bottom Adhesive Labels
```bash
ops cards label --output output/sleeve_labels.html
```

### Generate Prototype Loaded Waybills
```bash
ops waybills --output output/prototype_waybills.html
```

### Generate Empty Car Waybills (Yellow / Manila Stock)
```bash
ops empty-bills --output output/empty_car_waybills.html
```

### Generate Bad Order Slips (Red / Salmon Overlay)
```bash
ops bad-orders --output output/bad_order_slips.html
```

### Generate Conductor Switch Lists
Full-sheet Form 2603:
```bash
ops switchlist --train "SP Local 502" --output output/switch_list.html
```

Half-sheet (5.5" x 8.5" two per Letter page for clipboards):
```bash
ops switchlist --train "SP Local 502" --half-sheet --output output/switch_list_half.html
```

### CSV / Spreadsheet Import
Import rolling stock rosters or waybills from Excel, Apple Numbers, Google Sheets, or JMRI `.csv` files (or pass `.csv` files directly to `--roster` / `--traffic`):
```bash
# Convert a CSV roster or waybills spreadsheet to YAML
ops import roster-csv opstools/data/sample_roster.csv --yaml-out my_roster.yaml
ops import waybills-csv my_waybills.csv --yaml-out my_traffic.yaml

# Or render cards and waybills directly from CSV files
ops cards backer --roster opstools/data/sample_roster.csv --output output/sleeve_backers.html
ops waybills --traffic my_waybills.csv --output output/prototype_waybills.html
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
```


---

## Local Web App & Mobile Conductor

Launch the local web server:

```bash
ops serve --port 8000
```

Then open in your browser:
- **Web Dashboard**: [http://localhost:8000](http://localhost:8000)
- **Mobile Conductor View**: [http://localhost:8000/conductor](http://localhost:8000/conductor)
  - Open on your iPhone, Android, or iPad at the layout for touch-friendly operations with live progress tracking and station filters!

---

## Printing Tips

1. Open any generated HTML file in **Google Chrome**, **Safari**, or **Firefox**.
2. Press **Cmd + P** (macOS) or **Ctrl + P** (Windows).
3. In print settings:
   - Paper size: **Letter (8.5" x 11")**
   - Margins: **None** or **Default** (CSS provides exact inch margins)
   - Options: **Enable "Background graphics"** (to print colored bands, manila tints, and badges)
4. Cut along the dashed hairline borders. Cards slip directly into standard Ultra-PRO 2.5" x 3.5" baseball card collector sleeves!

---

## Running Tests

```bash
source .venv/bin/activate
pytest -v
```
