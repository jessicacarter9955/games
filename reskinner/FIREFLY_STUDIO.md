# Firefly Studio — integration and verification

## Current mode: assisted Firefly Web

Open Firefly Studio in the Reskinner header, or select local image assets in Global Asset Manager and choose "Usa come reference Firefly". Upload additional screenshots or style references. Select desired model, ratio, resolution and credit policy; these are intent metadata, not verified provider capabilities. Copy the prompt, open the official Adobe web app, upload the desired references and check plan/model/credit availability before generating. Import downloaded PNG/JPEG/WebP results. Apply a PNG to the same selected editable variant through the existing reskin replacement gate (exact original dimensions, maximum 20 MB). Originals remain protected. Export job metadata or restore prior settings. Reference/result files are session-local; metadata is browser-local. No provider credentials or automatic paid calls are stored or transmitted.

## Provider boundaries / lessons

- A Firefly Pro Plus web subscription is not proof of Firefly Services API entitlement. Verify the account and applicable pricing before enabling any automated provider request.
- Adobe for ChatGPT is a separate connection requiring Adobe login. Its Firefly image tool supports prompt, reference and certain size options, not arbitrary partner-model selection. It uses credits; unlimited availability is unverified. It is not an API that the Reskinner browser can call directly.
- Official Firefly Services requires separate Developer Console credentials, server-side OAuth, and verified billing/entitlements. Never put secrets in frontend code, public repositories or job JSON. No private web API, extracted cookie, or login bypass.
- Use only owned/licensed references. No automatic third-party asset transfer; review before uploading to Adobe.
- No batch automation, unlimited guarantee, or automatic generation currently implemented. A production provider adapter must explicitly confirm entitlement, support capability filtering, enforce cost limits and persist results privately.
- The public games repository contains code only for this feature. Do not upload private references, outputs, tokens, or account metadata.

References:
https://developer.adobe.com/firefly-services/docs/firefly-api/getting-started/
https://www.adobe.com/products/firefly/plans.html
https://firefly.adobe.com/

## Verification

Syntax parsed for firefly-studio.js, app.js and asset-library.js. A simulated DOM/URL test exercised opening, accepted local image references, rejected remote/audio references, copied a prompt, opened the official Firefly URL and persisted job metadata. This is not a browser or Adobe end-to-end test.

Manual QA still required: load latest branch on local server; open Studio from header and Global Asset Manager; upload a style reference; copy prompt; open Firefly and sign in; verify actual model/credit behavior; generate a single original test asset; import downloaded result; verify dimensions, preview, application only to editable variant, and revert. Do not mark direct provider integration green until a supported authenticated request and resulting asset have been verified.
