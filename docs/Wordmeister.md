# Wordmeister 6 · Registro di verifica del gioco originale

19 dicembre 2026 · [Repository dei giochi](https://github.com/jessicacarter9955/games) · [Branch di verifica](https://github.com/jessicacarter9955/games/tree/qa/archive-census-20261219)

## Partite registrate

Le registrazioni mostrano la build web contenuta nello ZIP. Il runner ha servito i file originali su HTTP locale, bloccando le richieste esterne del gioco. Chromium ha ricevuto input del mouse automatizzati. Le immagini del video provengono direttamente dalla pagina in esecuzione. Il video MP4 è senza audio, 960 × 540, 30 fps. Ogni registrazione termina durante la partita.

- [Partita con Daisy](https://github.com/jessicacarter9955/games/actions/runs/50499385357). Il computer apre con ACES. Il pannello segna 12 punti per Daisy e 0 per il giocatore. Nel sacchetto restano 80 tessere.
- [Partita con Tony](https://github.com/jessicacarter9955/games/actions/runs/50549222570). Il runner inizia una partita nuova e attende un sorteggio favorevole e una parola disponibile. Legge le lettere, trascina le tessere con il mouse e preme Play. TEARS vale 10 punti. Tony risponde con ALATES per 8 punti incrociando la T. Restano 74 tessere e il turno ritorna al giocatore. La registrazione è continua dall’apertura del menu di questa partita.
  
I video consegnati si chiamano `Wordmeister-Gameplay.mp4` (Tony) e `Wordmeister-Daisy.mp4`. Il runner salva fotogrammi JPEG e timestamp del protocollo DevTools. I video preservano i tempi della cattura e mantengono l'ultimo fotogramma per ulteriori 1,2 secondi.

Queste prove documentano l’avvio e i primi turni. Non certificano il completamento della partita, tutti i menu, una versione nativa Defold o un valore SSIM.

## Per riprendere il lavoro

1. Usare [Word games/wordmeister.zip](https://github.com/jessicacarter9955/games/blob/f7ac7767a44c0ad75e7d120ea5089da53a5cadf4/Word%20games/wordmeister.zip). SHA-256 dello ZIP verificato nel censimento del 19 dicembre, `13eb50f90013d41e8fc11cbcdd17924cf3852c3aecb54e872a4fb94cb1b0a2d8`.
2. Servire come radice HTTP la cartella interna `wordmeister.game-files.crazygames.com/wordmeister/6/`. Il documento iniziale è `index.html`. I file principali includono `game.css` e `game.js` (2.408.390 byte). Il [controllo statico](https://github.com/jessicacarter9955/games/actions/runs/50498792336) ha trovato 62 file nella cartella del gioco.
3. Il [workflow](https://github.com/jessicacarter9955/games/blob/qa/archive-census-20261219/.github/workflows/wordmeister-play.yml) gira su GitHub Actions con Chromium. L’autorizzazione riguarda il runner GitHub. Browser Use resta escluso. I file temporanei delle esecuzioni hanno una conservazione di sette giorni.
4. Percorso osservato da un profilo nuovo — Play, scelta del personaggio, Select, scelta tra Tutorial e Play, sorteggio del primo turno, chiusura del sorteggio, tabellone. Chi inizia dipende dal sorteggio.
5. Il server ha segnalato una richiesta mancante per `media/font/Asap-Regular.ttf`. Il gioco è arrivato al punteggio senza quel file. La resa tipografica può differire. Il test non ha richiesto ulteriori download dalla CDN del gioco.

## Catalogo e copie già esistenti

Nel [catalogo verificato](https://github.com/jessicacarter9955/games/tree/f7ac7767a44c0ad75e7d120ea5089da53a5cadf4) risultano 69 archivi ZIP con hash Git distinti e 69 manifest corrispondenti sotto `extracted/`. Ogni coppia ZIP e manifest vale una sola voce d’archivio. I dati non confermano 130 giochi distinti.

| Posizione | ZIP |
|---|---:|
| Radice | 24 |
| Word games | 10 |
| cards | 11 |
| io games | 13 |
| trivia | 11 |
| **Totale** | **69** |

Gli audit [dei primi 24](https://github.com/jessicacarter9955/games/blob/main/RESKIN_AUDIT.md) e [dei 45 successivi](https://github.com/jessicacarter9955/games/blob/main/RESKIN_AUDIT_NEW45.md) documentano copie aggiuntive sul PC Windows, sotto `Downloads/_chatgpt_games_full_mirrors` e `Downloads/_chatgpt_new45_cdn_mirrors`. La loro disponibilità attuale non è verificata.

- Block Puzzle Master e Drop & Merge. Gli audit storici riportano rispettivamente circa 57 e 55,5 MB recuperati su PC. Il [controllo degli ZIP GitHub](https://github.com/jessicacarter9955/games/actions/runs/50496931020) non ha trovato i file Unity .wasm e .data in questi due archivi.
- Word Wipe, Word Search e Blocks And That’s It. Il repository degli audit elenca [tre pacchetti di riferimento](https://github.com/jessicacarter9955/2night-replica-audits/releases/tag/reference-builds-20261130-v1). La verifica separata del loro contenuto è rimasta incompleta.


## Verifica parallela dei dieci originali

[Controllo dei dieci ZIP](https://github.com/jessicacarter9955/games/actions/runs/50549802188) e [verifica delle nove pagine ufficiali](https://github.com/jessicacarter9955/games/actions/runs/50549906504). Il primo controllo ha avuto errori nel registro HTTP. Nella verifica successiva il registro è stato corretto. Per Wordmeister valgono le due prove locali documentate sopra. Le altre nove pagine sono state eseguite su CrazyGames con Chromium nei runner GitHub, quindi non dimostrano che gli ZIP funzionino offline.

| Gioco e link ufficiale | ZIP nel catalogo | Evidenza |
|---|---|---|
| [Wordmeister](https://www.crazygames.com/game/wordmeister) | `Word games/wordmeister.zip` | Partita con punteggio da ZIP |
| [Mahjongg Solitaire](https://www.crazygames.com/game/mahjongg-solitaire) | `mahjongg.zip` | Menu Play |
| [Word Search](https://www.crazygames.com/game/word-search-lyg) | `Word games/wordsearchlyg.zip` | Griglia con timer |
| [Blocks And That’s It](https://www.crazygames.com/game/block-tour-kfz) | `blocks-and-that'it.zip` | Griglia con pezzi |
| [Words of Wonders](https://www.crazygames.com/game/words-of-wonders) | `Word games/wordofwonders.zip` | Selezione lingua |
| [Hearts Classic](https://www.crazygames.com/game/hearts-classic) | `cards/hearts-classic.zip` | Menu Play online. Errore locale data is not defined |
| [Word Wipe](https://www.crazygames.com/game/word-wipe) | `Word games/word-wipe.zip` | Menu Play |
| [Spider Solitaire](https://www.crazygames.com/game/spider-solitaire-fuw) | `cards/spider solitaire.zip` | Istruzioni |
| [Hangman](https://www.crazygames.com/game/hangman-cfc) | `Word games/hangman.zip` | Tutorial |
| [Spades](https://www.crazygames.com/game/spades) | `cards/spades.zip` | Menu Play |


