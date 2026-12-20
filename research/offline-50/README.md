# Verifica dei 50 collegamenti · 20 dicembre 2026

[Excel operativo](Verifica-50.xlsx) · [Dati del primo test completo](runner.json) · [Ripetizioni](follow.json)

Le 50 voci si riferiscono a 47 URL. Alcune pagine presentano varianti o prodotti di altri editori. Il foglio Accesso ai 100 mantiene i collegamenti di partenza. Le verifiche successive sono nei primi tre fogli. Il registro commerciale resta separato.

## Prove

- [Chrome su 47 URL](https://github.com/jessicacarter9955/games/actions/runs/50643791061) con cinque sessioni parallele, stato HTTP, canvas, tentativo di riapertura a rete disattivata.
- [Secondo passaggio su 12 casi](https://github.com/jessicacarter9955/games/actions/runs/50644171786) con immagini di controllo temporanee.
- [Prova di input sui tabelloni](https://github.com/jessicacarter9955/games/actions/runs/50644427652).

## Esito per le 50 voci

41 riaperture senza rete fallite, 7 pagine o menu senza partita dimostrata e 1 blocco HTTP 403 per Chess.com. Per il titolo restante, [Sudoku.com](https://sudoku.com/it), la [prova di ripresa](https://github.com/jessicacarter9955/games/actions/runs/50644703051) ha registrato due input e il fine partita dopo la disconnessione. Va iniziata una partita online prima di disconnettersi. L'esito dipende dalla cache e dai dati salvati del browser. Nessun APK autonomo confermato per i 50 riferimenti.

## Progetto separato · Block Rush

[ZIP web per uso locale](https://github.com/jessicacarter9955/best-block-blast/actions/runs/50643932964/artifacts/17372968988) · [APK di prova](https://github.com/jessicacarter9955/best-block-blast/actions/runs/50643932845/artifacts/17373661247)

I download di Actions richiedono un account GitHub con accesso e scadono. Lo ZIP contiene il gioco originale del progetto best-block-blast. Nessuna equivalenza con Block Blast. La prova in Chromium con richieste esterne bloccate ha raggiunto 63 punti dopo il primo trascinamento. Il bridge di Playgama rimane indisponibile senza rete. La firma v2 della build 0f77244 è valida e la [prova in modalità aereo su API 34](https://github.com/jessicacarter9955/games/actions/runs/50645052986) ha confermato l’installazione. Su API 30 e 34 il collegamento all’emulatore si è interrotto dopo il lancio. La partita è verificata solo sul pacchetto web.

Estrarre lo ZIP e dalla cartella con index.html eseguire `python -m http.server 8080 --bind 127.0.0.1`. Aprire [il server locale](http://127.0.0.1:8080/).

Per ripetere la preparazione, estrarre dall'[artifact di origine](https://github.com/jessicacarter9955/best-block-blast/actions/runs/42370209425/artifacts/13573621430) il file interno e avviare `python reproduce.py block-rush-web-cd58bd5.zip` in una cartella senza un precedente ZIP di destinazione. Lo script controlla l'hash prima di impostare CanvasKit e il font di riserva inclusi nella build.

[Schermata dei 63 punti](block-rush-63.jpg) · [Test Android](https://github.com/jessicacarter9955/games/actions/runs/50645400331)
