"""Read-only Firefly UI capability probe for 2Night.

No generation, interception of private APIs, credentials, cookies or
browser storage. Dedicated profile only; use interactive login when needed.
Report stays in the user's local Downloads folder, not Git.
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path.home() / "Downloads" / "2night_firefly_probe"
ALLOWED = re.compile(
    r"model|modello|firefly|nano banana|gpt image|flux|quality|qualit[aà]|"
    r"resolution|risoluzione|aspect|ratio|formato|reference|riferiment|"
    r"prompt|unlimited|illimitat|credit|generat|download|scarica|history|"
    r"cronologia|sign in|accedi|[124]k|medium|high|low", re.I
)
PRIVATE = re.compile(r"@|https?://|[a-zA-Z0-9_-]{40,}")
SELECTOR = (
    "button,select,[role=button],[role=combobox],[role=tab],"
    "textarea,sp-button,sp-picker,sp-textfield,a"
)
JS = """els => els.filter(e=>e.getBoundingClientRect().width
 && e.getBoundingClientRect().height).slice(0,300).map(e=>({
 tag:e.tagName.toLowerCase(),role:e.getAttribute('role'),
 label:(e.getAttribute('aria-label')||e.innerText||
 e.getAttribute('placeholder')||'').trim().slice(0,100),
 disabled:!!e.disabled||e.getAttribute('aria-disabled')==='true'
 }))"""


def scan(page):
    report = {"schemaVersion": 1, "mode": "readonly", "frames": []}
    for frame in page.frames:
        u = urlsplit(frame.url)
        if u.hostname != "firefly.adobe.com":
            continue
        rows = frame.locator(SELECTOR).evaluate_all(JS)
        rows = [r for r in rows if ALLOWED.search(r["label"])
                and not PRIVATE.search(r["label"])]
        report["frames"].append({"path": u.path, "controls": rows})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interactive", action="store_true",
                        help="Open dedicated browser and let owner sign in")
    args = parser.parse_args()
    ROOT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        if args.interactive:
            context = pw.chromium.launch_persistent_context(
                str(ROOT / "private-browser-profile"), channel="chrome",
                headless=False, viewport={"width": 1440, "height": 900}
            )
        else:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context()
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto("https://firefly.adobe.com/", wait_until="domcontentloaded")
            if args.interactive:
                input("Sign in and open the image-generation settings in the "
                      "dedicated window; then press Enter here to scan. "
                      "Do not click Generate. ")
                pages = [p for p in context.pages
                         if urlsplit(p.url).hostname == "firefly.adobe.com"]
                if pages:
                    page = pages[-1]
            else:
                page.wait_for_timeout(12000)
            report = scan(page)
            filename = ROOT / ("authenticated-ui.json" if args.interactive
                               else "public-capabilities.json")
            filename.write_text(json.dumps(report, indent=2,
                                           ensure_ascii=False), encoding="utf8")
            print(json.dumps({"file": filename.name,
                              "controlCount": sum(len(f["controls"])
                                                  for f in report["frames"]),
                              "frames": report["frames"]}, ensure_ascii=True))
        finally:
            context.close()


if __name__ == "__main__":
    main()
