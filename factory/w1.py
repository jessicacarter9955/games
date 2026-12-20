"""Tri editoriale della meccanica proposta. Mai una prova del motore originale.

C = contenuti da produrre o verificare (-30), S = simulazione, bot o
risolutore complesso (-20), R = rete o sincronizzazione (-35).
Priorità tecnica = 100 meno le penalità, zero finché escluso o in revisione.
I segnali commerciali richiedono un abbinamento confermato e una fonte datata.
"""
from zipfile import ZipFile

# Nodo editoriale, famiglia ipotizzata, rischi, principale verifica richiesta.
_GROUPS = (
    ("candidate", "Anagrammi e incroci", "CS", "Dizionario e verifica degli incroci",
     "crocword words-of-wonders"),
    ("candidate", "Lettere su griglia", "C", "Vocabolario, percorsi validi e lingue",
     "word-search-lyg word-wipe kitty-scramble"),
    ("candidate", "Parola da indovinare", "C", "Moderazione e difficoltà delle parole",
     "hangman-cfc"),
    ("candidate", "Tessere e parole a turni", "CS", "Mosse valide e avversario locale",
     "wordmeister"),
    ("candidate", "Blocchi su griglia", "", "Bilanciare le sequenze di pezzi",
     "block-puzzle-master"),
    ("candidate", "Carte a prese", "S", "Strategia dei bot e gestione delle mani",
     "hearts-classic spades"),
    ("candidate", "Carte a scarto", "RS", "Gestione dei turni e riconnessioni",
     "duo-with-friends foono-online-multiplayer-card-game uno-online"),
    ("candidate", "Combinazioni di carte", "RS", "Decisioni di scarto e tavoli online",
     "gin-rummy-online"),
    ("candidate", "Domino a turni", "RS", "Bot e sincronizzazione dei turni",
     "domino-duel-uit"),
    ("candidate", "Solitario a livelli", "S", "Verifica delle distribuzioni risolvibili",
     "kings-and-queens-solitaire-tripeaks spider-solitaire-fuw"),
    ("candidate", "Solitario sociale", "RS", "Distribuzioni e servizi sociali",
     "social-solitaire"),
    ("candidate", "Fisica di corde", "CS", "Collisioni ripetibili e verifica dei livelli",
     "cut-the-rope-ebx"),
    ("candidate", "Fusione numerica", "", "Gestire le combinazioni a catena",
     "drop-merge-the-numbers"),
    ("candidate", "Ricerca di differenze", "C", "Illustrazioni originali e zone di tocco",
     "find-it---find-the-differences what-s-the-difference-online"),
    ("candidate", "Arena di crescita", "RS", "Collisioni e latenza",
     "agario gulper-io snake-io"),
    ("candidate", "Combattimento in arena", "RSC", "Sincronizzazione e bilanciamento",
     "diepio evowarsio survev"),
    ("candidate", "Conquista di territori", "RS", "Chiusura delle aree e latenza",
     "hexanaut-io tileman-io"),
    ("candidate", "Allineamenti a catena", "CS", "Verifica degli obiettivi e degli ostacoli",
     "jewel-academy"),
    ("candidate", "Logica a caselle", "CS", "Verifica di ogni sequenza di mosse",
     "lava-and-aqua"),
    ("candidate", "Abbinamento di tessere", "S", "Controllo dei blocchi e delle coppie libere",
     "mahjongg-solitaire"),
    ("candidate", "Blocchi e sabbia", "S", "Costo della simulazione delle particelle",
     "sandtrix"),
    ("candidate", "Risposte per popolarità", "C", "Corpus originale e aggiornamenti",
     "google-feud"),
    ("candidate", "Quiz visivo", "C", "Disponibilità e diritti delle immagini",
     "logo-quiz-game-world-trivia memebattle-what-s-that-meme"),
    ("candidate", "Quiz a scelta multipla", "C", "Controllo delle risposte per lingua",
     "millionaire-quiz soccer-europe-quiz world-geography-flags-and-capitals"),
    ("candidate", "Quiz con sfide", "RC", "Domande e sincronizzazione fra giocatori",
     "trivia-crack"),
    ("review", "Identità incerta", "", "Nome archivio ambiguo o incoerente con lo slug",
     "worldguessr nut-sort-build-the-city block-tour-kfz"),
    ("review", "Meccanica da confermare", "", "Esaminare una sessione e identificare il gioco",
     "death-note-type wording pixel-blast tot-or-trivia"),
    ("review", "Fusione e decorazione", "", "Separare tabellone e scene di decorazione",
     "piece-of-cake-merge-and-bake park-town home-design---decorate-house"),
    ("review", "Carte e tavoli", "", "Controllare le varianti e la resa del tavolo",
     "classic-card-games-collection las-vegas-poker"),
    ("review", "Movimento di veicoli", "", "Verificare modelli e prospettiva dei veicoli",
     "car-out-jam-parking-puzzle"),
    ("review", "Ordinamento", "", "Verificare volumi, profondità e animazioni",
     "hexa-sort hexa-stack nuts-puzzle-sort-by-color cups---water-sort-puzzle twisted-tangle-nmt"),
    ("review", "Arena", "", "Controllare camera, modelli e dipendenza dal server",
     "cubes-2048-io cubes-2048-royale holey-io-battle-royale paper-io-2"),
    ("review", "Puzzle di immagini", "", "Verificare identità e animazioni delle tessere",
     "jigpic-solitaire"),
    ("review", "Quiz", "", "Verificare scene accessorie e personaggi",
     "guess-their-answer paint-the-flag"),
    ("review", "Geolocalizzazione", "", "Controllare panorami e dipendenze cartografiche",
     "openguessr"),
    ("3d", "Ordinamento", "", "Slug esplicitamente 3D, esclusione prudenziale",
     "color-water-sort-3d goods-triple-match-3d"),
)

RULES = {slug: (group, mechanic, flags, reason)
         for group, mechanic, flags, reason, slugs in _GROUPS for slug in slugs.split()}
WEIGHTS = {"C": 30, "S": 20, "R": 35}


def analyze(item, path):
    slug = str(item.get("slug") or "").casefold().strip()
    group, mechanic, flags, reason = RULES.get(
        slug, ("review", "Da identificare", "", "Slug senza valutazione editoriale"))
    if group == "candidate":
        # Un modello nel portale o in una pubblicità non identifica il gioco.
        prefix = f"{slug}.game-files.crazygames.com/{slug}/"
        with ZipFile(path) as archive:
            for name in archive.namelist():
                key = name.replace("\\", "/").casefold()
                if key.startswith(prefix) and key.endswith((".glb", ".gltf", ".fbx")):
                    group = "review"
                    reason = "Modello nel percorso del gioco, verificare l'uso in scena"
                    break
    priority = 100 - sum(WEIGHTS[f] for f in flags) if group == "candidate" else 0
    return dict(dimension=group, mechanic=mechanic, signal="n.d.", priority=priority,
                reason=reason, risks=flags)
