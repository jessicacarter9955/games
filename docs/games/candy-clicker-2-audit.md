# Candy Clicker 2 — audit and evidence queue
Original Unity vs Candy · Defold 01 (prototype, not certified). Next candidate: candy-defold-02, not yet created. Existing Unity variants untouched.
Current evidence: user screenshot of gameplay and tooltip, reported idle and click animation; prior comparison shows mismatched candy art/glow, typography, header/button proportions, shop layout and starting scroll. Settings/Stats/Skins/Bonus are not verified replicas: target placeholders cannot stand in for source.
**5 known primary destinations (gameplay + four menu buttons), 12 additional candidate evidence tasks = 17 rows total.** Count is provisional, not a complete verified screen count; S09/S12/S14/S16 may reveal multiple screens or no extra screen. The evidence rows are not one screenshot each necessarily. Do not call the old estimate of 24 assets exhaustive.
## Evidence queue
| ID | Kind | Name | User navigation | Screenshot | Motion | Priority | Evidence status |
|---|---|---|---|---|---|---|---|
| S01 | Schermata | Gameplay iniziale | Originale → avvia; non cliccare; puntatore fuori dal gioco. | Intero canvas, valuta, CPS, shop dall'inizio, pulsanti, sfondo. | Idle candy e glow: osservare almeno 5 s. | Priorità 1 | Riferimento già parziale |
| S02 | Stato | Hover Auto click | Passa sulla prima riga dello shop. | Tooltip completo, testo, prezzo e posizione rispetto alla riga. | Entrata, permanenza e uscita del tooltip. | Priorità 1 | Riferimento già parziale |
| S03 | Stato | Click caramella | Clicca una volta al centro; ripeti a distanza di 1 s. | Frame prima e subito dopo; numeri e particelle se presenti. | Rotazione, squash, bounce, effetti, suono e durata. | Priorità 1 | Da verificare |
| S04 | Stato | Auto click disponibile | Accumula abbastanza caramelle per il primo upgrade senza acquistarlo. | Riga disponibile, prezzo, mano, stato del cursore. | Transizione bloccato/disponibile, eventuale evidenziazione. | Priorità 1 | Da verificare |
| S05 | Stato | Acquisto Auto click | Compra il primo upgrade; osserva dopo l'acquisto. | Prezzo, quantità, CPS, eventuali effetti di acquisto. | Feedback acquisto, incremento automatico, progress bar. | Priorità 1 | Da verificare |
| S06 | Stato | Shop a metà | Scorri lo shop fino a circa metà. | Righe complete, icone, scrollbar; anche tooltip se presenti. | Scroll e clipping; inerzia se presente. | Priorità 2 | Da verificare |
| S07 | Stato | Shop in fondo | Scorri fino all'ultima riga. | Tutte le ultime righe; ripeti se alcune non sono visibili. | Fine scroll e stati bloccati. | Priorità 2 | Da verificare |
| S08 | Schermata | Settings | Torna a inizio shop, clicca ingranaggio. | Popup intero, tutti i controlli e sfondo sottostante. | Apertura, chiusura, hover, toggle. | Priorità 1 | Contenuto non censito |
| S09 | Stato | Settings: controlli e sottopopup | Prova ogni controllo non distruttivo; apri eventuale conferma reset senza confermare. | Ogni nuovo pannello e stato toggle; annulla reset. | Transizioni, toggle, cancel, feedback. | Priorità 1 | Solo se presenti |
| S10 | Schermata | Stats | Chiudi Settings, clicca icona statistiche. | Popup intero, sezioni, valori, scroll e controlli. | Apertura/chiusura, aggiornamento numeri. | Priorità 1 | Contenuto non censito |
| S11 | Schermata | Skins | Chiudi Stats, clicca Skins. | Tutti gli slot visibili, lock, prezzi e selezione. | Apertura, cambio pagina, preview animata. | Priorità 1 | Contenuto non censito |
| S12 | Stato | Skins: pagine e selezione | Scorri tutte le pagine disponibili; seleziona una skin già sbloccata se possibile. | Ogni pagina e dettaglio; stato selezionato/locked. | Animazione cambio skin e ritorno al gameplay. | Priorità 2 | Solo se presenti |
| S13 | Schermata | Bonus | Chiudi Skins, clicca Bonus. | Pannello effettivo, eventuale messaggio offline o ad. | Apertura/chiusura, countdown e feedback, se presenti. | Priorità 1 | Contenuto non censito |
| S14 | Stato | Bonus: esiti | Osserva eventuali esiti ottenibili senza spesa o pubblicità obbligatoria; non aggirare limiti. | Disponibile, indisponibile, ricompensa o errore realmente osservati. | Timer, transizioni ed effetti. | Priorità 2 | Solo se accessibili |
| S15 | Stato | Upgrade e unlock successivi | Gioca normalmente; quando appaiono nuove voci catturale e apri i tooltip. | Ogni icona e nome rivelati, prezzo, count, descrizione. | Unlock, acquisto, effetti persistenti. | Priorità 2 | Progressione da censire |
| S16 | Schermata/stato | Altre schermate scoperte | Segnala qualsiasi altro pulsante, overlay o percorso emerso. | Una cattura per ciascuno, con percorso e nome. | Tutte le transizioni e stati. | Priorità 1 | Inventario aperto |
| S17 | QA | Responsive | Confronta normale e Preview 100%; se puoi, cambia dimensione finestra. | Originale e Defold con viewport equivalenti; segnala clipping. | Stabilità layout durante resize. | Priorità 2 | Da verificare |
## Initial asset/prompt candidates (not exhaustive)
| ID | Screen | Asset | Mode | Evidence needed | Prompt / instruction |
|---|---|---|---|---|---|
| V01 | S01 | Caramella centrale | PNG RGBA + codice animazione | Screenshot isolato, orientamento, sagoma, colori, pivot, dimensioni; frame idle/click | Crea un asset singolo di una caramella incartata originale ispirata alla reference autorizzata allegata: centro rosa circolare con strisce diagonali, lembi viola ondulati, proporzioni e orientamento della reference; niente glow, testo o sfondo; PNG RGBA ad alta risoluzione. Non aggiungere decorazioni. |
| V02 | S01/S03 | Glow e particelle | PNG RGBA + FX | Riferimento separato dal corpo; frame di intensità e posizione | Crea solo un effetto radiale luminoso bianco-azzurro per casual game, basato sul riferimento autorizzato: raggi e dissolvenza morbida, centro trasparente dove richiesto, niente caramella, sfondo trasparente. Mantieni la distribuzione dei raggi osservata. |
| V03 | S01 | Icone Settings, Stats, Skins, Bonus | SVG o PNG separati | Una crop per icona; contorni, dimensioni, label esterna | Crea un'unica icona [NOME] per il gioco, usando il crop autorizzato allegato come riferimento di proporzioni e stile; bianco, leggibile, trasparente; niente testo, bordo o decorazioni non presenti. Una risorsa per icona. |
| V04 | S02/S04 | Mano Auto click | PNG RGBA | Sagoma esatta, orientamento, nessun raggio; master esistente | Usa il master già approvato 3d glassmorphism, senza rigenerare: adatta solo orientamento, pivot, area alpha e scala alla mano originale; niente raggi o segni aggiuntivi. Se non è fedele, blocca e segnala. |
| V05 | S01/S06/S07/S15 | Icone upgrade e valuta | PNG/SVG separati | Nome e crop di ogni icona sbloccata; non dedurre le icone dai placeholder | Crea solo [NOME ICONA] secondo la reference autorizzata allegata: stessa funzione, proporzioni e direzione, asset singolo trasparente, niente testo o elementi estranei. Mantieni lo stile indicato. |
| V06 | S08–S14 | Asset esclusivi dei popup e skin | Da decidere dopo audit | Screenshot reali dei popup, stati, ogni skin | Prompt da redigere per ciascun elemento dopo verifica della schermata; non inventare componenti o usare un prompt generico come specifica definitiva. |
| V07 | S01–S17 | Sfondo, pannelli, barre, testo, bordi | Layout e codice; immagini solo se giustificate | Colori campionati, font autorizzato, misure, padding e stati | Nessuna generazione necessaria per testo e geometria semplice; riprodurre attraverso token, layout e font autorizzati. |
## Automation ownership
AI should inspect source first, generate full inventories per screen with instance/unique counts, detect animation and interactions, and produce evidence-backed prompts for each missing authorized asset. User only captures remaining inaccessible states, supplies chosen artwork, approves intentional deviations and manual QA. No destructive reset on original; no purchase/spend required. Use existing Screenshot button for PNG clipboard. Browser-only motion recorder is a planned feature; until implemented provide a few screenshots before/after or describe movement, and mark timing unverified.
## Initial known mismatches
| Area | Observation | Next |
|---|---|---|
| Comparison | Different canvas resolution and aspect ratio | Use same logical viewport/DPR; original-only screenshot is baseline |
| Gameplay candy | Target simplified wrapper geometry and weaker glow | Use independent transparent sprite; separate effect asset; measure idle/click |
| HUD | Target font, sizing and spacing differ | Measure actual original typography and layout |
| Shop | Different row dimensions, unlock display and scroll position; original Auto click/Cursor visible at top | Capture shop from top and align state; implement tooltip and row behavior |
| Settings/Stats/Skins/Bonus | Target implementations are provisional; original content not fully seen | Enumerate each actual control/subpage and reconstruct before parity claim |
| Motion | Idle/click known from user; detailed timing and other motions not measured | Record sequences and measure |
| Assets | Previous hand variants lacked desired visual fidelity | Keep existing master and variants; verify new high-resolution sprite in context |
