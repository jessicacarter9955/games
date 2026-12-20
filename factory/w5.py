"""Static checks only. An APK signature does not establish a game's identity."""
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import tempfile
import zipfile
import zlib

MiB = 1024 * 1024
MAX_PACKAGES = 12
MAX_INPUT = 256 * MiB
MAX_EXPANDED = 768 * MiB
ERRORS = (OSError, EOFError, ValueError, RuntimeError, zipfile.BadZipFile,
          zipfile.LargeZipFile, zlib.error, struct.error)


def _signer():
    cmd = shutil.which("apksigner")
    if cmd:
        return cmd
    sdk = os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT")
    if sdk:
        for tool in sorted(Path(sdk).glob("build-tools/*/apksigner"), reverse=True):
            if os.access(tool, os.X_OK):
                return str(tool)
    return None


def _check(info):
    if (info.flag_bits & 1 or stat.S_ISLNK(info.external_attr >> 16)
            or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
            or info.file_size > MAX_INPUT):
        raise ValueError("Unsupported or oversized member")


def _package(path, kind, budget):
    with zipfile.ZipFile(path) as pkg:
        entries = pkg.infolist()
        if len(entries) > 50000 or len(set(pkg.namelist())) != len(entries):
            raise ValueError("Ambiguous directory")
        for entry in entries:
            _check(entry)
        budget[0] -= sum(e.file_size for e in entries)
        if budget[0] < 0:
            raise ValueError("Expansion limit")
        apk = kind == ".apk"
        manifest = "AndroidManifest.xml" if apk else "base/manifest/AndroidManifest.xml"
        dex = "classes.dex" if apk else "base/dex/classes.dex"
        required = {manifest, dex} if apk else {manifest, dex, "BundleConfig.pb"}
        if not required.issubset(pkg.namelist()) or not all(pkg.getinfo(x).file_size for x in required):
            raise ValueError("Missing game application components")
        if not 8 <= pkg.getinfo(manifest).file_size <= 8 * MiB:
            raise ValueError("Manifest size")
        with pkg.open(manifest) as stream:
            head = stream.read(8)
        if apk and struct.unpack("<HHI", head) != (3, 8, pkg.getinfo(manifest).file_size):
            raise ValueError("Binary XML header")
        if not apk and head[0] not in (10, 18, 26):
            raise ValueError("Unexpected bundle manifest")
        with pkg.open(dex) as stream:
            head = stream.read(112)
        if (len(head) != 112 or head[:4] != b"dex\n" or not head[4:7].isdigit()
                or head[7] != 0 or int.from_bytes(head[32:36], "little") != pkg.getinfo(dex).file_size
                or int.from_bytes(head[36:40], "little") not in (112, 120)):
            raise ValueError("DEX header")
        if pkg.testzip() is not None:
            raise ValueError("CRC")
    tool = _signer() if apk else None
    if not tool:
        return False
    try:
        # Never pass the runner's credentials to a signing tool.
        env = {k: os.environ[k] for k in ("PATH", "JAVA_HOME", "LANG") if k in os.environ}
        check = subprocess.run([tool, "verify", str(path.resolve())],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, env=env, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False
    if check.returncode:
        raise ValueError("Signature check failed")
    return True


def analyze(item, path):
    """Count actual package entries. Ignore ads, HTML links and ZIP comments."""
    path = Path(path)
    count = verified = structural = 0
    budget = [MAX_EXPANDED]
    kinds = (".apk", ".aab")
    try:
        if path.suffix.lower() in kinds:
            count = 1
            if path.stat().st_size > MAX_INPUT:
                raise ValueError("File size limit")
            verified = int(_package(path, path.suffix.lower(), budget))
            structural = 1
        else:
            with zipfile.ZipFile(path) as archive:
                files = [e for e in archive.infolist() if not e.is_dir()
                         and e.filename.lower().endswith(kinds)]
                count = len(files)
                if count > MAX_PACKAGES or sum(f.file_size for f in files) > MAX_INPUT:
                    raise ValueError("Archive limit")
                for info in files:
                    try:
                        _check(info)
                        suffix = Path(info.filename).suffix.lower()
                        with tempfile.TemporaryDirectory() as root:
                            temp = Path(root) / ("sample" + suffix)
                            with archive.open(info) as src, temp.open("xb") as dst:
                                shutil.copyfileobj(src, dst, length=MiB)
                            verified += int(_package(temp, suffix, budget))
                            structural += 1
                    except ERRORS:
                        continue
    except ERRORS:
        return dict(status="invalid", count=count, reason="Archivio illeggibile o fuori limiti")
    if not count:
        return dict(status="absent", count=0, reason="Nessun APK o AAB diretto")
    if structural != count:
        return dict(status="invalid", count=count, verified=verified,
                    reason=f"{count - structural} pacchetti incompleti o non convalidati")
    if verified == count:
        return dict(status="verified", count=count, verified=verified,
                    reason="Firma APK valida, identità e avvio da verificare")
    return dict(status="candidate", count=count, verified=verified,
                reason="Struttura compatibile, firma o installazione da verificare")
