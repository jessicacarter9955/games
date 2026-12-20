"""W6. Piani per prototipi Godot 4 originali. I test proposti non sono test eseguiti."""
from __future__ import annotations

# Le chiavi sono slug completi. Un cambio di posizione nel ranking non cambia il piano.
# Ogni modulo propone una variazione, un rischio e una prova di accettazione.
_GROUPS = (
    ("piece-of-cake-merge-and-bake park-town drop-merge-the-numbers", "fusioni", "GridContainer",
     "Coltivare semi collegando aiuole con canali temporanei.",
     "Code di fusione e crescita delle risorse.", "Una catena simultanea consuma ogni seme una sola volta."),
    ("crocword wording words-of-wonders", "incroci", "GridContainer",
     "Due definizioni condividono una sillaba mobile.",
     "Ambiguità delle soluzioni per lingua.", "Il risolutore trova una sola soluzione per ogni schema pubblicato."),
    ("death-note-type", "dettato", "LineEdit",
     "Trascrivere messaggi radio con indizi ritmici.",
     "Composizione del testo su mobile.", "La conferma della tastiera registra una sola risposta."),
    ("hangman-cfc", "indizi", "Control",
     "Sbloccare un itinerario scegliendo coppie di consonanti.",
     "Frequenze diverse tra lingue.", "Le lettere già tentate non consumano altre mosse."),
    ("kitty-scramble word-wipe word-search-lyg", "percorsi_lessicali", "GridContainer",
     "Seguire una rotta di lettere passando per fari obbligatori.",
     "Parole involontarie e tocchi diagonali.", "La rotta valida attraversa tutti i fari senza riusare celle."),
    ("wordmeister", "tessere_lessicali", "GridContainer",
     "Costruire quartieri con prefissi e suffissi condivisi.",
     "Punteggio degli incroci e lessico locale.", "Annullare una posa ripristina mano, bonus e punteggio."),
    ("worldguessr openguessr", "atlante", "TextureRect",
     "Localizzare città su mappe immaginarie usando ombre e distanze.",
     "Produzione di mappe e precisione del tocco.", "La stessa coordinata resta selezionata dopo lo zoom."),
    ("block-puzzle-master block-tour-kfz", "regioni", "TileMapLayer",
     "Riempire regioni i cui confini scorrono a ogni turno.",
     "Distribuzione dei pezzi e stalli.", "Dopo lo scorrimento il risolutore identifica tutte le pose legali."),
    ("classic-card-games-collection kings-and-queens-solitaire-tripeaks social-solitaire spider-solitaire-fuw",
     "solitari", "Control", "Aprire passaggi fra due arcipelaghi spostando carte ponte.",
     "Generazione di distribuzioni risolvibili.", "Il replay del risolutore completa ogni seme certificato."),
    ("domino-duel-uit", "catene", "Node2D",
     "Collegare stazioni con tessere a doppio binario.",
     "Gestione delle diramazioni.", "Ruotare quattro volte una tessera lascia invariate le mosse valide."),
    ("duo-with-friends foono-online-multiplayer-card-game uno-online", "scarti", "Control",
     "Scartare a ritmo di stagioni contro un avversario locale.",
     "Priorità degli effetti e IA locale.", "Ogni turno conserva il totale di carte fra mazzo, scarti e mani."),
    ("gin-rummy-online las-vegas-poker", "combinazioni", "Control",
     "Organizzare costellazioni di carte con obiettivi astronomici.",
     "Combinazioni sovrapposte.", "Ogni carta contribuisce al massimo a un insieme premiato."),
    ("hearts-classic spades", "prese", "Control",
     "Conquistare prese legate alle fasi della luna con bot locali.",
     "Decisioni con informazione incompleta.", "Il bot rispetta il seme richiesto quando ne possiede una carta."),
    ("car-out-jam-parking-puzzle lava-and-aqua", "percorsi", "TileMapLayer",
     "Instradare corrieri su strade a senso alternato.",
     "Esplosione del numero di stati.", "Il percorso calcolato raggiunge la meta senza attraversare blocchi."),
    ("color-water-sort-3d nut-sort-build-the-city nuts-puzzle-sort-by-color cups---water-sort-puzzle",
     "smistamento", "Control", "Ricostruire colonne geologiche invertendo uno strato per turno.",
     "Impossibilità di uscire da uno stallo.", "Ogni livello accettato ha una sequenza di mosse verificabile."),
    ("cut-the-rope-ebx", "traiettorie", "RigidBody2D",
     "Portare una sonda in orbita con impulsi limitati.",
     "Ripetibilità delle collisioni.", "A passo fisico fisso il replay atterra nella zona prevista."),
    ("find-it---find-the-differences what-s-the-difference-online", "osservazione", "TextureRect",
     "Ricostruire una scena confrontando due stagioni.",
     "Costo delle illustrazioni e bersagli troppo piccoli.", "Ogni area premiata risponde una sola volta a tutte le risoluzioni previste."),
    ("goods-triple-match-3d mahjongg-solitaire", "coppie", "Node2D",
     "Liberare coppie di impronte coperte da foglie mobili.",
     "Occlusione e ordine di rimozione.", "Una tessera coperta resta inattiva finché si libera."),
    ("hexa-sort hexa-stack", "esagoni", "TileMapLayer",
     "Connettere apiari tramite corridoi di polline.",
     "Adiacenze sul bordo.", "Tutte le adiacenze sono reciproche e interne alla mappa."),
    ("home-design---decorate-house jigpic-solitaire", "mosaici", "Control",
     "Completare un mosaico che racconta due epoche diverse.",
     "Produzione e allineamento degli elementi.", "Il salvataggio ripristina posizione e orientamento di ogni pezzo."),
    ("agario diepio evowarsio holey-io-battle-royale survev cubes-2048-io cubes-2048-royale", "arena", "CharacterBody2D",
     "Raccogliere satelliti in un'arena offline con correnti cicliche e bot.",
     "Costo delle collisioni e IA.", "La partita con soli bot arriva al risultato in modalità aereo."),
    ("gulper-io snake-io", "scie", "Line2D",
     "Tessere nastri evitando le scie lasciate dai turni precedenti.",
     "Precisione delle intersezioni.", "Una scia veloce intercetta anche un ostacolo largo una sola cella."),
    ("hexanaut-io paper-io-2 tileman-io", "territori", "TileMapLayer",
     "Delimitare oasi tramite canali chiusi contro bot locali.",
     "Calcolo delle superfici con fori.", "La chiusura del perimetro esclude tutte le celle connesse all'esterno."),
    ("jewel-academy pixel-blast", "allineamenti", "GridContainer",
     "Comporre circuiti che si accendono soltanto vicino a una batteria.",
     "Cascate eccessive e stalli.", "Ogni cascata termina e verifica la disponibilità di mosse."),
    ("sandtrix", "granuli", "ImageTexture",
     "Separare sabbie minerali con filtri orientabili.",
     "Aggiornamento per cella su mobile.", "In assenza di scarichi il conteggio dei granuli rimane costante."),
    ("google-feud guess-their-answer", "risposte", "LineEdit",
     "Risolvere indizi a più risposte con sinonimi curati.",
     "Localizzazione e risposte alternative.", "Maiuscole e spazi extra non duplicano il premio."),
    ("logo-quiz-game-world-trivia memebattle-what-s-that-meme paint-the-flag", "quiz_visivi", "TextureRect",
     "Associare emblemi originali a civiltà immaginarie.",
     "Accessibilità cromatica e costo delle immagini.", "Ogni domanda è risolvibile anche in scala di grigi."),
    ("millionaire-quiz soccer-europe-quiz tot-or-trivia trivia-crack world-geography-flags-and-capitals",
     "quiz", "Control", "Scegliere una pista di domande e investire indizi nelle tappe successive.",
     "Aggiornamento e controllo delle risposte.", "Ogni domanda ha una risposta univoca dopo il rimescolamento."),
    ("twisted-tangle-nmt", "connessioni", "Line2D",
     "Riorganizzare una rete di antenne minimizzando le intersezioni.",
     "Conteggio delle intersezioni ai vertici.", "Un estremo condiviso non conta come incrocio."),
)

_PLANS = {slug: fields for slugs, *fields in _GROUPS for slug in slugs.split()}


def analyze(item, path):
    if __package__:
        from . import w1
    else:
        import w1
    dimension = w1.analyze(item, path)["dimension"]
    plan = _PLANS.get(str(item.get("slug") or "").casefold().strip())
    if dimension != "candidate" or not plan:
        excluded = dimension == "3d"
        return dict(status="excluded" if excluded else "review", module="", node="", idea="",
                    risk="Fuori perimetro 2D." if excluded else "Classificazione o identità da confermare.",
                    test="" if excluded else "Verificare gameplay e identità prima di progettare.")
    return dict(status="planned", **dict(zip(("module", "node", "idea", "risk", "test"), plan)))
