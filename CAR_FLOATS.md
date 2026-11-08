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
