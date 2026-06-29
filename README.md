# FireSight NYC — AI-Prioritized Fire-Risk Inspection

Fusing four siloed NYC building-safety datasets into a single, ranked,
operator-facing inspection queue — built on Palantir Foundry + AIP.

**▶ Demo (3 min):** _add unlisted YouTube link here_

---

## The thesis

On January 9, 2022, a fire at Twin Parks North West (333 E 181st St, Bronx)
killed 17 people. The cause was a space heater; the deaths were caused by
self-closing fire doors that failed to contain the smoke — doors that had
been cited in 2017 and again in 2019.

The warning signs were already in the data. They were just sitting in four
city databases that don't talk to each other.

FireSight joins those databases on the building key, scores every building
with a transparent fire-risk model, and turns the result into a tool a
dispatcher can actually work: rank the borough, open a request, read an
AI-written rationale, and dispatch an inspection — all from one screen.

**Honest framing:** as of January 8, 2022, FireSight ranks Twin Parks
**#1,003 of 89,496 Bronx parcels (top 1.1%)** using only pre-fire data. A
prioritized queue reaches that building within weeks; complaint-driven
inspection never reached it. This is a backtest of the model's signal — not
a claim that the system would have prevented the fire.

## What it does

A three-view operator workflow:

1. **Inspection Command** — a Bronx risk map (top-500 buildings, colored by
   score) beside an AI-ranked priority queue with severity tags, an AI
   rationale that regenerates on selection, and an AI dispatch plan.
2. **Inspect Building** — a focused per-request detail view: full building
   profile, the AI risk rationale, the building's real HPD violation
   history, and a one-click **Dispatch Inspection** action that writes back
   to the ontology (status → *Queued for inspection*).
3. **Case Study: Twin Parks** — the pre-fire record and citation history,
   one click away, as the model's backtest.

## Architecture

```
NYC Open Data (4 sources)
        │   Socrata API, chunked pulls, cached as parquet
        ▼
pipeline.py  ──►  BBL join (borough-block-lot)  ──►  building-level table
        │                                              + transparent risk score
        ▼
Foundry: Pipeline Builder → Ontology (Building / Violation / DoorViolation /
Complaint311) → AIP Logic (rationale + dispatch plan) → Workshop app
```

The data engineering and risk model are reproducible from this repo
(`pipeline.py`). The Foundry pipeline, ontology, AIP functions, and Workshop
app were built in-platform; `BUILD_JOURNAL.md` documents every decision.

## The risk model (transparent by design)

A weighted 0–100 score — interpretable beats fancy for a system that has to
justify why a building was inspected:

| Factor | Weight | Why |
| --- | ---: | --- |
| Open self-closing door violations | 25 | The Twin Parks failure mode |
| Open Class C (immediately hazardous) violations | 20 | Acute habitability risk |
| Heat complaints per residential unit | 15 | Drives space-heater use |
| Pre-1974 high-rise flag | 15 | Pre-sprinkler-mandate construction |
| Door citation history | 10 | Past life-safety failures predict future ones |
| Fire-related DOB complaints | 10 | Direct fire signal |
| Exposure (floors × units) | 5 | Mass-casualty potential |

Each building also gets a `risk_factors` breakdown string that feeds the
AI rationale.

## Data sources (all public NYC Open Data)

| Dataset | Socrata ID |
| --- | --- |
| 311 Service Requests (HEAT/HOT WATER) | `erm2-nwe9` |
| HPD Housing Maintenance Code Violations | `wvxf-dwi5` |
| DOB Complaints | `eabe-havv` |
| DOB Violations | `3h2n-5cm9` |
| PLUTO (building characteristics) | `64uk-42ks` |

Scope: Bronx, 2019–2022 (pre-fire window for the Twin Parks backtest).

## Repo contents

| Path | What |
| --- | --- |
| `pipeline.py` | Pull → clean → BBL join → score; writes `output/` |
| `aip_prompts.md` | AIP Logic prompts (rationale + dispatch plan) |
| `BUILD_JOURNAL.md` | Full build log: every decision and why |
| `DEMO_SCRIPT.md` | 3-minute demo script |
| `output/top50_priority.csv` | Demo-ready priority queue (sample) |
| `output/twin_parks_record.csv` | The Twin Parks pre-fire record |
| `requirements.txt` | pandas, requests, pyarrow |

Large raw pulls and full derived tables are git-ignored; regenerate them
with the pipeline.

## Run the data pipeline

```bash
pip install -r requirements.txt
export SOCRATA_APP_TOKEN=...   # optional, avoids API throttling
python pipeline.py            # writes raw/ and output/
```

Outputs include `buildings_scored.csv` (full Bronx spine with scores),
`top50_priority.csv` (demo queue), and `twin_parks_record.csv`.

## Notes

- The live Workshop app runs on a Palantir AIP dev-tier instance behind
  authentication and is not publicly hostable; the demo video is the
  shareable walkthrough.
- Only public, legally redistributable NYC Open Data is used.
