"""W2. Static entry-point discovery in Web captures. No extraction or network."""
import html
import re
from collections import Counter
from urllib.parse import urlsplit
from zipfile import ZipFile

# Recognize both JavaScript object literals and minified JSON used by the portal.
_OPTIONS = re.compile(r"""\bloaderOptions["']?\s*:\s*\{([^{}]{0,8192})\}""", re.I)
_URL = re.compile(r"""\burl["']?\s*:\s*["']([^"'\s]{1,2048})["']""", re.I)
_HOST = re.compile(r"(?:[a-z0-9-]+\.)?game-files\.crazygames\.com")
_INDEX = re.compile(r"(?:\d{1,12}/)?index\.html?", re.I)
_PAGE = re.compile(r"<(?:html|head|body|script|canvas)\b", re.I)
_ENGINE = re.compile(r"<(?:script|canvas)\b", re.I)
_REJECT = re.compile(
    r"window\.czyVariables|__NEXT_DATA__|/gameframe/|"
    r"cf-chl-|/cdn-cgi/challenge-platform|"
    r"<title[^>]*>\s*(?:access denied|just a moment|403\b|404\b|forbidden|"
    r"site unavailable|blocked|not found|error\b)", re.I)
_SAFE = re.compile(r"[a-z0-9_. ()-]{1,80}", re.I | re.ASCII)
_UNITY = re.compile(r"""\bloader["']?\s*:\s*["']unity(?:\d+|webgl)?["']|\bunityLoaderUrl["']?\s*:""", re.I)
_SDK = re.compile(
    r"""sdk\.crazygames\.com/|crazygames[-.]sdk\b|\bgame-interface\.js\b|"""
    r"""YYGGames_crazygames\.js|\bfbinstant\.[\w.]+\.js|\bsg-session\.js""", re.I)


def _clean(name):
    parts = name.split("/")
    return len(parts) <= 12 and all(
        _SAFE.fullmatch(part) and part not in (".", "..") and
        not re.search(r"[A-Za-z0-9_]{40,}", part)
        for part in parts)


def _read(z, name):
    info = z.getinfo(name)
    if info.flag_bits & 1 or info.file_size > 4_194_304:
        return ""
    if (info.external_attr >> 16) & 0o170000 not in (0, 0o100000):
        return ""
    with z.open(info) as stream:
        return stream.read(524288).decode("utf-8", "ignore")


def _targets(text):
    source = html.unescape(text.replace(r"\/", "/").replace(r'\"', '"'))
    for body in _OPTIONS.findall(source):
        for url in _URL.findall(body):
            try:
                parsed = urlsplit(url)
            except ValueError:
                continue
            host = parsed.netloc.lower()
            if parsed.scheme not in ("", "http", "https") or not _HOST.fullmatch(host):
                continue
            key = host + parsed.path
            if key.endswith("/"):
                key += "index.html"
            if _clean(key) and key.lower().endswith((".html", ".htm")):
                yield key


def analyze(item, path):
    """Report only a unique, plausible game HTML. A hit is not a launch test."""
    slug = str(item.get("slug") or "").lower()
    wrapper = expected = player = candidate = None
    unity = sdk = False

    def result(reason, entry=None):
        return {"entry": entry, "wrapper": wrapper, "expected": expected,
                "reason": reason, "unity": unity, "player": player,
                "sdk": sdk, "candidate": candidate}

    with ZipFile(path) as z:
        counts = Counter(z.namelist())
        names = sorted(n for n in counts if n.lower().endswith((".html", ".htm"))
                       and _clean(n))
        shell = re.compile(r"(?:^|/)games\.crazygames\.com/(?:[A-Za-z_-]+/)?"
                           + re.escape(slug) + r"/index\.html?$", re.I)
        wrappers = [n for n in names if shell.search(n)]
        if len(wrappers) > 8 or any(counts[n] != 1 for n in wrappers):
            return result("Wrapper duplicati o ambigui")
        if wrappers:
            wrapper = wrappers[0]
        sources = [_read(z, name) for name in wrappers]
        unity = any(_UNITY.search(source) for source in sources)
        if unity:
            page = re.compile(r"(?:^|/)" + re.escape(slug) +
                              r"\.game-files\.crazygames\.com/unity/unity\d+/" +
                              re.escape(slug) + r"\.html$", re.I)
            players = [n for n in names if page.search(n)]
            if len(players) == 1 and counts[players[0]] == 1:
                body = _read(z, players[0])
                if _ENGINE.search(body) and "postMessage" in body:
                    player = players[0]
            return result("Unity, player del portale" if player else "Unity, player non identificato")
        found = {key for source in sources for key in _targets(source)}
        if len(found) > 1:
            return result("Versioni discordanti nel loader")
        if found:
            expected = found.pop()
            choices = [n for n in names if n == expected or n.endswith("/" + expected)]
            if not choices:
                return result("Manca l’HTML dichiarato dal loader")
        else:
            choices = []
            for name in names:
                parts = name.split("/")
                for j, part in enumerate(parts):
                    if not _HOST.fullmatch(part.lower()):
                        continue
                    subpath = "/".join(parts[j+1:])
                    has_slug = subpath.lower().startswith(slug + "/")
                    if has_slug:
                        subpath = subpath[len(slug) + 1:]
                    if (part.lower() == slug + ".game-files.crazygames.com"
                            or has_slug) and _INDEX.fullmatch(subpath):
                        choices.append(name)
            if not choices and not wrappers and not any("crazygames.com/" in n.lower() for n in names):
                choices = [n for n in names if n.lower() in (
                    "index.html", "index.htm", slug + "/index.html", slug + "/index.htm")]
        if not choices:
            return result("Solo portale o loader esterno" if wrapper else "HTML di gioco non identificato")
        if len(choices) != 1 or counts[choices[0]] != 1:
            return result("HTML multipli o duplicati")
        text = _read(z, choices[0])
        if not _PAGE.search(text) or not _ENGINE.search(text) or _REJECT.search(text):
            return result("HTML non valido, intermedio o bloccato")
        candidate = choices[0]
        sdk = bool(_SDK.search(text))
        if sdk:
            return result("HTML con integrazione SDK da verificare", candidate)
        return result("HTML dichiarato dal loader" if expected else "HTML candidato per percorso",
                      candidate)
