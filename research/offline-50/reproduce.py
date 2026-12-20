"""Ricostruisce la variante locale dalla build web Block Rush cd58bd5."""
import hashlib, json, pathlib, sys
from zipfile import ZipFile, ZIP_DEFLATED
src_path = pathlib.Path(sys.argv[1])
expected = 'e172c6996811f04d7b911d17d515294c486070702946112788de54061fb11ed0'
if hashlib.sha256(src_path.read_bytes()).hexdigest() != expected:
    sys.exit('Serve il file interno block-rush-web-cd58bd5.zip verificato.')
with ZipFile(src_path) as src, ZipFile('Block-Rush-offline.zip','x',ZIP_DEFLATED,compresslevel=2) as dst:
    for name in src.namelist():
        data=src.read(name)
        if name=='flutter_bootstrap.js':
            data=data[:data.rindex(b'_flutter.loader.load({')]+b'_flutter.loader.load({config:{canvasKitBaseUrl:"/canvaskit/"}});'
        if name=='assets/FontManifest.json':
            fonts=json.loads(data)
            fonts.append({'family':'Roboto','fonts':[{'asset':'assets/fonts/Riffic.ttf'}]})
            data=json.dumps(fonts).encode()
        dst.writestr(name,data)
