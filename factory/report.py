"""Operational workbook built entirely from the Director's normalized rows."""
from collections import Counter
import json
from urllib.parse import quote

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as col

BASE = "https://github.com/jessicacarter9955/games/blob/f7ac7767a44c0ad75e7d120ea5089da53a5cadf4/"
NA = "n.d."
DIM = {"candidate":"Candidato 2D", "review":"Da esaminare", "3d":"Escluso 3D"}
WEB = {"responsive":"Variazione dopo clic", "rendered":"Immagine visibile", "blank":"Schermo uniforme",
       "skipped":"Prova omessa", "error":"Errore"}
ANDROID = {"verified":"Firma valida", "absent":"Assente", "candidate":"Da verificare", "invalid":"Incompleto"}
PLAN = {"planned":"Proposta", "review":"In attesa", "excluded":"Escluso"}
ACTION = {"none":"Nessuno", "canvas":"Canvas", "button":"Pulsante"}
CRC = {"ok":"Conforme", "error":"Errore", "skipped":"Omesso"}


def _dict(x):
    return x if isinstance(x, dict) else {}


def _clean(x):
    if x is None or x == "":
        return NA
    if isinstance(x, bool):
        return "Sì" if x else "No"
    if isinstance(x, (int, float)):
        return x
    if isinstance(x, (list, dict, tuple)):
        x = json.dumps(x, ensure_ascii=False) if x else "—"
    return ILLEGAL_CHARACTERS_RE.sub("", str(x))[:500]


def _cell(s, row, j, value, bg, fg="15304B", bold=False, size=11):
    c = s.cell(row, j)
    c.value = _clean(value)
    if isinstance(c.value, str):
        c.data_type = "s"  # Untrusted names may start with = or resemble an Excel error.
    c.fill = PatternFill("solid", fgColor=bg)
    c.font = Font(name="Calibri", size=size, bold=bold, color=fg)
    c.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    return c


def _sheet(w, name, title, caption, widths, labels, accent="036B70"):
    s = w.create_sheet(name)
    s.sheet_properties.pageSetUpPr.fitToPage = True
    s.page_setup.orientation = "landscape"
    s.page_setup.fitToWidth = 1
    s.page_setup.fitToHeight = 0
    s.print_title_rows = "1:3"
    s.sheet_view.showGridLines = False
    s.sheet_view.zoomScale = 85
    s.sheet_properties.tabColor = accent
    for j, width in enumerate(widths, 1):
        s.column_dimensions[col(j)].width = width
    for k, text, bg, height in ((1,title,"102E49",35),(2,caption,accent,36)):
        s.merge_cells(start_row=k,start_column=1,end_row=k,end_column=len(widths))
        _cell(s,k,1,text,bg,"FFFFFF",k==1,16 if k==1 else 11)
        s.row_dimensions[k].height = height
    for j, label in enumerate(labels, 1):
        _cell(s,3,j,label,"254964","FFFFFF",True)
    s.row_dimensions[3].height = 40
    s.freeze_panes = "C4"
    return s


def _line(s, fields, path=None, height=68):
    k = s.max_row + 1
    s.row_dimensions[k].height = height
    for j, val in enumerate(fields,1):
        bg = "EEF5FA" if k%2 == 0 else "FFFFFF"
        if isinstance(val, str):
            if val in ("Escluso","Escluso 3D","Errore","Incompleto"):
                bg = "FBE0DF"
            elif val in ("Da esaminare","In attesa","Variazione dopo clic","Da verificare"):
                bg = "FFF0D0"
            elif val in ("Candidato 2D","Conforme","Proposta","Firma valida"):
                bg = "CEF1E7"
        linked = bool(path) and j == 2
        c = _cell(s,k,j,val,bg,"055B9A" if linked else "15304B",j == 2)
        if linked:
            c.hyperlink = BASE + quote(str(path), safe="/")
            c.data_type = "s"
        if isinstance(val,int) and not isinstance(val,bool) and val >= 1000:
            c.number_format = "#,##0"


def write(rows, summary, output):
    rows = list(rows)
    w = Workbook()
    w.remove(w.active)
    home = _sheet(w,"Sintesi","Game Factory   /   Esito della pipeline",
        "Apri Coda per scegliere il prossimo intervento. Il nome di ogni archivio rimanda allo ZIP di origine.",
        [28,20,78],["Indicatore","Totale o fase","Interpretazione"])
    home.freeze_panes = "A4"
    queue = _sheet(w,"Coda","01   /   Coda operativa",
        "Filtra per fase o livello. La priorità tecnica è un giudizio editoriale sulla fattibilità, indipendente dai ricavi.",
        [9,34,21,15,51,14,24,29,39,26,29],
        ["ID","ZIP su GitHub","Filtro 2D","Livello","Prossima azione","Priorità tecnica /100",
         "Prova web","Meccanica","Criterio di selezione","Segnale economico","Errore pipeline"])
    check = _sheet(w,"Verifiche","02   /   Integrità e dipendenze",
        "I conteggi statici riguardano il documento di ingresso. Le risorse dinamiche possono sfuggire all’analisi.",
        [9,34,17,14,15,14,14,14,16,16,16,17,16,17,44,41,46,46,27,42,37],
        ["ID","ZIP su GitHub","CRC","Percorsi ZIP sicuri","Nomi portabili","File attesi","File rilevati",
         "Byte ZIP","Rif. locali","Locali mancanti","Esterni","Extra verificati","Extra mancanti",
         "Conteggio corretto","Esito ricerca ingresso","Ingresso interno","Ingresso atteso","Pagina portale",
         "Problemi","SHA-256 di origine","Slug"])
    qa = _sheet(w,"Prove","03   /   Browser offline e Android",
        "Un cambio di pixel o una schermata ricaricata richiede conferma manuale. La firma di un APK non prova il gameplay.",
        [9,34,25,48,15,14,14,15,14,14,14,14,22,12,16,44],
        ["ID","ZIP su GitHub","Web","Osservazione web","Bersaglio clic","Canvas","Δ prima","Δ dopo",
         "Ricarica visibile","Servite","Bloccate","Errori JS","Android","APK o AAB","Firme valide","Osservazione Android"])
    gd = _sheet(w,"Godot","04   /   Ipotesi di sviluppo 2D",
        "Piani per progetti originali in Godot 4.3+. Le prove elencate qui sono criteri di accettazione futuri.",
        [9,34,17,25,24,46,39,53],["ID","ZIP su GitHub","Stato","Modulo riusabile","Nodo o risorsa",
        "Idea originale","Rischio tecnico","Verifica proposta"],"5D4C85")
    counts = Counter()
    levels = Counter()
    for r in rows:
        a,b,c,d,e,f = [_dict(r.get("w%d" % k)) for k in range(1,7)]
        overlay = _dict(r.get("overlay"))
        path = r.get("path")
        base = [r.get("id"), path]
        level = r.get("level") or NA
        dim = a.get("dimension")
        web = WEB.get(d.get("status"), d.get("status"))
        _line(queue,base+[DIM.get(dim),level,r.get("next"),a.get("priority"),web,a.get("mechanic"),
              a.get("reason"),_dict(r.get("market")).get("score",a.get("signal")),r.get("error") or "—"],path)
        _line(check,base+[CRC.get(c.get("crc")),c.get("safe"),c.get("portable"),r.get("effective_files", r.get("files")),
              c.get("files"),r.get("size"),c.get("static"),c.get("missing"),c.get("external"),
              overlay.get("verified"),overlay.get("missing"),c.get("count_ok"),b.get("reason"),b.get("entry"),
              b.get("expected"),b.get("wrapper"),c.get("issues"),r.get("sha256"),r.get("slug")],path,89)
        _line(qa,base+[web,d.get("reason"),ACTION.get(d.get("action")),d.get("canvas"),d.get("drift"),
              d.get("change"),d.get("reload"),d.get("served"),d.get("blocked"),d.get("errors"),
              ANDROID.get(e.get("status")),e.get("count"),e.get("verified"),e.get("reason")],path)
        _line(gd,base+[PLAN.get(f.get("status")),f.get("module"),f.get("node"),f.get("idea"),f.get("risk"),
              f.get("test")],path)
        levels[str(level)] += 1
        counts.update([str(dim),str(d.get("status")),str(f.get("status"))])
        counts["ok"] += c.get("crc")=="ok"
        counts["entries"] += bool(b.get("entry"))
        counts["android"] += bool(e.get("count"))
        counts["fail"] += bool(r.get("error"))
    for s in (queue,check,qa,gd):
        s.auto_filter.ref = f"A3:{col(s.max_column)}{s.max_row}"
    for label, amount, hint in (
        ("Archivi",len(rows),"Numero di righe. Un archivio può contenere una cattura parziale o solo la pagina di un portale."),
        ("Risultati riusati", _dict(summary).get("cache_hits"), "Controlli già disponibili in cache sui sei worker. Ogni ZIP vale fino a sei controlli."),
        ("File integrati", sum(_dict(r.get("overlay")).get("added") or 0 for r in rows),"Dipendenze aggiunte alla copia per i test. L’archivio di origine rimane intatto."),
        ("CRC conforme",counts["ok"],"Controllo di integrità dei file interni. Nessuna garanzia di avvio o di provenienza."),
        ("Candidati 2D",counts["candidate"],"Valutazione preliminare. Motore originale e grafica effettiva restano da verificare."),
        ("Riesame 2D",sum(_dict(r.get("w1")).get("dimension")=="review" for r in rows),"Identità o presentazione da accertare prima di procedere."),
        ("Esclusioni 3D",counts["3d"],"Fuori dal perimetro dei prototipi 2D."),
        ("Ingressi trovati",counts["entries"],"Possibile punto di avvio nella copia analizzata, incluse eventuali dipendenze aggiunte."),
        ("Variazioni dopo clic",counts["responsive"],"Una variazione visiva può provenire da una semplice animazione."),
        ("Contenuto visibile",counts["rendered"],"Immagine visibile senza risposta al clic sufficientemente distinta dal movimento spontaneo."),
        ("Pacchetti Android",counts["android"],"Numero di ZIP con almeno un pacchetto Android individuato, anche se incompleto."),
        ("Proposte Godot",counts["planned"],"Idee di sviluppo. Più ZIP possono condividere la stessa famiglia tecnica."),
        ("Errori pipeline",counts["fail"],"Righe con errore indicato dal Director. Consultare anche gli esiti dei singoli controlli."),
        ("Lettura dei livelli","L0–L10","Il livello è assegnato dal Director. Gli indizi tecnici isolati restano visibili anche in assenza delle prove necessarie per avanzare."),
    ):
        _line(home,[label,amount,hint],height=43)
    for i,desc in enumerate(("Censimento","Identità verificata","Gameplay 2D verificato","Pacchetto disponibile",
         "Avvio verificato","Input verificato","Gioco offline verificato","Salvataggio verificato",
         "Regressione superata","Analisi tecnica completa","Pronto per lo sviluppo")):
        _line(home,[f"L{i}",levels[f"L{i}"],desc],height=25)
    if levels[NA]:
        _line(home,["Senza livello",levels[NA],"Assegnazione non disponibile."],height=28)
    review = _sheet(w,"Riscontri","05   /   Identità web, dipendenze e fonti",
        "L’identità del titolo web non conferma un pacchetto Android. I campi commerciali richiedono un abbinamento verificato.",
        [9,34,13,16,15,58,66,14,14,14,34],["ID","ZIP su GitHub","Unity","SDK","Livello","Player Unity","Osservazioni","C /10","F /10","Score /100","Fonte ricavi"])
    for r in rows:
        b=_dict(r.get("w2"))
        m=_dict(r.get("market"))
        ev=_dict(m.get("evidence"))
        _line(review,[r["id"],r["path"],b.get("unity"),b.get("sdk"),r["level"],b.get("player"),r.get("note"),m.get("c"),m.get("f"),m.get("score"),ev.get("source")],r["path"],85)
        if ev.get("source"):review.cell(review.max_row,11).hyperlink=ev["source"]
    review.auto_filter.ref=f"A3:K{review.max_row}"
    w.save(output)
