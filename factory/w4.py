"""Offline-only Web QA. All observations are heuristic, no gameplay certification."""
import io
import mimetypes
import os
import re
import stat
from urllib.parse import unquote, urlsplit, quote
from zipfile import ZipFile, BadZipFile

HOST = "game.invalid"
MIB = 1024 * 1024
CSP = ("default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' "
       "'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; connect-src 'self' "
       "data: blob:; object-src 'none'; form-action 'none'; base-uri 'self'; "
       "frame-src 'self' blob:; frame-ancestors 'self'")


def clean(name):
    return bool(name) and not re.search(r'[\\:\x00-\x1f]', name) and all(
        part not in ('', '.', '..') for part in name.split('/'))


def scoped_files(archive, entry):
    """Only serve regular, unambiguous files from the selected game subtree."""
    if not clean(entry) or not entry.lower().endswith(('.htm', '.html')):
        return {}
    root = entry.rpartition('/')[0]
    prefix = root + '/' if root else ''
    result = {}
    total = 0
    for z in archive.infolist():
        if z.is_dir() or not z.filename.startswith(prefix):
            continue
        rel = z.filename[len(prefix):]
        total += z.file_size
        if (not clean(rel) or rel in result or (z.flag_bits & 1)
                or stat.S_IFMT(z.external_attr >> 16) not in (0, stat.S_IFREG)
                or total > 192 * MIB or z.file_size > 48 * MIB or len(result) >= 5000):
            return {}
        result[rel] = z
    return result if entry.rsplit('/', 1)[-1] in result else {}


def resource(url):
    try:
        parts = urlsplit(url)
        path = unquote(parts.path[1:], errors='strict')
        if parts.scheme == 'https' and parts.netloc == HOST and clean(path):
            return path
    except (ValueError, UnicodeError):
        pass
    return None


def frame(page):
    from PIL import Image, ImageStat
    png = page.screenshot(timeout=3500)
    im = Image.open(io.BytesIO(png)).convert('RGB').resize((160, 100))
    return im, max(ImageStat.Stat(im).stddev) > 5


def delta(a, b):
    from PIL import ImageChops
    counts = ImageChops.difference(a, b).convert('L').histogram()
    return round(100 * sum(counts[20:]) / (a.width * a.height), 2)


def probe(archive, files, entry):
    from playwright.sync_api import sync_playwright
    stats = dict(blocked=0, served=0, errors=0)
    budget = 384 * MIB
    url = 'https://' + HOST + '/' + quote(entry.rsplit('/', 1)[-1])

    def respond(route):
        nonlocal budget
        request = route.request
        name = resource(request.url)
        info = files.get(name)
        if not info or request.method != "GET" or info.file_size > budget:
            stats['blocked'] += 1
            route.abort('blockedbyclient')
            return
        budget -= info.file_size
        kind = mimetypes.guess_type(name)[0] or 'application/octet-stream'
        route.fulfill(body=archive.read(info), content_type=kind,
                      headers={'Content-Security-Policy': CSP, 'Cache-Control': 'no-store'})
        stats['served'] += 1

    def page_error(_):
        stats['errors'] += 1

    with sync_playwright() as pw:
        launch = {'executable_path':os.environ['FACTORY_CHROME']} if os.environ.get('FACTORY_CHROME') else {'channel':'chrome'}
        browser = pw.chromium.launch(**launch, chromium_sandbox=True, timeout=8000,
            env={k: os.environ[k] for k in ('PATH', 'LANG', 'TMPDIR') if k in os.environ},
            args=['--host-resolver-rules=MAP * ~NOTFOUND', '--disable-background-networking',
                  '--force-webrtc-ip-handling-policy=disable_non_proxied_udp',
                  '--disable-quic', '--no-proxy-server'])
        try:
            ctx = browser.new_context(offline=True, service_workers='block', accept_downloads=False,
                viewport={'width': 960, 'height': 600}, locale='it-IT')
            ctx.route('**/*', respond)
            ctx.route_web_socket('**/*', lambda ws: ws.close())
            page = ctx.new_page()
            page.set_default_timeout(1600)
            page.on('pageerror', page_error)
            page.on('popup', lambda p: p.close())
            page.goto(url, wait_until='domcontentloaded', timeout=6500)
            page.wait_for_timeout(2400)
            canvas = page.locator('canvas:visible')
            stats['canvas'] = canvas.count()
            before, visible_a = frame(page)
            play = page.get_by_role('button', name=re.compile(
                r'^(?:play|play now|start|start game|gioca|gioca ora|inizia|jouer|jugar)$', re.I)).first
            target = play if play.is_visible() else canvas.first
            box = target.bounding_box() if target.is_visible() else None
            if box:
                page.mouse.move(box['x'] + box['width']/2, box['y'] + box['height']/2)
            page.wait_for_timeout(600)
            base, visible_b = frame(page)
            stats['action'] = 'none'
            if box:
                page.mouse.down()
                page.mouse.up()
                stats['action'] = 'button' if target is play else 'canvas'
            page.wait_for_timeout(600)
            after, visible_c = frame(page)
            stats.update(drift=delta(before, base), change=delta(base, after), reload=False)
            try:
                page.goto(url, wait_until='domcontentloaded', timeout=5500)
                page.wait_for_timeout(1600)
                stats['reload'] = frame(page)[1]
            except Exception:
                pass
            if not (visible_a or visible_b or visible_c):
                return dict(status='blank', reason='Fotogramma uniforme o caricamento incompleto', **stats)
            if box and stats['change'] > max(1.0, 2 * stats['drift']):
                return dict(status='responsive', reason='Variazione dopo clic da verificare', **stats)
            return dict(status='rendered', reason='Contenuto visibile, mossa non provata', **stats)
        finally:
            browser.close()


def analyze(item, path):
    import w1
    import w2
    if w1.analyze(item, path)['dimension'] == '3d':
        return dict(status='skipped', reason='Fuori dai candidati 2D')
    entry = w2.analyze(item, path)['entry']
    if not entry:
        return dict(status='skipped', reason='Nessun ingresso di gioco accertato')
    try:
        with ZipFile(path) as archive:
            files = scoped_files(archive, entry)
            if not files:
                return dict(status='skipped', reason='Percorsi o dimensioni fuori dai limiti')
            return probe(archive, files, entry)
    except BadZipFile:
        return dict(status='error', reason='ZIP o CRC non valido')
    except Exception as exc:
        # Never publish URLs, file data or raw exception messages from game code.
        msg = str(exc).lower()
        reason = 'Errore browser isolato'
        if 'sandbox' in msg:
            reason = 'Sandbox Chromium non disponibile'
        if 'timeout' in msg:
            reason = 'Tempo di attesa browser superato'
        return dict(status='error', reason=reason, error=type(exc).__name__)
