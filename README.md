# opsTools

**Model Railroad Operations Tools** for generating **Gaming Card Sized Waybills (2.5" × 3.5")** (Tony Thompson style), **Micro-Mark Car Card Pocket Waybills (2" × 3")**, **Conductor Switch Lists**, and **Dispatching Paperwork** — right from your browser or terminal.

---

## What opsTools Does

Whether you run a 1' × 8' shelf switching lead or a basement-filling division with car floats, staging yards, and timetable & train order (TT&TO) dispatching, **opsTools** turns a simple description of your layout, freight cars, and industries into ready-to-print prototype paperwork and mobile crew screens:

- **Car Cards & Waybills**: Standard **2.5" × 3.5" gaming card sized waybills** & sleeves (Tony Thompson style) and **2" × 3" Micro-Mark pockets** (single-cycle, 4-cycle foldover, and 4-cycle double-sided duplex), complete with multi-railroad accounting codes, Gross/Tare/Net weights, rubber stamps, and blue/teal interchange stamps.
- **Special Forms & Slips**: Empty Car Bills (SP Form 151), Bad Order Car Bills (Form 156), Sleeve Overlay Slips (Diversion, Hold, Off-Spot, Stop-Off, Clean-Out, Temporary Waybill), Track Scale Weigh Slips (Form 158), Caboose Pool Cards (Form C-14), and MOW / multi-car cut / multi-compartment tank billing.
- **Operations & Audits**: Conductor Switch Lists (Form 2603, full-sheet or 4.25" × 11" timetable half-sheet), Yardmaster Classification (Form 2605), Layout Car Inventory & Capacity Audit (Form 2608), Agent's Pairs List (Form 2612), Active Staging Lineup ("The Mole", Form 2610), Marine Car Float Manifest (Form 3201), and SVG/HTML Track Schematics.
- **Dispatching & Timetables**: Employee Timetable (ETT No. 154), Dispatcher's Train Sheet (Form 2611), blank Form 19 Train Order pads, Clearance Card Form A, and modern GCOR Rule 14 Track Warrants.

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
   - Use the top **View Filter Bar** to focus on *Gaming Card Sized Waybills*, *Micro-Mark*, or *Operations & Dispatch*.
   - Preview card alignment in the **Virtual Gaming Card Sleeve Simulator**.
   - Click any **Print** button — your preferences (Label Position, Pre-colored Paper, Rubber Stamps, Duplex Back X/Y offsets) are saved automatically in your browser.

---

## Choose Your Guide

| Guide | Best For |
| :--- | :--- |
| **[Small Shelf Layout Tutorial](docs/SHELF_LAYOUT_TUTORIAL.md)** | New users with a 1' × 8' switching lead (step-by-step from blank folder to Session #1) |
| **[Car Cards, Supplies & Printing](docs/CAR_CARDS_AND_PRINTING.md)** | Choosing Gaming Card Sized Waybills vs. Micro-Mark pockets, shopping list, trimming, and duplex calibration |
| **[Full Operations Tutorial](docs/TUTORIAL.md)** | Deep dive into YAML/CSV setup, 40,000+ OpSIG industries, varied waybill decks, and TT&TO dispatching |
| **[Staging Yards & Active Staging](docs/STAGING_GUIDE.md)** | Designing staging yards, why waybills omit staging, and running "The Mole" (Form 2610) |
| **[Marine Car Float Operations](docs/CAR_FLOATS.md)** | Port/Starboard tonnage balancing, idler reach flatcars, and barge manifests (Form 3201) |
| **[Installation Guide](docs/INSTALL.md)** | Global `pipx` / `uv` setup, Windows PowerShell, and installing directly from GitHub |
| **[CLI Command Reference](docs/CLI_REFERENCE.md)** | Every `ops` terminal command, flag, CSV import/export, and output directory option |
| **[Roadmap & TODO](TODO.md)** | Upcoming features (session state engine, Micro-QR labels, direct `--pdf`, JMRI sync) |

---

## Browser Tools (`ops serve`)

When the local server is running, you have five interactive web views:

- **OpsTools Dashboard (`/`)**: Card system switcher, 1:1 Virtual Sleeve Simulator, roster snapshot, and one-click print links for every form.
- **Visual Layout & Traffic Editor (`/editor`)**: Point-and-click forms to edit stations, tracks, trains, cars, and waybills, import CSVs, run `ops validate`, or pull OpSIG industries without touching YAML by hand.
- **TrainMaster Dashboard (`/trainmaster` or `/tm`)**: Session-wide train completion, yard occupancy, car float trim, and bad-order rip-track holds.
- **Mobile Conductor (`/conductor`)**: Touch-friendly digital switch list for phones and tablets with large check-off buttons.
- **Layout Topology (`/topology`)**: Auto-generated schematic track chart (`?format=svg` and `?format=mermaid` also supported).

---

## Running Tests

```bash
source .venv/bin/activate
pytest -v
```
