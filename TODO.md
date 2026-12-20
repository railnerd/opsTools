# opsTools Roadmap & TODO List 📋

Tracking upcoming enhancements, completed features, prototypical paperwork forms, operational mechanics, and digital integrations for **opsTools**.

---

## Completed Milestones

### Car Card & Waybill Systems (Gaming Card Sized & Micro-Mark Pockets)
- [x] **Tony Thompson 2.5" x 3.5" Gaming Card Sized Waybills & Sleeves**:
  - [x] Sleeve Backer Cards (`ops cards backer`, 9 per sheet, 3x3 grid) and Avery Presta 94200 / 5160 Bottom Labels (`ops cards label`, 30 per sheet).
  - [x] AAR Loaded Freight Waybills with multi-railroad accounting codes and White/Pink paper separation (`ops waybills --separate-perishable`).
  - [x] SP Form 151 Empty Car Bills on canary stock (`ops empty-bills`) and SP Form 156 Bad Order Slips on coral/salmon stock (`ops bad-orders`).
- [x] **Micro-Mark Car Card Pocket System (2.0" x 3.0")**:
  - [x] Single-Move 2" x 3" Loaded Waybills (`ops waybills --micromark`, 12 per sheet in 4x3 grid) and Empty Car Bills (`ops empty-bills --micromark`, 12 per sheet in 4x3 grid).
  - [x] Micro-Mark 4-Cycle Foldover Waybills (`ops waybills --four-cycle`, 6 per sheet, 4.0" x 3.0" unfolded folding to 2.0" x 3.0").
  - [x] Micro-Mark 4-Cycle Double-Sided Duplex Waybills (`ops waybills --four-cycle --double-sided` / `--duplex`, 12 per sheet, Cycles 1–2 on front and horizontally mirrored Cycles 3–4 on back for Flip on Long Edge printing).
- [x] **Segregated Web Dashboard & CLI Banner Sections**:
  - [x] Separate web dashboard grids and CLI server startup groups for Gaming Card Sized Waybills (2.5" x 3.5"), Micro-Mark Single-Move (2" x 3"), Micro-Mark 4-Cycle (Foldover vs. Duplex), Scheduled Operations, and Blank Dispatching Pads.

### Layout Topology, Marine Car Floats & Active Staging
- [x] **Layout Topology & Schematic Track Chart (`ops topology` / `/topology`)**:
  - [x] Condensed profile SVG track chart, route statistics, Mermaid diagram export, and callouts for Active Staging Moles and Car Float Slips.
- [x] **Marine Car Float & Active Staging Paperwork**:
  - [x] Marine Car Float Transfer Manifest (Form 3201, `ops float-manifest`) with Port/Starboard tonnage balance and idler reach warnings.
  - [x] Active Staging Yardmaster Sheet ("The Mole", Form 2610, `ops active-staging`) with blocking order and turnover checklist.

### Easy Layout & Traffic Customization
- [x] **Web-Based Visual Editor (`/editor` in `ops serve`)**:
  - [x] Browser UI to add/edit stations, tracks/industries, scheduled trains, freight cars, loaded waybills, empty car bills, and bad orders, plus one-click OpSIG waybill generation, CSV import, YAML/CSV download, and direct YAML saving.
- [x] **Full Spreadsheet (CSV) Support (`ops import` / `ops export` / `ops init --csv`)**:
  - [x] Starter CSV export/import for `layout_tracks.csv`, `trains.csv`, `roster.csv`, `waybills.csv`, `empty_cars.csv`, and `bad_orders.csv`, plus direct `--layout`/`--roster`/`--traffic` CSV execution.
- [x] **Configuration Validator / Doctor (`ops validate` / `/api/validate`)**:
  - [x] Plain-English YAML syntax line/column error reporting (including tab warnings), Pydantic schema hints, and cross-reference checks for cars, stations, tracks, and trains.

---

## 1. Operating Session Turnover & State Tracking

- [ ] **Session State & Progression Engine (`ops session`)**:
  - [ ] Implement persistent session state tracking (`layout_state.yaml` / SQLite) recording current session number, active car locations, and cycle indices.
  - [ ] Add `ops session advance` / `ops session next` command (and one-click Web Dashboard button) to advance the railroad to the next operating session:
    - [ ] Cars set out during the session automatically update their physical track locations (e.g. from pickup tracks to customer industry spurs).
    - [ ] Rotate the active waybill in each car's varied deck to the next insert (`Deck #1` $\rightarrow$ `Deck #2` $\rightarrow$ `Deck #3` $\rightarrow$ `Deck #4` $\rightarrow$ `Deck #1`).
    - [ ] Keep bad-ordered cars spotted on the Rip Track until cleared and released by a car inspector.
    - [ ] Auto-generate all next-session paperwork (switch lists, staging sheets, manifests) with zero manual re-entry.
- [x] **Layout Car Inventory & Audit (`ops inventory`)**:
  - [x] Track-by-track roll call of where every freight car is currently spotted on the layout.
  - [x] Capacity warning alerts for overfilled industry tracks, cars spotted off-spot, or trains fouling passing sidings.
  - [x] Printable yard inventory and turnover sheet for the Guadalupe yardmaster.

---

## 2. Prototypical Dispatching & Timetable Paperwork

- [x] **Dispatcher's Train Sheet (SP Form 2611 / Prototype Ledger)**:
  - [x] Prototypical wide dispatcher ledger for tracking scheduled and extra trains across the operating session.
  - [x] Tabular columns for Engine number, Engineer, Conductor, caboose, car counts (loads/empties), gross tonnage, and station-by-station OS (Order of Station) arrival, departure, and train order meet times.
  - [x] Printable on landscape Letter paper with high-density grid.
- [x] **Employee Timetable (ETT No. 154) Schedule Generator**:
  - [x] Prototypical 2-column or multi-column Timetable schedule matrices:
    - [x] First-class passenger schedules, second-class through freights, fourth-class locals, and extra trains.
    - [x] Station mileposts, passing siding capacities, water/fuel/phone facilities, and timetable authority.
  - [x] Formatted for full Letter sheets and classic 4.25" x 11" narrow timetable half-sheets (2 side-by-side) to slip into conductor coat pockets.
- [x] **Form 19 Train Orders & Clearance Card Form A (TT&TO)**:
  - [x] Authentic Timetable & Train Order blank paperwork for 1950s branch line and main line dispatching:
    - [x] SP Form 19 Train Order blank slips (printed 2 per Letter sheet on 8.5" x 5.5" pads with telegraph shorthand and faint ruled copying lines, with pre-colored canary/onion-skin paper toggle).
    - [x] Clearance Card Form A blank slips authorizing trains to depart train-order stations with listed order numbers (printed 4 per Letter sheet with pre-colored paper toggle).
- [x] **Track Warrant Control Forms (GCOR Rule 14, modern era)**:
  - [x] Prototypical modern and transition radio dispatching forms with 17 standard operating checkboxes (proceed, work between, hold main track, clear main track, restricted speed, switch positions, and clear reports).
  - [x] Formatted as 8.5" x 5.5" half-sheet pads (2 per Letter page) and full-sheet forms with pre-colored canary paper toggle.

---

## 3. Digital, Hardware & Conductor Enhancements

- [ ] **Micro-QR Codes on Sleeve Labels**:
  - [ ] Add an optional high-density micro-QR code (0.35" square) on the Avery Presta 94200 label adjacent to the AAR classification badge.
  - [ ] Direct smartphone camera scanning at the layout: jumps straight to that car's active waybill or spots it in the Mobile Conductor view (`/conductor?car=SP-94821`).
  - [ ] Toggle in CLI (`ops cards label --qr`) and Web UI.
- [x] **Direct Headless PDF Generation (`--pdf`)**:
  - [x] Add an optional `--pdf` CLI flag to render PDFs directly using a headless engine (e.g. `playwright` or `weasyprint`) without needing a manual browser print dialog.
  - [x] Batch export multi-page packets (switch lists, manifests, waybill sheets) directly to disk.
- [ ] **JMRI OperationsPro Two-Way Sync**:
  - [ ] Bidirectional reading of JMRI XML/CSV layout locations, tracks, trains, and rolling stock rosters.
  - [ ] Export `opsTools` traffic and switch lists back to JMRI, or import existing JMRI layouts with zero manual reconfiguration.

---

## 4. Tony Thompson Prototype Waybill & Special Form Enhancements

Gaps identified against Tony Thompson's [*Waybills, Part 100: a guide*](https://modelingthesp.blogspot.com/2022/11/waybills-part-100-guide.html):

- [x] **Additional Sleeve Overlay Slips & Special Forms** *(Parts 45, 46, 47, 49, 53, 88, 89, 99)*:
  - [x] Diversion / Reconsignment overlay slips (e.g. PFE reefers diverted en route) (`ops overlays` / `/print/overlays`).
  - [x] Stop-Off form (Stop to Partially Load / Unload at an intermediate industry).
  - [x] Temporary / Non-Revenue slip waybills for cars moving ahead of regular billing.
  - [x] Preferred Movement / Rush, Hold, Off-Spot, and Clean-Out sleeve overlay slips (`ops overlays` / `/print/overlays`).
- [x] **Track Scale Weights, Weight Stamps & Weigh Slips** *(Parts 78, 79, 80, 84)*:
  - [x] Print Gross / Tare / Net weight block on loaded waybills.
  - [x] Support "Weigh at First Scale" routing instructions that generate yard-scale switching moves.
  - [x] Printable Weigh Slips / Scale Tickets.
- [x] **Simulated Rubber Stamps on Waybills** *(Parts 29, 63, 73)*:
  - [x] Optional angled ink-stamp overlays (`PERISHABLE`, `DO NOT HUMP`, `WEIGH`, `DANGEROUS`, `RUSH`, and custom stamps with toolbar toggle).
  - [x] Circular & oval inbound interchange stamps (blue/teal/indigo ink) auto-inferred from interline `route` strings.
- [x] **Specialized Cards & Non-Commercial Traffic** *(Parts 23, 31, 38, 43, 48)*:
  - [x] Dedicated 2.5" x 3.5" Caboose assignment / pool cards.
  - [x] MOW / Company Service non-revenue waybills (ballast, ties, company fuel, outfit cars).
  - [x] Multi-car cut waybills for blocks moving together (beets, logs, ballast).
  - [x] Multi-compartment tank car and private-owner empty return billing.
- [x] **Agent / Session-Prep Reference Sheets** *(Part 17)*:
  - [x] Printable Shipper–Consignee "Pairs List" / Traffic Matrix summarizing on-layout industries, commodities, AAR types, and off-layout partners.

---

## 5. Micro-Mark & 4-Cycle Waybill Enhancements

- [ ] **Destination-Based Cycle Marker Shapes (Rick Fortin Style)**:
  - [ ] Add optional geometric shapes around/as the 4-cycle waybill cycle marker (e.g. triangles, squares, circles, diamonds) mapped to destination yards, staging directions, or districts (inspired by Rick Fortin's use of triangles and squares for rapid yard classification).
  - [ ] Support configurable destination-to-shape rules in `layout.yaml` (with sensible defaults by direction/staging/yard) and a print/CLI toggle so operators can sort cars at a glance by shape without reading fine print.
