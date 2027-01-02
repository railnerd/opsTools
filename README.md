# opsTools

**Model Railroad Operations Tools** for generating **Gaming Card Sized Waybills (2.5" × 3.5")** ([Tony Thompson](https://modelingthesp.blogspot.com/) style), **Micro-Mark Car Card Pocket Waybills (2" × 3")**, **Conductor Switch Lists**, and **Dispatching Paperwork** — right from your browser or terminal.

New to `opsTools`? Start with the **[Introduction to opsTools](docs/INTRODUCTION.md)** for a full tour of the paperwork types, the 4 YAML workspace files, and the 8 browser views, then build a layout and print your first waybills with the **[Browser Walkthrough](docs/FIRST_LAYOUT_WALKTHROUGH.md)**.

---

## 5-Minute Quick Start (Web App)

> First time installing? See **[docs/INSTALL.md](docs/INSTALL.md)** for `pipx` / `uv` / `.venv` setup on macOS, Windows, and Linux.

1. **Create a sample railroad workspace:**
   ```bash
   ops init --sample my_railroad
   ```
2. **Launch the local web server:**
   ```bash
   ops serve -L my_railroad
   ```
3. **Open [http://localhost:8000](http://localhost:8000)** in your browser:
   - Click **OpsTools** in the top nav anytime to return to your Layouts home page — pick a layout to open **Editor**, **Waybills**, **Switch Lists**, or **Export ZIP**, or start a new one.
   - Use **? Help** (`/help`) in the top nav for an in-app Quick Guide and AAR car code legend; if your layout has validation issues, a **Config Doctor** badge in the top bar jumps straight to `/editor?doctor=1`.
   - On **Waybills** (`/waybills`), use the top **View Filter Bar** to focus on *Gaming Card Sized Waybills* or *Micro-Mark*, and preview card alignment in **Sleeve Simulator** (`/simulator`).
   - Your print preferences (Label Position, Pre-colored Paper, Rubber Stamps, Bills / Car, Direction Shapes, Duplex Back X/Y offsets) are saved automatically, summarized on `/waybills`, and carried into **Export Paperwork** PDF packets.

---

## Choose Your Guide

| Guide | Best For |
| :--- | :--- |
| **[Introduction to opsTools](docs/INTRODUCTION.md)** | What opsTools does, the 4 workspace files, and the 8 browser views |
| **[Browser Walkthrough: Your First Layout](docs/FIRST_LAYOUT_WALKTHROUGH.md)** | **Start here.** Build stations, industries, cars, a train, and waybills in the Editor, then print waybills and a switch list (no YAML needed) |
| **[Installation Guide](docs/INSTALL.md)** | First-time setup: global `pipx` / `uv`, Windows PowerShell, and macOS/Linux |
| **[Small Shelf Layout Tutorial](docs/SHELF_LAYOUT_TUTORIAL.md)** | The same 1' × 8' switching lead built from the command line and YAML files |
| **[Car Cards, Supplies & Printing](docs/CAR_CARDS_AND_PRINTING.md)** | Choosing Gaming Card Sized Waybills vs. Micro-Mark pockets, shopping list, trimming, and duplex calibration |
| **[Full Operations Tutorial](docs/TUTORIAL.md)** | Authoring YAML/CSV files, industries, traffic, roster, and varied waybill decks |
| **[OpSIG Industry Database](docs/OPSIG_DATABASE.md)** | Downloading 40,000+ real industries and generating traffic from them |
| **[Timetable & Train Orders](docs/TIMETABLE_AND_TRAIN_ORDERS.md)** | TT&TO paperwork: ETT, dispatcher train sheet, Form 19, Form A, track warrants |
| **[Staging Yards & Active Staging](docs/STAGING_GUIDE.md)** | Designing staging yards, why waybills omit staging, and running "The Mole" (Form 2610) |
| **[Marine Car Float Operations](docs/CAR_FLOATS.md)** | Port/Starboard tonnage balancing, idler reach flatcars, and barge manifests (Form 3201) |
| **[CLI Command Reference](docs/CLI_REFERENCE.md)** | Every `ops` terminal command, flag, CSV import/export, and output directory option |
| **[Roadmap & TODO](TODO.md)** | Completed features and what's next (one-way JMRI OperationsPro import) |

---

## Running Tests

```bash
source .venv/bin/activate
pytest -v
```

---

## License

Licensed under the [MIT License](LICENSE).
