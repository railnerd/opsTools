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
- `yard`: Classification, storage, or rip (repair) tracks.
- `staging`: Tracks representing off-line connections beyond the modeled territory.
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

Instead of writing every off-layout shipper and consignee by hand, `opsTools` integrates directly with the [Operations SIG Industry Database](https://www.opsig.org/resources/industryDB).

### Step A: Download Regional OpSIG Database Files (Optional)
A curated starter set of 1950s prototype industries is bundled out-of-the-box, or you can fetch the full regional tab-separated files (`wst`, `mwc`, `sth`, `est`, or `all`) directly from `opsig.org`:

```bash
# Download Western US & Canada (~10,000 industries) into .opsig_cache/
ops opsig fetch --region wst

# Or download all 4 North American regions (~40,000 industries)
ops opsig fetch --region all
```

### Step B: Search for Prototype Shippers & Consignees
Filter by commodity, state/province, railroad, shipping direction (`S` = ships, `R` = receives), and maximum observation year (e.g. `--max-year 1960` for steam/transition-era layouts):

```bash
# Find 1950s off-layout Lumber shippers
ops opsig search --commodity "Lumber" --direction S --max-year 1960

# Find off-layout Produce receivers in Illinois
ops opsig search --commodity "Celery" --state IL --direction R
```

### Step C: Auto-Generate Waybills Paired with Your Layout Industries
`ops opsig generate-waybills` inspects the `commodities_shipped` and `commodities_received` on your layout's tracks (in `sample_layout.yaml`), matches them with real historical off-layout shippers and consignees from the OpSIG database, infers the required AAR car type (`RS`, `XM`, `TM`, `FM`, `LO`, `GS`), assigns cars from your roster, and outputs both printable HTML waybills and/or a YAML traffic file:

```bash
ops opsig generate-waybills \
  --layout my_layout/sample_layout.yaml \
  --roster my_layout/sample_roster.yaml \
  --count 9 \
  --max-year 1960 \
  --yaml-out my_layout/opsig_traffic.yaml \
  --output output/opsig_waybills.html
```

