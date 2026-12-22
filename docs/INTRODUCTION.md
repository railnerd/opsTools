> **Navigation:** [Home](../README.md) &bull; [Installation](INSTALL.md) &bull; [Small Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md) &bull; [Car Cards & Printing](CAR_CARDS_AND_PRINTING.md)

# Introduction to opsTools

**opsTools** is a local desktop and browser-based toolkit that helps model railroaders **create printable paperwork and PDF packets for operating sessions**.

Instead of hand-writing dozens of car cards, switch lists, or dispatcher forms before every session, you describe your railroad once in plain-text YAML files (or in the built-in visual editor), and opsTools generates prototype-inspired paperwork ready to print at home or export as a single PDF packet.

Everything lives locally on your machine—by default in **`~/Documents/opsTools/<layout>/`** on macOS, Windows, and Linux—so there is no cloud account or internet connection required during your operating session.

---

## What Paperwork Does opsTools Create?

opsTools organizes session paperwork into focused views in the web app (`ops serve`):

| Web View | Route | What It Produces |
| :--- | :--- | :--- |
| **Waybills** | `/waybills` | 4-cycle duplex waybills, Micro-Mark (2" × 3") and Gaming Card Sized (2.5" × 3.5") waybills, SP Form 151 Empty Car Bills, Car Cards, and Duplex Calibration sheets |
| **Switch Lists** | `/switchlists` | Conductor's Switch Lists (Form 2603, half-sheet & full-sheet), Yardmaster's Classification Sheet (Form 2605), Car Inventory & Capacity Audit (Form 2608), Agent's Pairs List (Form 2612), Active Staging ("The Mole", Form 2610), and Marine Car Float Manifest (Form 3201) |
| **Dispatch** | `/dispatch` | Employee Timetables (ETT No. 154), Dispatcher's Train Sheet (Form 2611), Form 19 Train Orders, Clearance Card Form A, and Track Warrants (GCOR Rule 14) |
| **Topology** | `/topology` | Interactive SVG schematic of your railroad's towns, industries, yards, staging, and train routes |
| **Sleeve Simulator** | `/simulator` | 1:1 alignment & overlay reference preview for 2.5" × 3.5" Gaming Card Sized sleeves |

Need everything bundled for a session? Click **Export Paperwork** in the web app (or run `ops packet`) to export a dated folder of ready-to-print **PDF files** in `~/Documents/opsTools/<Layout>_Paperwork_<date>/`.

> **Prototype-Inspired Waybill Practices:** opsTools incorporates prototype-inspired practices such as Tony Thompson's car-card and waybill approach on [*Modeling the SP*](https://modelingthesp.blogspot.com/). For example, empty tank cars (`TM`, `TA`, `TP`) travel on regular Freight Waybills marked `DANGEROUS EMPTY` rather than SP Form 151 Empty Car Bills, matching prototype safety and billing rules.

---

## How Your Layout Is Stored (The 4 Workspace Files)

Each layout workspace is a folder containing four straightforward YAML files:

1. **`layout.yaml`** — Your railroad's physical map: stations/towns, industries, car spots, yard tracks, staging/interchange, and mileage.
2. **`trains.yaml`** — The trains that run on your railroad: locals, turns, through freights, passenger trains, and their schedules/work orders.
3. **`roster.yaml`** — Your freight car fleet: reporting marks, car numbers, AAR car types, and home-road info.
4. **`traffic.yaml`** — Shipments and car movements: commodities, origins, destinations, and 4-cycle routing.

You can edit these files directly in any text editor or use the built-in **Visual Layout & Traffic Editor** (`/editor`).

---

## The 4-Step Workflow

1. **Create or Pick a Layout** — Open the web app (`ops serve`) and choose a starter template, an included example (such as Alameda Switching or Southern Pacific Coast Division), or import CSV spreadsheets / pull off-layout industries from the OpSIG database.
2. **Refine Towns, Trains & Traffic** — Adjust industries, trains, car roster, and shipments in the **Editor** (`/editor`), or generate off-layout/local/bridge traffic with the CLI traffic tools.
3. **Preview & Print Paperwork** — Open **Waybills** (`/waybills`), **Switch Lists** (`/switchlists`), or **Dispatch** (`/dispatch`) to print directly from your browser.
4. **Export a Session Packet** — Use **Export Paperwork** (or `ops packet`) to save a ready-to-print PDF packet for your crew.

---

## Where to Go Next

| Goal | Guide |
| :--- | :--- |
| Install `ops` on macOS, Windows, or Linux | **[Installation Guide](INSTALL.md)** |
| Build a complete working layout in 15 minutes | **[Small Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md)** |
| Understand the 4 YAML files and traffic generation | **[Workspace Files & Traffic Guide](TUTORIAL.md)** |
| Choose card sizes, calibrate duplex printing, and print waybills | **[Car Cards & Printing Guide](CAR_CARDS_AND_PRINTING.md)** |
| Import off-layout traffic from the OPSIG Industries Database | **[OPSIG Industries Database](OPSIG_DATABASE.md)** |
