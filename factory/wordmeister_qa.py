"""Browser-only check for the pinned Wordmeister capture, without persistent images."""
import hashlib
import json
import mimetypes
import os
import sys
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile
from w4 import HOST, MIB, CSP, scoped_files, resource
import w2

# Read only numeric state and tile positions from the running game.
READ = """() => {
 const g = window.ig?.game?.entities.find(x=>x.board && x.player && x.AI);
 if(!g || !g.tilesOnBoard) return null;
 return {player:g.player.score, cpu:g.AI.score, turn:g.player.withArrow,
   bag:g.tilesLeft.length, board:g.tilesOnBoard.flat().filter(x=>x?.letter).length,
   rack:g.letters.map(t=>[t.letter,t.pos.x+14,t.pos.y+44])}
}"""


def observe(page, result):
    def state():
        return page.evaluate(READ)
    def mark(name, state):
        result[name] = {k:v for k,v in state.items() if k != 'rack'}
        result[name]['frame_sha256'] = hashlib.sha256(page.screenshot(timeout=4500)).hexdigest()
    def click(x, y):
        page.mouse.click(x, y, delay=90)
        page.wait_for_timeout(1200)
    def drag(x,y,end):
        page.mouse.move(x,y)
        page.wait_for_timeout(180)
        page.mouse.down()
        page.wait_for_timeout(220)
        page.mouse.move(end,266,steps=12)
        page.wait_for_timeout(200)
        page.mouse.up()
        page.wait_for_timeout(350)
    page.wait_for_timeout(3900)
    # Start, avatar, standard mode, close the first-turn lottery.
    for point in [(480,414),(480,374),(480,334),(640,211)]:
        click(*point)
    for _ in range(24):
        start = state()
        if start and start['turn'] and len(start['rack'])==8:
            break
        page.wait_for_timeout(400)
    else:
        return dict(result, status="inconclusive", reason="Turno non disponibile")
    mark('before',start)
    letters = {letter:(x,y) for letter,x,y in start['rack']}
    words = 'AN IN ON AT TO IS IT AS OR DO UP NO BE WE ME AM GO HE BY US SO OF HI OH IF MY AX OX EX'.split()
    word = next((w for w in words if all(c in letters for c in w)), None)
    if start['board']==0 and word:
        for i,c in enumerate(word):
            drag(*letters[c], 355+i*28)
        click(642,534)
        result['action'] = word
        now = state()
        ok = (now and now['player']>start['player'] and now['board']>=2 and now['bag']<=82)
    else:
        click(886,535)
        result['action'] = 'skip'
        handoff = state()
        for _ in range(26):
            now = state()
            if now and now['turn'] and now['cpu']>start['cpu']:
                break
            page.wait_for_timeout(350)
        ok = (handoff and not handoff['turn'] and now and now['turn']
              and now['cpu']>start['cpu'] and now['board']>start['board']
              and now['bag']<start['bag'])
    if now:
        mark('after', now)
    result['status']='move_confirmed' if ok else 'inconclusive'
    result['persistence']='unverified'
    try:
        page.reload(wait_until='domcontentloaded',timeout=6500)
        page.wait_for_timeout(3500)
        result['board_after_reload']=bool(state())
    except Exception:
        result['board_after_reload']=None
    return result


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
            return observe(page, stats)
        finally:
            browser.close()


def run(path):
    item = next(i for i in json.loads(Path(__file__).with_name('manifest.json').read_text())
                if i['slug']=='wordmeister')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=item['sha256']:
        raise ValueError('Unexpected archive')
    entry = w2.analyze(item,path)['entry']
    with ZipFile(path) as archive:
        files = scoped_files(archive,entry)
        if not files or archive.testzip() is not None:
            raise ValueError('Invalid ZIP')
        return dict(probe(archive,files,entry),sha256=digest)


if __name__ == '__main__':
    try:
        output = run(Path(sys.argv[1]))
    except Exception as exc:
        output = dict(status='error', reason=type(exc).__name__)
    print(json.dumps(output,separators=(',',':')))
    sys.exit(0 if output['status']=='move_confirmed' else 1)
