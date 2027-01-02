# Small Shelf Layout Tutorial: Alameda Industrial Lead (1' × 8')

> **Navigation:** [Home](../README.md) &bull; [Browser Walkthrough](FIRST_LAYOUT_WALKTHROUGH.md) &bull; [Car Cards & Printing](CAR_CARDS_AND_PRINTING.md) &bull; [Full Operations Tutorial](TUTORIAL.md) &bull; [CLI Reference](CLI_REFERENCE.md)

> **Prefer point-and-click?** The **[Browser Walkthrough](FIRST_LAYOUT_WALKTHROUGH.md)** builds this same layout entirely in the Editor. This page shows the command-line/YAML route.

If you are building or operating a small shelf switching layout (for example, a 1' × 8' HO or N-scale industrial lead with 3–4 industries and a fiddle/interchange cassette), you do not need a complex timetable, dispatcher's train sheet, or multiple staging yards to get full, prototype-flavored operating sessions.

This walkthrough takes you from an empty folder to a complete, validated operating session in about 10 minutes.

---

## Our Example Shelf Layout

The **Alameda Industrial Lead** is a classic 1' × 8' switching puzzle with one runaround/team track, one fiddle/interchange track at the left end, and four small customer spots:

```text
[ Fiddle / Interchange ]====+=====================[ Main / Runaround ]=====
  (3 cars: SP / ATSF)       |                     \
                            |                      \===[ Bayview Lumber (2) ]
                            |                      \===[ Coastline Cannery (2) ]
                            \===[ Pacific Cold Storage (2) ]
                            \===[ Acme Fuel & Oil (1) ]
```

**Shelf-Layout Car-Count Rule of Thumb:**
- Total on-layout industry spots = **7 cars** (plus 3 cars on the Team/Runaround and 3 on the Interchange).
- Keep your active operating roster to **8–10 cars** (~60–75% of total track capacity) so you always have room to run around cars without gridlocking the lead.

---

## Step 1: Create Your Workspace

Pick a folder outside the `opsTools` source repository (for example `~/my-shelf-layout`):

```bash
ops init ~/my-shelf-layout
```

This creates four clean starter files:
- `~/my-shelf-layout/layout.yaml`
- `~/my-shelf-layout/trains.yaml`
- `~/my-shelf-layout/roster.yaml`
- `~/my-shelf-layout/traffic.yaml`

*(Prefer spreadsheets or a browser form? Pass `--csv` to edit in Excel/Numbers, or run `ops serve -L ~/my-shelf-layout` and open `/editor`.)*

> **Shortcut:** Want to skip typing the YAML files below? You can scaffold this entire precooked Alameda layout in one command with `ops init --alameda ~/my-shelf-layout`, or choose **Alameda Switching Lead (1'×8' Shelf Layout)** in the browser **+ New Railroad** dialog.

---

## Step 2: Define the Track Plan (`layout.yaml`) & Local Job (`trains.yaml`)

Replace `~/my-shelf-layout/layout.yaml` with our shelf layout's stations and track capacities:

```yaml
railroad_name: "Southern Pacific - Alameda Lead"
era: "1953"
session_date: "OCT 15 1953"
division_name: "Western Division"
chief_dispatcher: "J. B. Barnes"

stations:
  - name: "Alameda"
    code: "ALM"
    order: 1
    milepost: 0.0
    train_order_office: false
    tracks:
      - name: "Interchange Cassette"
        track_type: "interchange"
        capacity_cars: 3
        industry_name: "SP / ATSF Oakland Interchange"
        connecting_railroads: ["SP", "ATSF", "UP"]
        junction_name: "Oakland Jct"

      - name: "Runaround / Team Track"
        track_type: "team"
        capacity_cars: 3
        industry_name: "Public Team Track"
        commodities_received: ["Machinery", "Bagged Cement", "Lumber"]
        commodities_shipped: ["Scrap Iron"]

      - name: "Pacific Cold Storage"
        track_type: "industry"
        capacity_cars: 2
        industry_name: "Pacific Cold Storage Co."
        commodities_received: ["Ice", "Empty Crates"]
        commodities_shipped: ["Chilled Produce", "Frozen Fish"]
        spots:
          - name: "Door 1 (Ice)"
          - name: "Door 2 (Produce)"

      - name: "Bayview Lumber"
        track_type: "industry"
        capacity_cars: 2
        industry_name: "Bayview Lumber & Supply"
        commodities_received: ["Douglas Fir Lumber", "Plywood"]

      - name: "Coastline Cannery"
        track_type: "industry"
        capacity_cars: 2
        industry_name: "Coastline Cannery"
        commodities_received: ["Tin Plate", "Empty Cans", "Salt"]
        commodities_shipped: ["Canned Tomatoes"]

      - name: "Acme Fuel & Oil"
        track_type: "industry"
        capacity_cars: 1
        industry_name: "Acme Fuel & Oil Co."
        commodities_received: ["Fuel Oil & Lubricants"]

```

And define your daily local switching job in `~/my-shelf-layout/trains.yaml` (keeping your train schedule separate from your physical track plan so you can swap operating lineups easily):

```yaml
trains:
  - name: "Alameda Switcher (Job 1)"
    train_number: "SW-1"
    class_type: "Extra"
    description: "Daily shelf switching turn working Alameda industries from Interchange Cassette"
    engine: "SP 1412 (S-12 Switcher)"
    conductor: "J. D. Thompson"
    engineer: "W. C. Myers"
    departure_time: "08:00 AM"
    stations: ["Alameda"]
```

---

## Step 3: Add a 10-Car Freight Roster (`roster.yaml`)

Replace `~/my-shelf-layout/roster.yaml` with 10 cars matched to those industries:

```yaml
cars:
  - reporting_marks: "PFE"
    car_number: "41982"
    aar_type: "RS"
    length: 40
    car_type_desc: "40' Ice Bunker Reefer"
    color: "PFE Orange"
    home_road: "PFE"

  - reporting_marks: "PFE"
    car_number: "44105"
    aar_type: "RS"
    length: 40
    car_type_desc: "40' Ice Bunker Reefer"
    color: "PFE Orange"
    home_road: "PFE"

  - reporting_marks: "SP"
    car_number: "94821"
    aar_type: "XM"
    length: 40
    car_type_desc: "40' Boxcar"
    color: "Boxcar Red"
    home_road: "SP"

  - reporting_marks: "ATSF"
    car_number: "148220"
    aar_type: "XM"
    length: 40
    car_type_desc: "40' Boxcar"
    color: "Boxcar Red"
    home_road: "ATSF"

  - reporting_marks: "UP"
    car_number: "192410"
    aar_type: "XM"
    length: 40
    car_type_desc: "40' Boxcar"
    color: "Boxcar Red"
    home_road: "UP"

  - reporting_marks: "SP"
    car_number: "56104"
    aar_type: "FM"
    length: 50
    car_type_desc: "50' Flatcar"
    color: "Boxcar Red"
    home_road: "SP"

  - reporting_marks: "GN"
    car_number: "38410"
    aar_type: "XM"
    length: 40
    car_type_desc: "40' Double-Door Boxcar"
    color: "Mineral Red"
    home_road: "GN"

  - reporting_marks: "GATX"
    car_number: "84120"
    aar_type: "TM"
    length: 40
    car_type_desc: "10,000 Gal Tank Car"
    color: "Black"
    home_road: "GATX"

  - reporting_marks: "SP"
    car_number: "53180"
    aar_type: "XM"
    length: 40
    car_type_desc: "40' Boxcar"
    color: "Boxcar Red"
    home_road: "SP"

  - reporting_marks: "SP"
    car_number: "31290"
    aar_type: "GS"
    length: 40
    car_type_desc: "40' Drop-Bottom Gondola"
    color: "Boxcar Red"
    home_road: "SP"
```

---

## Step 4: Create Your Session Traffic (`traffic.yaml`)

Replace `~/my-shelf-layout/traffic.yaml` with a realistic mix of inbound loads, outbound loads, empty returns, and one bad-order car:

```yaml
waybills:
  - waybill_number: "ALM-101"
    origin_road: "NORTHERN PACIFIC"
    origin_station: "Tacoma, WA"
    shipper: "Cascade Timber Mills"
    destination_station: "Alameda, CA"
    destination_track: "Bayview Lumber"
    consignee: "Bayview Lumber & Supply"
    route: "NP - PORTLAND - SP"
    commodity: "Douglas Fir Lumber"
    car_reporting_marks: "GN"
    car_number: "38410"
    car_aar_type: "XM"
    weight_lbs: 64000

  - waybill_number: "ALM-102"
    origin_road: "SOUTHERN PACIFIC"
    origin_station: "Alameda, CA"
    shipper: "Pacific Cold Storage Co."
    destination_station: "Chicago, IL"
    consignee: "Midwest Produce Terminal"
    route: "SP - OGDEN - UP - CNW"
    commodity: "Chilled Produce"
    car_reporting_marks: "PFE"
    car_number: "41982"
    car_aar_type: "RS"
    weight_lbs: 38000
    special_instructions: "Standard Refrigeration — Re-ice at Roseville & Ogden."

  - waybill_number: "ALM-103"
    origin_road: "SANTA FE"
    origin_station: "Los Angeles, CA"
    shipper: "Kaiser Steel Tin Mill"
    destination_station: "Alameda, CA"
    destination_track: "Coastline Cannery"
    consignee: "Coastline Cannery"
    route: "ATSF - OAKLAND - SP"
    commodity: "Tin Plate Sheets"
    car_reporting_marks: "ATSF"
    car_number: "148220"
    car_aar_type: "XM"
    weight_lbs: 82000

  - waybill_number: "ALM-104"
    origin_road: "SOUTHERN PACIFIC"
    origin_station: "Alameda, CA"
    shipper: "Coastline Cannery"
    destination_station: "Denver, CO"
    consignee: "Front Range Grocers"
    route: "SP - OGDEN - DRGW"
    commodity: "Canned Tomatoes"
    car_reporting_marks: "SP"
    car_number: "94821"
    car_aar_type: "XM"
    weight_lbs: 54000

  - waybill_number: "ALM-105"
    origin_road: "SOUTHERN PACIFIC"
    origin_station: "Richmond, CA"
    shipper: "Standard Oil Refinery"
    destination_station: "Alameda, CA"
    destination_track: "Acme Fuel & Oil"
    consignee: "Acme Fuel & Oil Co."
    route: "SP"
    commodity: "Fuel Oil & Lubricants"
    car_reporting_marks: "GATX"
    car_number: "84120"
    car_aar_type: "TM"
    weight_lbs: 76000
    compartments:
      - "Comp A: Diesel Fuel (6,000 gal)"
      - "Comp B: Lubricating Oil (4,000 gal)"

  - waybill_number: "ALM-106"
    origin_road: "UNION PACIFIC"
    origin_station: "Salt Lake City, UT"
    shipper: "Intermountain Machinery"
    destination_station: "Alameda, CA"
    destination_track: "Runaround / Team Track"
    consignee: "Alameda Machine Works"
    route: "UP - OGDEN - SP"
    commodity: "Crated Lathe & Mill"
    car_reporting_marks: "SP"
    car_number: "56104"
    car_aar_type: "FM"
    weight_lbs: 48000
    special_instructions: "Weigh at First Scale — spot at ramp."

empty_cars:
  - reporting_marks: "PFE"
    car_number: "44105"
    aar_type: "RS"
    home_road: "PFE"
    home_junction: "Roseville"
    destination_station: "Alameda"
    destination_track: "Pacific Cold Storage"
    billing_station: "Oakland"
    purpose: "loading"
    instructions: "Spot at Door 2 for next chilled produce load."

  - reporting_marks: "UP"
    car_number: "192410"
    aar_type: "XM"
    home_road: "UP"
    home_junction: "Ogden"
    destination_station: "Alameda"
    destination_track: "Interchange Cassette"
    billing_station: "Alameda"
    purpose: "home"
    instructions: "Return empty to UP via Oakland Jct."

bad_orders:
  - reporting_marks: "SP"
    car_number: "53180"
    defect: "Broken air hose & angle cock"
    station_set_out: "Alameda"
    track: "Runaround / Team Track"
```

> **Tip:** Want authentic 1950s shippers and consignees instead of writing `traffic.yaml` by hand? Download the OpSIG database and build a complete session traffic file (combining off-layout OpSIG loads, empty returns, and optional local/bridge moves) in one command — or click **Auto-Generate from OpSIG** inside `/editor`:
> ```bash
> ops opsig fetch --region wst
> ops traffic build -L ~/my-shelf-layout --opsig 8 --local 2 --max-year 1958 -o ~/my-shelf-layout/traffic.yaml
> ```

---

## Step 5: Validate & Run an Inventory Check

Before printing anything, verify that all stations, tracks, cars, and capacities line up:

```bash
ops validate -L ~/my-shelf-layout
ops inventory -L ~/my-shelf-layout
```

`ops inventory` prints a track-by-track roll call and warns you immediately if any spur is over capacity (causing an **OFF-SPOT**) or if cars are parked where they block switching.

---

## Step 6: Launch the Web App & Pick Your Card System

Start the local web server pointed at your shelf layout:

```bash
ops serve -L ~/my-shelf-layout
```

Open `http://localhost:8000/` in your browser, pick your layout, and open **Waybills** (`/waybills`):

1. **Filter the Waybills Page**: Click **Gaming Card Sized Waybills (2.5" × 3.5")** or **Micro-Mark (2" × 3")** in the top filter bar to hide the card format you don't use (your choice is saved automatically).
2. **Check Label Alignment**: If using 2.5" × 3.5" sleeves, toggle **Top / Below Heading** vs. **Bottom (Classic)** on the **Card Sleeve Simulator** page (`/simulator`).
3. **If Printing Double-Sided 4-Cycle Micro-Mark Waybills**: Print the **Duplex Calibration Sheet** (`/print/duplex-calibration`) once, hold it up to a light, and enter your printer's **Back X / Back Y (mm)** offsets. opsTools remembers those offsets for all future duplex waybill prints.

---

## Step 7: Print Your First Session Packet

For a small shelf layout, you only need **4 printouts** to run a complete session:

1. **Car Cards & Labels** (or **Micro-Mark Pockets**):
   - Sleeve Labels (`/print/labels`)
2. **Waybills & Slips**:
   - All Waybills (`/print/waybills` — includes loaded + empty car bills with white/pink/canary paper filters; or `/print/waybills-4cycle-duplex` for 4-cycle Micro-Mark)
   - Bad Order Slips (`/print/bad-orders`) and Canary Empty-Only (`/print/empty`)
3. **Conductor's Switch List** (`/print/switchlist-half` or `ops switchlist --half-sheet -L ~/my-shelf-layout`):
   - The **4.25" × 11" Half-Sheet** fits neatly in a shirt pocket or clips right to the layout fascia.
4. **Fascia Track Schematic** (`/topology` or `ops topology -f svg -L ~/my-shelf-layout`):
   - Tape a compact printed schematic next to the lead so guest operators know which spur is **Bayview Lumber** vs. **Coastline Cannery**.

---

## Step 8: Running Session #1 & Turning Over Between Sessions

1. **Stage the shelf**: Spot the inbound/outbound/empty cars onto the tracks shown on your **Layout Car Inventory** (`/print/inventory`). Place the remaining cars on the **Interchange Cassette**.
2. **Switch the lead**: Work through the **Switch List** (`SP 1412`), pulling outbound loads (`PFE 41982`, `SP 94821`) and empties (`UP 192410`) to the Interchange Cassette, and spotting inbound loads (`GN 38410`, `ATSF 148220`, `GATX 84120`, `SP 56104`).
3. **If a spur is full**: Slip an **Off-Spot Notice** (`/print/overlays?type=off_spot`) into the front of that car's sleeve and park it on the Runaround / Team Track until the next session.
4. **Between sessions**:
   - Swap out cars on the Interchange Cassette by hand ("the fiddle").
   - Rotate each car's waybill (flip/rotate for 4-cycle Micro-Mark cards, or pull the next waybill from the deck in a 2.5" × 3.5" sleeve) so every car has a fresh movement for Session #2!
