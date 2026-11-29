# Replica Audit — mandatory completion protocol

A replica audit is exhaustive, not a smoke test or a screenshot batch. Work one game at a time. Fix delivery/runtime defects before recording evidence. Do not label an audit complete until all known reachable screens, state variants, menus, overlays and gameplay paths are documented and checked. Unreachable or unknown states are explicit blockers, never fabricated.

## Mandatory prerequisite gate — BEFORE creating any Replica Audit

The Replica Audit is a final deliverable, not a work-in-progress container. Every requirement below is a hard prerequisite. Collect and validate evidence in private staging/QA files first. **Do not create a Replica Audit HTML/Markdown page, publish screenshots as an audit, generate a preliminary Defold specification as a deliverable, or publish a partial GitHub Pages report before the entire gate passes.** No partial, provisional, placeholder, or "incomplete audit" pages. Do not confuse capture count or successful loading with gameplay certification.

| Prerequisite | PASS criteria |
|---|---|
| Runtime and gameplay certification | Actual interactive gameplay on the real reference build; verify meaningful input, resulting state changes, scoring/progression, failure/end and restart when applicable. Resolve runtime and delivery defects first. Loading screens, idle captures, zero console errors and source inspection alone do not certify gameplay. |
| Runtime screenshots | Real, visually inspected, annotated captures for every distinct reachable screen/state/variant, with navigation, input, viewport, source build and timestamp. Deduplicate visually equivalent captures; never count them as separate screens. |
| Asset manifest | Complete inventory of the actual reference build and runtime-loaded resources, including images, atlases, fonts, audio, data and relevant procedural assets; paths, sizes, hashes, dimensions, usage and replacement slots. |
| Element inventory | All visible and interactive elements classified and mapped by stable ID, bounds, layer/order, behavior, text/font, variants and source asset or procedural origin. |
| Atlas mapping | All relevant sprite frames, UVs/rectangles, pivots and animation frame associations mapped and validated. If the game does not use atlases, document evidence for verified N/A. |
| Animation and FX | Timelines, triggers, duration, transitions, easing, particles and relevant dynamic states documented and verified. |
| Audio mapping | Sound/music inventory mapped to events, playback behavior and controls; verified N/A only if no relevant audio exists. |
| All game states | Complete verified state graph, menus, overlays, gameplay, pause/settings, score, progression, end/retry, persistence, localization, responsive variants and platform/monetization states where applicable. |
| Defold specification | Complete independent implementation specification prepared in staging and reviewed against verified evidence, with resources, game objects, scripts, GUI, rules, state machine, acceptance tests and original/licensed asset contracts. Not a preliminary outline. |
| Publication readiness | GitHub Pages configuration, authorized publication scope, complete linked evidence and inventories, working paths and deployment access verified before report creation. |

All prerequisites must be PASS or evidence-backed N/A. FAIL, UNKNOWN, PARTIAL, BLOCKED, or unverified N/A on any applicable requirement stops audit creation. Unknown/unreachable states must be investigated and resolved or remain blockers. Do not silently waive requirements. Work on one game at a time; fix blockers and continue verification on that game before starting the next.

Only after the evidence gate passes: assemble the final HTML report and JSON/CSV inventories, include authorized screenshots and annotations, commit incrementally, deploy to GitHub Pages, then verify the live URL, screenshots, links and downloadable files. Publication is a mandatory final delivery gate: the audit is not delivered until the deployed page passes these checks. User performs final manual QA; do not substitute it for automated evidence. Do not start implementation before the gate passes.

Existing incomplete pages are legacy drafts, not audits; keep their evidence in staging and do not present or publish them as completed Replica Audits. No scheduled workflow.

## Chat-only execution and continuity

Use the current ChatGPT conversation and the authorized Local Bridge; do not delegate to Codex, paid APIs, or scheduled jobs. Group related operations into substantial scripts with bounded timeouts, deterministic retries, evidence checkpoints and clear exit criteria. Retrieve and inspect completed job results before concluding the turn whenever possible; starting a job is not completing it. Keep progress updates separate from the final deliverable. Continue through ordinary failures by diagnosing and testing authorized alternatives; do not request repeated "continue" messages or routine confirmations. Stop only when the objective is verified, a genuine platform limit is reached, or an unresolved blocker requires user action. Be explicit about what has actually completed, and preserve resumable staging evidence. Never weaken the mandatory audit gate to achieve continuity.

## Required outputs
- Actual runtime screenshots for every distinct reachable state; record navigation, viewport, input, timestamp and source build. Annotate each screen with stable element IDs and bounds.
- Element inventory: ID, screenshot/scene, position, size, z-order, type, interaction, text/font, animation, variants, reskin eligibility, source asset URL/path and atlas frame/UV if known; distinguish file-backed, procedural, text, and unresolved elements.
- Asset manifest: paths, MIME, dimensions, hashes, bytes, atlas mappings, audio and fonts; original reference links when identifiable, replacement slots and production brief; do not redistribute third-party assets without rights.
- State graph and gameplay rules: controls, motion/physics, collisions, scoring, timers, progression, randomization, difficulty, persistence, monetization states and platform integration. Record observed vs inferred vs unknown, with evidence.
- Animation/FX timeline and audio event mapping, responsive layouts, localization/config/data.
- Defold-ready implementation specification: collections, game objects, scripts, GUI, atlas/audio resources, input, state machine, data schemas, replacement asset contract, acceptance tests. Independent implementation and original or licensed art, sound and data.
- Completion gate: all known screens accounted for, all visible elements classified, unresolved mappings/blockers explicit, no fake screenshots, no invented measurements. No implementation before gate passes. Incremental commits of authorized work; user performs final manual QA. No scheduled workflow.

Deliver HTML report plus machine-readable inventories (JSON/CSV), screenshot index, and implementation specification. Keep incomplete evidence in staging; never create or present an incomplete report as a Replica Audit.
