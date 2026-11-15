# opsTools Tutorial: Setting Up Your Layout, Industries & Traffic

This guide walks you through setting up your own model railroad operations using **opsTools**—from defining your freight car roster and layout tracks to configuring **on-layout** and **off-layout** industries, waybills, and switch lists.

---

## 1. Initializing Your Workspace

To start with a clean set of configuration files, run:

```bash
source .venv/bin/activate
ops init my_layout
```

This creates four starter files inside `my_layout/`:
1. `sample_roster.yaml` & `sample_roster.csv` — Your rolling stock (freight cars) in YAML and CSV spreadsheet formats.
2. `sample_layout.yaml` — Your layout stations, tracks, and **on-layout industries**.
3. `sample_traffic.yaml` — Your waybills, **off-layout industries**, empty car movements, and bad orders.

---

## 2. Specifying On-Layout Industries (`sample_layout.yaml`)

On-layout industries are modeled as physical tracks within your stations. Each station has a list of `tracks`, and each track can represent an industry spur, team track, interchange, yard track, passing siding, or staging track.

### Track Types Supported
- `industry`: A dedicated spur serving a specific customer or factory.
- `team`: A public delivery or freight house track where multiple local merchants receive or ship freight.
- `interchange`: A track where cars are exchanged with a connecting railroad.
- `staging`: Fiddle yards, cassettes, or hidden staging tracks representing off-line main-line connections.
- `yard`: Classification, storage, or rip (repair) tracks.
- `siding`: Passing tracks.
- `car_float`: A marine rail barge / float bridge apron (see [CAR_FLOATS.md](CAR_FLOATS.md) for details).

### Example: Defining a Station and Its On-Layout Industries

```yaml
railroad_name: "Southern Pacific - Coast Division"
era: "October 1953"

stations:
  - name: "Santa Maria"
    code: "SMA"
    order: 2
    tracks:
      # 1. Multi-spot Packing House Spur
      - name: "Packing House Spur"
        track_type: "industry"
        capacity_cars: 4
        industry_name: "Santa Maria Citrus & Vegetable Assn"
        commodities_shipped:
          - "Crated Celery"
          - "Lettuce in Ice"
          - "Valencia Oranges"
        commodities_received:
          - "Box Shook"
          - "Paper Wrappers"
          - "Ice"
        spots:
          - name: "Door 1"
            description: "Citrus loading"
          - name: "Door 2"
            description: "Vegetable iced loading"
          - name: "Icing Dock"
            description: "Top icing"

      # 2. Bulk Oil Dealer
      - name: "Union Oil Bulk Plant"
        track_type: "industry"
        capacity_cars: 3
        industry_name: "Union Oil Distributing"
        commodities_received:
          - "Refined Gasoline"
          - "Fuel Oil"
          - "Lubricants"
        spots:
          - name: "Rack 1"
            description: "Gasoline unloading standpipe"
          - name: "Rack 2"
            description: "Fuel oil unloading"

      # 3. Public Team Track (serves multiple local businesses)
      - name: "Team Track"
        track_type: "team"
        capacity_cars: 4
        industry_name: "Public Delivery & Freight House"
        commodities_received:
          - "General Merchandise"
          - "Lumber"
          - "Farm Machinery"
        commodities_shipped:
          - "Bagged Beans"
```

### Configuring Interchanges & Off-Layout Staging

Gateway tracks (`interchange` and `staging`) bridge your on-layout industries with off-layout origins and destinations. By specifying `connecting_railroads` and `junction_name`, the [`OpsEngine`](opstools/engine/ops_engine.py) automatically routes inbound and outbound waybills through the matching gateway track on your switch lists:

1. **Interchange Track (`track_type: "interchange"`)**:
   ```yaml
   - name: "Interchange Track"
     track_type: "interchange"
     capacity_cars: 6
     industry_name: "Santa Maria Valley RR / Santa Fe Interchange"
     connecting_railroads: ["SMV", "ATSF"]
     junction_name: "Guadalupe"
   ```

2. **Off-Layout Staging (`track_type: "staging"`)**:
   Represents hidden staging tracks or cassettes at the ends of your modeled territory:
   ```yaml
   - name: "East Staging (Mainline)"
     track_type: "staging"
     capacity_cars: 12
     industry_name: "SP Coast Mainline / Overland Connections"
     connecting_railroads: ["SP", "UP", "CNW"]
     junction_name: "Ogden"
   ```

> ⛴️ **Modeling a Car Float or Marine Terminal?** See [CAR_FLOATS.md](CAR_FLOATS.md) for configuring `track_type: "car_float"`, multi-track barges, and apron idler flatcars.
> 
> 🚉 **Operating Staging Tracks or "The Mole"?** See [STAGING_GUIDE.md](STAGING_GUIDE.md) for traditional multi-track staging vs. active staging, train blocking, and why waybills never reference staging yards.

#### How Gateway Routing Works on Your Switch Lists
When a waybill's `route` contains one of a gateway track's `connecting_railroads` (e.g., `"ATSF - GUADALUPE - SP"` or `"SP - OGDEN - UP"`):
- **Outbound Cars** (loaded at an on-layout industry and headed off-layout) are picked up from the industry spur and directed to the matching **Interchange** or **Staging** track on the switch list (e.g., `Chicago, IL (To Guadalupe - East Staging (Mainline))`).
- **Inbound Cars** (originating off-layout and headed to an on-layout industry) indicate which gateway they entered from (e.g., `Santa Maria, CA (Ex Guadalupe Interchange Track)`).

---

## 3. Specifying Off-Layout Industries (`sample_traffic.yaml`)

In Tony Thompson's prototype waybill system, **off-layout industries** (shippers and consignees located in distant cities across the country) do not need physical track definitions in `sample_layout.yaml`. Instead, they appear directly on the waybills in `sample_traffic.yaml` as the **origin** (for inbound shipments coming onto your layout) or the **destination** (for outbound shipments leaving your layout).

### Case A: Outbound Shipment (On-Layout Shipper $\rightarrow$ Off-Layout Consignee)
Here, the car is loaded at an **on-layout** industry (`Santa Maria Citrus & Vegetable Assn`) and billed to an **off-layout** consignee (`G. H. Hammond & Co.` in Chicago, IL):

```yaml
waybills:
  - waybill_number: "SP-84102"
    date: "OCT 14 1953"
    origin_road: "SOUTHERN PACIFIC COMPANY"
    origin_station: "Santa Maria, CA"                  # On-layout station
    shipper: "Santa Maria Citrus & Vegetable Assn"     # On-layout industry
    destination_station: "Chicago, IL"                 # Off-layout city & state
    destination_track: "Produce Terminal Track 4"      # Off-layout delivery spot
    consignee: "G. H. Hammond & Co."                   # Off-layout consignee
    route: "SP - OGDEN - UP - CNW"                     # Prototype routing
    commodity: "Crated Celery under Standard Refrigeration"
    car_reporting_marks: "PFE"
    car_number: "41982"
    car_aar_type: "RS"
    weight_lbs: 42500
    special_instructions: "Re-ice to full capacity at all regular icing stations."
```

### Case B: Inbound Shipment (Off-Layout Shipper $\rightarrow$ On-Layout Consignee)
Here, the car originates at an **off-layout** factory (`Deere & Mansur Works` in Moline, IL) and is delivered to an **on-layout** customer (`Valley Farm Implement Co.` at the Santa Maria Team Track):

```yaml
  - waybill_number: "ATSF-21940"
    date: "OCT 12 1953"
    origin_road: "ATCHISON TOPEKA & SANTA FE"
    origin_station: "Moline, IL"                       # Off-layout city & state
    shipper: "Deere & Mansur Works"                    # Off-layout shipper
    destination_station: "Santa Maria, CA"             # On-layout station
    destination_track: "Team Track"                   # On-layout track
    consignee: "Valley Farm Implement Co."             # On-layout consignee
    route: "ATSF - STOCKTON - SP"                      # Prototype routing
    commodity: "Agricultural Implements (Tractors & Plows)"
    car_reporting_marks: "ATSF"
    car_number: "145210"
    car_aar_type: "XM"
    weight_lbs: 38200
    special_instructions: "Block wheels and check tie-down cables."
```

### Multi-Railroad Waybill Typography & Perishable Pink Stock
Following Tony Thompson's prototype waybill practices, `opsTools` automatically varies the visual appearance of each waybill based on its `origin_road` (or `waybill_number` prefix) and car/commodity type—modeled directly after prototype open-sided AAR Standard Forms (such as Southern Pacific Form C.S. 102):

| Originating Railroad (`origin_road`) | AAR Road Code & Header | Form Number | Visual Style |
| :--- | :--- | :--- | :--- |
| **Southern Pacific** (`SP`, `PFE`) | `721 SOUTHERN PACIFIC COMPANY 721` | `Form C.S. 102` | Classic serif header, open-sided AAR grid |
| **Santa Fe** (`ATSF`, `SANTA FE`) | `022 SANTA FE RAILWAY 022` | `Form 504 Std` | Sans-serif header, open-sided AAR grid |
| **Union Pacific** (`UP`, `UNION PACIFIC`) | `802 UNION PACIFIC R.R. CO. 802` | `Form 3102-A` | Bold display header, open-sided AAR grid |
| **Western Pacific** (`WP`, `WESTERN PACIFIC`) | `840 WESTERN PACIFIC R.R. CO. 840` | `Form A.D. 104` | Clean sans-serif header, open-sided AAR grid |
| **Pennsylvania RR** (`PRR`, `PENNSYLVANIA`) | `620 PENNSYLVANIA RAILROAD 620` | `Form A.D. 7101` | Serif header, open-sided AAR grid |
| **New York Central** (`NYC`, `NEW YORK CENTRAL`) | `540 NEW YORK CENTRAL SYSTEM 540` | `Form A.R. 10` | Bold sans-serif header, open-sided AAR grid |
| **Burlington Route** (`CB&Q`, `CBQ`, `BURLINGTON`) | `195 BURLINGTON ROUTE 195` | `Form 14-B` | Classic serif header, open-sided AAR grid |
| **Great Northern** (`GN`, `GREAT NORTHERN`) | `310 GREAT NORTHERN RY. CO. 310` | `Form 1205` | Sans-serif header, open-sided AAR grid |

- **Open-Sided AAR Layout**: Organized with a 50/50 two-column grid (`TO STATION STATE` &bull; `FROM STATION STATE`), full-width `CONSIGNEE AND ADDRESS` and `SHIPPER`, `ROUTE` paired with stacked `AAR CLASS` and `LENGTH/CAPY` sub-boxes, and full-width `COMMODITY` and `INSTRUCTIONS` sections.
- **Sleeve Label Clearance**: The bottom margin (0.42"–0.55") of each waybill is kept unprinted so the sleeve exterior car label never covers any text (with a subtle screen-only dashed guideline that disappears when printed).
- **Perishable Freight Pink Stock**: Any waybill assigned to a refrigerator car (`car_aar_type: "RS"` or `"RP"`) or containing icing/refrigeration instructions is automatically titled **`PERISHABLE WAYBILL`** and printed on authentic **pink paper stock** (`#fdf0f2`). If you use physical pink cardstock or paper, use `ops waybills --separate-perishable` (or the in-browser `Pink Paper` filter) and check the **"Pre-colored Paper"** toggle to save colored ink!

---

## 4. Empty Car Routing & Bad Orders (`sample_traffic.yaml`)

Not every car on a railroad moves under a loaded waybill. `sample_traffic.yaml` also lets you specify:

### Empty Car Waybills (SP Form 151 Canary Stock)
Modeled directly on Southern Pacific Form 151 (`EMPTY CAR BILL`), printed on authentic canary yellow card stock. The form automatically fills either the **`FOR LOADING`** section (to spot an empty car at an on-layout industry) or the **`FOR HOME`** section (to route an empty foreign car toward its home road under Car Service Rules) while leaving the alternate section blank:

```yaml
empty_cars:
  - reporting_marks: "PFE"
    car_number: "66120"
    aar_type: "RS"
    home_road: "PFE"
    home_junction: "Roseville, CA"
    destination_station: "Santa Maria, CA"
    destination_track: "Packing House Spur"
    billing_station: "Guadalupe, CA"
    date: "OCT 15 1953"
    instructions: "Spot at Santa Maria Citrus & Vegetable Assn for vegetable loading."
```

### Bad Order Slips (SP Form 156 Coral Stock)
Modeled after Southern Pacific Form 156 (`BAD ORDER CAR BILL`), printed on coral/salmon stock. Slipped into the clear plastic sleeve in front of the car card when equipment develops a mechanical defect and must be set out to the Rip Track. Features authentic ruled `PROBLEM` lines, `FOR HOME` routing, and personalized handwriting fonts (`Homemade Apple`, `Rock Salt`, `Permanent Marker`) matched consistently to individual car inspectors who sign each bill:

```yaml
bad_orders:
  - reporting_marks: "SP"
    car_number: "53180"
    defect: "Bent brake staff and defective coupler knuckle pin"
    station_set_out: "Guadalupe"
    track: "Rip Track"
    date: "OCT 15 1953"
    inspector: "E. H. Miller, Car Inspector"
```

---

## 5. Defining Your Freight Car Roster (`sample_roster.yaml` or `.csv`)

Each car in `sample_roster.yaml` (or a spreadsheet exported to `.csv` such as [`sample_roster.csv`](opstools/data/sample_roster.csv)) generates a 2.5" x 3.5" sleeve backer card (or 1" x 2-5/8" Avery Presta 94200 / 5160 bottom sleeve label):

```yaml
cars:
  - reporting_marks: "SP"
    car_number: "94821"
    aar_type: "XM"                                     # XM=Boxcar, RS=Reefer, TM=Tank, GS=Gondola, FM=Flat
    length: 40
    car_type_desc: "40ft Steel Boxcar (Class B-50-24)"
    color: "Boxcar Red"
    notes: "Overhanging diagonal roof, 6ft Youngstown door"
    home_road: "SP"
    home_division: "Coast Division"
    built_date: "BLT 4-48"
    capacity_tons: 50
```

### Importing from a Spreadsheet (`.csv`)
If you keep your roster or waybills in Excel, Apple Numbers, Google Sheets, or JMRI OperationsPro, you can either render cards/waybills directly from your `.csv` or convert them to YAML:

```bash
# Render sleeve backers or waybills directly from CSV files
ops cards backer --roster my_layout/sample_roster.csv --output output/backers.html
ops waybills --traffic my_waybills.csv --output output/waybills.html

# Convert a CSV roster or waybill sheet to YAML
ops import roster-csv my_layout/sample_roster.csv --yaml-out my_layout/roster.yaml
ops import waybills-csv my_waybills.csv --yaml-out my_layout/traffic.yaml
```

The CSV importer recognizes common spreadsheet column headers automatically (case-insensitive):
- **Roster CSV columns**: `reporting_marks` (or `Road`, `Marks`, `Initials`), `car_number` (or `Number`, `Road Number`), `aar_type` (or `Type`, `AAR`, `Kind`), `length` (or `Len`), `car_type_desc` (or `Description`, `Class`), `color` (or `Paint`), `notes` (or `Remarks`, `Comments`), `home_road` (or `Owner`), `home_division` (or `Division`, `Pool`), `built_date` (or `Built`, `BLT`), and `capacity_tons` (or `Capacity`, `Tons`).
- **Waybills CSV columns**: `waybill_number` (or `WB No`), `date`, `origin_road` (or `Carrier`, `Railroad`), `origin_station` (or `From`, `Origin`), `shipper` (or `Sender`), `destination_station` (or `To`, `Destination`), `destination_track` (or `Track`, `Spot`), `consignee` (or `Receiver`), `route` (or `Via`), `commodity` (or `Lading`, `Cargo`), `car_reporting_marks`, `car_number`, `car_aar_type` (or `AAR`, `Type`), `weight_lbs` (or `Weight`), and `special_instructions` (or `Notes`, `Remarks`).

---

## 6. Generating Your Paperwork & Switch Lists

Once you have edited your YAML files, generate your printable HTML sheets:

```bash
# 1. Car Card Sleeve Backers (2.5" x 3.5", 9 per page)
ops cards backer -r my_layout/sample_roster.yaml -o output/backers.html

# 2. Loaded AAR Waybills (2.5" x 3.5" sleeves, 9 per page)
# (Print all together, or separate for white vs physical pink paper)
ops waybills -t my_layout/sample_traffic.yaml -o output/waybills.html
ops waybills -t my_layout/sample_traffic.yaml --separate-perishable -o output/waybills.html

# 2b. Micro-Mark Pocket Waybills (2" x 3" pockets)
ops waybills -t my_layout/sample_traffic.yaml --micromark -o output/micromark_waybills.html
ops waybills -t my_layout/sample_traffic.yaml --four-cycle -o output/micromark_4cycle.html
ops waybills -t my_layout/sample_traffic.yaml --four-cycle --double-sided -o output/micromark_4cycle_duplex.html

# 3. Empty Car Bills & Bad Order Slips (2.5" x 3.5" or 2" x 3" Micro-Mark)
ops empty-bills -t my_layout/sample_traffic.yaml -o output/empty_bills.html
ops empty-bills -t my_layout/sample_traffic.yaml --micromark -o output/micromark_empty_bills.html
ops bad-orders -t my_layout/sample_traffic.yaml -o output/bad_orders.html

# 4. Conductor Switch List (Full Sheet or Timetable Half-Sheet)
ops switchlist \
  -l my_layout/sample_layout.yaml \
  -r my_layout/sample_roster.yaml \
  -t my_layout/sample_traffic.yaml \
  --train "Extra 2788 West (Local 502)" \
  --engine "SP 2788 (2-8-0)" \
  --conductor "J. D. Thompson" \
  --half-sheet \
  -o output/switch_list_half.html
```

---

## 7. Using the OpSIG Industry Database (40,000+ Real Off-Layout Industries)

Instead of manually inventing every off-layout shipper and consignee in `sample_traffic.yaml`, `opsTools` can pull directly from the [Operations SIG Industry Database](https://www.opsig.org/resources/industryDB)—a directory of over 40,000 real North American industries compiled by model railroaders and historians.

### Understanding the OpSIG Regions
The OpSIG database is divided into four regional tab-separated files (`~10,000` industries each):
| Region Code | File Name | States / Provinces Covered |
| :--- | :--- | :--- |
| `est` | `OpSigEST.txt` | ME, NH, VT, MA, CT, RI, NY, NJ, PA, DE, MD, DC, MI |
| `mwc` | `OpSigMWC.txt` | OH, IN, IL, WI, MN, ND, SD, NE, IA |
| `sth` | `OpSigSTH.txt` | VA, NC, SC, GA, FL, AL, MS, KY, TN, WV, MO, AR, LA, TX, OK, KS, plus Mexico (`MX`) |
| `wst` | `OpSigWST.txt` | WA, OR, ID, MT, WY, AK, CO, NM, UT, AZ, NV, CA, plus all of Canada |

> **Note:** `opsTools` comes bundled with a starter 1950s dataset ([`sample_opsig_db.txt`](opstools/data/sample_opsig_db.txt)) so you can test `ops opsig` commands immediately offline before downloading the full regional files.

---

### Step A: Download Regional OpSIG Database Files
Use `ops opsig fetch` to download one or all regional files from `opsig.org` into your local `.opsig_cache/` directory:

```bash
# Download Western US & Canada (~10,000 industries)
ops opsig fetch --region wst

# Download Midwest (~10,000 industries)
ops opsig fetch --region mwc

# Or download all 4 North American regions (~40,000 industries)
ops opsig fetch --region all
```

Once downloaded to `.opsig_cache/`, all subsequent `ops opsig` commands automatically use your cached regional files. You can also pass your own downloaded or customized OpSIG TSV file at any time using `--file /path/to/OpSigWST.txt`.

---

### Step B: Search for Prototype Shippers & Consignees
Use `ops opsig search` to explore off-layout customers to pair with your layout's industries. You can filter by:
- `--commodity` / `-c`: Commodity keyword (e.g. `"Lumber"`, `"Celery"`, `"Gasoline"`, `"Machinery"`, `"Grain"`)
- `--direction` / `-d`: `S` (Ships / Origin) or `R` (Receives / Consignee)
- `--state` / `-s`: Two-letter State or Province code (e.g. `CA`, `OR`, `IL`, `PA`)
- `--railroad` / `-r`: Serving railroad reporting mark (e.g. `SP`, `UP`, `ATSF`, `PRR`)
- `--max-year` / `--min-year`: Era filter (normalizes 2-digit years like `50` to `1950` so `--max-year 1960` excludes modern-era listings)
- `--include-model-rr`: By default, model railroads in the OpSIG database (marked with a trailing `*`) are excluded so only prototype industries are returned. Pass `--include-model-rr` to include them.
- `--limit` / `-n`: Maximum rows to display (default `25`).

#### Example Searches:

```bash
# 1. Find 1950s prototype Lumber shippers (origins for inbound lumber to your team track)
ops opsig search --commodity "Lumber" --direction S --max-year 1960

# 2. Find East Coast & Midwest receivers for your layout's outbound Celery/Produce
ops opsig search --commodity "Celery" --direction R
```

Example output:
```text
Found 4 matching OpSIG industries (out of 22 loaded):

ERA    DIR  RR       LOCATION               INDUSTRY                         COMMODITY
---------------------------------------------------------------------------------------------------------
53     R    ATSF     Chicago, IL            Chicago Produce Terminal         Lettuce, celery, oranges, fresh vegetables, produce
50     R    CMStP&P  Chicago, IL            Fulton Market Cold Storage       Produce, celery, lettuce, frozen foods
52     R    PRR      Pittsburgh, PA         A&P National Produce Div         Valencia oranges, citrus, celery, lettuce
54     R    NYC      Cincinnati, OH         Kroger Grocery & Baking          Oranges, celery, lettuce, canned goods, beans
```

---

### Step C: Auto-Generate Waybills Paired with Your On-Layout Industries
Instead of copying and pasting records manually, `ops opsig generate-waybills` automatically connects your layout to the OpSIG database:

1. **Reads Your On-Layout Tracks (`sample_layout.yaml`)**: Inspects every `industry`, `team`, `interchange`, and `car_float` track and looks at its `commodities_shipped` and `commodities_received` lists.
2. **Matches Off-Layout Partners & Gateway Junctions**:
   - For each **on-layout commodity shipped** (e.g., `"Crated Celery"` from Santa Maria Packing House), it searches OpSIG for an **off-layout receiver (`R`)** of that commodity and creates an **outbound** waybill.
   - For each **on-layout commodity received** (e.g., `"Farm Machinery"` or `"Lumber"` at the Santa Maria Team Track), it searches OpSIG for an **off-layout shipper (`S`)** of that commodity and creates an **inbound** waybill.
   - If the off-layout industry's serving railroad matches `connecting_railroads` on one of your layout's `interchange`, `car_float`, or `staging` tracks, its `junction_name` is automatically inserted into the waybill `route` (e.g., `ATSF - STOCKTON - SP`).
3. **Infers AAR Car Type & Selects From Your Roster**:
   - Produce / Citrus / Meat / Ice $\rightarrow$ `RS` (Refrigerator Car)
   - Gasoline / Fuel Oil / Chemicals / LPG $\rightarrow$ `TM` (Tank Car)
   - Machinery / Tractors / Implements $\rightarrow$ `FM` (Flat Car)
   - Grain / Flour / Cement / Pellets $\rightarrow$ `LO` or `XM`
   - Gravel / Sand / Scrap / Beets $\rightarrow$ `GS` (Gondola)
   - Lumber / Box Shook / Merchandise $\rightarrow$ `XM` (Boxcar)
   - Matches the inferred AAR type to an available car in your `sample_roster.yaml`.

```bash
ops opsig generate-waybills \
  --layout my_layout/sample_layout.yaml \
  --roster my_layout/sample_roster.yaml \
  --count 9 \
  --max-year 1960 \
  --seed 42 \
  --yaml-out my_layout/opsig_traffic.yaml \
  --output output/opsig_waybills.html
```

- `--output output/opsig_waybills.html` renders a ready-to-print 3x3 sheet of 9 prototype waybills sized for your 2.5" x 3.5" baseball card sleeves.
- `--yaml-out my_layout/opsig_traffic.yaml` saves the generated waybills as a standard traffic YAML file so you can edit them or feed them straight into `ops switchlist`!

---

### Step D: Generate a Train Switch List from Your OpSIG Traffic
Once `opsig_traffic.yaml` is created, generate a matching Southern Pacific Form 2603 Conductor's Switch List for those exact OpSIG shipments:

```bash
ops switchlist \
  --layout my_layout/sample_layout.yaml \
  --roster my_layout/sample_roster.yaml \
  --traffic my_layout/opsig_traffic.yaml \
  --train "Extra 2788 West (Local 502)" \
  --output output/opsig_switch_list.html
```

---

## 8. Physical Supplies, Sleeve Labels & Car Card Assembly

`opsTools` uses a modern baseball card sleeve system that eliminates folded paper pockets, stapling, and tape:

```text
+-----------------------------------+
| SP 124089                [XM]     |  <-- Permanent Card Backer (2.5" x 3.5")
| 40ft Steel Boxcar (Class B-50-24) |      Inside clear sleeve
| 40ft * 50 Ton * Boxcar Red        |
+-----------------------------------+
|                                   |
|      [ WAYBILL INSERT ]           |  <-- Slipped in and out during ops
|      Shipper: Butte County Rice   |      (Prototype Waybill, Empty Bill,
|      Consignee: Golden State Groc |       or Bad Order slip)
|                                   |
+-----------------------------------+
| SP 124089                 [XM]    |  <-- Adhesive Label (Avery Presta 94200)
+-----------------------------------+      Applied to bottom outside of sleeve
```

### Recommended Supplies

1. **Clear Card Sleeves (2.5" x 3.5")**:
   - Standard 2.5" x 3.5" clear plastic trading card sleeves (often called "penny sleeves" or clear deck protectors by **Ultra-PRO**, **BCW**, or **Dragon Shield**).
   - Clear on both front and back.
2. **Sleeve Bottom Labels**:
   - **Template**: **Avery Presta 94200** (or standard **Avery 5160 / 8160** compatible sheets).
   - **Dimensions**: **1" x 2-5/8"** rectangle labels with 0.1" (7.2pt) rounded corners, arranged in 3 columns of 10 rows (30 labels per 8.5" x 11" sheet).
   - **Label Material Options**:
     - **Glossy Clear Labels** (e.g., Avery Presta 94200 Clear / Avery 18660 / 15660): **Highly recommended!** When applied to the bottom front exterior of the clear sleeve, the car marks and AAR badge appear to be printed directly on the sleeve, allowing whatever is behind or inside to show cleanly.
     - **Matte White Labels** (e.g., Avery 5160 / 8160 / Presta 94200 White): Opaque labels providing high contrast text on the sleeve.
   - **Text Layout**:
     - Features a left-aligned, single-spaced car ID in large typewriter text (e.g. `SP 94821` at 19pt) and a right-aligned boxed AAR mechanical badge (e.g. `[XM]`), vertically centered along the bottom edge of the label so it is legible at a glance when cards are filed in staging or caboose boxes.
3. **Cardstock for Backers**:
   - 65 lb to 110 lb white cardstock (Letter size 8.5" x 11").
   - Cut along the dashed hairlines to 2.5" x 3.5" (9 per sheet).
4. **Waybill & Slip Papers**:
   - **Loaded Waybills (`ops waybills`)**: Standard 20–24 lb bond paper or 65 lb light cardstock. The bottom margin is kept clear of text, ensuring the sleeve label remains completely visible.
   - **Empty Car Waybills (`ops empty-bills`)**: Canary / yellow 20–24 lb paper (prototype SP Form 151).
   - **Bad Order Slips (`ops bad-orders`)**: Coral / pink / salmon paper (prototype SP Form 156).

---

### Step-by-Step Assembly

1. **Generate and Print Backers**:
   ```bash
   ops cards backer --output output/sleeve_backers.html
   ```
   Print on white cardstock (Scale: 100% / Actual Size, Enable Background Graphics). Cut cards out and slip one into each plastic sleeve. This stays in the sleeve permanently.

2. **Generate and Print Sleeve Labels**:
   ```bash
   ops cards label --output output/sleeve_labels.html
   ```
   - Print onto your Avery Presta 94200 or 5160 label sheet.
   - *Tip:* Check the **"Print with Alignment Outlines"** toggle in the browser toolbar if you want to test alignment on plain paper before feeding pre-cut label stock into your printer.
   - Peel each label and stick it across the bottom front of the matching car's sleeve.

3. **Generate and Insert Waybills**:
   ```bash
   # Loaded waybills (all together or separated for white vs pink paper)
   ops waybills --output output/prototype_waybills.html
   ops waybills --separate-perishable --output output/prototype_waybills.html

   # Empty car bills (canary yellow stock) & bad order slips (coral stock)
   ops empty-bills --output output/empty_car_bills.html
   ops bad-orders --output output/bad_order_slips.html
   ```
   Print on bond paper or light cardstock, cut out, and slip into the top opening of the sleeve in front of the backer card. When the car delivers or moves empty, simply swap or cycle the insert!

   - **Printing on Physical Colored Paper Stock**:
     - **Canary Yellow Paper**: When feeding canary yellow paper for `empty_car_bills.html`, check the **"Pre-colored Canary Paper (Plain Background)"** box in the toolbar so yellow toner isn't printed on yellow paper.
     - **Coral / Salmon Paper**: When feeding coral paper for `bad_order_slips.html`, check **"Pre-colored Coral Paper (Plain Background)"**.
     - **Pink Paper for Perishables**: When printing `prototype_waybills_perishable.html` on pink stock, check **"Pre-colored Paper (Plain Background)"** or use the **Pink Paper** button in the waybill toolbar.

---

## 9. Multi-Waybill Cycles & Waybill Stacking per Car

One of the great advantages of Tony Thompson's baseball card sleeve system is that clear plastic sleeves comfortably hold **3 to 5 paper waybills** stacked together. This enables rich, session-to-session traffic turnover without needing complex card boxes or re-filing between operating sessions.

```text
+------------------------------------+
| SP 94821                  [XM]     |  <-- Permanent Card Backer (stays at back)
+------------------------------------+
|                                    |
|   [ WAYBILL #1: INBOUND LUMBER ]   |  <-- Active Front Waybill (Visible)
|   From: Eugene, OR                 |
|   To: Santa Maria Team Track       |
|                                    |
|   - - - - - - - - - - - - - - -    |
|   [ Waybill #2: Outbound Beans ]   |  <-- Stacked behind #1 inside the sleeve
|   [ Waybill #3: Inbound Wire   ]   |
|   [ Waybill #4: Form 151 Empty ]   |
|                                    |
+------------------------------------+
| SP 94821                  [XM]     |  <-- Bottom Sleeve Label (Always Visible)
+------------------------------------+
```

### How Session-to-Session Turnover Works

1. **During the Session**: Train crews and conductors read only the front-most waybill in the sleeve.
2. **At Destination Spot**: The crew spots the car at its assigned industry or team track spot.
3. **Between Sessions**: The conductor or yardmaster pulls the active front waybill out of the sleeve and slides it to the **very back of the stack** (right in front of the card backer).
4. **Next Session**: The next waybill in the sequence is now at the front and immediately visible for the upcoming operating session!

---

### Operational Stacking Patterns

#### Pattern A: Deck of Varied Shipments per Car (Preferred & Recommended)

For most model railroad operations, assigning a **deck of 3 to 6 varied shipments per car** is strongly preferred over rigid loops:

- **Prototypical Realism**: In real railroading, freight cars do not run in predictable four-step merry-go-round loops. An `XM` boxcar might carry kiln-dried lumber one week, crated merchandise three weeks later, bagged fertilizer next, and auto parts after that.
- **Eliminates Repetition**: Operators can't "memorize" train makeups or guess the next destination. Each session presents fresh switching moves and routing decisions.
- **Zero Card-Box Sorting**: The entire deck stays safely inside the car's clear plastic sleeve. When a car is spotted at an industry, the conductor or yardmaster simply slides the active waybill to the back of the stack (immediately in front of the backer card).
- **AAR Mechanical Type Matching**: Waybills in the deck are matched to the car's AAR designation:
  - **Refrigerator Car (`RS`)**: Fresh vegetables to Chicago, citrus to New York, return produce to local grocery, inbound ice/salt.
  - **Tank Car (`TM`)**: Aviation gasoline, fuel oil, asphalt, solvent, empty return to refinery.
  - **Boxcar (`XM`)**: Finished lumber, farm implements, canned goods, bagged sugar, newsprint.
  - **Gondola / Flatcar (`GS` / `FM`)**: Structural steel, pipe, tractors, lumber, machinery.

#### Pattern B: Closed 4-Cycle Waybills for Micro-Mark Pockets (`2.0" x 3.0"`)

If you use traditional **2.0" x 3.0" Micro-Mark car card pockets** (or prefer rotating four-sided cards instead of stacked single-move inserts), `opsTools` can pair sequential shipments per car into **4-cycle waybills** supporting two print workflows:

- **Foldover 4-Cycle (`ops waybills --four-cycle` / `/print/waybills-4cycle`)**: Prints 6 cards per Letter page (`4.0" x 3.0"` unfolded). Cycles 1–2 sit on the left half and inverted Cycles 3–4 on the right half; cut the outer dashed box and fold vertically along the center fold line to fit a 2.0" x 3.0" pocket.
- **Double-Sided Duplex 4-Cycle (`ops waybills --four-cycle --double-sided` / `/print/waybills-4cycle-duplex`)**: Prints 12 cards per sheet in a 4x3 grid (Cycles 1–2 on the front page, horizontally mirrored Cycles 3–4 on the back page). Choose **"Flip on Long Edge"** in your printer's duplex dialog so front and back cycles align cleanly when cut.

Single-move 2.0" x 3.0" waybills (`--micromark` / `/print/waybills-micromark`) and empty car bills (`ops empty-bills --micromark` / `/print/empty-micromark`) are also available in a 4x3 grid (12 per sheet):

- **Cycle 1 (Inbound Load)**: Off-layout shipper delivers raw materials to an on-layout industry.
- **Cycle 2 (Outbound Load)**: On-layout industry ships finished products to an off-layout consignee.
- **Cycle 3 (Secondary Move)**: Inbound load to a team track or local industry.
- **Cycle 4 (Empty Return)**: Car returns to home road under car service rules (SP Form 151).

---

### Example: Defining a Varied Shipment Deck (`sample_traffic.yaml`)

To assign a varied deck to a car, define multiple `waybill` entries matching the car's reporting marks and number, labeling the deck or cycle number in `waybill_number`:

```yaml
waybills:
  # SP 94821 (40ft XM Boxcar) - Shipment #1: Inbound lumber load
  - waybill_number: "SP-84101 (Deck #1)"
    date: "OCT 12 1953"
    origin_road: "SOUTHERN PACIFIC"
    origin_station: "Eugene, OR"
    shipper: "Booth-Kelly Lumber Co."
    destination_station: "Santa Maria, CA"
    destination_track: "Team Track"
    consignee: "Santa Maria Valley Lumber"
    route: "SP"
    commodity: "Rough Green Douglas Fir Lumber"
    car_reporting_marks: "SP"
    car_number: "94821"
    car_aar_type: "XM"
    weight_lbs: 48500

  # SP 94821 - Shipment #2: Outbound dried bean shipment
  - waybill_number: "SP-84102 (Deck #2)"
    date: "OCT 14 1953"
    origin_road: "SOUTHERN PACIFIC"
    origin_station: "Santa Maria, CA"
    shipper: "Santa Maria Valley Growers"
    destination_station: "New Orleans, LA"
    consignee: "Gulf Coast Wholesale Grocery"
    route: "SP - SUNSET ROUTE - T&NO"
    commodity: "Bagged Small White Beans"
    car_reporting_marks: "SP"
    car_number: "94821"
    car_aar_type: "XM"
    weight_lbs: 51200

  # SP 94821 - Shipment #3: Inbound wire fencing & nails
  - waybill_number: "PRR-31904 (Deck #3)"
    date: "OCT 16 1953"
    origin_road: "PENNSYLVANIA RAILROAD"
    origin_station: "Steelton, PA"
    shipper: "Bethlehem Steel Co."
    destination_station: "Santa Maria, CA"
    destination_track: "Team Track"
    consignee: "Valley Farm Supply"
    route: "PRR - CHICAGO - UP - OGDEN - SP"
    commodity: "Woven Wire Fencing & Nails"
    car_reporting_marks: "SP"
    car_number: "94821"
    car_aar_type: "XM"
    weight_lbs: 44000
```

When you render waybills via `ops waybills --output output/prototype_waybills.html`, all three waybills are printed on the 3x3 sheet ready to be cut and inserted together into `SP 94821`'s clear plastic sleeve!

---

### Generating Varied Shipment Decks Automatically from OpSIG

Rather than typing out dozens of waybills by hand, you can use the OpSIG industry integration to automatically generate a complete session rotation deck for **every car in your roster**:

```bash
ops opsig generate-waybills \
  --layout opstools/data/sample_layout.yaml \
  --roster opstools/data/sample_roster.yaml \
  --per-car 4 \
  --yaml-out output/varied_decks.yaml \
  --output output/varied_waybills.html \
  --perishable-output output/varied_perishable_waybills.html \
  --empty-output output/varied_empty_bills.html
```

The `--per-car 4` option inspects each car's AAR mechanical classification (`XM`, `RS`, `TM`, etc.), finds compatible layout shippers/receivers, and pairs them with authentic prototype industries from the OpSIG database:
1. **Standard Freight Waybills (`varied_waybills.html`)**: Generates unique prototype loaded waybills for boxcars, gondolas, flats, and tank cars (labeled `Deck #1` through `Deck #3`) formatted for standard **White paper**.
2. **Perishable Reefer Waybills (`varied_perishable_waybills.html`)**: Automatically routes reefer shipments (`RS`/`RP`) to a dedicated file formatted for physical **Pink paper** stock.
3. **Empty Car Bills (`varied_empty_bills.html`)**: Automatically includes 1 authentic Southern Pacific Form 151 Empty Car Bill per car (`Deck #4`) formatted for **Canary yellow paper**:
   - **Foreign Road Cars** (e.g. ATSF, PRR, UP, GN): Routed **FOR HOME** via layout interchange or staging tracks under Car Service Rules.
   - **Home Road & Specialized Cars** (e.g. SP, PFE): Routed **FOR LOADING** to an on-layout packing house, oil rack, or team track.
4. **Three-Way Paper Separation**: Automatically separates your print jobs into White (standard), Pink (perishable), and Canary (empty) HTML files so you can feed physical colored paper stock to your monochrome or laser printer without needing a color printer!
5. **Complete Traffic YAML**: All loaded waybills (standard and perishable) and empty car bills are written directly into `output/varied_decks.yaml`.

---

## 10. Operating Session Dispatching & Yardmaster Reports

### Configuring Scheduled Trains (`sample_layout.yaml`)

You can define multiple trains in your layout configuration so that each train crew receives paperwork tailored specifically to the stations and tracks they work:

```yaml
trains:
  - name: "SP Local 501 (Santa Maria Turn)"
    description: "Morning local freight from Guadalupe to Santa Maria and return"
    engine: "SP 2788 (Consolidation 2-8-0)"
    caboose: "SP 1024"
    conductor: "J. D. Thompson"
    engineer: "W. C. Myers"
    staging_track: "West Staging Track 1 (Mole)"
    departure_time: "07:30 AM"
    arrival_time: "11:45 AM"
    direction: "WESTBOUND"
    stations: ["Guadalupe", "Santa Maria"]

  - name: "SP Local 502 (Surf Branch Freight)"
    description: "Way freight serving Surf Team Track and main line passing siding setouts"
    engine: "SP 2831 (Consolidation 2-8-0)"
    caboose: "SP 1088"
    conductor: "H. A. Davis"
    engineer: "G. R. Adams"
    staging_track: "West Staging Track 2 (Mole)"
    departure_time: "08:15 AM"
    arrival_time: "12:30 PM"
    direction: "EASTBOUND"
    stations: ["Guadalupe", "Surf"]

  - name: "Guadalupe Yard Switcher (Job 101)"
    description: "Classifies inbound mainline and SMV interchange cuts; spots Rip Track and makes up outbound local turns"
    engine: "SP 1004 (Alco S-2)"
    caboose: "SP 1010"
    conductor: "R. M. Martinez"
    engineer: "E. V. Kelly"
    stations: ["Guadalupe"]
```

### Generating Switch List Packets (`ops switchlist --all`)

Print a complete packet containing switch lists for all scheduled trains in a single operation:

```bash
# Full-sheet multi-train packet with page breaks
ops switchlist --all --output output/switch_lists_all.html

# Tall & narrow timetable format (4.25" x 11", 2 side-by-side per page)
ops switchlist --all --half-sheet --output output/switch_lists_half.html

# Individual train list
ops switchlist --train "Local 501" --output output/switch_list_501.html
```

### Yardmaster's Classification Sheet (`ops yardlist`)

For yard operators managing classification yards, `ops yardlist` renders an authentic **Southern Pacific Form 2605 (YARDMASTER'S REPORT OF CARS & CLASSIFICATION SHEET)**:

```bash
ops yardlist --station "Guadalupe" --output output/yard_list.html
```

- **Track Inventory**: Shows each classification track, interchange, staging, and rip track alongside its car capacity and real-time car count.
- **Classification Cut List**: Lists every inbound cut, assigned yard track, outbound destination block, and defect notes for the yard switching crew.

---

## 11. Marine Car Float Operations & Active Staging (The Mole)

> [!IMPORTANT]
> **The Cardinal Rule of Prototype Operations**: Waybills must **never** reference a staging yard, "The Mole", or off-layout staging track as a location. Waybills represent real-world shipping contracts between authentic prototype shippers and consignees (e.g. *Eugene, OR* &rarr; *Santa Maria, CA*). Staging exists purely as an operational gateway on the layout. For an in-depth guide on traditional multi-track staging vs. active staging, see [STAGING_GUIDE.md](STAGING_GUIDE.md).

### Marine Car Float Transfer Manifest (`ops float-manifest`)

Car floats are marine barges fitted with tracks (typically 2 or 3 tracks) used to transport railroad cars across waterways (such as San Francisco Bay, New York Harbor, or Norfolk). Because weight imbalance can cause a barge to list or capsize, car float switching requires strict safety paperwork.

You can configure scheduled marine transfers in `sample_layout.yaml` using the `marine_transfers:` list:

```yaml
marine_transfers:
  - transfer_id: "F-101"
    name: "Morning Richmond Transfer (Santa Fe)"
    float_name: "ATSF Barge No. 5"
    tugboat: "Tug 'Paul P. Hastings'"
    apron_track: "China Basin Float Slip"
    connecting_railroads: ["ATSF"]
    origin_terminal: "Richmond Yard, CA"
    destination_terminal: "Richmond Yard, CA"
    arrival_time: "07:30 AM"
    departure_time: "08:45 AM"
    capacity_cars: 8

  - transfer_id: "F-102"
    name: "Mid-Day Oakland Transfer (Western Pacific)"
    float_name: "WP Float No. 2"
    tugboat: "Tug 'Sea Wolf'"
    apron_track: "China Basin Float Slip"
    connecting_railroads: ["WP"]
    origin_terminal: "Oakland Yard, CA"
    destination_terminal: "Oakland Yard, CA"
    arrival_time: "11:15 AM"
    departure_time: "12:30 PM"
    capacity_cars: 8
```

Generate Form 3201 transfer manifests using `ops float-manifest`:

```bash
# Specific scheduled marine transfer (e.g. ATSF Richmond)
ops float-manifest --transfer F-101 --output output/manifest_f101.html

# Multi-page packet for all scheduled marine transfers across the session
ops float-manifest --all --output output/car_float_packet.html
```

- **Multi-Track Barge Loading Grid**: Displays cars separated into Port Track (West) and Starboard Track (East) cuts with positions from inshore/apron to barge end.
- **Gross Tonnage Balance Verification**: Computes total weight on Port and Starboard sides. If the weight delta exceeds marine safety limits (&gt; 15.0 tons), a prominent warning badge alerts the yard crew to re-trim the barge before towing.
- **Reach / Idler Flatcar Warnings**: Alerts crews that locomotives must never run onto the floating apron and mandates the use of reach flatcars.
- **Prototypical 4-Step Unloading / Loading Sequence**:
  1. Pull outer Port track cut (half-cut) using reach cars.
  2. Pull all cars from Starboard track to relieve lateral list.
  3. Pull remaining inner Port track cars to clear the barge.
  4. Shove outbound cuts in reverse sequence (inner Port &rarr; Starboard &rarr; outer Port).

---

### Active Staging Lineup & Turnover Sheet (`ops active-staging`)

In model railroad operations, an **Active Staging Yard** connects your modeled world with off-layout destinations. In hobby operating circles, this role is affectionately known as **"The Mole"**, paying homage to John Armstrong's seminal article *"The Mole: Secret Agent of Staging"* (*Model Railroader*, December 1978, later collected in *Track Planning for Realistic Operation*).

The Active Staging Yardmaster manages arriving and departing trains, power servicing, block cuts, and car sleeve rotation between operating sessions:

```bash
# Primary command
ops active-staging --output output/active_staging_sheet.html

# Short aliases also supported
ops staging
ops mole-sheet
```

- **Staging Track Lineup**: Track-by-track lineup for all staging tracks showing assigned train symbol, departure time, timetable direction, locomotive power, and caboose.
- **Block Order from Head-End to Rear**: Sequential listing of cars in train makeup order (station-by-station blocks) from the locomotive to the caboose.
- **Between-Session Turnover Checklist**: An interactive and printable checklist for the staging yardmaster:
  - `[ ]` Inbound train verified: All cars accounted for on lineup.
  - `[ ]` Card sleeve turnover: Rotate active waybill to rear of deck inside sleeve.
  - `[ ]` Bad order check: Set out defective cars to staging rip track.
  - `[ ]` Power & caboose turned / serviced for outbound run.
  - `[ ]` Outbound sleeve packet banded and placed in staging train box.

---

## 12. Timetable & Train Order (TT&TO) Dispatching Paperwork

In prototype railroading prior to radio dispatching and Direct Traffic Control (DTC) or Centralized Traffic Control (CTC), trains operated under the **Timetable and Train Order (TT&TO)** system. Under TT&TO:
1. **The Employee Timetable (ETT)** establishes standard operating schedules, train superiorities by class and direction, station mileposts, passing siding capacities, and station facilities.
2. **Train Orders (SP Form 19)** are issued by the Train Dispatcher to authorize movements contrary to or not provided for in the timetable (such as running Extra trains, advancing inferior trains, establishing meeting points, or annulling scheduled trains).
3. **The Station Operator** copies train orders dictated over the wire or telephone, hangs train order signals ("board red"), and delivers the orders to passing train crews along with an authorizing **Clearance Card (Form A)**.
4. **The Dispatcher's Train Sheet (SP Form 2611)** serves as the dispatcher's master legal ledger, recording station-by-station "OS" (*On Sheet* or *Order of Station*) departure and arrival reports phoned in by operators along the line.

`opsTools` includes a complete suite of prototypical TT&TO paperwork designed for operating sessions.

---

### Step A: Configuring Stations and Trains for Timetable Operations

Era-wide settings live at the top of `sample_layout.yaml` and flow into every piece of paperwork (switch lists, manifests, timetable, train sheet, clearance cards). Each can still be overridden per run with `--date` / `--dispatcher`:

```yaml
railroad_name: "Southern Pacific - Coast Division"
era: "October 1953"
session_date: "OCTOBER 15, 1953"      # default date printed on paperwork
division_name: "Coast Division"
chief_dispatcher: "J. B. Barnes"
```

In `sample_layout.yaml`, stations and trains are enriched with prototypical TT&TO metadata:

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

---

## 13. Layout Topology & Track Schematic (`ops topology`)

`opsTools` can generate an operational diagram and track schematic directly from your `sample_layout.yaml`:

```bash
# Interactive HTML schematic page (with route statistics & embedded SVG)
ops topology --output output/layout_topology.html

# Standalone vector SVG track chart
ops topology --format svg --output output/layout_topology.svg

# Mermaid flowchart source for docs / Markdown
ops topology --format mermaid --output output/layout_topology.mmd

# Short aliases
ops schematic
ops track-chart
```

Or view it live in the local web app at [`http://localhost:8000/topology`](http://localhost:8000/topology) (with one-click SVG and Mermaid downloads). The schematic highlights **Active Staging ("The Mole")** tracks, **Interchanges**, and **Marine Car Float slips** along your modeled corridor.





