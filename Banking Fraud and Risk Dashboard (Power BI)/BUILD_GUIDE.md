# Banking Fraud and Risk Dashboard: Build Guide

Work through this top to bottom in Power BI Desktop. Everything you need
is here: Power Query code, relationships, DAX, and the layout of each page.
Power BI can't be scripted into a `.pbix`, so you do the clicking. Every
step names the exact menu or button.

Source file: `Data/banking_transactions.csv` (10,000 rows, 20 columns, no nulls, no duplicates)

---

## Part 1: Power Query (the cleaning)

### 1.1 Load the CSV

1. Open Power BI Desktop > **Home** > **Get data** > **Text/CSV**.
2. Pick `Data/banking_transactions.csv` > **Transform Data** (not Load).
   The Power Query Editor opens.
3. Rename the query (right panel, "Query Settings" > Name): `FactTransactions`.

### 1.2 Replace the query with this code

Click **Home** > **Advanced Editor**, delete everything, paste this, click **Done**.
Change the file path to wherever your `Data` folder lives.
The `"en-US"` at the end of the type step matters: the CSV uses dots as decimal
separators, and on a German or Indian Windows locale Power BI would otherwise
misread `17829.01` or fail on `TRUE`/`FALSE`.

```m
let
    Source = Csv.Document(File.Contents("C:\Users\varsh\Downloads\Job Search\05 Projects\Banking Fraud and Risk Dashboard (Power BI)\Data\banking_transactions.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),

    // 1. Data types
    Typed = Table.TransformColumnTypes(Promoted, {
        {"transaction_id", Int64.Type}, {"transaction_amount", type number},
        {"login_attempts", Int64.Type}, {"device_risk_score", type number},
        {"transfer_frequency", Int64.Type}, {"anomaly_score", type number},
        {"account_age_days", Int64.Type}, {"transaction_time_hour", Int64.Type},
        {"failed_transactions_last_30d", Int64.Type}, {"avg_monthly_balance", type number},
        {"daily_transaction_count", Int64.Type}, {"geo_distance_km", type number},
        {"session_duration_minutes", type number}, {"transaction_velocity_score", type number},
        {"card_present_flag", Int64.Type}, {"international_transaction_flag", Int64.Type},
        {"suspicious_ip_flag", Int64.Type}, {"fraud_flag", type logical}
    }, "en-US"),

    // 2. Fraud as 1/0 (summable)
    Fraud = Table.AddColumn(Typed, "Fraud", each if [fraud_flag] then 1 else 0, Int64.Type),

    // 3. Band columns, each with a sort-order column
    AnomalyBand = Table.AddColumn(Fraud, "Anomaly Score Band", each
        if [anomaly_score] <= 0.2 then "0.0-0.2"
        else if [anomaly_score] <= 0.4 then "0.2-0.4"
        else if [anomaly_score] <= 0.6 then "0.4-0.6"
        else if [anomaly_score] <= 0.8 then "0.6-0.8"
        else "0.8-1.0", type text),
    AnomalyBandSort = Table.AddColumn(AnomalyBand, "Anomaly Band Sort", each
        if [anomaly_score] <= 0.2 then 1
        else if [anomaly_score] <= 0.4 then 2
        else if [anomaly_score] <= 0.6 then 3
        else if [anomaly_score] <= 0.8 then 4
        else 5, Int64.Type),

    DeviceBand = Table.AddColumn(AnomalyBandSort, "Device Risk Band", each
        if [device_risk_score] < 40 then "Low (0-39)"
        else if [device_risk_score] < 70 then "Medium (40-69)"
        else "High (70-100)", type text),
    DeviceBandSort = Table.AddColumn(DeviceBand, "Device Risk Sort", each
        if [device_risk_score] < 40 then 1
        else if [device_risk_score] < 70 then 2
        else 3, Int64.Type),

    LoginBand = Table.AddColumn(DeviceBandSort, "Login Attempts Band", each
        if [login_attempts] <= 3 then "1-3"
        else if [login_attempts] <= 6 then "4-6"
        else if [login_attempts] <= 9 then "7-9"
        else "10+", type text),
    LoginBandSort = Table.AddColumn(LoginBand, "Login Attempts Sort", each
        if [login_attempts] <= 3 then 1
        else if [login_attempts] <= 6 then 2
        else if [login_attempts] <= 9 then 3
        else 4, Int64.Type),

    VelocityBand = Table.AddColumn(LoginBandSort, "Velocity Band", each
        if [transaction_velocity_score] <= 25 then "0-25"
        else if [transaction_velocity_score] <= 50 then "26-50"
        else if [transaction_velocity_score] <= 75 then "51-75"
        else "76-100", type text),
    VelocityBandSort = Table.AddColumn(VelocityBand, "Velocity Sort", each
        if [transaction_velocity_score] <= 25 then 1
        else if [transaction_velocity_score] <= 50 then 2
        else if [transaction_velocity_score] <= 75 then 3
        else 4, Int64.Type),

    AmountBand = Table.AddColumn(VelocityBandSort, "Amount Band", each
        if [transaction_amount] < 1000 then "Under 1k"
        else if [transaction_amount] < 5000 then "1k-5k"
        else if [transaction_amount] < 10000 then "5k-10k"
        else if [transaction_amount] < 20000 then "10k-20k"
        else "20k+", type text),
    AmountBandSort = Table.AddColumn(AmountBand, "Amount Band Sort", each
        if [transaction_amount] < 1000 then 1
        else if [transaction_amount] < 5000 then 2
        else if [transaction_amount] < 10000 then 3
        else if [transaction_amount] < 20000 then 4
        else 5, Int64.Type),

    AgeBand = Table.AddColumn(AmountBandSort, "Account Age Band", each
        if [account_age_days] < 365 then "Under 1 year"
        else if [account_age_days] < 1095 then "1-3 years"
        else if [account_age_days] < 2555 then "3-7 years"
        else "7+ years", type text),
    AgeBandSort = Table.AddColumn(AgeBand, "Account Age Sort", each
        if [account_age_days] < 365 then 1
        else if [account_age_days] < 1095 then 2
        else if [account_age_days] < 2555 then 3
        else 4, Int64.Type),

    TimeBand = Table.AddColumn(AgeBandSort, "Time of Day", each
        if [transaction_time_hour] <= 5 then "Night"
        else if [transaction_time_hour] <= 11 then "Morning"
        else if [transaction_time_hour] <= 17 then "Afternoon"
        else "Evening", type text),
    TimeBandSort = Table.AddColumn(TimeBand, "Time of Day Sort", each
        if [transaction_time_hour] <= 5 then 1
        else if [transaction_time_hour] <= 11 then 2
        else if [transaction_time_hour] <= 17 then 3
        else 4, Int64.Type),

    // 4. Readable labels for the 0/1 flags
    CardLabel = Table.AddColumn(TimeBandSort, "Card Presence", each
        if [card_present_flag] = 1 then "Card Present" else "Card Not Present", type text),
    BorderLabel = Table.AddColumn(CardLabel, "Transaction Type", each
        if [international_transaction_flag] = 1 then "International" else "Domestic", type text),
    IPLabel = Table.AddColumn(BorderLabel, "IP Status", each
        if [suspicious_ip_flag] = 1 then "Suspicious IP" else "Clean IP", type text)
in
    IPLabel
```

Click **Close & Apply**. Power BI loads the table.

### 1.3 Dimension queries (small lookup tables)

Make each of these from the Home ribbon: **New Source** > **Blank Query** >
**Advanced Editor** > paste > **Done**. Rename each one as shown.

**DimChannel**
```m
let
    Source = Table.Distinct(Table.SelectColumns(FactTransactions, {"payment_channel"}))
in
    Source
```

**DimAuthentication**
```m
let
    Source = Table.Distinct(Table.SelectColumns(FactTransactions, {"authentication_type"}))
in
    Source
```

**DimHour** (0 to 23, with time of day)
```m
let
    Hours = Table.TransformColumnTypes(
        Table.FromRecords(List.Transform({0..23}, each [Hour = _])),
        {{"Hour", Int64.Type}}),
    WithTime = Table.AddColumn(Hours, "Time of Day", each
        if [Hour] <= 5 then "Night"
        else if [Hour] <= 11 then "Morning"
        else if [Hour] <= 17 then "Afternoon"
        else "Evening", type text)
in
    WithTime
```

Click **Home** > **Close & Apply**.

Without the `Int64.Type` on DimHour, Hour loads as text and the relationship to
`transaction_time_hour` (whole number) cannot be created.

---

## Part 2: Data model

Go to **Model view** (left sidebar, third icon). Drag these to build single-direction
one-to-many relationships (many = FactTransactions side, one = dimension side):

| From (dimension, "one") | To (FactTransactions, "many") |
|---|---|
| DimChannel[payment_channel] | FactTransactions[payment_channel] |
| DimAuthentication[authentication_type] | FactTransactions[authentication_type] |
| DimHour[Hour] | FactTransactions[transaction_time_hour] |

Check the relationship line: "1 to *" and the arrow points from the dimension to the fact.

**Sort the band columns** (this is what makes charts order 0.0-0.2 before 0.8-1.0 instead of alphabetically):
1. Click the table **FactTransactions** in the Data view (second icon).
2. Click the column **Anomaly Score Band**. In the **Column tools** tab > **Sort by column** > choose **Anomaly Band Sort**.
3. Repeat for: Device Risk Band > Device Risk Sort; Login Attempts Band > Login Attempts Sort;
   Velocity Band > Velocity Sort; Amount Band > Amount Band Sort; Account Age Band > Account Age Sort;
   Time of Day > Time of Day Sort.

Hide the sort columns afterwards: right-click each one > **Hide in report view**.

Keep one table, not five, for the risk bands. The plan wanted separate band dimensions;
sorting the band columns in place is the standard, simpler way to get the same result.

Do not mark any table as a date table. This dataset has no dates.

**Use the dimension columns in visuals.** For axes and slicers, always drag
`payment_channel` from **DimChannel**, `authentication_type` from **DimAuthentication**
and `Hour` from **DimHour**. Then hide the duplicates in the fact table: in
**FactTransactions**, right-click `payment_channel`, `authentication_type` and
`transaction_time_hour` > **Hide in report view**.

**Stop Power BI from summing IDs.** In Data view, click **FactTransactions** >
column `transaction_id` > **Column tools** > **Summarization: Don't summarize**.
Otherwise the Page 4 table collapses into one row with a summed ID.

---

## Part 3: What-if threshold parameter

1. **Modeling** tab > **New parameter** > **Numeric range**.
2. Name: `Alert Threshold`. Data type: **Decimal number**. Minimum: `0`. Maximum: `1`.
   Increment: `0.05`. Default: `0.6`. **Untick** "Add slider to this page"
(you add the slicer yourself on Page 3 later).
3. Click **OK**. Power BI creates a table called `Alert Threshold` and a measure called
   `Alert Threshold Value`. The measures below use that name.

This measure lives in the **Alert Threshold** table (Power BI puts it there).
If it is missing or named differently, right-click the **Alert Threshold** table >
**New measure** and paste:
```dax
Alert Threshold Value = SELECTEDVALUE('Alert Threshold'[Alert Threshold], 0.6)
```

---

## Part 4: DAX measures

**Every measure in this part goes in the FactTransactions table.** For each one:
Data pane > right-click **FactTransactions** > **New measure** > paste the whole
block (name and formula) into the formula bar > Enter. One measure at a time.

The only measure that lives elsewhere is `Alert Threshold Value`, which sits in the
**Alert Threshold** table (Part 3).

### KPIs (table: FactTransactions)
```dax
Total Transactions = COUNTROWS(FactTransactions)

Fraud Transactions = SUM(FactTransactions[Fraud])

Fraud Rate % = DIVIDE([Fraud Transactions], [Total Transactions])

Total Amount = SUM(FactTransactions[transaction_amount])

Fraud Amount = CALCULATE([Total Amount], FactTransactions[Fraud] = 1)

Fraud Amount Share % = DIVIDE([Fraud Amount], [Total Amount])

Avg Fraud Ticket = DIVIDE([Fraud Amount], [Fraud Transactions])
```

### Signal evaluation (table: FactTransactions)
```dax
Fraud Rate Lift =
DIVIDE([Fraud Rate %], CALCULATE([Fraud Rate %], ALL(FactTransactions)))
```
Above 1.0 means the segment is riskier than average. The baseline ignores all filters
on FactTransactions, so it is always the overall fraud rate (12.5%).

### Alert threshold simulator (table: FactTransactions)

The threshold is read into a variable first. Putting a measure directly inside a
CALCULATE filter is not allowed in older Power BI versions and is slower in newer ones.

```dax
Alerts Raised =
VAR t = [Alert Threshold Value]
RETURN CALCULATE([Total Transactions], FactTransactions[anomaly_score] >= t)

True Positives =
VAR t = [Alert Threshold Value]
RETURN CALCULATE([Fraud Transactions], FactTransactions[anomaly_score] >= t)

False Positives = [Alerts Raised] - [True Positives]

Missed Fraud = [Fraud Transactions] - [True Positives]

Detection Rate = DIVIDE([True Positives], [Fraud Transactions])

Alert Precision = DIVIDE([True Positives], [Alerts Raised])

Fraud Amount Caught =
VAR t = [Alert Threshold Value]
RETURN CALCULATE([Fraud Amount], FactTransactions[anomaly_score] >= t)

Analyst Workload per 1000 =
DIVIDE([Alerts Raised], [Total Transactions]) * 1000
```

**Formats** (click the measure > **Measure tools**): set `Fraud Rate %`,
`Fraud Amount Share %`, `Detection Rate`, `Alert Precision` to **Percentage, 1 decimal**;
`Fraud Rate Lift` to **Decimal, 2 places**; `Analyst Workload per 1000` to 1 decimal;
amounts to **Whole number with thousands separator**.

### Check your measures against the verified numbers

At threshold **0.60** you should see exactly these (from `scripts/verify_findings.py`):

| Measure | Expected at 0.60 |
|---|---|
| Alerts Raised | 1,553 |
| True Positives | 1,113 |
| False Positives | 440 |
| Missed Fraud | 138 |
| Detection Rate | 89.0% |
| Alert Precision | 71.7% |
| Analyst Workload per 1000 | 155.3 |
| Fraud Rate % (no filters) | 12.5% |

If yours differ, check the Power Query band code first.

---

## Part 5: Report pages (detailed layout)

Every visual below has an exact **position and size**. To set them: select the
visual > **Format** pane (paint roller) > **General** > **Properties** > **Size**
(Height, Width) and **Position** (Horizontal = X, Vertical = Y). Type the numbers;
do not drag. This is what makes everything line up.

### 5.0 One-time setup (do this before building any page)

**A. Apply the theme** (sets blue/coral/teal/amber chart colours, fonts, white cards with
rounded borders and a soft shadow, a navy table header and a light blue-grey page background):
**View** > **Themes** dropdown > **Browse for themes** > pick `Fraud_Theme.json`
from the project folder. Re-import it if you used the old grey version.

**A2. Remove colours you painted by hand (why your charts stay grey).** A colour set on
a visual always beats the theme. Power BI never lets a theme overwrite it. So for every chart
you already built: select it > **Format** pane > **Visual** > open **Bars** / **Columns** /
**Lines** > **Colors** > click **Reset to default** at the bottom of that section. Do the same
for **Data labels** and the **Callout value** of cards if you coloured them. After the reset
the chart takes the theme colour. Only set a colour by hand where this guide says so.

**B. Page size**, on every page: click empty canvas > **Format** pane >
**Canvas settings** > **Type: 16:9** (1280 x 720).

**C. The colour rule**

| Use | Colour | Hex |
|---|---|---|
| Normal bars and lines (theme default, nothing to set) | Blue | `#2E6FBA` |
| Fraud, risk, reference lines, high-risk bands | Coral red | `#E4572E` |
| Medium risk | Amber | `#F2A541` |
| Safe / fraud caught (good news) | Teal | `#2BA6A0` |
| Header banner, headlines, numbers | Navy | `#1F2A44` |
| Labels, small text | Slate | `#5B6478` |
| Borders | Light grey-blue | `#E3E7EE` |
| Page background | Light blue-grey | `#F4F6FA` |

Coral is never used for titles or borders. If everything is coral, nothing stands out.

**D. Header used on every page** (a navy banner with two text boxes on top of it).

First the banner: **Insert** > **Shapes** > **Rectangle**. Size and position: X 0, Y 0,
W 1280, H 70. **Format** > **Style** > **Fill**: `#1F2A44`, transparency 0; **Border**: off.
Then right-click it > **Send to back**.

| Text box | Text | Font | X | Y | W | H |
|---|---|---|---|---|---|---|
| Label | `BANKING FRAUD AND RISK DASHBOARD` | Segoe UI Bold, 9, `#AFC3E0` | 20 | 6 | 600 | 24 |
| Headline | (page headline, see each page) | Segoe UI Semibold, 18, `#FFFFFF` | 20 | 26 | 1240 | 38 |

The theme already turns text box background and border off. No quote marks around the
headline. Build banner and text boxes once on Page 1, select all three, copy (Ctrl+C) and
paste (Ctrl+V) on the other pages; they keep their position.

**E. Every chart, every page**
- **Title**: on, Segoe UI Semibold 12, `#1F2A44`, written as a sentence (given below).
- **Y-axis / X-axis titles**: Off (the chart title already says what it is).
- **Gridlines**, axis titles off, data labels on: the theme sets all three, nothing to do.
- **Bar and line colour**: leave it on the theme default unless a step below says otherwise.
- **Bar charts on Pages 1 and 2**: **Data labels** > **Options** > **Position: Inside end**, value colour white,
  so the labels don't collide with the dashed reference line.

---

### Page 1: Overview

**Headline:** `Fraud is 1 in 8 transactions, and it is flat across channel, authentication and time of day`

**Row 1: slicers** (Slicer visual > Format > **Slicer settings** > **Style: Dropdown**;
**Slicer header**: on, size 9, `#5B6478`; rename the header text as given)

| Field | Header text | X | Y | W | H |
|---|---|---|---|---|---|
| DimChannel[payment_channel] | Payment channel | 20 | 80 | 300 | 50 |
| DimAuthentication[authentication_type] | Authentication | 333 | 80 | 300 | 50 |
| FactTransactions[Transaction Type] | Domestic / International | 646 | 80 | 300 | 50 |
| FactTransactions[Card Presence] | Card presence | 959 | 80 | 300 | 50 |

Leave all slicers on **All** before taking screenshots.

**Row 2: KPI cards** (use the **Card** visual; Format > **Callout value**: size 28;
**Category label**: on, size 10, `#5B6478`)

Newer Power BI versions give the "123" Card a new layout with the label above the number.
To get number on top, label below, centred: select the card > **Format** pane > **Visual** tab >
type `position` in the **Search** box at the top of the pane > set the label position to
**Below value**; then search `alignment` > set horizontal alignment to **Center**. If neither
appears, look in the Visualizations gallery (hover the icons to read their names) for
**Card (legacy)** and use that instead, which puts the label below the number by default.

| Measure | Callout colour | X | Y | W | H | Expected (all slicers = All) |
|---|---|---|---|---|---|---|
| Total Transactions | `#1F2A44` | 20 | 142 | 300 | 96 | 10K |
| Fraud Rate % | `#E4572E` | 333 | 142 | 300 | 96 | 12.5% |
| Fraud Amount | `#E4572E` | 646 | 142 | 300 | 96 | 15.66M |
| Avg Fraud Ticket | `#1F2A44` | 959 | 142 | 300 | 96 | 12.52K |

**Row 3: three charts side by side**

| Chart | Visual type | Fields | Title | X | Y | W | H |
|---|---|---|---|---|---|---|---|
| A | Clustered bar | Y-axis: DimChannel[payment_channel]; X-axis: Fraud Rate % | Fraud rate by payment channel | 20 | 254 | 404 | 446 |
| B | Clustered bar | Y-axis: DimAuthentication[authentication_type]; X-axis: Fraud Rate % | Fraud rate by authentication type | 438 | 254 | 404 | 446 |
| C | Line chart | X-axis: DimHour[Hour]; Y-axis: Fraud Rate % | Fraud rate by hour of day | 856 | 254 | 404 | 446 |

Settings for A and B:
1. **Bars** > **Color**: leave the theme blue (Reset to default if it is grey).
2. **X-axis** > **Range**: Minimum `0`, Maximum `0.2` (so all three charts share a 0 to 20% scale).
3. **Data labels**: On.
4. Sort: click **...** on the visual > **Sort axis** > Fraud Rate % > **Sort descending**.
5. **Analytics** pane (magnifier icon) > **Constant line** (not Average line) > **Add** >
   **Value** > click **fx** > **Format style: Field value** > field **Fraud Rate %** > OK.
   Colour `#E4572E`, style **Dashed**, width 2, **Data label: On** (shows the value).
   Why not Average line: it averages the 4 bars (12.4%), not the overall rate (12.5%).
   The constant line bound to Fraud Rate % shows the true overall rate and follows the slicers.

Settings for C:
1. **Lines** > **Color**: theme blue, stroke width 3.
2. **Lines** > **Shape**: turn **Smooth** off (straight segments; smoothing invents curves).
3. **Y-axis** > **Range**: Minimum `0`, Maximum `0.2`.
4. **X-axis** > **Type: Categorical** (so all 24 hours show as 0 to 23).
5. **Markers**: On, size 5 (they take the line colour).
6. **Analytics** > **Y-axis constant line** bound to Fraud Rate % with **fx**: same coral dashed style as A and B.
7. **Data labels**: Off on this chart only (24 labels crowd the line; the mockup has none).

Expected: channel and authentication bars between 11% and 13%; hourly line
between about 9% and 15%, all hugging the coral line.

---

### Page 2: Risk Signals

**Headline:** `Only the anomaly score separates fraud from normal transactions`

| # | Visual | Fields | Title | X | Y | W | H |
|---|---|---|---|---|---|---|---|
| 1 | Clustered column | X-axis: Anomaly Score Band; Y-axis: Fraud Rate % | Fraud rate by anomaly score band | 20 | 80 | 820 | 360 |
| 2 | Text box | (text below) | none | 856 | 80 | 404 | 360 |
| 3 | Clustered bar | Y: Device Risk Band; X: Fraud Rate Lift | Device risk score | 20 | 456 | 298 | 244 |
| 4 | Clustered bar | Y: Login Attempts Band; X: Fraud Rate Lift | Login attempts | 334 | 456 | 298 | 244 |
| 5 | Clustered bar | Y: IP Status; X: Fraud Rate Lift | IP flag | 648 | 456 | 298 | 244 |
| 6 | Clustered bar | Y: Velocity Band; X: Fraud Rate Lift | Transaction velocity | 962 | 456 | 298 | 244 |

Visual 1 (the key chart):
1. **Columns** > **Color** > click **fx** > **Format style: Rules** > based on **Fraud Rate %**
   (choose **Number**, not Percent, in the rule boxes):
   - If value `>= 0` and `< 0.05` then `#2BA6A0` (teal, safe)
   - If value `>= 0.05` and `< 0.5` then `#F2A541` (amber, watch)
   - If value `>= 0.5` and `<= 1` then `#E4572E` (coral, fraud)
   This gives a traffic light: two teal bands, one amber, two coral.
2. **Data labels**: On, size 10. Expected: 0.0%, 0.2%, 7.3%, 61.0%, 91.5%.
3. **Y-axis** > **Range**: 0 to 1.
4. Check the band order is 0.0-0.2 first (Part 2 sort-by-column step).

Visual 2 (text box), Segoe UI 12, `#1F2A44`, background on (white), border on:
- Line 1, bold: `What predicts fraud`
- `Above 0.6 anomaly score, 61% to 92% of transactions are fraud. Below 0.4, almost none are.`
- Line, bold: `What does not`
- `Device risk, login attempts, IP flag and velocity all sit at a lift of about 1.0: no better than random. Account age 1 to 3 years is the only weak exception (14% fraud, lift 1.13).`

Visuals 3 to 6 (the four lift charts), same settings on each:
1. **Bars** > **Color**: theme blue (they all sit at about 1.0, so one calm colour is right).
2. **X-axis** > **Range**: Minimum `0`, Maximum `1.5` (same scale on all four).
3. **Data labels**: On, format 0.00.
4. **Analytics** > **Constant line** > Value `1` > colour `#E4572E`, dashed, width 2,
   data label on, text "No lift (1.0)".
5. Title size 11 (smaller than visual 1, so visual 1 reads as the main chart).

Expected: every bar between 0.93 and 1.04, sitting on the coral line.

---

### Page 3: Threshold Simulator

**Headline:** `At a 0.60 threshold, 89% of fraud is caught and about 7 in 10 alerts are real`

| # | Visual | Fields | X | Y | W | H |
|---|---|---|---|---|---|---|
| 1 | Slicer | Alert Threshold[Alert Threshold] | 20 | 80 | 300 | 100 |
| 2 | Text box (recommendation) | text below | 20 | 196 | 300 | 504 |
| 3 to 8 | 6 Cards | see table below | see below | 80 | 144 | 100 |
| 9 | Line chart (trade-off curve) | see below | 336 | 196 | 924 | 504 |

Slicer (1): **Slicer settings** > **Style: Single value** (gives a slider);
header text `Alert threshold (anomaly score)`; **Values** font size 14. Set it to 0.6.

Cards (3 to 8), all W 144, H 100, Y 80, callout size 20, category label size 9:

| Measure | Card label | Callout colour | X | Expected at 0.60 |
|---|---|---|---|---|
| Alerts Raised | Alerts raised | `#1F2A44` | 336 | 1,553 |
| Detection Rate | Fraud caught | `#2BA6A0` | 492 | 89.0% |
| Alert Precision | Alerts that are fraud | `#2E6FBA` | 648 | 71.7% |
| Missed Fraud | Fraud missed | `#E4572E` | 804 | 138 |
| Fraud Amount Caught | Fraud amount caught | `#2BA6A0` | 960 | about 13.86M |
| Analyst Workload per 1000 | Alerts per 1,000 txns | `#1F2A44` | 1116 | 155.3 |

To rename a card label: select the card > in the **Fields** well, double-click the
measure name > type the new label.

Line chart (9):
1. **X-axis**: Alert Threshold[Alert Threshold]. **Y-axis**: Detection Rate and Alert Precision.
2. **Lines** > series colours: Detection Rate `#2BA6A0` (teal), Alert Precision `#2E6FBA` (blue).
   Stroke width 3, markers on, smooth off.
3. **Y-axis** range 0 to 1; **Legend**: on, position Top left.
4. Title: `Trade-off: more fraud caught means more false alerts`.
5. **Analytics** > **X-axis constant line** at `0.6`, coral `#E4572E` dashed, label "Recommended 0.60".
6. **Stop the slicer filtering the curve**: select the slicer > **Format** ribbon >
   **Edit interactions** > on the line chart click the **None** icon (circle with a line).
   Click Edit interactions again to finish. The cards still react to the slider.

Recommendation text box (2), Segoe UI 11, white background, border on:
- Bold: `Recommendation: 0.60`
- `Catches 89% of fraud (1,113 of 1,251 cases). About 7 in 10 alerts are real fraud.`
- Bold: `If analyst capacity is tight: 0.65`
- `Same F1 score, fewer alerts (128 vs 155 per 1,000 transactions), but detection drops to 80%.`
- Italic, `#5B6478`: `The threshold is a business decision: it trades fraud caught against analyst workload.`

---

### Page 4: Transaction Drill-down

**Headline:** `High-risk transactions (anomaly score 0.8 and above)`

**Page filter first:** click empty canvas > **Filters** pane > drag
FactTransactions[anomaly_score] into **Filters on this page** > **Advanced filtering** >
**is greater than or equal to** `0.8` > **Apply filter**.

| # | Visual | Field | Label | Callout colour | X | Y | W | H | Expected |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Card | Total Transactions | High-risk transactions | `#1F2A44` | 20 | 80 | 404 | 96 | 633 |
| 2 | Card | Fraud Rate % | Of which fraud | `#E4572E` | 438 | 80 | 404 | 96 | about 91% |
| 3 | Card | Fraud Amount | Fraud amount at stake | `#E4572E` | 856 | 80 | 404 | 96 | about 7.3M |
| 4 | Table | see below | | | 20 | 192 | 1240 | 508 | |

Table (4):
1. Columns in this order: transaction_id, transaction_amount, anomaly_score,
   device_risk_score, login_attempts, DimChannel[payment_channel],
   DimAuthentication[authentication_type], Fraud.
2. Rename headers (double-click in the Columns well): Transaction ID, Amount,
   Anomaly score, Device risk, Login attempts, Channel, Authentication, Fraud (1 = yes).
3. Check transaction_id shows **Don't summarize** (Part 2). If the table shows one row, that is the cause.
4. **Style presets**: leave on Default (the theme gives navy headers with white text and
   light striped rows). **Grid**: horizontal lines on, `#E3E7EE`.
5. Sort by anomaly_score descending (click its header).
6. **Cell elements** > Series: anomaly_score > **Data bars**: On, positive bar colour `#F6B8A4`.
7. **Cell elements** > Series: Fraud > **Font color** > fx > Rules: if value = 1 then `#E4572E`.

**Drill-through setup** (on this page): Visualizations pane > scroll to **Drill through** >
drag DimChannel[payment_channel] and DimAuthentication[authentication_type] into it.
Power BI adds a back arrow at the top left; move it to X 1220, Y 10, W 40, H 26.
Test: Page 1 > right-click the ATM bar > **Drill through** > **Transaction Drill-down**.
The page shows only high-risk ATM transactions.

---

### Final check before screenshots
- All slicers on **All**, threshold slider on **0.6**.
- No grey bars left (Reset to default, step 5.0 A2). Coral only on fraud values, reference lines and the two high anomaly bands.
- Tab names: Overview, Risk Signals, Threshold Simulator, Transaction Drill-down.
- **View** > **Gridlines** and **Snap to grid** off, so screenshots are clean.

---

## Part 6: Save and screenshots

1. **File** > **Save** (the file is `Banking Fraud and Risk Dashboard.pbix` in the project folder).
2. Take one screenshot per page: open the page, press **Win + Shift + S**, select the report
   canvas, save as `screenshots/page1_executive_overview.png`, `page2_risk_signal_review.png`,
   `page3_threshold_simulator.png`, `page4_transaction_drilldown.png`.
3. Done. Tell me, and I'll finish the README and push to GitHub.
