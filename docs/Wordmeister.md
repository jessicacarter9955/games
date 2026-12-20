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
| [Wordmeister](https://www.crazygames.com/game/wordmeister) | `Word games/wordmeister.zip` | 0:00 · TEARS 10 punti, risposta ALATES 8. Partita da ZIP. |
| [Mahjongg Solitaire](https://www.crazygames.com/game/mahjongg-solitaire) | `mahjongg.zip` | 0:34 · Due coppie eliminate, da 144 a 140 tessere. Punteggio 1.708. |
| [Word Search](https://www.crazygames.com/game/word-search-lyg) | `Word games/wordsearchlyg.zip` | 1:01 · FISCAL, INDICATOR, DECENT e THINKING evidenziate nella griglia. |
| [Blocks And That’s It](https://www.crazygames.com/game/block-tour-kfz) | `blocks-and-that'it.zip` | 1:16 · Pezzi posizionati e riga eliminata. Punteggio 21. |
| [Words of Wonders](https://www.crazygames.com/game/words-of-wonders) | `Word games/wordofwonders.zip` | 1:35 · CAT e ACT, primo livello completato. Compare Level 2. |
| [Hearts Classic](https://www.crazygames.com/game/hearts-classic) | `cards/hearts-classic.zip` | 1:59 · Scambio di tre carte e prima presa. |
| [Word Wipe](https://www.crazygames.com/game/word-wipe) | `Word games/word-wipe.zip` | 2:22 · Livello 1, parole selezionate e punteggio 292. |
| [Spider Solitaire](https://www.crazygames.com/game/spider-solitaire-fuw) | `cards/spider solitaire.zip` | 3:03 · Distribuzione delle carte, contatore a 1 mossa, punteggio 499. |
| [Hangman](https://www.crazygames.com/game/hangman-cfc) | `Word games/hangman.zip` | 3:17 · Scelta di lettere, Game Over e nuova partita. |
| [Spades](https://www.crazygames.com/game/spades) | `cards/spades.zip` | 3:51 · Dichiarazione e prima presa. |

### Come leggere i risultati

Il criterio per includere un video è una modifica osservabile dello stato di gioco dopo l’input. Menu e caricamento da soli sono esclusi. La verifica riguarda i turni mostrati. Il campione non certifica partite complete, tutte le schermate o la parità con Defold. I filmati sono senza audio, a 30 fps. Le nove registrazioni online mostrano il riquadro di gioco, senza il resto del sito. Per Hearts e Spades è stata accorciata la coda della registrazione dopo la prima presa.

Le esecuzioni GitHub Actions conservano gli artefatti per sette giorni. Usare il commit della singola esecuzione per vedere le istruzioni relative a quella specifica partita. Il workflow cambia fra i test e non sostituisce un controllo visivo. Una conclusione positiva del job attesta soltanto che la procedura tecnica è terminata.

- [Wordmeister locale](https://github.com/jessicacarter9955/games/actions/runs/50549222570)
- [Word Search, Blocks And That’s It e Spider Solitaire](https://github.com/jessicacarter9955/games/actions/runs/50550287561)
- [Word Wipe](https://github.com/jessicacarter9955/games/actions/runs/50550526067)
- [Hearts Classic e Spades](https://github.com/jessicacarter9955/games/actions/runs/50550588987)
- [Mahjongg Solitaire, job riuscito nella matrice con due errori di esportazione](https://github.com/jessicacarter9955/games/actions/runs/50550750347)
- [Hangman e Words of Wonders dopo la correzione dell’esportazione](https://github.com/jessicacarter9955/games/actions/runs/50550921057)

I tempi nella tabella sono gli inizi dei capitoli di `Gameplay-Originali.mp4`, arrotondati al secondo. L’archivio `Giochi-2D.zip` contiene i dieci MP4 separati. Entrambi sono stati consegnati nella conversazione.


## Tier S+, S e A · 20 dicembre 2026

24 giochi su 30 con una sequenza giocata. 17 nuove registrazioni e 7 già verificate (7, 8, 9, 11, 19, 21, 24). I tempi indicano gli inizi dei capitoli di `Gameplay-Tier30.mp4`. Nel pacchetto `Tier30-Video.zip` la cartella Extra tiene separato Block Blaster.

Le fonti sono le edizioni web effettivamente aperte, salvo lo ZIP locale di Wordmeister. La corrispondenza con la versione mobile o con una specifica build del produttore resta da verificare. I filmati mostrano singole azioni, anche nei tutorial. Nessuna verifica di copertura completa o SSIM.

| # | Gioco | Fonte provata | Inizio | Evidenza o blocco | Actions |
|---:|---|---|---|---|---|
| 1 | Block Blast | [Miniplay](https://www.miniplay.com/game/block-blast) | 0:00 | Eliminazioni nel tutorial fino a 550 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552995909) |
| 2 | Blockudoku | [Miniplay](https://www.miniplay.com/game/blockudoku) | 0:50 | Riga completata e passaggio alla colonna. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552698738) |
| 3 | Suika Game | [Miniplay](https://www.miniplay.com/game/suika-game) | 1:05 | Caduta e fusione di frutti fino a 15 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552995909) |
| 4 | Collect Em All | [CrazyGames](https://www.crazygames.com/game/collect-em-all) · [link iniziale](https://www.miniplay.com/game/collect-em-all) | 1:41 | Cinque catene, da 20 a 15 mosse. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50553056391) |
| 5 | Flow Free | [Miniplay](https://www.miniplay.com/game/flow-free) | 2:18 | Cinque coppie collegate. Livello 1 completato. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50554806541) |
| 6 | Ball Blast | [CrazyGames](https://www.crazygames.com/game/ball-blast) · [link iniziale](https://www.miniplay.com/game/ball-blast) | 3:28 | Spari e primo punto. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50553056391) |
| 7 | Mahjongg Solitaire | [CrazyGames](https://www.crazygames.com/game/mahjongg-solitaire) | 3:38 | Da 144 a 140 tessere. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50550750347) |
| 8 | Blocks And That’s It | [CrazyGames](https://www.crazygames.com/game/block-tour-kfz) | 4:05 | Riga eliminata, 21 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50550287561) |
| 9 | Words of Wonders | [CrazyGames](https://www.crazygames.com/game/words-of-wonders) | 4:23 | CAT e ACT, livello completato. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50550921057) |
| 10 | Snake VS Block | [CrazyGames](https://www.crazygames.com/game/snake-vs-block) · [link iniziale](https://www.miniplay.com/game/snake-vs-block) | 4:47 | Collisioni e 8 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552626677) |
| 11 | Word Search | [CrazyGames](https://www.crazygames.com/game/word-search-lyg) | 5:04 | Quattro parole trovate. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50550287561) |
| 12 | Happy Glass | [Miniplay](https://www.miniplay.com/game/happy-glass) | 5:19 | Linea, acqua nel bicchiere e nuovo tentativo. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552453365) |
| 13 | Wordle | [NYT](https://www.nytimes.com/games/wordle/index.html) · [link iniziale](https://www.miniplay.com/game/wordle) | 5:52 | FLAME, RIGHT e BOOKS con valutazione delle lettere. Riquadro Miniplay non funzionante. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50553678802) |
| 14 | Block Puzzle Master | [CrazyGames](https://www.crazygames.com/game/block-puzzle-master) | Extra | Il link dello ZIP apre Block Blaster. Video extra con 33 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552626677) |
| 15 | Tomb of the Mask | [Miniplay](https://www.miniplay.com/game/tomb-of-the-mask) | Escluso | Riquadro nero anche dopo la prova estesa. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50553481513) |
| 16 | Royal Match | [Miniplay](https://www.miniplay.com/game/royal-match) | Escluso | Livello 1. Il contatore resta a 30 dopo i tentativi di scambio. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50555106199) |
| 17 | Vampire Survivors | [Miniplay](https://www.miniplay.com/game/vampire-survivors) | 6:08 | Scelta del personaggio, movimento e danni ai nemici. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552698738) |
| 18 | Geometry Dash | [Miniplay](https://www.miniplay.com/game/geometry-dash) | Escluso | Si apre Geometry Jump. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552453365) |
| 19 | Spider Solitaire | [CrazyGames](https://www.crazygames.com/game/spider-solitaire-fuw) | 6:37 | Prima mossa, 499 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50550287561) |
| 20 | Drop & Merge | [CrazyGames](https://www.crazygames.com/game/drop-merge-the-numbers) | 6:52 | Fusioni fino a 56 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552207378) |
| 21 | Wordmeister | ZIP locale | 7:14 | TEARS 10 punti, risposta ALATES 8. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50549222570) |
| 22 | Paper.io 2 | [CrazyGames](https://www.crazygames.com/game/paper-io-2) | 7:49 | Movimento e variazione dell’area nel tutorial. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552626677) |
| 23 | Mr Bullet | [Miniplay](https://www.miniplay.com/game/mr-bullet) | Escluso | Si apre Bullet Time. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552453365) |
| 24 | Word Wipe | [CrazyGames](https://www.crazygames.com/game/word-wipe) | 8:10 | Parole selezionate, 292 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50550526067) |
| 25 | AdVenture Capitalist | [Miniplay](https://www.miniplay.com/game/adventure-capitalist) | 8:51 | Vendite di limonate e saldo di 8 dollari. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552698738) |
| 26 | State.io | [Miniplay](https://www.miniplay.com/game/state-io) | Escluso | [Campo di gioco raggiunto](https://github.com/jessicacarter9955/games/actions/runs/50553782933), senza conquista verificata. Ultima prova ferma su un annuncio. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50555106199) |
| 27 | Balatro | [Miniplay](https://www.miniplay.com/game/balatro) | 9:15 | Buio piccolo, carte selezionate e mano da 60 punti. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50553944934) |
| 28 | Ludo King | [CrazyGames](https://www.crazygames.com/game/ludo-king) · [link iniziale](https://www.miniplay.com/game/ludo-king) | 10:10 | Partita contro il computer e primo lancio del dado. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552810910) |
| 29 | Brain Test | [Miniplay](https://www.miniplay.com/game/brain-test) | 10:36 | Risposta al quesito dell’autobus e spiegazione. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50553217176) |
| 30 | Magic Tiles 3 | [Miniplay](https://www.miniplay.com/game/magic-tiles-3) | 10:50 | Dance Monkey, avvio e interruzione per errore. | [Run](https://github.com/jessicacarter9955/games/actions/runs/50552698738) |

### Esecuzione e controlli

- Chrome su GitHub Actions Ubuntu, fino a 16 job in parallelo. Ogni Run identifica il commit con lo script usato per il test. Il workflow sul ramo cambia tra le prove. Gli artefatti dei nuovi job sono configurati per sette giorni.
- [Primo controllo dei link](https://github.com/jessicacarter9955/games/actions/runs/50551844423) e [controllo delle pagine alternative](https://github.com/jessicacarter9955/games/actions/runs/50553331932). Il completamento del job da solo non certifica una partita.
- H.264 senza audio a 30 fps. Il montaggio a 960 × 540 conserva le proporzioni. Sono stati tagliati tempi morti e ritagliati alcuni banner. I rallentamenti del runner possono restare visibili.
- Controlli finali di decodifica, integrità dello ZIP e corrispondenza tra capitoli e file.

## Confronti Defold su 24 titoli · 20 dicembre 2026

[GitHub Actions, matrice da 24 job](https://github.com/jessicacarter9955/games/actions/runs/50557368327) ha verificato la decodifica delle 24 registrazioni. Wordmeister viene ricostruito dai JPEG con i tempi di cattura. Il workflow segnala i video Defold assenti nel checkout pubblico. Il risultato verde copre la lettura delle sorgenti. I confronti sotto sono stati eseguiti separatamente nel cloud su build Linux strumentate con Defold 1.14.2. I sorgenti privati rimangono fuori dal repository pubblico.

| Titolo | Secondi | Coppie di frame | SSIM minimo | Medio | Massimo | Sopra 0,95 |
|---|---:|---:|---:|---:|---:|---:|
| Word Search | 11 | 330 | 0,1527 | 0,1722 | 0,1877 | 0 |
| Spider Solitaire | 6 | 180 | 0,2380 | 0,2697 | 0,2918 | 0 |

- Word Search. Quattro conferme di parole sulla griglia media. Fotogrammi originali 61, 139, 209, 281 e Defold 62, 139, 209, 281. Griglie e dizionari diversi. Il timer iniziale della build di test è stato impostato a 24 secondi per la cattura. Le risorse vettoriali sono state rigenerate con librsvg e DejaVu.
- Spider Solitaire. Prima distribuzione dal mazzo. Il contatore passa da 0 a 1 al fotogramma 235 del video originale e 93 della cattura Defold. Il confronto parte da 142 e 0 rispettivamente. Le carte differiscono e la distribuzione Defold è istantanea.
- Il confronto segue eventi equivalenti, senza identità di partita o garanzia di sincronizzazione a tempo reale. SSIM RGB con finestra uniforme 7 × 7 e covarianza campionaria, a 30 fps. Il fotogramma Defold è ridimensionato con Lanczos su tutto il riferimento 660 × 326, quindi la differenza di proporzioni incide sulla misura. Il video affiancato preserva le proporzioni. Grafiche e bordi del montaggio sono esclusi.
- Copertura effettiva 2/24 con confronto, 0/24 sopra soglia. Mancano catture Defold abbinabili per gli altri 22 titoli. I risultati statici delle versioni offline non costituiscono verifiche di gameplay.

### Titoli senza coppia verificata

Block Blast · Blockudoku · Suika Game · Collect Em All · Flow Free · Ball Blast · Mahjongg Solitaire · Blocks And That’s It · Words of Wonders · Snake VS Block · Happy Glass · Wordle · Vampire Survivors · Drop & Merge · Wordmeister · Paper.io 2 · Word Wipe · AdVenture Capitalist · Balatro · Ludo King · Brain Test · Magic Tiles 3

### File consegnati nella conversazione

- `Confronti-Defold-24.pdf` con otto istanti di gameplay e l’appendice storica offline separata.
- `Word-Search.mp4` e `Spider.mp4` con originale a sinistra e Defold a destra.
- `Misure-Defold-24.zip` con tracce separate, hash, dati per fotogramma e procedura di verifica.

## 20 dicembre 2026 • Porting Defold nativo e misure PNG

Il bilancio aggiornato è di tre giochi confrontabili su 24. Wordmeister aggiunge una build alle due già confrontate. Restano 21 giochi senza build abbinata. Nessun titolo è verificato su tutti i flussi.

- [Progetto Lua](../defold/wordmeister) e [compilazione parallela Linux e WebAssembly](https://github.com/jessicacarter9955/games/actions/runs/50613159841). Entrambi i job sono passati. Il test Linux verifica i punteggi e il numero di catture. Il job WebAssembly verifica i file di output. La misura SSIM è stata eseguita separatamente nel cloud su Linux con Defold 1.14.2.
- [Originale PNG con estrazioni controllate](https://github.com/jessicacarter9955/games/actions/runs/50612802493). La procedura modifica in una copia temporanea le estrazioni, il sorteggio e l'avversario. Lo ZIP rimane intatto. Chromium gioca TEARS da 10 punti. L'originale risponde con ALAE da 5. Rimangono 76 tessere.
- Il secondo scenario Defold ripete gli input, con risposta CPU prefissata e controllo delle parole e del punteggio. Il gioco libero ha una ricerca delle mosse indipendente e non validata per equivalenza. Tutorial parziale e audio non implementato. Pausa, istruzioni e scambio hanno catture aggiuntive solo Defold.

| Sorgente | Fotogrammi | Minimo | Media | Oltre 0,95 |
|---|---:|---:|---:|---:|
| Wordmeister PNG, TEARS e ALAE | 998 | 0,9580 | 0,9764 | 998 |
| Wordmeister video storico, TEARS e ALATES | 1.034 | 0,9129 | 0,9262 | 149 |
| Word Search, test precedente | 330 | 0,1527 | 0,1722 | 0 |
| Spider Solitaire, test precedente | 180 | 0,2380 | 0,2697 | 0 |

Il test PNG usa 196 stati indicizzati per evento con i tempi della cattura originale a 30 fps. Ogni stato permane fino al successivo. La media senza pesatura temporale è 0,9758. I due calcoli indipendenti concordano su 196 coppie. SSIM RGB 7 × 7 su 960 × 540 prima del montaggio. Il confronto non dimostra equivalenza della temporizzazione libera o di una partita completa. La prova storica usa un'altra partita e una sorgente compressa.

### Materiale mancante

[Inventario dei nove archivi candidati](https://github.com/jessicacarter9955/games/actions/runs/50557768637). Wordmeister è stato preparato dallo ZIP. Words of Wonders contiene game.js ma mancano risorse come WordWheel.png e LetterCircle.png. Blocks And That’s It contiene solo parte del progetto Cocos. Drop & Merge e Spider sono privi dei componenti Unity completi. Word Wipe, Word Search, Paper.io 2 e Mahjongg non offrono la build originale completa nei percorsi esaminati. Gli altri 15 titoli del campione non hanno uno ZIP sorgente abbinato nell'inventario.

Consegne aggiornate nella conversazione — Wordmeister-PNG-Defold.mp4, Wordmeister-Defold.mp4, Confronti-Defold-aggiornati.pdf, Wordmeister-Defold.zip e Misure-Wordmeister.zip.

## 20 dicembre 2026 • Gioco libero, otto passi di tutorial e 44 confronti

[Commit del porting](https://github.com/jessicacarter9955/games/commit/2fc1e15f805acee4a9c7c0b12f3cfa97c7b453e5) · [Due job su GitHub Actions](https://github.com/jessicacarter9955/games/actions/runs/50614311908)

La versione 2 aggiunge il gioco libero fino al risultato e al riavvio, ricerca per prefissi, uso dei jolly, bonus di 50 punti per otto tessere, scambio, fine per quattro passaggi consecutivi e conteggio dei residui. La ricerca del computer è limitata e differisce dall'algoritmo originale. Cinque effetti sonori integrati. Audio non verificato sul display virtuale. WebAssembly compilato e verificato strutturalmente. Esecuzione della partita su Linux.

- Avvio normale senza argomenti per il controllo manuale. Con `--config=qa.scenario=5` un giocatore automatico sceglie in base alla mano e invia trascinamenti. Nessuna sequenza di mosse prefissata in questo scenario. In locale due giochi completi con riavvio, 411–470 e 491–414. Il runner GitHub ha registrato 353–370. Altre otto simulazioni del solo regolamento con verifica delle 100 tessere.
- [Prima acquisizione dei menu](https://github.com/jessicacarter9955/games/actions/runs/50613790316) e [seconda con jolly e fine partita controllata](https://github.com/jessicacarter9955/games/actions/runs/50613918353). 44 coppie PNG verificate su 44, media 0,972662 e minimo 0,950968. Il campione comprende gli otto personaggi, gli otto passi delle istruzioni, il sorteggio, il sacchetto, la pausa, lo scambio, la scelta del jolly, i risultati e ritorni a viste precedenti. Il test di fine partita parte da tre passaggi già contabilizzati su entrambi i lati.
- Replay a eventi con TEARS e ALAE. 196 stati e 998 fotogrammi sopra soglia. Minimo 0,958049 e media temporale 0,976993. Il calcolo separato nel cloud confronta PNG RGB a 960 × 540 prima della codifica, su finestre 7 × 7. Le partite libere non dispongono di una traccia originale abbinata e non hanno SSIM. Restano da verificare varianti di errore, esiti, tempi di animazione, aperture e tutte le possibili partite.

### Recupero altri giochi

[Controllo dipendenze](https://github.com/jessicacarter9955/games/actions/runs/50613830887) e [controllo degli ingressi e pacchetti Cocos](https://github.com/jessicacarter9955/games/actions/runs/50614371381). Tutti i 175 tentativi su otto giochi hanno restituito HTTP 403. Nessun recupero di file. Un URL candidato può riferirsi anche a una risorsa inesistente. Sono stati consultati anche altri cataloghi e progetti GitHub, senza identificare ulteriori pacchetti completi corrispondenti. Prossimo input utile, un archivio completo o un percorso di distribuzione accessibile fornito dal titolare.

Consegne della versione 2 — Wordmeister-Libero.mp4, Wordmeister-Confronto-v2.mp4, Wordmeister-Schermate.pdf, Wordmeister-Defold-v2.zip e Wordmeister-Verifica.zip.

## 20 dicembre • Nuova verifica CDN con Chromium

[Otto sessioni di caricamento](https://github.com/jessicacarter9955/games/actions/runs/50618002973) hanno letto e calcolato gli hash di 350 percorsi aggiuntivi rispetto agli ZIP, 55.214.461 byte decodificati. Solo nove URL completi erano presenti letteralmente nei testi controllati. I 175 tentativi diretti con errore 403 non rappresentano il caricamento normale. Conteggi per percorso e gioco, esclusi i trasferimenti parziali. I report contengono metadati, non file di gioco.

| Gioco | Percorsi aggiuntivi |
|---|---:|
| Blocks And That's It |108|
| Words of Wonders |97|
| Word Wipe |53|
| Word Search |46|
| Paper.io 2 |34|
| Spider Solitaire |8|
| Mahjongg Solitaire |3|
| Drop & Merge |1|

Conservazione dei pacchetti e prova offline ancora aperte. I job privati non hanno eseguito alcuno step. Nessun pacchetto pubblicato.
