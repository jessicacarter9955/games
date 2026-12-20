"""Audit ZIP in sola lettura. Analisi statica diretta della pagina di gioco."""
from html.parser import HTMLParser
import re
import stat
from unicodedata import normalize
from urllib.parse import unquote, urljoin, urlsplit
from zipfile import ZipFile, BadZipFile
import zlib

MiB = 1 << 20
MAX_FILES, MAX_TOTAL, MAX_MEMBER, MAX_HTML = 20_000, 512 * MiB, 128 * MiB, 2 * MiB
WINDOWS = re.compile(r'[<>:"|?*]|[. ]$|^(?:con|nul|aux|prn|com[1-9]|lpt[1-9])(?:\.|$)', re.I)


def _paths(infos):
    problems, files, folders, explicit = set(), set(), set(), set()
    portable = True
    for i in infos:
        name = i.orig_filename
        kind = stat.S_IFMT(i.external_attr >> 16)
        if kind not in (0, stat.S_IFDIR if i.is_dir() else stat.S_IFREG):
            problems.add("special-file")
        if i.is_dir() and i.file_size:
            problems.add("directory-data")
        parts = (name[:-1] if i.is_dir() else name).split("/")
        if (len(parts) > 128 or len(name) > 4096 or "\\" in name
                or re.match("^[a-zA-Z]:", name) or re.search(r"[\x00-\x1f]", name)
                or any(p in {"", ".", ".."} for p in parts)):
            problems.add("unsafe-path")
            continue
        if any(WINDOWS.search(p) for p in parts):
            portable = False
        key = normalize("NFC", "/".join(parts)).casefold()
        if key in explicit:
            problems.add("duplicate")
        explicit.add(key)
        prefix = ""
        for p in key.split("/")[:-1]:
            prefix = prefix + "/" + p if prefix else p
            folders.add(prefix)
        (folders if i.is_dir() else files).add(key)
    if folders & files:
        problems.add("file-dir-conflict")
    return problems, portable


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.base, self.refs = None, set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "base" and self.base is None:
            self.base = d.get("href")
        if tag in {"img", "script", "iframe", "embed", "audio", "video", "source", "track"}:
            self.refs.add(d.get("src"))
        if tag == "video":
            self.refs.add(d.get("poster"))
        if tag == "object":
            self.refs.add(d.get("data"))
        if tag == "link" and set((d.get("rel") or "").lower().split()) & {
                "stylesheet", "preload", "modulepreload", "manifest", "icon"}:
            self.refs.add(d.get("href"))


def _dependencies(entry, html, names):
    # Le catture web usano una cartella per host. I pacchetti autonomi
    # servono i file dalla radice dello ZIP.
    first, sep, _ = entry.partition("/")
    host = first if sep and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", first, re.I) else None
    origin = host or "local.invalid"
    base = "https://" + origin + "/" + (entry[len(host)+1:] if host else entry)
    links = _Links()
    links.feed(html)
    links.close()
    local, external = set(), set()
    for ref in links.refs:
        if not ref or ref.strip().startswith("#"):
            continue
        target = urlsplit(urljoin(urljoin(base, links.base or ""), ref.strip()))
        if target.scheme not in ("http", "https") or not target.hostname:
            continue
        path = unquote(target.path).lstrip("/")
        if target.hostname.casefold() != origin.casefold():
            external.add((target.hostname, path))
            continue
        if not path or path.endswith("/"):
            path += "index.html"
        local.add((host + "/" if host else "") + path)
    return dict(static=len(local), missing=len(local - names), external=len(external))


def analyze(item, path):
    out = dict(crc="skipped", safe=False, files=None, count_ok=None, portable=False,
               missing=None, static=None, external=None, issues=[])
    try:
        with ZipFile(path) as z:
            infos = z.infolist()
            count = sum(not i.is_dir() for i in infos)
            out.update(files=count, count_ok=count == item["files"] if "files" in item else None)
            if (not count or len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_TOTAL
                    or any(i.file_size > MAX_MEMBER or i.file_size > max(1, i.compress_size) * 1000
                           for i in infos)):
                out["issues"] = ["empty" if not count else "budget"]
                return out
            problems, portable = _paths(infos)
            out["issues"] = sorted(problems)
            out["portable"] = portable and not problems
            if any(i.flag_bits & 1 for i in infos):
                out["issues"].append("encrypted")
                return out
            # zipfile verifica il CRC alla fine di ogni flusso. Nessuna estrazione.
            for i in infos:
                with z.open(i) as f:
                    length = 0
                    while chunk := f.read(256 * 1024):
                        length += len(chunk)
                    if length != i.file_size:
                        raise BadZipFile("size mismatch")
            out.update(crc="ok", safe=not problems)
            if not out["safe"]:
                return out
            try:
                if __package__:
                    from . import w2
                else:
                    import w2
                entry = w2.analyze(item, path).get("entry")
                if entry:
                    info = z.getinfo(entry)
                    if info.file_size > MAX_HTML:
                        out["issues"].append("html-budget")
                    else:
                        text = z.read(info).decode("utf-8-sig", "replace")
                        out.update(_dependencies(entry, text, set(z.namelist())))
            except (ImportError, KeyError, ValueError, UnicodeError, AssertionError, RecursionError):
                out["issues"].append("static-unavailable")
    except (OSError, EOFError, BadZipFile, RuntimeError, ValueError, zlib.error, NotImplementedError):
        out["crc"] = "error"
        out["safe"] = False
        out["issues"].append("unreadable")
    return out
