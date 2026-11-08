# opsTools Tutorial: Setting Up Your Layout, Industries & Traffic

This guide walks you through setting up your own model railroad operations using **opsTools**—from defining your freight car roster and layout tracks to configuring **on-layout** and **off-layout** industries, waybills, and switch lists.

---

## 1. Initializing Your Workspace

To start with a clean set of configuration files, run:

```bash
source .venv/bin/activate
ops init my_layout
```

This creates three YAML files inside `my_layout/`:
1. `sample_roster.yaml` — Your rolling stock (freight cars).
2. `sample_layout.yaml` — Your layout stations, tracks, and **on-layout industries**.
3. `sample_traffic.yaml` — Your waybills, **off-layout industries**, empty car movements, and bad orders.

---

## 2. Specifying On-Layout Industries (`sample_layout.yaml`)

On-layout industries are modeled as physical tracks within your stations. Each station has a list of `tracks`, and each track can represent an industry spur, team track, interchange, yard track, passing siding, or staging track.

### Track Types Supported
- `industry`: A dedicated spur serving a specific customer or factory.
- `team`: A public delivery or freight house track where multiple local merchants receive or ship freight.
- `interchange`: A track where cars are exchanged with a connecting railroad.
- `car_float`: A marine rail barge / float bridge apron serving connecting railroads or waterfront terminals.
- `staging`: Fiddle yards, cassettes, or hidden staging tracks representing off-line main-line connections.
- `yard`: Classification, storage, or rip (repair) tracks.
- `siding`: Passing tracks.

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
      - name: "House Track / Team Track"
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

### Configuring Interchanges, Car Floats & Off-Layout Staging

Gateway tracks (`interchange`, `car_float`, and `staging`) bridge your on-layout industries with off-layout origins and destinations. By specifying `connecting_railroads` and `junction_name`, the [`OpsEngine`](opstools/engine/ops_engine.py) automatically routes inbound and outbound waybills through the matching gateway track on your switch lists:

1. **Interchange Track (`track_type: "interchange"`)**:
   ```yaml
   - name: "Interchange Track"
     track_type: "interchange"
     capacity_cars: 6
     industry_name: "Santa Maria Valley RR Interchange"
     connecting_railroads: ["SMV"]
     junction_name: "Guadalupe"
   ```

2. **Car Float / Marine Rail Barge (`track_type: "car_float"`)**:
   Supports multi-track barges (`Port Track 1`, `Center Track 2`, `Starboard Track 3`) and `idler_required: true`, which automatically adds conductor instructions to balance port/starboard loading and use an idler/reach flatcar on the float apron:
   ```yaml
   - name: "Car Float Slip 1"
     track_type: "car_float"
     capacity_cars: 9
     industry_name: "Santa Fe / Western Pacific Bay Car Float"
     connecting_railroads: ["ATSF", "WP"]
     junction_name: "Stockton"
     idler_required: true
     spots:
       - name: "Port Track 1"
         description: "3-car port rail"
       - name: "Center Track 2"
         description: "3-car center rail"
       - name: "Starboard Track 3"
         description: "3-car starboard rail"
   ```

3. **Off-Layout Staging (`track_type: "staging"`)**:
   Represents hidden staging tracks or cassettes at the ends of your modeled territory:
   ```yaml
   - name: "East Staging (Mainline)"
     track_type: "staging"
     capacity_cars: 12
     industry_name: "SP Coast Mainline / Overland Connections"
     connecting_railroads: ["SP", "UP", "CNW"]
     junction_name: "Ogden"
   ```

#### How Gateway Routing Works on Your Switch Lists
When a waybill's `route` contains one of a gateway track's `connecting_railroads` (e.g., `"ATSF - STOCKTON - SP"` or `"SP - OGDEN - UP"`):
- **Outbound Cars** (loaded at an on-layout industry and headed off-layout) are picked up from the industry spur and directed to the matching **Interchange**, **Car Float**, or **Staging** track on the switch list (e.g., `Chicago, IL (To Guadalupe - East Staging (Mainline))`).
- **Inbound Cars** (originating off-layout and headed to an on-layout industry) indicate which gateway they entered from (e.g., `Santa Maria, CA (Ex Surf Car Float Slip 1)`) and include any required gateway handling instructions (such as car float idler car and port/starboard balancing notes).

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
    destination_track: "House Track / Team Track"      # On-layout track
    consignee: "Valley Farm Implement Co."             # On-layout consignee
    route: "ATSF - STOCKTON - SP"                      # Prototype routing
    commodity: "Agricultural Implements (Tractors & Plows)"
    car_reporting_marks: "ATSF"
    car_number: "145210"
    car_aar_type: "XM"
    weight_lbs: 38200
    special_instructions: "Block wheels and check tie-down cables."
```

---

## 4. Empty Car Routing & Bad Orders (`sample_traffic.yaml`)

Not every car on a railroad moves under a loaded waybill. `sample_traffic.yaml` also lets you specify:

### Empty Car Waybills (Manila/Yellow Slips)
Used to spot an empty car at an on-layout industry for loading, or to return an empty foreign car toward its home road:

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

### Bad Order Slips (Red/Salmon Overlays)
Slipped into the clear plastic sleeve in front of the current waybill when a car develops a mechanical defect and must be set out to the Rip Track:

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

## 5. Defining Your Freight Car Roster (`sample_roster.yaml`)

Each car in `sample_roster.yaml` generates a 2.5" x 3.5" sleeve backer card (or 2.5" x 0.75" bottom sleeve label):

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

---

## 6. Generating Your Paperwork & Switch Lists

Once you have edited your YAML files, generate your printable HTML sheets:

```bash
# 1. Car Card Sleeve Backers (2.5" x 3.5", 9 per page)
ops cards backer -r my_layout/sample_roster.yaml -o output/backers.html

# 2. Loaded AAR Waybills
ops waybills -t my_layout/sample_traffic.yaml -o output/waybills.html

# 3. Empty Car Bills & Bad Order Slips
ops empty-bills -t my_layout/sample_traffic.yaml -o output/empty_bills.html
ops bad-orders -t my_layout/sample_traffic.yaml -o output/bad_orders.html

# 4. Conductor Switch List (Full Sheet or Half-Sheet)
ops switchlist \
  -l my_layout/sample_layout.yaml \
  -r my_layout/sample_roster.yaml \
  -t my_layout/sample_traffic.yaml \
  --train "Extra 2788 West (Local 502)" \
  --engine "SP 2788 (2-8-0)" \
  --conductor "J. D. Thompson" \
  -o output/switch_list.html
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


