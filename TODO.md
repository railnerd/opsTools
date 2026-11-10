# opsTools Roadmap & TODO List 📋

Tracking upcoming enhancements, prototypical paperwork forms, operational mechanics, and digital integrations for **opsTools**.

---

## 1. Operating Session Turnover & State Tracking

- [ ] **Session State & Progression Engine (`ops session`)**:
  - [ ] Implement persistent session state tracking (`layout_state.yaml` / SQLite) recording current session number, active car locations, and cycle indices.
  - [ ] Add `ops session advance` / `ops session next` command (and one-click Web Dashboard button) to advance the railroad to the next operating session:
    - [ ] Cars set out during the session automatically update their physical track locations (e.g. from pickup tracks to customer industry spurs).
    - [ ] Rotate the active waybill in each car's varied deck to the next insert (`Deck #1` $\rightarrow$ `Deck #2` $\rightarrow$ `Deck #3` $\rightarrow$ `Deck #4` $\rightarrow$ `Deck #1`).
    - [ ] Keep bad-ordered cars spotted on the Rip Track until cleared and released by a car inspector.
    - [ ] Auto-generate all next-session paperwork (switch lists, staging sheets, manifests) with zero manual re-entry.
- [ ] **Layout Car Inventory & Audit (`ops inventory`)**:
  - [ ] Track-by-track roll call of where every freight car is currently spotted on the layout.
  - [ ] Capacity warning alerts for overfilled industry tracks, cars spotted off-spot, or trains fouling passing sidings.
  - [ ] Printable yard inventory and turnover sheet for the Guadalupe yardmaster.

---

## 2. Prototypical Dispatching & Timetable Paperwork

- [ ] **Dispatcher's Train Sheet (SP Form 2611 / Prototype Ledger)**:
  - [ ] Prototypical wide dispatcher ledger for tracking scheduled and extra trains across the operating session.
  - [ ] Tabular columns for Engine number, Engineer, Conductor, caboose, car counts (loads/empties), gross tonnage, and station-by-station OS (Order of Station) arrival, departure, and train order meet times.
  - [ ] Printable on Tabloid (11" x 17") or landscape Letter paper.
- [ ] **Employee Timetable (ETT) Schedule Generator**:
  - [ ] Prototypical 2-column or multi-column Timetable schedule matrices:
    - [ ] First-class passenger schedules, second-class through freights, fourth-class locals, and extra trains.
    - [ ] Station mileposts, passing siding capacities, water/fuel/phone facilities, and timetable authority.
  - [ ] Formatted to fold into classic 4.25" x 11" narrow timetable format to slip into conductor coat pockets.
- [ ] **Form 19 Train Orders & Clearance Card Form A (TT&TO)**:
  - [ ] Authentic Timetable & Train Order paperwork for 1950s branch line and main line dispatching:
    - [ ] SP Form 19 Train Order slips (printed 2 per half-sheet on yellow / onion-skin paper styling).
    - [ ] Clearance Card Form A authorizing trains to depart train-order stations with listed order numbers.
    - [ ] Automated meet-order generation based on scheduled train meets and extra trains.

---

## 3. Digital, Hardware & Conductor Enhancements

- [ ] **Micro-QR Codes on Sleeve Labels**:
  - [ ] Add an optional high-density micro-QR code (0.35" square) on the Avery Presta 94200 label adjacent to the AAR classification badge.
  - [ ] Direct smartphone camera scanning at the layout: jumps straight to that car's active waybill or spots it in the Mobile Conductor view (`/conductor?car=SP-94821`).
  - [ ] Toggle in CLI (`ops cards label --qr`) and Web UI.
- [ ] **Direct Headless PDF Generation (`--pdf`)**:
  - [ ] Add an optional `--pdf` CLI flag to render PDFs directly using a headless engine (e.g. `playwright` or `weasyprint`) without needing a manual browser print dialog.
  - [ ] Batch export multi-page packets (switch lists, manifests, waybill sheets) directly to disk.
- [ ] **JMRI OperationsPro Two-Way Sync**:
  - [ ] Bidirectional reading of JMRI XML/CSV layout locations, tracks, trains, and rolling stock rosters.
  - [ ] Export `opsTools` traffic and switch lists back to JMRI, or import existing JMRI layouts with zero manual reconfiguration.
