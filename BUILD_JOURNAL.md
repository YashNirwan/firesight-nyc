# FireSight NYC: Build Journal

Decisions and reasoning, in order. Source material for the demo script and for
explaining every implementation choice unaided.

## Data pulls (Socrata API)
- Scope: Bronx only, complaints 2019 to Jan 8 2022, violations 2017 to Jan 8 2022.
  The Jan 9 2022 cutoff matters: every number in the demo is what the city could
  have seen BEFORE the Twin Parks fire. No hindsight leakage.
- Datasets confirmed working: 311 (erm2-nwe9), HPD violations (wvxf-dwi5),
  DOB violations (3h2n-5cm9), PLUTO (64uk-42ks), DOB complaints (eabe-havv).
- Gotchas hit and fixed:
  - 311 borough column is `borough`, not `boroname`; address is `incident_address`.
  - HPD has no `closedate` column; the status timestamp is `currentstatusdate`.
  - DOB complaints have NO block/lot, only BIN. Without a BIN-to-BBL crosswalk
    they cannot join to the building spine. Deferred; noted as future work.
  - PLUTO returns BBL as a float string ("2031430036.00000000"). Naive string
    joins silently match nothing. Normalized by stripping decimals and
    zero-padding to 10 chars (B + 5-digit block + 4-digit lot).

## Join strategy
- PLUTO is the spine (89,496 Bronx BBLs). Everything left-joins onto it.
- HPD BBL is constructed from boroid + block + lot with zero padding.

## The Class B discovery (key demo talking point)
- First pass pulled only Class C (immediately hazardous) violations and found
  ZERO door violations at Twin Parks, even though the building was famously
  cited in 2017 and 2019.
- Reason: self-closing door violations are mostly filed as Class B.
  A severity-only filter hides the single most predictive signal for this
  building. Added a dedicated pull matching 'SELF-CLOS' in the violation
  description across all classes: 28,396 door violations in the Bronx alone.
- This is the demo's data-integration moral: the deadliest signal in the
  dataset was invisible at the "obvious" severity tier.

## Risk score iterations (honest, no hardcoding Twin Parks)
1. v1: weighted sum, max-normalized. Problem: one outlier building (33 open
   door violations) compressed everyone else toward zero.
2. v2: percentile-rank normalization. Problem: flattened real magnitude
   differences; a building with 1 complaint scored close to one with 8.
3. v3 (final): log1p normalization. Damps outliers, preserves magnitude.
- Added door citation HISTORY (weight 10) alongside open door violations
  (weight 25). Underwriting logic: past failures on life-safety systems
  predict future failures. This is exactly the Twin Parks pattern: cited in
  2017 and 2019, marked resolved, doors failed again in 2022.
- Final weights: open doors 25, door history 10, open Class C 20,
  heat density 15, pre-1974 high-rise flag 15, DOB fire complaints 10,
  exposure (floors x units) 5.

## Twin Parks validation result
- BBL 2031430036, 333 East 181 Street, built 1972, 19 floors, 120 units.
- As of Jan 8 2022 the system shows: 3 prior self-closing door citations,
  2 open Class C violations, 17 total Class C since 2017, 8 heat complaints,
  pre-1974 high-rise. Risk score 35.5.
- Rank #1003 of 89,496 Bronx parcels (top 1.1%). Among 9,387 residential
  buildings with 6+ units: #967 (top 10.3%).
- Honest framing for the video: the buildings ranked above it have worse
  live data (e.g. 23 currently open door violations). Twin Parks would have
  been flagged and reached within the first weeks of a prioritized queue,
  versus never under random or complaint-driven inspection.

## Output files (upload to Foundry)
- buildings_scored.csv: 89,496 rows, full building spine with scores
- top50_priority.csv: demo-ready priority queue
- twin_parks_record.csv: the money-shot record
- hpd_violations.csv (69MB), hpd_door_violations.csv, complaints_311.csv,
  dob_violations.csv, pluto_bronx.csv: raw entity tables for the ontology

## Foundry build session (completed overnight via browser automation)

### Pipeline Builder
- 4 transform paths: BBL construction (cast boroid/block/lot to string,
  left-pad block to 5 and lot to 4, concatenate) for HPD violations and door
  violations; bbl string cast for buildings and 311.
- Verified in preview: bbl = boroid + padded block + padded lot, 10 chars.
- Outputs: buildings_master, hpd_violations_clean, hpd_door_violations_clean,
  complaints_311_clean, plus 4 ontology object type outputs.
- GeoPoint: Create GeoPoint(latitude, longitude) then Convert to Ontology
  GeoPoint, mapped to a Location property (type Ontology GeoPoint) on Building.
  Type-matching matters: raw geoPoint columns do not match geohash or String
  property types; Ontology GeoPoint is the correct property logical type.

### Ontology
- Object types: Building (89,496 indexed), Violation (220K), DoorViolation
  (28K), Complaint311 (146K). Primary keys: Bbl / Violationid / Unique Key.
- Link types created in Ontology Manager (not Pipeline Builder; its link-type
  output panel has an inverted FK model that fights one-to-many):
  Building->Violations, Building->DoorViolations, Building->Complaints311,
  all FK on bbl. The swap-horizontal button in the OM wizard auto-matches keys.

### AIP Logic (both published v1.0.0)
- generate_rationale(building) -> string. Model: GPT-5.5. Claude Opus 4.7
  failed with LanguageModelUnsupportedRequest (structured output flag not
  enabled for Anthropic backend on dev tier).
- generate_inspection_plan(buildings, capacity, teamName) -> string.
  Model: GPT-5.4 mini. Tested with top-5 buildings, capacity 3: respected
  capacity, sorted by risk, grouped geographically.
- Prompt trick: insert the whole object input as one chip; AIP expands it to
  all properties automatically.

### Workshop app: FireSight Inspection Command (published v0.4.x)
- Page 1: Bronx risk map (Location geopoint layer) + priority queue object
  table (sorted by Risk Rank; columns: address, rank, door violations, heat
  complaints, score, factors) + live AI rationale on row select + live
  AI inspection plan (top-10 buildings, capacity 4, Bronx Team 1).
- Variables: Building (all), top_buildings (Risk Rank <= 10),
  Object table 1 Active object (selection), rationale (function-backed),
  inspection_plan (function-backed).

### Visual polish session (v0.5.0 to v0.9.x)
- Dark theme: Workshop module setting under Settings > Module appearance.
  Basemap switched to Mapbox Dark to match.
- Module header enabled: flame icon (Red 3), title "FireSight NYC:
  Fire-Risk Inspection Command".
- KPI metric card row (one Metric card widget, 3 metrics, each backed by a
  new numeric variable using Object set aggregation on Building):
  Buildings monitored = Count = 89,496; Open door violations =
  Sum(Hpd Door Open) = 1,727; Heat complaints since 2019 =
  Sum(Heat Complaint Count) = 145,796.
- Sections renamed: "Bronx Fire-Risk Map" and "Priority Queue and AI
  Dispatch". Map column changed from Absolute 300px to Flex.
- Map dots colored by Risk Score: layer Style > Color > Property >
  Risk Score, Blue/Red spectrum, domain 0 to 100.
- Marker style: layer Displays > Icon > Marker shape = Circle, size 10
  (minimum). Was 20px pins, which tiled the whole borough.
- THE MAP ZOOM BUG: Viewport Auto Zoom was enabled targeting the object
  set, but "Maximum zoom limit" was set to World, which CLAMPS how far
  auto zoom may zoom in. Map looked stuck at world view. Fix: max zoom
  limit = City, auto zoom target = top_buildings (10 Bronx objects).
  Also cleared "Viewport follow object set" (was following all 89K
  buildings) and disabled "Only update if outside viewport".
- Table was invisible in view mode: the Object table widget height
  collapsed to 0 because the markdown widgets below it (plan, rationale)
  had Auto height and starved it. Fix: table Row height Absolute 400,
  plan markdown Absolute 340.
- Removed 1 unused widget warning (old "Building Map" from an early
  iteration).

### Remaining for Yash
- Inspector View page: object view of selected building + linked Violations
  and Complaints tables (links exist; drag Get linked objects in a new page).
- Optional: AIP Agent Studio chatbot for the plan-modification demo beat.
- Optional: comma formatting on the KPI numbers (Metric card > metric >
  Numeric formatting).
- Record the 3-minute video.

## Final tasks session (June 11, 2026)

### Task 1: Rationale on map marker click — PASS, no changes needed
- Investigated in editor (v0.13.0): rationale variable already has
  Recompute = Automatically, input = Object table 1 Active object. The map
  layer's "Selected objects" is bound to the SAME variable, and neither the
  table nor the map has any ON SELECTED OBJECTS CHANGE events. So the
  documented wiring was already correct in the saved version; the earlier
  failure was the published app lagging behind the draft.
- Verified in published app (/view/latest/): clicked an isolated marker
  (1345 East Gun Hill Road) via synthetic pointer events on the mapbox
  canvas; rationale regenerated with that building's numbers in ~10-15s.
  Table click (9 Metropolitan Oval) also regenerates. Both paths PASS.
- Playwright note: found isolated markers by screenshotting the map element
  (1:1 CSS pixels) and clustering red pixels in Python; clicking empty map
  clears the selection variable and blanks the rationale, which is actually
  proof the variable chain is live.

### Task 2 (ontology side): inspection_status + Mark for Inspection action
- "User edits"-backed properties are NOT allowed on Pipeline Builder-owned
  object types (tooltip confirmed). Workaround: added an "Add constant
  column" board to Transform path (2) in firesight_pipeline producing
  inspection_status = "Unreviewed", mapped it to a new "Inspection Status"
  property directly in the PB Building output (clicking the "1 dropped"
  chip auto-matched the column), checked "Allow edits to objects of this
  type" on the PB output, saved, deployed. Deleted the OM-created duplicate
  property from working state before saving OM.
- OM working state had 3 UNSAVED link types from the overnight session
  (Building->Violations/DoorViolations/Complaint311s). Saved them now via
  Review changes > Update (merge) > Save to ontology. 0 conflicts.
- Created Action type "Mark for Inspection" (Modify Building). Parameter
  Inspection Status: hidden, default = static value "Queued for inspection".
  Submission criteria: default. Saved; RID ri.actions.main.action-type.
  7e3cb713-bfe1-472b-9fc6-b7465f6f8e51.

### Task 2 (Workshop side) + Task 3 + Task 4 (published v0.16.0)
- Status column: Object table > Column configuration > Add column >
  Inspection Status, renamed header to "Status". Title column (raw BBL)
  has no hide toggle in the column list, only delete - deleted it
  (equivalent; BBL now visible only on the case study page).
- Mark for Inspection button: Button group widget in the Priority Queue
  section under the rationale. On click > Action > Mark for Inspection on
  Building; parameter default Building = Object table 1 Active object;
  "Hide form and apply immediately if valid" checked, so it is one-click.
- Twin Parks page: new page "Case Study: Twin Parks (333 E 181 St)"
  (page ID twin-parks). twin_parks variable = Object set definition on
  Building variable, filter Bbl is 2031430036 (resolves to exactly 1).
  Property list widget (sections renamed "Building Profile: 333 East 181
  Street" / "What the System Saw") + Markdown with the exact Task 3c copy.
- Navigation: published header does NOT auto-show page tabs. Added a Tabs
  widget into the module header (header has 3 "+ Add a widget" slots);
  2 tabs wired to "Switch to <page>" events. One-click nav both ways.
- KPI formatting: Metric card > each metric > Numeric formatting checkbox >
  Additional options > Use grouping. All 3 KPIs now 89,496 / 1,727 / 145,796.
- Main page renamed "Page" -> "Inspection Command" (shows in tab).

### Task 5: Final QA (published v0.16.0, fresh session)
1. PASS - loads to dashboard, map framed on Bronx, top-500 layer visible
   (pixel scan found ~405 distinct red clusters; overlaps merge dots).
2. PASS - KPIs formatted with thousands separators.
3. PASS - table sorted Risk Rank ascending, no BBL column, Status column
   present (far right), all rows "Unreviewed" by default.
4. PASS - table row click (9 Metropolitan Oval) regenerated the rationale
   with building-specific numbers. Phrasing varies run to run - do not
   script exact wording in the video.
5. PASS - isolated map marker click (6141 Broadway) regenerated the
   rationale, ~15-30s. Note: the selected row highlights, but buildings
   outside the visible top rows need a scroll to see the highlight.
6. PASS - selected 2049 Bartow Avenue, clicked Mark for Inspection, Status
   cell changed to "Queued for inspection" essentially instantly (hidden
   form applies immediately; no ontology sync delay observed).
7. PASS - dispatch plan renders as formatted numbered stops with bolded
   facts and a routing note; no raw markdown syntax.
8. PASS - one click via header tab reaches Twin Parks; copy matches Task 3c
   verbatim; values: built 1972, 19 floors, risk 35.5, rank 1003, door
   citations 3, open Class C 2, heat complaints 8 - all correct.
9. PASS - no red error states anywhere on either page.
10. Timing for video pauses: full app load to fully rendered (both AIP
    functions populated) ~20s; rationale recompute after any selection
    change ~15-30s; plan only recomputes if top_buildings changes.

Playwright gotchas added this session:
- The published Mark for Inspection button is overlapped by the table's
  scroll container; click it via JS el.click(), not pointer coords.
- "Add value" property-picker menus in the editor swallow every other
  click; click, grep snapshot for the menuitem, click again if closed.
- The browser session resets between long gaps; Workshop autosaves, so
  reopening the edit URL resumes cleanly.

### Twin Parks case study page redesign (published v0.18.x)
- Yash flagged the page as sparse: narrow column layout, truncated labels.
- Page layout switched Columns -> Rows. Profile section Absolute 230px,
  property list 3 columns (labels no longer truncate).
- Added twin_parks_violations variable (Object set definition: twin_parks
  -> Get linked objects -> Violation) and an Object table under the copy
  in "What the System Saw": columns Violation Description / Inspection
  Date / Status, Fit columns horizontally, Flex height. Shows the
  building's real HPD citations (window guard installs, roach abatement,
  Class C upgrades) with dates and statuses.
- Bug recurrence: putting an Absolute-height table in the markdown's
  section collapsed the Auto-height markdown to zero in the published
  view (inverse of the v0.9 table-starvation bug). Fix: markdown
  Absolute 80px. Rule of thumb: in a shared section, give every widget
  an explicit height.
- Deleted the table's default Title column - Violation's title key IS the
  description text, so it duplicated the description column.

### Operator detail view — "Inspect Building" page (published v0.21.0)
Reason: feedback that the app read as a dashboard, not an operational tool
(cf. Anant's 311.ai "View Request" + crew-assign detail screen).
- New page "Inspect Building" (id: inspect), added as a 3rd header tab.
- New variables: selected_building = Object set definition starting from
  "Object table 1 Active object" (the shared selection, as a 1-object set);
  selected_violations = selected_building -> Get linked objects -> Violation.
  Key trick: an object-set variable CAN start from a single Active-object
  variable, which converts the selection into a set usable by property list
  / linked tables.
- Layout (master-detail):
  * Section "Priority Queue — Select a Building": Object table on
    top_buildings, active selection rebound to the EXISTING
    "Object table 1 Active object" var (via Clear variable then pick), so
    selecting here OR on the Command page drives the same detail. Removed
    the default Title(BBL) column; Address only.
  * Section "Building Detail & Dispatch": Property list (selected_building)
    showing Address, Yearbuilt, Numfloors, Risk Score, Risk Rank,
    Inspection Status; Markdown bound to the rationale variable (Variable
    mode, not Text); Button group "Dispatch Inspection" -> Mark for
    Inspection action, Building param defaulted to active object, hide-form
    apply-immediately; plus a linked Violation table (selected_violations).
- Selection persists across pages (module-scoped var) and defaults to the
  top building, so the detail page is never blank.
- Deliberately NOT done (cost vs. token/time budget, AFK): a separate
  "AI Priority" page (the Command queue already is the ranked, colored-
  severity list) and a real crew-assignment writeback (needs a Crew object
  type + pipeline/ontology deploy). The "Dispatch Inspection" writeback
  already demonstrates the operator verb end to end.
