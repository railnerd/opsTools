# Car Cards, Supplies & Printing Guide

> **Navigation:** [Home](../README.md) &bull; [Shelf Layout Tutorial](SHELF_LAYOUT_TUTORIAL.md) &bull; [Full Operations Tutorial](TUTORIAL.md) &bull; [CLI Reference](CLI_REFERENCE.md)

OpsTools supports two physical car-card systems. Pick whichever fits your fascia boxes and club standards—or filter the Print Paperwork page (`/print`) to hide the one you don't use.

---

## 1. Which Card System Should You Use?

### Option A: Gaming Card Sized Waybills (`2.5" × 3.5"` Sleeves, Tony Thompson Style)
- Uses standard clear trading-card sleeves (**Ultra-PRO** or **BCW** penny sleeves / deck protectors).
- Each car gets a permanent **Sleeve Backer** (`9/sheet`) plus an adhesive **Sleeve Label** (**Avery Presta 94200 / 5160**, `30/sheet`) on the outside of the sleeve.
- Active waybills (`9/sheet`) slip inside the sleeve in front of the backer in **varied decks of 3–5 shipments** per car.
- **Label Placement**: Defaults to **Top / Below Heading** (`CAR INITIAL | CAR NUMBER` + `AAR CLASS | LENGTH/CAPY`) so overlay slips and waybills leave the car ID unobstructed. Classic **Bottom** placement (`SP 94821 [XM]`) is also selectable in the toolbar.
- Use the **Card Sleeve Simulator** page (`/simulator`, linked in the top navigation) to check alignment before printing.

### Option B: Micro-Mark Car Card Pockets (`2.0" × 3.0"`)
- Sized for **Micro-Mark** `2" × 3"` car card pockets (`12/sheet` on 4×3 Letter grid):
  - **Single-Cycle Waybills** (`/print/waybills-micromark`) & **Empty Car Bills** (`/print/empty-micromark`) with top `CAR INITIAL` / `CAR NUMBER` boxes.
  - **4-Cycle Foldover Waybills** (`/print/waybills-4cycle`, `6/sheet`): `4.0" × 3.0"` cards that fold vertically in half to `2.0" × 3.0"` (Cycles 1 & 3 upright, Cycles 2 & 4 inverted).
  - **4-Cycle Double-Sided Duplex Waybills** (`/print/waybills-4cycle-duplex`, `12/sheet`): Cycles 1–2 on front, horizontally mirrored Cycles 3–4 on back for **"Flip on Long Edge"** two-sided printing.

---

## 2. Recommended Shopping List

| Component | Recommended Supply | Sheet Layout | Notes |
| :--- | :--- | :--- | :--- |
| **Car Card Sleeves** | Ultra-PRO or BCW `2.5" × 3.5"` clear sleeves | — | Standard trading card size |
| **Sleeve Labels** | **Avery Presta 94200** (or **5160 / 8160**) | `1" × 2-5/8"` (`30/sheet`, 3×10) | **Glossy Clear** (e.g. 94200 / 18660) looks seamless on sleeves |
| **Card Backers** | 65–110 lb white cardstock | `8.5" × 11"` (`9/sheet`, 3×3) | Permanent car insert behind waybills |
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
6. **Saved Browser Preferences**: Every print page automatically remembers your **Label Position**, **Pre-colored Paper**, **Show Rubber Stamps**, and **Duplex Back X / Y (mm)** settings in `localStorage`. Click **Reset Print Defaults** on the Dashboard to clear them.

---

## 4. Calibrating Double-Sided Duplex Waybills

Home duplex printers often shift the back side by 1–4 mm when flipping a sheet. Before printing a full batch of **4-Cycle Duplex Waybills**:

1. Open **`/print/duplex-calibration`** (or run `ops calibration`, or click **Duplex Calibration Sheet** on the Dashboard).
2. Print the 2-page sheet **Two-Sided (Flip on Long Edge)** at **100% / Actual Size**.
3. Verify the printed `4.00 IN`, `3.00 IN`, and `100 MM` rulers.
4. Hold the sheet up to a light: compare the **red** back-side crosshairs against the **black** front-side crosshairs (each tick on the crosshair arms = **2 mm**).
5. Enter the needed **Back X (mm)** and **Back Y (mm)** correction in the toolbar. Your offsets are saved automatically and applied to every `/print/waybills-4cycle-duplex` print job.

---

## Direct Headless PDF Export (`--pdf` & `ops packet`)

Prefer saving ready-to-print PDFs directly from the command line without opening a browser print dialog? Pass `--pdf` (or an `-o file.pdf` path) to any printable `ops` command:

```bash
ops switchlist --all --pdf
ops waybills --separate-perishable --pdf
ops packet --section all
```

By default, `opsTools` uses your installed **Google Chrome, Chromium, Microsoft Edge, or Brave** in headless mode with zero extra Python packages required. You can also install Playwright (`pip install 'opstools[pdf]' && playwright install chromium`) or WeasyPrint (`pip install 'opstools[pdf-weasyprint]'`) and select `--pdf-engine chrome|playwright|weasyprint`.

---

## Appendix: Physical Supplies, Sleeve Labels & Car Card Assembly

`opsTools` uses a modern gaming card sleeve system (2.5" x 3.5") that eliminates folded paper pockets, stapling, and tape:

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

   # Empty car bills (canary yellow stock), bad order slips (coral stock), & overlay slips
   ops empty-bills --output output/empty_car_bills.html
   ops bad-orders --output output/bad_order_slips.html
   ops overlays --output output/overlay_slips.html
   ```
   Print on bond paper or light cardstock, cut out, and slip into the top opening of the sleeve in front of the backer card. When the car delivers or moves empty, simply swap or cycle the insert!

   - **Printing on Physical Colored Paper Stock**:
     - **Canary Yellow Paper**: When feeding canary yellow paper for `empty_car_bills.html`, check the **"Pre-colored Canary Paper (Plain Background)"** box in the toolbar so yellow toner isn't printed on yellow paper.
     - **Coral / Salmon Paper**: When feeding coral paper for `bad_order_slips.html`, check **"Pre-colored Coral Paper (Plain Background)"**.
     - **Pink Paper for Perishables**: When printing `prototype_waybills_perishable.html` on pink stock, check **"Pre-colored Paper (Plain Background)"** or use the **Pink Paper** button in the waybill toolbar.
