# Candy Studio / Defold v0.1
Independent, original implementation inspired by the supplied Candy Clicker UI layout. No Unity binary, proprietary code or extracted artwork is used. Existing Unity original and reskins remain unchanged.

- Desktop: blue striped play area, currency header, progress, central candy, settings/stats/skins/bonus, right-hand upgrade shop. Portrait: shop below.
- Working clicker economy, upgrade costs and CPS, local save, stats, skin selection, settings state, local test bonus. No advertising, audio or production progression balancing yet.
- Each node has a semantic ID; HTML5 publishes scene metadata to window.__nightSemanticScene for an inspector adapter. Positions are layout coordinates, not CSS pixels. Initial scope is the prototype UI, not a complete certified remake.
- Procedural high-resolution UI master: tools/art.py; palette: main/theme.lua; economy: main/economy.lua. Change a single semantic asset without Unity texture extraction.
- Generate atlas images with `python tools/art.py` (Pillow); build with Defold 1.14.1 / OpenJDK 25 and Bob: `java -jar bob.jar --platform wasm-web --architectures wasm-web --archive --variant release --bundle-output web build bundle`. Native Android/iOS builds share the code but need separate platform testing and signing.
- Budget: initial transfer 1–3 MB target, 60 FPS target, no remote assets. Measure actual release bundle and cold load before certifying.
- Reference: user screenshot; Defold docs https://defold.com/manuals/bob/ ; Playgama/Green Train https://defold.com/2026/09/07/Interview-Green-Train-Playgama/.
