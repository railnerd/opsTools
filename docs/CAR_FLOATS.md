# Marine Operations: Modeling Car Floats (`car_float`)

While most layouts exchange traffic with the outside world via standard rail **Interchanges** (`interchange`) and **Off-Layout Staging** (`staging`), some layouts model waterfront terminals, harbor railroads, or isolated branches served by **Car Floats** (rail barges and float bridges)—such as San Francisco Bay (SP, Santa Fe, Western Pacific, Northwestern Pacific), New York Harbor, or Puget Sound.

`opsTools` includes built-in support for car floats as a specialized type of interchange (`track_type: "car_float"`).

---

## 1. Configuring a Car Float Track in Your Layout YAML

To add a car float slip or apron to a station in your layout YAML file:
- Set `track_type: "car_float"`.
- Specify `connecting_railroads` (the reporting marks of railroads reached via the barge) and `junction_name` (the marine terminal or transfer point).
- Set `idler_required: true` if your float bridge apron requires a reach/idler flatcar to keep the heavy switch engine off the apron and barge.
- Define the barge's individual tracks under `spots` (typically a 2-track or 3-track barge: `Port Track 1`, `Center Track 2`, `Starboard Track 3`).

```yaml
stations:
  - name: "Surf"
    code: "SRF"
    order: 3
    tracks:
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

---

## 2. How Car Floats Behave on Switch Lists

When [`OpsEngine`](opstools/engine/ops_engine.py) generates a train switch list (`ops switchlist`), any waybill whose `route` includes one of the car float's `connecting_railroads` (e.g., `"ATSF - STOCKTON - SP"`) is automatically routed via the car float slip:

1. **Outbound Cars (Layout Shipper $\rightarrow$ Car Float)**:
   - Picked up at the on-layout shipper and directed to the Car Float slip:
     `Destination: Chicago, IL (To Surf - Car Float Slip 1)`
2. **Inbound Cars (Car Float $\rightarrow$ Layout Consignee)**:
   - Shows the car float origin gateway on the switch list:
     `Destination: Santa Maria, CA (Ex Surf Car Float Slip 1)`
3. **Automatic Conductor Handling Remarks**:
   - Whenever a move involves a `car_float` track, the switch list automatically appends marine handling instructions to the **Contents & Remarks** column:
     > `CAR FLOAT (Car Float Slip 1): Balance Port/Starboard loading. Use idler flatcar on apron.`
   - If `idler_required: false`, only the Port/Starboard weight-balancing reminder is included.

---

## 3. Direct Barge Spotting & OpSIG Waybills

If you want `ops opsig generate-waybills` to generate traffic terminating or originating directly at the car float slip itself (for example, when modeling a dedicated marine terminal switching layout where the barge is the primary interchange), you can also add `commodities_shipped` and `commodities_received` directly to the `car_float` track entry.

---

## 4. Multiple Routes & Scheduled Marine Transfers (`marine_transfers:`)

In prototype railroading, a car float is not a static piece of track; **it is a floating marine train (a "marine transfer" or "float run")**.

Throughout an operating session, you may have:
- **Multiple Connecting Railroads & Routes**: For example, in San Francisco Bay, Santa Fe floats connected to Richmond, Western Pacific floats connected to Oakland, and Northwestern Pacific floats connected to Tiburon.
- **Multiple Sequential Arrivals & Departures**: Even on a layout with only **one physical float slip**, multiple scheduled transfers can arrive, unload, reload, and cast off across the session.

### Configuring Scheduled Marine Transfers (`layout.yaml`)

Just as `trains:` models scheduled trains on the rails, you can define `marine_transfers:` in your layout configuration:

```yaml
# Scheduled Marine Car Float Transfers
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

---

## 5. Generating Marine Transfer Paperwork (Form 3201)

### A. Specific Scheduled Transfer
To generate a transfer manifest for a specific scheduled float arrival:
```bash
ops float-manifest --transfer F-101 --output output/manifest_f101.html
```

### B. Full Session Marine Packet (`--all`)
To generate a multi-page packet containing Form 3201 manifests for **every scheduled marine transfer** during the operating session:
```bash
ops float-manifest --all --output output/car_float_packet.html
```

Each transfer sheet includes:
- **Transfer Header**: Transfer ID (`#F-101`), Barge Name, Tugboat, Apron Slip, Arrival/Departure times, and connecting marine destination.
- **Port and Starboard Cuts**: Car road numbers, AAR mechanical types, contents, gross tonnage, and final destinations.
- **Lateral Balance Safety Check**: Weight verification ensuring the delta between Port and Starboard does not exceed 15.0 tons.
- **Idler/Reach Car Warning**: Mandatory notice that locomotives must not pass over the floating apron.
- **4-Step Stability Unloading/Loading Sequence**: Explicit instructions for the apron switch crew to maintain stability while pulling and shoving cars.

---

## Appendix: Marine Car Float Operations & Active Staging (The Mole)

> [!IMPORTANT]
> **The Cardinal Rule of Prototype Operations**: Waybills must **never** reference a staging yard, "The Mole", or off-layout staging track as a location. Waybills represent real-world shipping contracts between authentic prototype shippers and consignees (e.g. *Eugene, OR* &rarr; *Santa Maria, CA*). Staging exists purely as an operational gateway on the layout. For an in-depth guide on traditional multi-track staging vs. active staging, see [STAGING_GUIDE.md](STAGING_GUIDE.md).

### Marine Car Float Transfer Manifest (`ops float-manifest`)

Car floats are marine barges fitted with tracks (typically 2 or 3 tracks) used to transport railroad cars across waterways (such as San Francisco Bay, New York Harbor, or Norfolk). Because weight imbalance can cause a barge to list or capsize, car float switching requires strict safety paperwork.

You can configure scheduled marine transfers in `layout.yaml` using the `marine_transfers:` list:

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
