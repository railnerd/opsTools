# Timetable & Train Order (TT&TO) Dispatching Paperwork

> **Navigation:** [Home](../README.md) &bull; [Small Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md) &bull; [Full Operations Tutorial](TUTORIAL.md) &bull; [CLI Reference](CLI_REFERENCE.md)

In prototype railroading prior to radio dispatching and Direct Traffic Control (DTC) or Centralized Traffic Control (CTC), trains operated under the **Timetable and Train Order (TT&TO)** system. Under TT&TO:
1. **The Employee Timetable (ETT)** establishes standard operating schedules, train superiorities by class and direction, station mileposts, passing siding capacities, and station facilities.
2. **Train Orders (SP Form 19)** are issued by the Train Dispatcher to authorize movements contrary to or not provided for in the timetable (such as running Extra trains, advancing inferior trains, establishing meeting points, or annulling scheduled trains).
3. **The Station Operator** copies train orders dictated over the wire or telephone, hangs train order signals ("board red"), and delivers the orders to passing train crews along with an authorizing **Clearance Card (Form A)**.
4. **The Dispatcher's Train Sheet (SP Form 2611)** serves as the dispatcher's master legal ledger, recording station-by-station "OS" (*On Sheet* or *Order of Station*) departure and arrival reports phoned in by operators along the line.

`opsTools` includes a complete suite of prototypical TT&TO paperwork designed for operating sessions.

---

### Step A: Configuring Stations and Trains for Timetable Operations

Era-wide settings live at the top of `layout.yaml` and flow into every piece of paperwork (switch lists, manifests, timetable, train sheet, clearance cards). Each can still be overridden per run with `--date` / `--dispatcher`:

```yaml
railroad_name: "Southern Pacific - Coast Division"
era: "October 1953"
session_date: "OCTOBER 15, 1953"      # default date printed on paperwork
division_name: "Coast Division"
chief_dispatcher: "J. B. Barnes"
```

In `layout.yaml`, stations and trains are enriched with prototypical TT&TO metadata:

```yaml
stations:
  - id: "guadalupe"
    name: "Guadalupe"
    milepost: 275.9
    call_code: "GPE"
    train_order_office: true
    facilities: "R B TO P W F T"  # Train order office, Register, Water, Fuel, Turntable
    tracks:
      - name: "Passing Siding"
        track_type: "siding"
        capacity_cars: 45
      ...

  - id: "surf"
    name: "Surf"
    milepost: 303.7
    call_code: "SRF"
    train_order_office: true
    facilities: "TO P"            # Train order office, Telephone
    tracks:
      - name: "Passing Siding"
        track_type: "siding"
        capacity_cars: 52
      ...

trains:
  - train_id: "501"
    name: "Local 501"
    train_number: 501
    class_type: "Fourth Class"
    direction: "Westward"
    origin: "Guadalupe"
    destination: "Surf"
    scheduled_departure: "08:15 AM"
    scheduled_arrival: "11:45 AM"
    default_engine: "SP 2814 (2-8-0)"
    default_conductor: "O. Nelson"
```

#### Facility Symbols Legend (Southern Pacific Standard)
- **TO**: Train Order Office
- **R**: Train Register Station
- **B**: Bulletin Station
- **P**: Telephone Station
- **W**: Water Column
- **F**: Fuel Oil Station
- **T**: Turntable / Wye

---

### Step B: Employee Timetable (`ops timetable` / `ops ett`)

Generate the official subdivision timetable matrix:

```bash
# Standard Letter full-sheet
ops timetable --output output/employee_timetable.html

# Tall & narrow timetable half-sheet (4.25" x 11", 2 side-by-side per page)
ops timetable --half-sheet --output output/employee_timetable_half.html

# Short alias
ops ett
```

- **Westward vs. Eastward Schedule Matrix**: Displays scheduled trains arranged symmetrically around the central station list, with mileposts, telegraph call codes, facilities, and passing siding capacities (in 40-foot cars).
- **Directional Superiority Rule**: Explicitly notes operating superiority (e.g. *Westward trains are superior to Eastward trains of the same class under Rule S-72*).
- **Special Operating Rules & Yard Limits**: Documents Rule 93 yard limits, marine apron idler flatcar mandates, and timetable speed restrictions.
- **Half-Sheet Timetable Format**: Formatted to 4.25" x 11" so operators can fold or cut the sheets and slip them into prototype timetable leather covers or clipboards alongside their conductor switch lists.

---

### Step C: Dispatcher's Train Sheet (`ops train-sheet` / `ops dispatcher`)

The **SP Form 2611** Train Sheet is the centerpiece of the dispatcher's desk:

```bash
ops train-sheet --output output/dispatcher_train_sheet.html

# Short alias
ops dispatcher
```

- **Landscape Operating Ledger**: Designed to print cleanly on landscape 8.5" x 11" (or Tabloid 11" x 17") paper.
- **Motive Power & Crew Columns**: Designated entry blocks for Engine number, Engineer, Fireman, Conductor, Brakemen, initial terminal departure time, caboose number, loaded cars, empty cars, and gross tonnage.
- **Station-by-Station OS Grid**: Horizontal rows for every station on the subdivision with dual arrival/departure cells beneath each train column, allowing the dispatcher to record OS telegraph reports in real time during the session.

---

### Step D: Blank Form 19 Train Order Pads (`ops train-orders` / `ops form19`)

In real operations, train orders were not pre-printed—operators copied them down by hand in telegraphic pencil or typewriter as the dispatcher dictated them simultaneously across the circuit:

```bash
# Generate 2 Letter pages (4 blank 8.5" x 5.5" operator half-sheets, 1 center cut per page)
ops train-orders --sheets 2 --output output/train_orders_form19.html

# Short alias
ops form19
```

- **Authentic Form 19 Headers**: Formatted with telegraph call codes, shorthand check boxes (`X`, `Opr.`, `Time`, `M.`), an addressee line (`To C. & E. ___ at ___`), and operator/`Made` blocks (`Made ___ at ___ M.`, `Opr.`). The date is deliberately omitted — operators write it in the body when copying the order.
- **Faint Ruled Writing Lines**: Faint blue ruled lines provide neat spacing for operators copying meet orders (e.g., `No 501 Eng 2814 meet Extra 2742 East at Santa Maria`).
- **Pre-colored Paper (Canary / Yellow Onion-skin)**: Click the **"Pre-colored Paper (Plain Background)"** checkbox in the top toolbar when feeding physical canary yellow paper or onion-skin stock to suppress CSS background fills and print crisp black borders and text.

---

### Step E: Blank Clearance Cards Form A (`ops clearance` / `ops form-a`)

Under TT&TO rules, a train order board displayed at "stop" may only be passed if the train receives a **Clearance Card (Form A)** certifying how many train orders are addressed to that train:

```bash
# Generate 1 Letter page (4 blank 4.25" x 5.5" clearance slips)
ops clearance --sheets 1 --output output/clearance_form_a.html

# Short alias
ops form-a
```

- **Prototypical Clearance Statement**: Features the classic prototype phrasing: *"I have (0 / number) orders for your train, Nos. [ ]"*.
- **Dispatcher OK & Operator Signature Blocks**: Blank fields for time repeated, dispatcher initials, and operator signature.
- **4 Cards per Letter Sheet**: Trim along cut guidelines to produce four 4.25" x 5.5" cards per page.

---

### Step F: Track Warrant Control Forms (`ops track-warrant` / `ops twc`)

> **Era note:** Track Warrant Control is a modern practice (it largely replaced TT&TO from the 1980s onward). It is *not* period-correct for the sample 1953 Southern Pacific layout — use Form 19 / Form A above for that. The layout of this form follows the common GCOR condition list and has not been checked against a specific railroad's official form.

On modern railroads operating under the **General Code of Operating Rules (GCOR)**, **Track Warrant Control (TWC)** replaced train order telegraphy with direct radio transmission between train dispatchers and train crews or maintenance forces.

Under GCOR Rule 14, the dispatcher verbally transmits instructions using standard numbered condition check-boxes ("X-boxes"), which the conductor or engineer copies down onto a standardized Track Warrant form and repeats back before the dispatcher issues the authorizing "OK" timestamp.

```bash
# Standard 8.5" x 5.5" half-sheet pads (2 per Letter page, standard for clipboards)
ops track-warrant --sheets 2 --output output/track_warrants.html

# Roomy full-sheet format (1 per Letter page)
ops track-warrant --full-sheet --sheets 1 --output output/track_warrants_full.html

# Short aliases
ops twc
ops warrant
```

- **17 Prototypical GCOR Condition Checkboxes**:
  1. Voiding previous warrants (`Box 1: Track warrant No. ___ is void`)
  2. Directional proceed authority (`Box 2 & 3: Proceed from ___ to ___ on ___ track`)
  3. Work extra bidirectional authority (`Box 4: Work between ___ and ___ on ___ track`)
  4. Time-delay and expiration limits (`Box 5 & 6: Not in effect until ___ / Authority expires at ___`)
  5. Conditional meet authority (`Box 7: Not in effect until after the arrival of ___ at ___`)
  6. Main track authority at limits (`Box 8: Hold main track / Box 10: Clear main track`)
  7. Protection against following trains and preceding limits (`Box 9 & 15`)
  8. Joint occupancy & restricted speed (`Box 11: Train/engine / Box 12: Men or equipment`)
  9. Main track hand-throw switch alignment (`Box 13: Restore to normal / Box 14: Leave open`)
  10. Bulletins & special instructions (`Box 16 & 17`)
- **Dual-Row Validation & Clearance Footer**:
  - `OK: ___ M. • DISPATCHER: ___ • COPIED BY: ___ • RELAYED TO/BY: ___`
  - `LIMITS REPORTED CLEAR AT: ___ M. • BY: ___ • DISPATCHER: ___`
- **Pre-colored Canary Paper Toggle**: Just like Form 19, check **"Pre-colored Paper (Plain Background)"** when feeding yellow paper into your printer to print crisp black typewriter borders and text.
