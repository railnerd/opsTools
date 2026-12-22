# Using the OpSIG Industry Database

> **Navigation:** [Home](../README.md) &bull; [Small Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md) &bull; [Full Operations Tutorial](TUTORIAL.md) &bull; [CLI Reference](CLI_REFERENCE.md)

Instead of manually inventing every off-layout shipper and consignee in `traffic.yaml`, `opsTools` can pull directly from the [Operations SIG Industry Database](https://www.opsig.org/resources/industryDB)—a directory of over 40,000 real North American industries compiled by model railroaders and historians.

## Understanding the OpSIG Regions
The OpSIG database is divided into four regional tab-separated files (`~10,000` industries each):
| Region Code | File Name | States / Provinces Covered |
| :--- | :--- | :--- |
| `est` | `OpSigEST.txt` | ME, NH, VT, MA, CT, RI, NY, NJ, PA, DE, MD, DC, MI |
| `mwc` | `OpSigMWC.txt` | OH, IN, IL, WI, MN, ND, SD, NE, IA |
| `sth` | `OpSigSTH.txt` | VA, NC, SC, GA, FL, AL, MS, KY, TN, WV, MO, AR, LA, TX, OK, KS, plus Mexico (`MX`) |
| `wst` | `OpSigWST.txt` | WA, OR, ID, MT, WY, AK, CO, NM, UT, AZ, NV, CA, plus all of Canada |

> **Note:** `opsTools` comes bundled with a starter 1950s dataset ([`sample_opsig_db.txt`](../opstools/sample_layout/sample_opsig_db.txt)) so you can test `ops opsig` commands immediately offline before downloading the full regional files.

---

## Step A: Download Regional OpSIG Database Files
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

## Step B: Search for Prototype Shippers & Consignees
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

## Step C: Auto-Generate Waybills Paired with Your On-Layout Industries
Instead of copying and pasting records manually, `ops opsig generate-waybills` automatically connects your layout to the OpSIG database:

1. **Reads Your On-Layout Tracks (`layout.yaml`)**: Inspects every `industry`, `team`, `interchange`, and `car_float` track and looks at its `commodities_shipped` and `commodities_received` lists.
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
   - Matches the inferred AAR type to an available car in your `roster.yaml`.

```bash
ops opsig generate-waybills \
  --layout my_layout/layout.yaml \
  --roster my_layout/roster.yaml \
  --count 9 \
  --max-year 1960 \
  --seed 42 \
  --yaml-out my_layout/opsig_traffic.yaml \
  --output output/opsig_waybills.html
```

- `--output output/opsig_waybills.html` renders a ready-to-print 3x3 sheet of 9 prototype waybills sized for your 2.5" x 3.5" gaming card sleeves.
- `--yaml-out my_layout/opsig_traffic.yaml` saves the generated waybills as a standard traffic YAML file so you can edit them or feed them straight into `ops switchlist`!
- Add `--append` to concatenate new OpSIG waybills onto an existing `traffic.yaml`, or use **`ops traffic build`** to generate and combine OpSIG off-layout traffic, on-layout local moves (`ops traffic local`), and bridge/overhead traffic (`ops traffic bridge`) into a single session `traffic.yaml` (also available in `/editor` via **Auto-Generate from OpSIG**).

---

## Step D: Generate a Train Switch List from Your OpSIG Traffic
Once `opsig_traffic.yaml` is created, generate a matching Southern Pacific Form 2603 Conductor's Switch List for those exact OpSIG shipments:

```bash
ops switchlist \
  --layout my_layout/layout.yaml \
  --roster my_layout/roster.yaml \
  --traffic my_layout/opsig_traffic.yaml \
  --train "Extra 2788 West (Local 502)" \
  --output output/opsig_switch_list.html
```
