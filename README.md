# opsTools

**Model Railroad Operations Tools** for generating **Gaming Card Sized Waybills (2.5" × 3.5")** ([Tony Thompson](https://modelingthesp.blogspot.com/) style), **Micro-Mark Car Card Pocket Waybills (2" × 3")**, **Conductor Switch Lists**, and **Dispatching Paperwork** — right from your browser or terminal.

---

## What opsTools Does

Whether you run a 1' × 8' shelf switching lead or a basement-filling division with car floats, staging yards, and timetable & train order (TT&TO) dispatching, **opsTools** turns a simple description of your layout, freight cars, and industries into ready-to-print prototype paperwork and PDF packets:

- **Car Cards & Waybills**: Standard **2.5" × 3.5" gaming card sized waybills** & sleeves (Tony Thompson style) and **2" × 3" Micro-Mark pockets** (single-cycle, 4-cycle foldover, and 4-cycle double-sided duplex), complete with multi-railroad accounting codes, Gross/Tare/Net weights, rubber stamps, and blue/teal interchange stamps.
- **Special Forms & Slips**: Empty Car Bills (SP Form 151), Bad Order Car Bills (Form 156), Sleeve Overlay Slips (Diversion, Hold, Off-Spot, Stop-Off, Clean-Out, Temporary Waybill), Track Scale Weigh Slips (Form 158), Caboose Pool Cards (Form C-14), and MOW / multi-car cut / multi-compartment tank billing.
- **Operations & Audits**: Conductor Switch Lists (Form 2603, full-sheet or 4.25" × 11" timetable half-sheet), Yardmaster Classification (Form 2605), Layout Car Inventory & Capacity Audit (Form 2608), Agent's Pairs List (Form 2612), Active Staging Lineup ("The Mole", Form 2610), Marine Car Float Manifest (Form 3201), and SVG/HTML Track Schematics.
- **Dispatching & Timetables**: Employee Timetable (ETT No. 154), Dispatcher's Train Sheet (Form 2611), blank Form 19 Train Order pads, Clearance Card Form A, and modern GCOR Rule 14 Track Warrants.

---

## How It Works: Four Files Drive Everything

Every web screen, switch list, waybill card, and PDF packet in **opsTools** is generated from **four single-source-of-truth files** in your layout folder (and you can swap in CSV spreadsheets for any of them):

```text
  layout.yaml  (Stations, Tracks, Industries) ──┐                        ┌──▶ Car Cards & Waybills (2.5"x3.5" & Micro-Mark 2"x3")
  trains.yaml  (Scheduled Trains & Crews)     ──┼──▶ [ opsTools Engine ] ┼──▶ Switch Lists, Audits & Timetables (HTML / --pdf)
  roster.yaml  (Cars, AAR Types, Spots)       ──┤                        └──▶ Web Screens (Layouts, Editor, Waybills, Switch Lists, Dispatch, Topology)
  traffic.yaml (Waybills, Empties, BOs)       ──┘
```

| File | Role | What It Contains | What It Drives |
| :--- | :--- | :--- | :--- |
| **`layout.yaml`** | *The Railroad* | Railroad name, era/date, stations, tracks & industries (capacities, AAR types, staging/car floats) | Topology diagrams, Yard/Staging/Float sheets, Inventory Audits, and physical track capacities |
| **`trains.yaml`** | *The Operating Lineup* | Scheduled trains, numbers, engines, cabooses, crews, directions, times, and station routes *(legacy inline `trains:` in `layout.yaml` is also supported)* | Employee Timetables, Dispatcher Train Sheets, and Switch List routing |
| **`roster.yaml`** | *The Rolling Stock* | Freight cars and cabooses (reporting marks, numbers, AAR types, lengths, home roads, and current spotted locations) | Avery 94200 Sleeve Labels, Caboose Cards, Inventory Audits, and car matching on switch lists |
| **`traffic.yaml`** | *The Shipments* | Loaded freight waybills (shipper, consignee, commodity, route, weights, stamps), SP Form 151 Empty Car Bills, Form 156 Bad Orders, and Overlay Slips | Gaming Card & Micro-Mark Waybills, Special Slips, Agent's Pairs List, and every pickup/setout move on Switch Lists |

**The 3-step workflow (without hand-editing traffic):**
1. Define your **`layout.yaml`**, **`trains.yaml`**, and **`roster.yaml`** (via `/editor`, CSV spreadsheets, or YAML).
2. **Auto-generate `traffic.yaml`** from the 40,000+ OpSIG database + local & bridge traffic:
   - **In the browser (`/editor`)**: Click **Auto-Generate from OpSIG**, download any OpSIG region (`WST`, `MWC`, `STH`, `EST`, or `All`), pick your off-layout / local / bridge counts (in *Varied Deck per Car* mode you can also cap the total with **Max Waybills to Add**), and click **Generate Traffic**.
   - **In the terminal**:
     ```bash
     ops opsig fetch --region all
     ops traffic build -L my_railroad --per-car 4 --local 4 --bridge 4 --max-year 1960 -o my_railroad/traffic.yaml
     ```
3. Verify anytime with `ops validate -L my_railroad` and print or run your session!

---

## 5-Minute Quick Start (Web App)

> First time installing? See **[docs/INSTALL.md](docs/INSTALL.md)** for `pipx` / `uv` / `venv` setup on macOS, Windows, and Linux.

1. **Create a sample railroad workspace:**
   ```bash
   ops init --sample my_railroad
   ```
2. **Launch the local web server:**
   ```bash
   ops serve -L my_railroad
   ```
3. **Open [http://localhost:8000](http://localhost:8000)** in your browser:
   - The home page lists your layouts: pick one to **Edit**, open **Waybills** or **Switch Lists**, or **Export ZIP**, or start a new one. On the **Waybills** page (`/waybills`), use the top **View Filter Bar** to focus on *Gaming Card Sized Waybills* or *Micro-Mark*.
   - Preview card alignment anytime in the dedicated **Sleeve Simulator** (`/simulator`).
   - Click any **Print** button — your preferences (Label Position, Pre-colored Paper, Rubber Stamps, Duplex Back X/Y offsets) are saved automatically in your browser.

---

## Choose Your Guide

| Guide | Best For |
| :--- | :--- |
| **[Introduction to opsTools](docs/INTRODUCTION.md)** | What opsTools does and how it turns your layout into session paperwork |
| **[Installation Guide](docs/INSTALL.md)** | First-time setup: global `pipx` / `uv`, Windows PowerShell, and macOS/Linux |
| **[Small Shelf Layout Tutorial](docs/SHELF_LAYOUT_TUTORIAL.md)** | New users with a 1' × 8' switching lead (step-by-step from blank folder to Session #1) |
| **[Car Cards, Supplies & Printing](docs/CAR_CARDS_AND_PRINTING.md)** | Choosing Gaming Card Sized Waybills vs. Micro-Mark pockets, shopping list, trimming, and duplex calibration |
| **[Full Operations Tutorial](docs/TUTORIAL.md)** | Core setup: YAML/CSV files, industries, traffic, roster, paperwork, and varied waybill decks |
| **[OpSIG Industry Database](docs/OPSIG_DATABASE.md)** | Downloading 40,000+ real industries and generating traffic from them |
| **[Timetable & Train Orders](docs/TIMETABLE_AND_TRAIN_ORDERS.md)** | TT&TO paperwork: ETT, dispatcher train sheet, Form 19, Form A, track warrants |
| **[Staging Yards & Active Staging](docs/STAGING_GUIDE.md)** | Designing staging yards, why waybills omit staging, and running "The Mole" (Form 2610) |
| **[Marine Car Float Operations](docs/CAR_FLOATS.md)** | Port/Starboard tonnage balancing, idler reach flatcars, and barge manifests (Form 3201) |
| **[CLI Command Reference](docs/CLI_REFERENCE.md)** | Every `ops` terminal command, flag, CSV import/export, and output directory option |
| **[Roadmap & TODO](TODO.md)** | Upcoming features (4-cycle destination shapes, one-way JMRI OperationsPro import) |

---

## Browser Tools (`ops serve`)

When the local server is running, you have seven interactive web views (all automatically adapting to your browser's light or dark theme):

- **Layouts (`/` — click OpsTools in the top nav)**: Home page. Cards for every layout in `~/Documents/opsTools/` (with station/train/car counts), built-in examples, **+ New Layout**, and *Open a layout folder elsewhere*. Each card has **Edit**, **Waybills**, **Switch Lists**, and **Export ZIP** (downloads the layout's YAML files).
- **Waybills (`/waybills`, alias `/print`)**: Gaming Card Sized & Micro-Mark waybills, sleeve labels, bad orders, overlays, rolling stock roster snapshot, and **Export Paperwork** (one-click PDF packet in a dated `<Layout>_Paperwork_<date>` folder).
- **Switch Lists (`/switchlists`)**: Conductor's Switch Lists (Form 2603), Yardmaster's Classification Sheet (Form 2605), Car Inventory Audit (Form 2608), Agent's Pairs List (Form 2612), Active Staging (Form 2610), and Car Float Manifest (Form 3201).
- **Dispatch (`/dispatch`)**: Employee Timetable (ETT No. 154), Dispatcher's Train Sheet (Form 2611), Form 19 Train Order pads, Clearance Card Form A, and Track Warrants (GCOR Rule 14).
- **Editor (`/editor`)**: Edit stations, tracks, trains, cars, and waybills in your browser, import CSVs, run the **Config Doctor** (with one-click **Auto-Fix** and **Edit →** jump links; CLI: `ops validate --fix`), or download OpSIG regions without touching YAML by hand.
- **Card Sleeve Simulator (`/simulator`)**: Dedicated 1:1 alignment & overlay reference page for 2.5" × 3.5" gaming card sleeves.
- **Layout Topology (`/topology`)**: Auto-generated schematic track chart (`?format=svg` also supported).

---

## Running Tests

```bash
source .venv/bin/activate
pytest -v
```
