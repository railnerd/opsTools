> **Navigation:** [Home](../README.md) &bull; [Installation](INSTALL.md) &bull; [Browser Walkthrough](FIRST_LAYOUT_WALKTHROUGH.md) &bull; [Small Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md) &bull; [Car Cards & Printing](CAR_CARDS_AND_PRINTING.md)

# Introduction to opsTools

**opsTools** is a local desktop and browser-based toolkit that helps model railroaders **create printable paperwork and PDF packets for operating sessions** — from a 1' × 8' shelf switching lead to a basement-filling division with car floats, staging yards, and timetable & train order (TT&TO) dispatching.

Instead of hand-writing dozens of car cards, switch lists, or dispatcher forms before every session, you describe your railroad once in plain-text YAML files (or in the built-in visual editor), and opsTools generates prototype-inspired paperwork ready to print at home or export as PDFs.

Everything lives locally on your machine—by default in **`~/Documents/opsTools/<layout>/`** on macOS, Windows, and Linux—so no cloud account or internet connection is required during your operating session.

---

## Browser Tools & Paperwork (`ops serve`)

opsTools organizes your workspace and session paperwork into eight focused views in the web app (all automatically adapting to your browser's light or dark theme):

| Web View | Route | What It Does / Produces |
| :--- | :--- | :--- |
| **OpsTools (Layouts)** | `/` | Home page. Cards for every layout in `~/Documents/opsTools/` (with station/train/car/waybill counts and **Editor**, **Waybills**, **Switch Lists**, **Export ZIP**, and **Delete** buttons), **+ New Layout**, **Open Folder…** for layouts stored elsewhere, and **Create a New Layout** templates (Blank, Minimal Starter, Alameda Switching Lead, Southern Pacific Full Sample) |
| **Editor** | `/editor` | Edit stations, tracks, trains, cars, and waybills in your browser, import CSVs, run the **Config Doctor** (with one-click **Auto-Fix** and **Edit →** jump links; CLI: `ops validate --fix`), or download OpSIG regions and auto-generate traffic |
| **Waybills** | `/waybills` *(alias `/print`)* | 2.5" × 3.5" Gaming Card Sized & 2" × 3" Micro-Mark waybills (single-move, 4-cycle foldover, 4-cycle duplex with optional ■ East / ▲ West direction shapes), Avery 94200/5160 sleeve labels, SP Form 151 Empty Car Bills, Form 156 Bad Orders, Overlay Slips, Track Scale Weigh Slips, Caboose Cards, MOW waybills, and Duplex Calibration sheets |
| **Switch Lists** | `/switchlists` | Conductor's Switch Lists (Form 2603, half-sheet & full-sheet), Yardmaster's Classification Sheet (Form 2605), Car Inventory & Capacity Audit (Form 2608), Agent's Pairs List (Form 2612), Active Staging ("The Mole", Form 2610), and Marine Car Float Manifest (Form 3201) |
| **Dispatch** | `/dispatch` | Employee Timetables (ETT No. 154), Dispatcher's Train Sheet (Form 2611), Form 19 Train Orders, Clearance Card Form A, and Track Warrants (GCOR Rule 14) |
| **Topology** | `/topology` | Interactive SVG schematic of your railroad's towns, industries, yards, staging, and train routes (`?format=svg` also supported) |
| **Sleeve Simulator** | `/simulator` | 1:1 alignment & overlay reference preview for 2.5" × 3.5" Gaming Card Sized sleeves |
| **Quick Guide (? Help)** | `/help` | In-app 4-step workflow overview, Car Cards vs. Switch Lists guide, printing/duplex tips, and AAR Mechanical Car Type code reference |

Need everything bundled for a session? Click **Export Paperwork** in the web app (or run `ops packet`) to export a dated folder of ready-to-print **PDF files** in `~/Documents/opsTools/<Layout>_Paperwork_<date>/`.

> **Prototype-Inspired Waybill Practices:** opsTools incorporates prototype-inspired practices such as Tony Thompson's car-card and waybill approach on [*Modeling the SP*](https://modelingthesp.blogspot.com/). For example, empty tank cars (`TM`, `TA`, `TP`) travel on regular Freight Waybills marked `DANGEROUS EMPTY` rather than SP Form 151 Empty Car Bills, matching prototype safety and billing rules.

---

## How Your Layout Is Stored (The 4 Workspace Files)

Every web view, switch list, waybill card, and PDF packet is generated from **four single-source-of-truth YAML files** in your layout folder (and you can swap in CSV spreadsheets for any of them):

```text
  layout.yaml  (Stations, Tracks, Industries) ──┐                        ┌──▶ Car Cards & Waybills (2.5"x3.5" & Micro-Mark 2"x3")
  trains.yaml  (Scheduled Trains & Crews)     ──┼──▶ [ opsTools Engine ] ┼──▶ Switch Lists, Audits & Timetables (HTML / --pdf)
  roster.yaml  (Cars, AAR Types, Spots)       ──┤                        └──▶ Web Views (Layouts, Editor, Waybills, Switch Lists, Dispatch, Topology)
  traffic.yaml (Waybills, Empties, BOs)       ──┘
```

| File | Role | What It Contains |
| :--- | :--- | :--- |
| **`layout.yaml`** | *The Railroad* | Railroad name, era/date, stations, tracks & industries (capacities, AAR types, staging/car floats) |
| **`trains.yaml`** | *The Operating Lineup* | Scheduled trains, numbers, engines, cabooses, crews, directions, times, and station routes *(legacy inline `trains:` in `layout.yaml` is also supported)* |
| **`roster.yaml`** | *The Rolling Stock* | Freight cars and cabooses (reporting marks, numbers, AAR types, lengths, home roads, and current spotted locations) |
| **`traffic.yaml`** | *The Shipments* | Loaded freight waybills, SP Form 151 Empty Car Bills, Form 156 Bad Orders, and Overlay Slips |

---

## The 4-Step Workflow

1. **Create or Pick a Layout** — Open the web app (`ops serve`) and click **Create a copy** on a template (Blank Layout, Minimal Starter, Alameda Switching Lead, or Southern Pacific Full Sample), or import CSV spreadsheets / pull off-layout industries from the OpSIG database.
2. **Refine Towns, Trains & Traffic** — Adjust industries, trains, car roster, and shipments in **Editor** (`/editor`), or auto-generate off-layout, local, and bridge traffic (with an optional **Max Waybills to Add** cap in *Varied Deck per Car* mode).
3. **Preview & Print Paperwork** — Open **Waybills** (`/waybills`), **Switch Lists** (`/switchlists`), or **Dispatch** (`/dispatch`) to print directly from your browser.
4. **Export a Session Packet** — Use **Export Paperwork** (or `ops packet`) to save a ready-to-print folder of PDFs for your crew.

---

## Where to Go Next

| Goal | Guide |
| :--- | :--- |
| Install `ops` on macOS, Windows, or Linux | **[Installation Guide](INSTALL.md)** |
| Build your first layout in the browser and print waybills (no YAML) | **[Browser Walkthrough](FIRST_LAYOUT_WALKTHROUGH.md)** |
| Build a complete working layout from the command line in 15 minutes | **[Small Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md)** |
| Author the 4 YAML files and waybill decks by hand | **[Full Operations Tutorial](TUTORIAL.md)** |
| Choose card sizes, calibrate duplex printing, and print waybills | **[Car Cards & Printing Guide](CAR_CARDS_AND_PRINTING.md)** |
| Import off-layout traffic from the OpSIG Industry Database | **[OpSIG Industry Database](OPSIG_DATABASE.md)** |
| Browse every CLI command and flag | **[CLI Command Reference](CLI_REFERENCE.md)** |
