# Replica Audit — mandatory completion protocol

A replica audit is exhaustive, not a smoke test or a screenshot batch. Work one game at a time. Fix delivery/runtime defects before recording evidence. Do not label an audit complete until all known reachable screens, state variants, menus, overlays and gameplay paths are documented and checked. Unreachable or unknown states are explicit blockers, never fabricated.

## Required outputs
- Actual runtime screenshots for every distinct reachable state; record navigation, viewport, input, timestamp and source build. Annotate each screen with stable element IDs and bounds.
- Element inventory: ID, screenshot/scene, position, size, z-order, type, interaction, text/font, animation, variants, reskin eligibility, source asset URL/path and atlas frame/UV if known; distinguish file-backed, procedural, text, and unresolved elements.
- Asset manifest: paths, MIME, dimensions, hashes, bytes, atlas mappings, audio and fonts; original reference links when identifiable, replacement slots and production brief; do not redistribute third-party assets without rights.
- State graph and gameplay rules: controls, motion/physics, collisions, scoring, timers, progression, randomization, difficulty, persistence, monetization states and platform integration. Record observed vs inferred vs unknown, with evidence.
- Animation/FX timeline and audio event mapping, responsive layouts, localization/config/data.
- Defold-ready implementation specification: collections, game objects, scripts, GUI, atlas/audio resources, input, state machine, data schemas, replacement asset contract, acceptance tests. Independent implementation and original or licensed art, sound and data.
- Completion gate: all known screens accounted for, all visible elements classified, unresolved mappings/blockers explicit, no fake screenshots, no invented measurements. No implementation before gate passes. Incremental commits of authorized work; user performs final manual QA. No scheduled workflow.

Deliver HTML report plus machine-readable inventories (JSON/CSV), screenshot index, and implementation specification. Reopen incomplete reports rather than treating runtime success as completed audit.
