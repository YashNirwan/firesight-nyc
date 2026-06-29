# FireSight NYC: 3-Minute Demo Script v2 (operator-tool framing)
Target runtime ~2:52. ~445 spoken words. Conversational, not read flat.
Rule: "would have flagged it," never "would have prevented it."

## Why this version
Restructured around a real operator workflow with 3 tabs:
Inspection Command (map + AI-ranked queue) -> Inspect Building (focused
per-request detail + dispatch action) -> Case Study: Twin Parks (the proof).
The story is now "a dispatcher's day," not "a tour of a dashboard."

## Pre-record setup
- Open the published app 1 min early so both AIP functions are warm.
- Selection defaults to 2049 Bartow, so every page shows data immediately.
- Two scripted clicks drive the whole demo: a queue row, then the
  Inspect Building tab. Rehearse those two.
- If Bartow already shows "Queued for inspection" from a prior take, use
  row 2 (9 Metropolitan Oval) for the dispatch beat.

---

## 0:00–0:26 | HOOK
SCREEN: Inspection Command tab. Don't move the mouse.
> On January 9th, 2022, a space heater started a fire at Twin Parks North
> West in the Bronx. Seventeen people died, eight of them children, almost
> all from smoke, because the building's self-closing fire doors failed.
> Those doors had been cited in 2017, and again in 2019. The warning signs
> were already in the data. They were sitting in four city databases that
> don't talk to each other.

## 0:26–0:44 | CREDIBILITY
SCREEN: hover the three KPI cards.
> I spent the last year on commercial property data for insurers, where
> underwriters price fire risk daily from building age, construction, and
> protection signals. FireSight brings that underwriting lens to a city
> inspection queue, built on Foundry: four open datasets, an ontology of
> 89,496 Bronx buildings, and a transparent, auditable risk score.

## 0:44–1:08 | COMMAND: the AI-ranked queue
SCREEN: gesture across the map, then the queue table.
> This is the dispatcher's command view. The map is the 500 highest-risk
> buildings, colored by score. The queue ranks every building by risk, and
> the severity tags make the worst cases jump out. Number one, 2049 Bartow
> Avenue: 23 open self-closing door violations, the exact failure mode from
> Twin Parks, and 150 heat complaints, which is what drives space-heater use.

## 1:08–1:30 | DRILL IN: open the request
ACTION at 1:08: click the 2049 Bartow row, then click the "Inspect
Building" tab.
> But ranking isn't the job. The job is working a request. I click the
> building and open it in the inspection view. This is what an inspector or
> dispatcher actually opens: the full building profile, year built, height,
> rank, current status, all in one place, with the priority queue still
> right here so they can move down the list.

## 1:30–1:55 | THE AI RATIONALE
SCREEN: point to the rationale paragraph under the profile.
> And instead of making them read raw violation codes, an AIP function reads
> the building's live record and writes the underwriter-style note: 23 open
> door citations, a pre-1974 33-story high-rise, 117 open Class C violations.
> It even scrolls into the full citation history below, the actual HPD
> records on file. The score tells you the rank; this tells you why.

## 1:55–2:12 | THE DECISION (writeback)
ACTION: click "Dispatch Inspection." Status flips to "Queued for inspection."
> Then the dispatcher acts. One click, Dispatch Inspection, and it writes
> straight back to the ontology, the status flips to queued, and every team
> on this data sees it instantly. That's the closed loop: see the risk,
> understand it, dispatch it, all from one screen. A tool, not a report.

## 2:12–2:40 | TWIN PARKS (the backtest / proof)
ACTION: click the "Case Study: Twin Parks" tab.
> So does the model actually work? Here's the backtest. This is Twin Parks
> exactly as the system would have seen it on January 8th, 2022, the day
> before the fire: three door citations, two open Class C violations, eight
> heat complaints, a pre-1974 high-rise. Rank 1003 out of 89,496, top one
> percent. And these are its real violation records. A prioritized queue
> reaches this building in weeks. Complaint-driven inspection never did.

## 2:40–2:52 | CLOSE
> I'm not claiming this prevents fires. I'm claiming the city already owns
> the data that flags the risk, and today it can't act on it. Every big city
> has these datasets, and this is standard Foundry, so pointing it at Queens
> or Chicago is a data refresh, not a rebuild. Thanks for watching.

---

## Rehearsal notes
- Two clicks carry the demo: queue row (1:08) and Inspect tab (right after).
  Dispatch Inspection at 1:55 is the third. Everything else is hover/scroll.
- The rationale on the Inspect page is the SAME variable as Command, so it's
  already populated when you arrive; no waiting on screen.
- If you want a fourth beat: the Inspect page selector lets you switch
  buildings live without leaving the view; use it only if under time.
- Hard checkpoint: be on the Twin Parks tab by 2:15. If behind, trim the
  Command section, never the drill-in or the case study.
