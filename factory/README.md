# Game Factory · 69 archivi

[Inventario Excel](../factory-results/Inventario-69.xlsx) · [Sintesi](../factory-results/brief.json) · [Modifiche](../factory-results/changes.json) · [Evidenza Wordmeister](wordmeister-evidence.json)

Il Director condivide una sola copia degli input tra sei processi avviati con una barriera sullo stesso runner. La pubblicazione è separata dai test. Gli ZIP vengono letti a partire dal [commit di origine](https://github.com/jessicacarter9955/games/tree/f7ac7767a44c0ad75e7d120ea5089da53a5cadf4). Gli output contengono metadati, piani ed esiti. Nessun APK viene eseguito.

| Processo | Compito | Limite principale |
|---|---|---|
| W1 | Fattibilità tecnica, meccanica, indizi 3D | I nomi e i modelli rilevati servono a selezionare le verifiche |
| W2 | Distinzione tra HTML del gioco, portale e player Unity | La presenza di un HTML non certifica l'avvio |
| W3 | CRC, percorsi, conflitti, riferimenti HTML diretti | Le richieste dinamiche possono sfuggire |
| W4 | Browser isolato, risorse dalla sottocartella del gioco, clic e riapertura | Una variazione di pixel può essere una semplice animazione |
| W5 | Rilevamento APK/AAB, verifica strutturale e firma se disponibile | L'identità Android richiede un riscontro indipendente |
| W6 | Idee originali e piano Godot, rischi, test da realizzare | Nessun porting o riuso di asset |

## Come riprendere

- Branch dedicato `factory/zip69-v1`. I push in `factory/` avviano Factory 69. Per richiedere un ciclo incrementare `revision` in [request.json](request.json) e lasciare `refresh` vuoto. Se serve ripetere una prova specificare ad esempio `["w4"]`, poi svuotare il campo. Il workflow non richiede modifiche a main.
- Il Director scarica solo gli archivi richiesti e verifica SHA-256 e dimensione prima delle prove. Aggiornare la revisione fissata, il manifest e i collegamenti di origine insieme per utilizzare nuove versioni. Non sostituire i file originali.
- La cache in [state.json](../factory-results/state.json) è legata a manifest, revisione, versioni dei moduli e dipendenze del worker. Un cambiamento al Director invalida tutte le corsie. Gli errori di esecuzione restano isolati e vengono riprovati. I checkpoint in corso sono temporanei. Lo stato persiste dopo la pubblicazione. Un'interruzione anticipata conserva l'ultimo ciclo completato.
- [metrics.json](../factory-results/metrics.json) rileva i tempi interni fino all'aggregazione. La seconda esecuzione di controllo usa una cartella sorgente vuota e richiede parità dei record, zero download e zero variazioni. I tempi non includono installazione, coda GitHub, generazione Excel o push.
- [packed.json](../factory-results/packed.json) conserva tutti i record con internamento dei valori ripetuti. Il test di ricostruzione precede la pubblicazione. Usare prima [brief.json](../factory-results/brief.json), poi solo i record cambiati e gli errori. [costs.json](../factory-results/costs.json) confronta le serializzazioni con o200k_base quando disponibile. Il riepilogo è selettivo, il registro compresso è reversibile. Nessuna stima del consumo totale di una chat.

## Qualità e prove

I livelli L0–L10 sono cumulativi e richiedono in [proofs.json](proofs.json) hash del pacchetto, osservazione, revisore e indirizzo GitHub. L'identità L1 riguarda esclusivamente la versione web. L0 indica che le evidenze confermate non bastano per il primo passaggio, anche se il browser ha mostrato una pagina. Per L6 è necessaria una mossa vera senza rete. L7 richiede ripristino dello stato dopo chiusura. Una schermata di menu dopo una ricarica non è un salvataggio.

Per verificare Wordmeister in Chrome con Playwright e Pillow installati eseguire `python factory/wordmeister_qa.py "/percorso/Word games/wordmeister.zip"`. La prova cambia in funzione delle lettere e del primo turno. Sono registrati soltanto dati numerici e hash dei fotogrammi. La logica di gioco non viene modificata.

Le note in [observations.json](observations.json) sono associate allo SHA-256. Il campo facoltativo market richiede un'identità confermata, almeno evidenza media e le fonti economiche e di abbinamento. I nove voti ordinati sono segnale, durata, monetizzazione, differenziazione, regole, livelli, grafica, offline e riuso. Lo score usa 6C + 4F. In assenza di fonti i ricavi restano n.d. L'indice tecnico di W1 parte da 100 e sottrae 30 per contenuti, 20 per simulazione e 35 per rete. Non stima la redditività.

## Ripetibilità del lotto iniziale

[Esecuzione su GitHub Actions](https://github.com/jessicacarter9955/games/actions/runs/50653796473) · [Tempi misurati](https://github.com/jessicacarter9955/games/blob/cf0e57b7e9c2129a138c1d81846d1d0b0bf8501b/factory-results/metrics.json) · [Misura token](https://github.com/jessicacarter9955/games/blob/cf0e57b7e9c2129a138c1d81846d1d0b0bf8501b/factory-results/costs.json)

Nel lotto iniziale i sei worker hanno completato 414 controlli. La prova successiva verifica che la cache sopravviva al cambio del runner. L'archivio con ID 42 viene isolato per un nome di 9.007 caratteri. Gli indizi tecnici relativi al browser riguardano il solo HTML individuato e le risorse della sua cartella.
