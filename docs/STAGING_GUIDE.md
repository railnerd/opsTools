# Prototypical Staging Yard Guide: Traditional Staging, Active Staging ("The Mole"), and Prototype Geography

> **Navigation:** [Home](../README.md) &bull; [Marine Car Floats](CAR_FLOATS.md) &bull; [Full Operations Tutorial](TUTORIAL.md) &bull; [CLI Reference](CLI_REFERENCE.md)

In model railroad operations, **staging yards** represent the rest of the North American railroad network. They allow trains to appear from off-stage, deliver and pick up cars across your modeled towns, and vanish back into the outside world.

However, a common pitfall in model railroad paperwork is treating staging as if it were a physical place on a waybill. This guide explains the golden rule of prototypical staging, the crucial difference between **Traditional (Passive) Staging** and **Active Staging ("The Mole")**, and how `opsTools` handles both cleanly.

---

## 1. The Golden Prototype Rule: Waybills Never Reference Staging

> [!IMPORTANT]
> **A waybill is a real-world legal shipping contract and billing instrument.** Real railroads have never heard of a "Staging Yard," "The Mole," or "Track 4 Under the Stairs."

- **On a Prototype Waybill**:
  - **Shipper & Origin**: A real company in a real prototype city (e.g. *Booth-Kelly Lumber Co., Eugene, OR* or *Swift & Co. Packing, Omaha, NE*).
  - **Consignee & Destination**: A real customer on or off your modeled line (e.g. *Santa Maria Valley Lumber, Santa Maria, CA* or *Chicago Produce Terminal, Chicago, IL*).
  - **Route**: Authentic railroad interchange junctions and gateways (e.g. `SP - OGDEN - UP - CNW` or `ATSF - STOCKTON - SP`).
- **Where Staging Exists**:
  - Staging exists **only** in the layout's physical track plan, the timetable schedule, the dispatcher's train sheet, and the staging yardmaster's lineup.
  - The staging yard is strictly an **operational abstraction** used by crews to introduce and terminate trains.

---

## 2. How `opsTools` Maps Real Geography to Physical Staging Tracks

`opsTools` connects prototype waybills to physical staging tracks using **gateways** and **connecting railroads** defined in your `layout.yaml`:

```text
[ Real World Origin ]           [ Layout Staging Gateway ]         [ On-Layout Industry ]
Eugene, OR (Lumber)   ------>   East Staging (SP Mainline)  -----> Santa Maria Team Track
Waybill: "Eugene, OR"           Layout: "East Staging"            Switch List: "Team Track"
Route: "SP Direct"              Junction: "Portland/Eugene"       (Ex East Staging)
```

### Concrete Example

1. **The Waybill** (`traffic.yaml`):
   ```yaml
   waybills:
     - waybill_number: "SP-84101"
       origin_station: "Eugene, OR"
       shipper: "Booth-Kelly Lumber Co."
       destination_station: "Santa Maria, CA"
       destination_track: "Team Track"
       consignee: "Santa Maria Valley Lumber"
       route: "SP"
       commodity: "Rough Green Douglas Fir Lumber"
       car_reporting_marks: "SP"
       car_number: "94821"
   ```
   *Notice: Not a single mention of staging! The car is simply shipping from Oregon to California.*

2. **The Staging Track Gateway** (`layout.yaml`):
   ```yaml
   stations:
     - name: "Guadalupe"
       tracks:
         - name: "East Staging (Mainline)"
           track_type: "staging"
           capacity_cars: 12
           connecting_railroads: ["SP", "UP"]
           junction_name: "Portland / Ogden"
   ```

3. **What the Conductor Sees on the Switch List (`ops switchlist`)**:
   - The switch list tells the local crew:
     `Set out SP 94821 at Santa Maria Team Track (Ex Guadalupe - East Staging)`
   - The Ultra-PRO gaming card sleeve holds the authentic SP prototype waybill showing *Eugene, OR &rarr; Santa Maria, CA*.

---

## 3. Traditional Multi-Track Staging vs. Active Staging ("The Mole")

Layouts typically implement staging in one of two ways based on available basement or room space:

| Operational Feature | **Traditional (Passive / Static) Staging** | **Active Staging ("The Mole" / Fiddle Yard)** |
| :--- | :--- | :--- |
| **Track Count** | **Large** (6 to 20+ tracks). | **Compact** (typically 2 to 5 tracks, or cassettes). |
| **Attendance** | **Unattended** during the session. | **Attended** by a live staging yardmaster. |
| **Track Reuse** | Tracks hold a single pre-staged train for the whole session. | Tracks are **recycled and re-staged** multiple times during a single operating session. |
| **Session Turnover** | Restaged and reset between operating nights. | Real-time or mid-session train turning, power servicing, and sleeve waybill cycling. |
| **Primary Paperwork** | **Master Staging Occupancy Board** (track lineup & crew calls). | **Active Staging Lineup & Turnover Sheet (Form 2610)**. |

---

### Type A: Traditional Multi-Track (Passive) Staging

On large layouts with ample space, multi-track staging ladders (or balloon return loops) hold all scheduled trains simultaneously:

- **How it Operates**:
  - Before the session, every scheduled train sits fully made up on its assigned staging track with its road engine and caboose.
  - When the timetable or dispatcher calls a train, the road crew walks into the staging aisle, checks out the train from the staging board, powers up the locomotive, and pulls out onto the main line.
  - Arriving trains terminate into designated empty tracks held open for their arrival.
  - No human operator works in staging during the session.
- **Paperwork Needed**:
  - The dispatcher and train crews use a **Master Staging Occupancy Board**:
    - Which track holds which train symbol (e.g. `Track 1: SP Local 501`, `Track 2: ATSF Fast Freight #402`, `Track 3: Empty (Held for Inbound Turn)`).
    - Locomotive road number, caboose ID, and crew call time.
    - Physical track length vs. train car count (preventing fouling ladders).

---

### Type B: Active Staging ("The Mole" / Fiddle Yard)

On branch-line, shelf, or compact layouts where space is at a premium, you cannot fit 15 staging tracks. Instead, 2 to 4 staging tracks represent the entire external world.

#### The Homage to John Armstrong's "The Mole"
In December 1978, legendary model railroad designer **John Armstrong** published his classic *Model Railroader* article:
> **"The Mole: Secret Agent of Staging"** *(later expanded in Track Planning for Realistic Operation)*.

Armstrong coined the term **"The Mole"** for the human staging yardmaster stationed behind the scenes (often under benchwork or behind a backdrop). Because staging tracks had to be reused across the session:
1. When an inbound train terminates in staging, the Mole uncouples the engine, turns the power on a hidden turntable or fiddle cassette, and services the locomotive.
2. The Mole performs **sleeve turnover**: pulling the active waybill out of each car's clear gaming card sleeve and sliding it to the back of the deck to reveal the next destination.
3. The Mole sets out defective cars to a staging rip track and cuts in new blocks.
4. The Mole blocks the cars in prototypical head-end to caboose station order and re-dispatches the train as a brand new outbound run!

#### Paperwork Needed: Form 2610 (`ops active-staging`)
The Active Staging Yardmaster uses **Form 2610 (Active Staging Lineup & Turnover Sheet)**:
- Head-end to caboose car block sequences for each departing train.
- Station destination and spotting instructions for every cut.
- The 5-point **Between-Session Turnover Checklist** to ensure trains are properly prepped for the next trick.

---

## 4. Configuring Staging in `layout.yaml`

### Example: Defining Multi-Track Traditional Staging

```yaml
stations:
  - name: "Overland Staging Yard"
    code: "OVL"
    order: 0
    tracks:
      - name: "Staging Track 1 - Westbound Overland"
        track_type: "staging"
        capacity_cars: 16
        connecting_railroads: ["SP", "UP"]
        junction_name: "Ogden, UT"

      - name: "Staging Track 2 - Eastbound Coast"
        track_type: "staging"
        capacity_cars: 16
        connecting_railroads: ["SP"]
        junction_name: "Roseville / Coast Division"

      - name: "Staging Track 3 - Santa Fe Connection"
        track_type: "staging"
        capacity_cars: 14
        connecting_railroads: ["ATSF"]
        junction_name: "Stockton / Richmond"

      - name: "Staging Track 4 - Open Arrival Track"
        track_type: "staging"
        capacity_cars: 16
        industry_name: "Held open for inbound session arrivals"
```

### Example: Defining Active Staging ("The Mole")

```yaml
stations:
  - name: "Guadalupe Mole"
    code: "MOL"
    order: 1
    tracks:
      - name: "Active Track 1"
        track_type: "staging"
        capacity_cars: 10
        connecting_railroads: ["SP"]
        junction_name: "San Luis Obispo"

      - name: "Active Track 2"
        track_type: "staging"
        capacity_cars: 10
        connecting_railroads: ["SP", "SMV"]
        junction_name: "Santa Maria Valley Interchange"

      - name: "Fiddle / Rip Track"
        track_type: "yard"
        capacity_cars: 4
        industry_name: "Mole Bad Order & Fiddle Storage"
```

---

## 5. Summary: Who Sees What?

| Document | Purpose | Staging Referenced? |
| :--- | :--- | :--- |
| **Prototype Waybill** | Authentic shipping contract inserted into gaming card sleeve. | **NO.** Shows real shippers, consignees, cities, and railroads. |
| **Conductor Switch List** (`ops switchlist`) | Switching instructions for the on-layout train crew. | **Operational Gateway only** (`Ex East Staging` or `To Interchange`). |
| **Master Staging Board** (staging occupancy chart, kept by the dispatcher) | Master occupancy chart for traditional multi-track staging. | **YES.** Shows physical staging tracks 1..N and staged train consists. |
| **Active Staging Sheet** (`ops active-staging`) | Work orders and turnover checklist for "The Mole". | **YES.** Shows staging track turnover, block cuts, and sleeve cycling. |
