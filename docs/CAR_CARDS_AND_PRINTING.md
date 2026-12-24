# Car Cards, Supplies & Printing Guide

> **Navigation:** [Home](../README.md) &bull; [Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md) &bull; [Full Operations Tutorial](TUTORIAL.md) &bull; [CLI Reference](CLI_REFERENCE.md)

opsTools supports two physical car-card systems. Pick whichever fits your fascia boxes and club standards—or filter the **Waybills** page (`/waybills`) to hide the one you don't use.

---

## 1. Which Card System Should You Use?

### Option A: Gaming Card Sized Waybills (`2.5" × 3.5"` Sleeves, Tony Thompson Style)
- Uses standard clear trading-card sleeves (**Ultra-PRO** or **BCW** penny sleeves / deck protectors).
- Each car gets an adhesive **Sleeve Label** (**Avery Presta 94200 / 5160**, `30/sheet`) on the outside of the sleeve.
- Active waybills (`9/sheet`) slip inside the sleeve in **varied decks of 3–5 shipments** per car.
- **Label Placement**: Defaults to **Top / Below Heading** (`CAR INITIAL | CAR NUMBER` + `AAR CLASS | LENGTH/CAPY`) so overlay slips and waybills leave the car ID unobstructed. Classic **Bottom** placement (`SP 94821 [XM]`) is also selectable in the toolbar.
- Use the **Card Sleeve Simulator** page (`/simulator`, linked in the top navigation) to check alignment before printing.
- For background on this system, see [Tony Thompson's *Modeling the SP* blog](https://modelingthesp.blogspot.com/) and his [waybills posts](https://modelingthesp.blogspot.com/search/label/waybills).

### Option B: Micro-Mark Car Card Pockets (`2.0" × 3.0"`)
- Sized for **Micro-Mark** `2" × 3"` car card pockets (`12/sheet` on 4×3 Letter grid):
  - **Single-Move Waybills** (`/print/waybills-micromark`) & **Empty Car Bills** (`/print/empty-micromark`) with top `CAR INITIAL` / `CAR NUMBER` boxes.
  - **4-Cycle Foldover Waybills** (`/print/waybills-4cycle`, `6/sheet`): `4.0" × 3.0"` cards that fold vertically in half to `2.0" × 3.0"` (Cycles 1 & 3 upright, Cycles 2 & 4 inverted).
  - **4-Cycle Double-Sided Duplex Waybills** (`/print/waybills-4cycle-duplex`, `12/sheet`): Cycles 1–2 on front, horizontally mirrored Cycles 3–4 on back for **"Flip on Long Edge"** two-sided printing.
  - **Direction Shapes** (optional, both 4-cycle formats): check **Direction Shapes (■ East / ▲ West)** in the print toolbar (or pass `--destination-shapes`) to draw the cycle number inside a **square** for eastern off-layout destinations or a **triangle** for western ones (Rick Fortin style). On-layout destinations keep the plain cycle number.
- **Bills / Car**: The **Waybills** page filter bar caps single-move waybills printed per car at **2**, **4** (default), or **All** (CLI: `--max-per-car`).

---

## 2. Recommended Shopping List

| Component | Recommended Supply | Sheet Layout | Notes |
| :--- | :--- | :--- | :--- |
| **Car Card Sleeves** | Ultra-PRO or BCW `2.5" × 3.5"` clear sleeves | — | Standard trading card size |
| **Sleeve Labels** | **Avery Presta 94200** (or **5160 / 8160**) | `1" × 2-5/8"` (`30/sheet`, 3×10) | **Glossy Clear** (e.g. 94200 / 18660) looks seamless on sleeves |
| **Loaded Waybills (White)** | 20–24 lb bond paper (or 65 lb for 4-cycle) | `8.5" × 11"` (`9/sheet` or `12/sheet`) | Standard freight shipments |
| **Perishable Waybills (Pink)** | Pink 20–24 lb paper or cardstock | Same | Filter with `--separate-perishable` or toolbar **Pink Paper** button |
| **Empty Car Bills (Canary)** | Canary yellow 20–24 lb paper | `8.5" × 11"` (SP Form 151) | Empty car / home-route movements |
| **Bad Order Slips (Coral)** | Coral / salmon 20–24 lb paper | `8.5" × 11"` (SP Form 156) | Mechanical defect set-outs |
| **Form 19 / Track Warrants** | Canary yellow 20 lb or onion-skin paper | `8.5" × 11"` (2-up `8.5" × 5.5"`) | Operator pads |
| **Clearance Form A** | Buff / manila or white 20–24 lb paper | `8.5" × 11"` (4-up `4.25" × 5.5"`) | Station departure clearances |

---

## 3. Printing & Trimming Tips

1. **Always print at `100%` / `Actual Size`** on **Letter (`8.5" × 11"`)** paper. Never use "Fit to printable area" — it will shrink Avery labels and crop marks out of alignment.
2. **Enable "Background graphics"** in your browser's print dialog so colored bands, paper tints, and badges print cleanly.
3. **Outer Grey Crop Tick Marks**: Card and waybill sheets print subtle grey crop ticks in the outer page margins (instead of heavy dashed boxes around every card) so your trimmed cards look crisp and clean.
4. **Pre-Colored Paper Ink Saver**: When feeding physical pink, canary yellow, or coral paper into your printer, check **Pre-colored Paper (Plain Background)** in the page toolbar to suppress HTML background fills.
5. **Avery Sleeve Labels**: Die-cut borders are hidden by default when printing. To test alignment on plain paper first, check **Print with Alignment Outlines** in the `/print/labels` toolbar.
6. **Saved Browser Preferences**: Every print page automatically remembers your **Label Position**, **Pre-colored Paper**, **Show Rubber Stamps**, **Bills / Car**, **Direction Shapes**, and **Duplex Back X / Y (mm)** settings in `localStorage`. Click **Reset Print Defaults** on the **Waybills** page (`/waybills`) to clear them.

---

## 4. Calibrating Double-Sided Duplex Waybills

Home duplex printers often shift the back side by 1–4 mm when flipping a sheet. Before printing a full batch of **4-Cycle Duplex Waybills**:

1. Open **`/print/duplex-calibration`** (or run `ops calibration`, or click **Duplex Calibration Sheet** on the **Waybills** page (`/waybills`)).
2. Print the 2-page sheet **Two-Sided (Flip on Long Edge)** at **100% / Actual Size**.
3. Verify the printed `4.00 IN`, `3.00 IN`, and `100 MM` rulers.
4. Hold the sheet up to a light: compare the **red** back-side crosshairs against the **black** front-side crosshairs (each tick on the crosshair arms = **2 mm**).
5. Enter the needed **Back X (mm)** and **Back Y (mm)** correction in the toolbar. Your offsets are saved automatically and applied to every `/print/waybills-4cycle-duplex` print job.

---

## 5. Step-by-Step Assembly (2.5" × 3.5" Sleeves)

`opsTools` uses clear gaming card sleeves (`2.5" × 3.5"`) so you never have to fold pockets, staple, or tape:

```text
+-----------------------------------+
| SP 124089                [XM]     |  <-- Top Label (Default)
| (Avery 94200 clear sleeve label)  |      Label adheres to outside of sleeve
+-----------------------------------+
|                                   |
|      [ WAYBILL INSERT ]           |  <-- Slipped in and out during ops
|      Shipper: Butte County Rice   |      (Prototype Waybill, Empty Bill,
|      Consignee: Golden State Groc |       Bad Order, or Overlay slip)
|                                   |
+-----------------------------------+
| (Optional Classic Bottom Label)   |
+-----------------------------------+
```

1. **Print Sleeve Labels**:
   ```bash
   ops cards label --output output/sleeve_labels.html
   ```
   Print onto Avery Presta 94200 (or 5160) label sheets—use **Print with Alignment Outlines** on plain paper first to check alignment—and apply to the outside front of each sleeve (default **Top / Below Heading** leaves the lower area clear for overlay slips; `--label-position bottom` uses the classic bottom edge).
2. **Print & Insert Waybills and Slips**:
   ```bash
   ops waybills --separate-perishable --output output/prototype_waybills.html
   ops empty-bills --output output/empty_car_bills.html
   ops bad-orders --output output/bad_order_slips.html
   ops overlays --output output/overlay_slips.html
   ```
   Print, trim using the outer grey crop ticks, and slip into the labeled sleeve. When feeding physical pink, canary yellow, or coral paper, check **Pre-colored Paper (Plain Background)** in the toolbar so HTML background tints are suppressed.

---

## 6. Direct Headless PDF Export (`--pdf` & `ops packet`)

Prefer saving ready-to-print PDFs directly from the command line without opening a browser print dialog? Pass `--pdf` (or an `-o file.pdf` path) to any printable `ops` command:

```bash
ops switchlist --all --pdf
ops waybills --separate-perishable --pdf
ops packet --section all
```

By default, `opsTools` uses your installed **Google Chrome, Chromium, Microsoft Edge, or Brave** in headless mode with zero extra Python packages required. You can also install Playwright (`pip install 'opstools[pdf]' && playwright install chromium`) or WeasyPrint (`pip install 'opstools[pdf-weasyprint]'`) and select `--pdf-engine chrome|playwright|weasyprint`.
