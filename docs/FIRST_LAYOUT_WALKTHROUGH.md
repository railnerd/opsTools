> **Navigation:** [Home](../README.md) &bull; [Introduction](INTRODUCTION.md) &bull; [Installation](INSTALL.md) &bull; [Car Cards & Printing](CAR_CARDS_AND_PRINTING.md) &bull; [YAML/CLI Shelf Tutorial](SHELF_LAYOUT_TUTORIAL.md)

# Your First Layout, Start to Finish (Browser Walkthrough)

This guide takes you from an empty layout to a printed stack of **waybills and a conductor's switch list** using only your web browser — no YAML editing required. Plan on 20–30 minutes.

We'll build the **Alameda Industrial Lead**, a 1' × 8' shelf switching layout with one interchange track, a team track, and four industries. It is the same layout as the built-in **Alameda Switching Lead** template, so you can always create a copy of that template and compare your work against it.

**What you'll create**

| Step | You build | Editor tab |
| :--- | :--- | :--- |
| 1 | Railroad name, era, and session date | *Railroad & Stations* |
| 2 | A station with an interchange, team track, and industries | *Railroad & Stations* |
| 3 | A 10-car freight roster | *Freight Car Roster* |
| 4 | A local switching job (train) | *Scheduled Trains* |
| 5 | Waybills, empty car bills, and a bad order | *Loaded Waybills*, *Empty Bills & Bad Orders* |
| 6 | A clean Config Doctor report and a saved layout | toolbar |
| 7 | Printed waybills, switch list, and a PDF packet | *Waybills*, *Switch Lists* |

> **Prerequisite:** opsTools is installed and running (`ops serve`). See the [Installation Guide](INSTALL.md) if you haven't done that yet, then open <http://localhost:8000>.

---

## How opsTools Thinks About Your Railroad

Before typing anything, it helps to know the four ideas everything else is built on:

- **Stations** are places on your railroad. Each station owns a set of **tracks**.
- **Tracks** are where cars physically sit: an industry spur, a team track, a yard lead, an interchange with another railroad, and so on. Each track has a **capacity** (how many cars fit).
- **Cars** are your freight cars (reporting marks, number, and an **AAR type** such as `XM` = boxcar).
- **Waybills** are the shipping orders that tell a car where to go next. The waybill is what generates the switch list, so *the waybills drive the operating session*.

Everything you enter is saved as four plain-text files in your layout folder (`layout.yaml`, `trains.yaml`, `roster.yaml`, `traffic.yaml`), but you never have to open them.

---

## Step 0: Create a Blank Layout

1. On the **Layouts** home page (the **OpsTools** link in the top bar), scroll to **Create a New Layout** and click **Start Blank**.
2. Name the layout `Alameda Lead` and click **Create & Edit**.

You land in the **Editor**. Take a moment to look around:

![The Editor, showing the toolbar, setup checklist, tabs, and the station cards](images/editor-stations.png)

| Area | What it does |
| :--- | :--- |
| **Save All Changes** | Writes your work to disk. Shortcut: `Cmd+S` / `Ctrl+S`. A **Discard Changes** button appears next to it when you have unsaved edits. |
| **Run Config Doctor** | Checks your layout for mistakes (and offers one-click fixes). The pill on the right shows the current status. |
| **Setup checklist** | Tracks your progress: Stations → Cars → Traffic → Print. Dismiss it any time. |
| **Tabs** | *Railroad & Stations*, *Scheduled Trains*, *Freight Car Roster*, *Loaded Waybills*, *Empty Bills & Bad Orders*. The badges show how many items each tab holds. |

> **Tip:** The editor warns you before you leave the page with unsaved changes, and you can press `Cmd+S` / `Ctrl+S` at any time.

---

## Step 1: Railroad Basics

On the **Railroad & Stations** tab, fill in *Railroad & Operating Session Defaults*:

| Field | Enter |
| :--- | :--- |
| Railroad Name | `Southern Pacific - Alameda Lead` |
| Division | `Western Division` |
| Era | `1953` |
| Session Date | `OCT 15 1953` |
| Chief Dispatcher | `J. B. Barnes` |

The **era** controls how the OpSIG industry database is filtered later, and the **session date** is printed on your waybills and switch lists.

---

## Step 2: Add the Station and Its Industries

### 2a. Add the station

Click **+ Add Station** and fill in the new station card:

| Field | Enter | Notes |
| :--- | :--- | :--- |
| Station Name | `Alameda` | Waybills refer to this name (as `Alameda, CA`). |
| Call Code | `ALM` | A short code for timetables. |
| Order | `1` | Station order along the line. |
| Milepost | `0` | |
| Train Order Office | `Closed (No)` | A shelf switching lead doesn't need one. |
| **Facilities** | click **Select…** | See below. |

The **Facilities** button opens a checklist of things the station has — *Train Order Office, Telephone, Train Register, Bulletin Board, Water, Fuel, Turntable, Wye, Standard Clock, Track Scale, Icing Platform*. They appear in the Employee Timetable. For this tiny lead you can leave them all unchecked (or tick *Telephone*); click **Apply Facilities** when done.

A new station starts with one sample track called "Industry Spur". Rename it in the next step rather than deleting it.

### 2b. Add the tracks

Each station card has **+ Add Track / Industry**. Every track has the same fields, and the **Track Type** decides what the track *is*:

| Track Type | Use it for | On a waybill, cars are routed… |
| :--- | :--- | :--- |
| `industry` | A customer spur that receives and/or ships freight | to this spur by name |
| `team` | A public team track anyone can use | to this track by name |
| `interchange` | The connection to another railroad (or your fiddle/cassette) | to and from the outside world |
| `yard` | A classification or storage yard | as a holding/sorting track |
| `siding` | A passing siding | (timetable and capacity only) |
| `staging` | Hidden staging that stands in for the rest of the railroad | see the [Staging Guide](STAGING_GUIDE.md) |
| `car_float` | A marine car float slip | see [Car Floats](CAR_FLOATS.md) |

The other fields on a track:

| Field | Meaning |
| :--- | :--- |
| **Capacity (Cars)** | How many cars fit. The inventory and switch list warn you if you overfill it. |
| **Industry / Connection Name** | The customer's name as it prints on paperwork. |
| **Connecting RRs** | *Interchange only* — railroads you trade cars with (`SP; ATSF; UP`). |
| **Junction / Terminal** | *Interchange only* — where the hand-off happens (`Oakland Jct`). |
| **Commodities Received / Shipped** | What the industry takes in and sends out, separated by `;`. Used for smart waybill suggestions and OpSIG matching. |
| **Spots** | Named places on the track, such as `Door 1 (Ice); Door 2 (Produce)`. |

Build these six tracks (rename the sample "Industry Spur" into the first one, and use **Clone** to duplicate a track when two look alike):

| Track Name | Type | Cap. | Industry / Connection | Received | Shipped | Other |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Interchange Cassette` | interchange | 3 | `SP / ATSF Oakland Interchange` | | | Connecting RRs `SP; ATSF; UP`, Junction `Oakland Jct` |
| `Runaround / Team Track` | team | 3 | `Public Team Track` | `Machinery; Bagged Cement; Lumber` | `Scrap Iron` | |
| `Pacific Cold Storage` | industry | 2 | `Pacific Cold Storage Co.` | `Ice; Empty Crates` | `Chilled Produce; Frozen Fish` | Spots `Door 1 (Ice); Door 2 (Produce)` |
| `Bayview Lumber` | industry | 2 | `Bayview Lumber & Supply` | `Douglas Fir Lumber; Plywood` | | |
| `Coastline Cannery` | industry | 2 | `Coastline Cannery` | `Tin Plate; Empty Cans; Salt` | `Canned Tomatoes` | |
| `Acme Fuel & Oil` | industry | 1 | `Acme Fuel & Oil Co.` | `Fuel Oil & Lubricants` | | |

> **Why commodities matter:** waybills are far more believable when an industry only receives things it would really use and ships things it would really make. The **+ Bill** button and OpSIG generator both read these lists.

The layout now has **one station and six tracks** — the setup checklist will tick *Stations* and the **Railroad & Stations** badge shows `1`.

Press `Cmd+S` / `Ctrl+S` to save your progress.

---

## Step 3: Build the Car Roster

Open the **Freight Car Roster** tab and click **+ Add Car** for each car. Every row has:

| Column | Meaning |
| :--- | :--- |
| **Marks / Number** | Reporting marks and road number, e.g. `PFE` `41982` |
| **AAR** | Car type. Choose from the drop-down, which spells out each code. |
| **Len** | Length in feet (used for track capacity) |
| **Description / Color** | Free text for the car card (`40' Ice Bunker Reefer`, `PFE Orange`) |
| **Home Road** | Who owns the car — it decides where the car goes when it's empty |
| **Bills** | How many waybills reference this car, plus **+ Bill** and **OpSIG** shortcuts (Step 5) |
| **Clone** | Copies the row and bumps a numeric car number by one |

The most common AAR codes:

| Code | Car | Code | Car |
| :--- | :--- | :--- | :--- |
| `XM` | Boxcar | `GS` / `GB` | Gondola |
| `RS` / `RP` | Reefer (ice / mechanical) | `HM` / `HT` | Open hopper |
| `TM` / `TA` / `TP` | Tank car | `LO` | Covered hopper |
| `FM` / `FD` / `FC` | Flatcar | `SM` | Stock car |

Enter these ten cars (for the cars with a shared pattern, add one, then **Clone** it and change the number):

| Marks | Number | AAR | Len | Description | Color | Home Road |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| PFE | 41982 | RS | 40 | 40' Ice Bunker Reefer | PFE Orange | PFE |
| PFE | 44105 | RS | 40 | 40' Ice Bunker Reefer | PFE Orange | PFE |
| SP | 94821 | XM | 40 | 40' Boxcar | Boxcar Red | SP |
| ATSF | 148220 | XM | 40 | 40' Boxcar | Boxcar Red | ATSF |
| UP | 192410 | XM | 40 | 40' Boxcar | Boxcar Red | UP |
| SP | 56104 | FM | 50 | 50' Flatcar | Boxcar Red | SP |
| GN | 38410 | XM | 40 | 40' Double-Door Boxcar | Mineral Red | GN |
| GATX | 84120 | TM | 40 | 10,000 Gal Tank Car | Black | GATX |
| SP | 53180 | XM | 40 | 40' Boxcar | Boxcar Red | SP |
| SP | 31290 | GS | 40 | 40' Drop-Bottom Gondola | Boxcar Red | SP |

> **How many cars?** On a small shelf layout, aim for roughly **60–75% of your total track capacity** (about 8–10 cars here) so there's always room to run around cars without gridlocking the lead.

---

## Step 4: Add a Train (Your Switching Job)

Open **Scheduled Trains**, click **+ Add Train**, and fill in the card:

| Field | Enter |
| :--- | :--- |
| Train Name / Symbol | `Alameda Switcher (Job 1)` |
| Train Number | `SW-1` |
| Class | `Extra` |
| Engine | `SP 1412 (S-12 Switcher)` |
| Conductor / Engineer | `J. D. Thompson` / `W. C. Myers` |
| Departure Time | `08:00 AM` |
| Stations Served | `Alameda` |
| Description / Work Notes | `Daily shelf switching turn working Alameda industries from the Interchange Cassette` |

**Stations Served** decides which cars show up on this train's switch list: leave it blank to serve every station, or list station names separated by `;`. On a bigger railroad you'd add one train per job (local freights, yard switchers, through freights) and list the stations each one works.

---

## Step 5: Create the Traffic (Waybills)

A **waybill** ties one car to one shipment: who ships it, who receives it, what's in the car, and the route. There are three ways to make them — pick whichever is quickest for you. They can be mixed freely.

### Option A: Add a waybill for a specific car (`+ Bill`)

On the **Freight Car Roster** tab, click **+ Bill** on a car's row. opsTools drops you on the **Loaded Waybills** tab with a new waybill pre-filled to suit the car's AAR type — a reefer gets fresh produce, a tank car gets fuel oil, a stock car gets cattle, and so on — pointed at a real industry on *your* layout that accepts that kind of load. Edit anything that isn't right.

Here is a finished outbound waybill for the reefer `PFE 41982` (the field labels match the Editor exactly):

| Field | Value |
| :--- | :--- |
| Waybill No. | `ALM-102` |
| Origin Road | `SOUTHERN PACIFIC` |
| From Station | `Alameda, CA` |
| Shipper | `Pacific Cold Storage Co.` |
| To Station | `Chicago, IL` |
| Consignee | `Midwest Produce Terminal` |
| Route | `SP - OGDEN - UP - CNW` |
| Commodity | `Chilled Produce` |
| Car Marks / Number / AAR | `PFE` / `41982` / `RS` |
| Weight (lbs) | `38000` |
| Special Instructions | `Standard Refrigeration — Re-ice at Roseville & Ogden.` |

**How to read a waybill:** the **From** and **To** stations are the whole trip. One of them is almost always *on your layout* (`Alameda, CA`); the other is somewhere off it. A waybill whose **To** is on-layout is an **inbound load** (also fill in **Dest Track / Spot** with the industry track, e.g. `Coastline Cannery`). One whose **From** is on-layout is an **outbound load**, which the train picks up and takes to the interchange.

### Option B: Let OpSIG write them (`Auto-Generate from OpSIG`)

The Operations SIG industry database holds over 40,000 real industries. Click **Auto-Generate from OpSIG** (toolbar, or the button on the **Loaded Waybills** tab):

1. If you haven't already, click a region button (**Fetch West (WST)**) to download the database. A tiny offline sample is built in so you can try it immediately.
2. Choose **Varied Deck per Car** to give every car several shipments, and set **Cards per Car** (2–4).
3. Set **Max Waybills to Add** if you want to cap the total.
4. Set **Max Era Year** to `1953` (your era), choose **Append** (keep what you have) or **Replace**, and click **Generate Traffic**.

To generate traffic for **just one car**, click **OpSIG** on that car's roster row (or pick it in the **Target Car** drop-down). See the [OpSIG Industry Database guide](OPSIG_DATABASE.md) for more.

### Option C: Type them in

On **Loaded Waybills**, click **+ Add Waybill**. The **Clone** button copies a waybill to save typing, and the search box plus **Group by car** toggle make a long list easy to manage.

### Empty car bills and bad orders

On **Empty Bills & Bad Orders**:

- **Empty Car Bills (SP Form 151)** send an empty car where it's needed — to a shipper to be loaded, or home over its home route. Example: `PFE 44105` (RS, home road `PFE`), destination `Pacific Cold Storage`, *Instructions:* `Spot at Door 2 for next chilled produce load.`
- **Bad Order Slips (SP Form 156)** flag a damaged car that must be set out for repair. Example: `SP 53180`, defect `Broken air hose & angle cock`, set out at `Alameda` on `Runaround / Team Track`.

> **Empty tank cars are different.** Prototype practice (per Tony Thompson) is that an empty tank car never moves on an empty-car bill because of the danger of residual vapors. opsTools bills it on a regular **freight waybill marked `DANGEROUS EMPTY`** instead, and the Config Doctor will offer to fix any that slip through.

### The complete Alameda traffic

If you'd rather type in a complete example, here is the set used by the template:

| No. | Direction | Car | Shipment | From → To |
| :--- | :--- | :--- | :--- | :--- |
| ALM-101 | Inbound | GN 38410 (XM) | Douglas Fir Lumber | Tacoma, WA → **Bayview Lumber** |
| ALM-102 | Outbound | PFE 41982 (RS) | Chilled Produce | **Alameda** → Chicago, IL |
| ALM-103 | Inbound | ATSF 148220 (XM) | Tin Plate Sheets | Los Angeles, CA → **Coastline Cannery** |
| ALM-104 | Outbound | SP 94821 (XM) | Canned Tomatoes | **Alameda** → Denver, CO |
| ALM-105 | Inbound | GATX 84120 (TM) | Fuel Oil & Lubricants | Richmond, CA → **Acme Fuel & Oil** |
| ALM-106 | Inbound | SP 56104 (FM) | Crated Lathe & Mill (*Weigh at First Scale*) | Salt Lake City, UT → **Runaround / Team Track** |
| Empty | Empty for loading | PFE 44105 (RS) | Spot at Door 2 | → **Pacific Cold Storage** |
| Empty | Empty, home | UP 192410 (XM) | Return to UP via Oakland Jct | → **Interchange Cassette** |
| Bad order | Set out | SP 53180 (XM) | Broken air hose & angle cock | **Runaround / Team Track** |

---

## Step 6: Run the Config Doctor and Save

Click **Run Config Doctor**. The report opens under the toolbar and the pill at the top right summarises it (`All checks passed`, or a count of warnings and errors). Each issue explains the problem and offers:

- **Edit →** — jumps straight to the offending station, car, or waybill and highlights it.
- **Auto-Fix** (or **Auto-Fix All**) — applies the safe repair for you, such as moving an empty tank car onto a `DANGEROUS EMPTY` freight waybill, syncing a waybill's AAR type to its car, or adding a car that's on a waybill but missing from the roster.

The same count shows as a red/amber **⚠ N issues** badge in the top bar on every page, so you always know if something needs attention. Errors must be fixed before the layout will save; warnings never block you.

When the doctor is happy, click **Save All Changes**.

---

## Step 7: Print Your Paperwork

### 7a. Waybills (`Waybills` in the top bar)

The **Waybills** page lists every kind of car paperwork. Choose your card system with the filter pills at the top — **Gaming Card Sized Waybills (2.5" × 3.5")** (clear trading-card sleeves, Tony Thompson style) or **Micro-Mark (2" × 3")** pockets — and set **Bills / Car** (2, 4, or All) to limit how many shipments print for each car.

![The Waybills page with card systems, print options, and your saved print defaults](images/waybills-page.png)

Click **All Waybills** under *Print Waybills* to open the print sheet:

![A printable sheet of 2.5" x 3.5" waybills, with a pink perishable bill and canary empty car bills](images/print-waybills.png)

Notice how opsTools does the prototype bookkeeping for you:

- **White** waybills for regular freight, **pink** for perishables (our reefer), and **canary yellow** SP Form 151 Empty Car Bills. Use the **White / Pink / Canary** buttons to print each on matching paper.
- The **car initial and number boxes are left blank** on the 2.5" × 3.5" waybills — the car's identity comes from the **Sleeve Label** on the sleeve the waybill slides into (print those from the *Sleeve Labels* card).
- Each bill shows the route, consignee, shipper, commodity, gross/tare/net weights, and **rubber stamps** (such as `PERISHABLE` or `WEIGH`) taken from the shipment details.

Trim along the grey crop ticks, and slip each waybill into its car's sleeve. Print at **100% / Actual Size** with **Background graphics** turned on — the [Car Cards & Printing guide](CAR_CARDS_AND_PRINTING.md) covers paper, trimming, and duplex printing.

Using Micro-Mark pockets and want each car to rotate through several shipments on one card? Choose **Micro-Mark 4-Cycle Waybills** instead. Each car gets a single fold-over card whose moves 1 and 3 are loads (yours first, borrowing a similar car's shipment when a car only has one) and whose moves 2 and 4 are the yellow empty-return legs. An optional ■ / ▲ marker shows whether a destination is east or west:

![A 4-cycle Micro-Mark foldover waybill](images/print-4cycle.png)

### 7b. The Conductor's Switch List (`Switch Lists` in the top bar)

Open **Switch Lists → Conductor's Switch List**. It reads the waybills and builds a work order for each train — here, `Alameda Switcher (Job 1)`:

![Form 2603 Conductor's Switch List for the Alameda Switcher](images/print-switchlist.png)

Each line is one move: a **PICKUP**, **SETOUT**, or **MOVE**, which car, and the track (and spot) where it goes. The conductor ticks the **OK** box as each move is finished. The same page has the **Yardmaster's Classification Sheet**, **Car Inventory & Audit** (overfilled tracks!), and **Agent's Pairs List**.

### 7c. Export a session packet

Click the green **Export Paperwork** button on any printing page. Pick the folder, which **Section** you want (everything, waybills only, and so on), **PDF** or **HTML**, your **card system**, **Bills / Car**, and whether to include direction shapes. You'll get a dated folder of ready-to-print PDFs. The command-line equivalent is `ops packet`.

---

## Step 8: A Worked Example — Session #1

Here's how the paperwork comes together at the layout. We'll follow one car, **PFE 41982**, the ice reefer.

1. **Before the session.** You print the waybills and switch list, put each waybill in its car's sleeve, and place cars on the tracks. The reefer's sleeve holds waybill **ALM-102** (*Chilled Produce, Alameda → Chicago via SP–Ogden–UP–CNW*) — it has already been loaded and is waiting at Pacific Cold Storage.
2. **The switch list says what to do.** Line 3 reads `PICKUP · PFE 41982 · RS · Pacific Cold Storage (Door 1 (Ice)) → Chicago, IL · Chilled Produce · Re-ice at Roseville & Ogden`.
3. **Switch the lead.** The conductor pulls PFE 41982 from Door 1 and moves it to the **Interchange Cassette** — the outbound block to the rest of the railroad — and ticks the **OK** box.
4. **Refill the door.** Line 9 reads `SETOUT · PFE 44105 · RS · Pacific Cold Storage (Position for Loading)`. The empty reefer (canary **Empty Car Bill**: *"Spot at Door 2 for next chilled produce load"*) goes to the now-vacant spot.
5. **Between sessions**, the operator swaps cars on the cassette (the "fiddle"), then rotates each car to its next waybill (flip the 4-cycle card, or pull the next waybill from the deck in the sleeve) and prints a fresh switch list. The next session is completely different, with no two the same.

> **Tip:** If a spur is already full when a car arrives, slide an **Off-Spot** overlay slip (from the *Sleeve Overlay Slips* card on the Waybills page) into the front of that car's sleeve and park it until there's room.

---

## Troubleshooting

| Problem | Fix |
| :--- | :--- |
| The switch list is empty | Make sure the train's **Stations Served** includes your station (or is blank), and that waybills reference a **To/From Station** that exists on your layout (`Alameda, CA` matches station `Alameda`). |
| A print button shows `(0)` | You haven't defined that kind of item yet — for example, no Bad Orders. Add some in the Editor. |
| "Save" is refused | The Config Doctor found an **error**. Use **Edit →** to jump to it, or **Auto-Fix**. |
| A waybill mentions a car that isn't in the roster | Click **Auto-Fix** on the doctor's issue to add the car, or add it in the **Freight Car Roster** tab. |
| The cards print at the wrong size | Print at **100% / Actual Size**, never "Fit to page". See [Car Cards & Printing](CAR_CARDS_AND_PRINTING.md). |
| Too many waybills per car | Set **Bills / Car** to 2 or 4 on the Waybills page, or run **Auto-Fix** for *limit to 4 per car*. |

---

## Where to Go Next

| I want to… | Read |
| :--- | :--- |
| Choose card sizes, buy supplies, calibrate duplex printing | [Car Cards, Supplies & Printing](CAR_CARDS_AND_PRINTING.md) |
| Fill my railroad with authentic 1950s shippers and receivers | [OpSIG Industry Database](OPSIG_DATABASE.md) |
| Run a larger railroad with timetable and train orders | [Timetable & Train Orders](TIMETABLE_AND_TRAIN_ORDERS.md) |
| Add hidden staging or a car float | [Staging Guide](STAGING_GUIDE.md), [Car Floats](CAR_FLOATS.md) |
| Edit the YAML/CSV files by hand or script everything | [Small Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md), [Full Operations Tutorial](TUTORIAL.md), [CLI Reference](CLI_REFERENCE.md) |
