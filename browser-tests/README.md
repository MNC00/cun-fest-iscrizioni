# Test browser dei percorsi pubblici e operatori

Questi test usano Playwright su un server locale di prova. Coprono iscrizioni
singole e familiari, eventi, solo pranzo, estensione di un nucleo, validazioni
del modulo e annullamenti. Nell'area operatori verificano accesso, ricerca,
filtri e consultazione di pagamenti e report pasti con dati fittizi.
Le pagine riservate sono verificate anche senza accesso e con dati errati;
il report dei pasti viene controllato separatamente per evento.
Non verificano tutte le combinazioni, la sicurezza, il database di produzione
o la consegna effettiva delle email.

## Prima di eseguire

- Il server `server_isolato.py` usa SQLite in memoria e soli dati inventati,
  disabilita `.env`, svuota le variabili ereditate e simula l'invio email.
  Non usa il sito remoto né le sue credenziali.
- Solo il server di prova espone un percorso locale per rileggere il nome e
  la scelta della cena dei partecipanti fittizi, così i test controllano anche
  i dati salvati in memoria. Questo percorso non fa parte dell'app normale.
- Il server blocca le connessioni non locali e i processi esterni tramite
  le normali API Python; i test bloccano le richieste browser fuori
  dall'origine locale. Queste misure non sono una sandbox di sistema e non
  impediscono ogni possibile accesso da codice nativo.
- Il foglio Bootstrap esterno è sostituito soltanto da una regola locale
  minima per nascondere gli elementi: i test non verificano l'aspetto reale
  del sito né il funzionamento del servizio esterno.
- Non usare dati, link o ricevute reali. Gli indirizzi `example.org` sono
  fittizi e non devono ricevere email reali.

La variabile `CUN_TEST_ISOLATO` è una conferma operativa, non verifica
tecnicamente l'isolamento del database o dei servizi backend.

## Esecuzione

Avviare il server in un terminale PowerShell:

```powershell
.\.venv\Scripts\python.exe -I -B .\browser-tests\server_isolato.py
```

In un secondo terminale, sostituire `<porta>` con il numero `PORTA_TEST`
stampato dal server:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path (Get-Location) 'browser-tests\.browser-cache'
$env:CUN_TEST_URL = 'http://127.0.0.1:<porta>'
$env:CUN_TEST_ISOLATO = 'confermato'
$env:CUN_TEST_ANNULLAMENTO_TOKEN = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
npm test --prefix .\browser-tests
```

Il token sopra identifica solo una persona fittizia creata dal server locale.
Senza token il test di annullamento singolo viene segnalato come saltato; non
equivale a una verifica riuscita. Gli altri casi di annullamento usano nuclei
fittizi predisposti dal server. Arrestare e riavviare il server prima di ogni
esecuzione completa, perché gli annullamenti cambiano i dati in memoria.
Al termine arrestare il server con Ctrl+C: i dati non vengono conservati.
La configurazione accetta solo 127.0.0.1.

I retry, gli screenshot, i video e le tracce Playwright sono disabilitati.
Gli errori possono comunque contenere informazioni dell'ambiente: rivedere
il risultato prima di condividerlo, senza divulgare token o dati personali.

Per controllare soltanto i tipi senza avviare app o test:

```powershell
npm run build --prefix .\browser-tests
```

## Test Python isolati: prezzi, pasti e pagamenti

Per eseguire solo le prove dedicate a questi casi:

```powershell
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_pasti_pagamenti_recupero.py'
```

Il runner elimina le variabili ereditate, disabilita `.env`, imposta SQLite
e blocca rete e processi esterni tramite le API Python. Le nuove fixture devono
contenere solo dati inventati; il database temporaneo di recupero deve essere
creato dalla prova stessa. Non usare dati, backup o ricevute reali. Queste
protezioni non sono una sandbox di sistema e non verificano il sito online,
le sue allerte o il ripristino dai suoi backup.

Le prove sui prezzi confrontano importi attesi per solo pranzo, soggiorno con
più eventi, tariffe per fascia e tariffa base, limite di età per lo sconto,
tetto di spesa e tariffa mancante. I valori sono fittizi.
Il report pasti è controllato per iscrizioni attive, da calcolare, annullate
e senza date, per i pasti agli estremi del soggiorno, il filtro per evento
e i giorni con conteggio zero.
Per i pagamenti iniziali si controllano importo e stato salvati quando il
prezzo è ignoto, pari a zero o positivo.
Una prova richiama la registrazione operatore con una sessione fittizia e
controlla importo, stato e conservazione del pagamento; controlla anche
accesso anonimo e identificativo inesistente. Non usa ricevute.
Per gli errori simulati si verifica che un'interruzione prima del salvataggio
non lasci dati parziali, che una tariffa mancante lasci l'iscrizione da
calcolare e compaia nel registro, e che un'email simulata fallita lasci
l'iscrizione salvata e produca un avviso e un'operazione incerta.
Una prova interrompe il salvataggio di un pagamento fittizio, chiude la
connessione e riapre il database temporaneo: verifica che il pagamento
precedente sia integro e non compaiano modifiche parziali. Non è una prova
di ripristino da backup né di recupero del database online.

Una precedente esecuzione isolata: 13 prove Python riuscite; controllo dei tipi
riuscito; 35 prove browser riuscite. Le prove non dimostrano l'invio reale
delle email, un sistema automatico di allerta o il recupero del sito pubblico.

## Verifiche della gestione stanze

Il runner Python usa SQLite in memoria, disabilita `.env` e blocca rete e
processi tramite le API Python. Con dati inventati e servizi simulati:

```powershell
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_gestione_stanze_*.py'
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_edizioni_iscrizioni.py'
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_signup_flow.py'
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_pasti_pagamenti_recupero.py'
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_eliminazione_edizioni.py'
```

Risultati rispettivamente: 28, 11, 11, 14 e 19 prove riuscite. Nel primo
comando la prova PostgreSQL è saltata perché viene eseguita separatamente.
Gli errori email e Storage mostrati durante alcune prove sono simulati.

Con il server isolato e le variabili indicate sopra:

```powershell
npm run build --prefix .\browser-tests
npm test --prefix .\browser-tests -- 'gestione_stanze.spec.ts|annullamento.spec.ts|modifica_iscrizione.spec.ts|iscrizione.spec.ts'
```

Controllo dei tipi e 30 prove browser riusciti. La stampa è verificata come
apertura della vista e invocazione simulata del comando: non è stata usata una
stampante. I test su SQLite non dimostrano il comportamento concorrente di
PostgreSQL.

La prova concorrente separata è stata eseguita su un container PostgreSQL 16
temporaneo, vuoto e accessibile su `127.0.0.1`, con credenziali e dati
inventati. Il runner disabilita `.env`, pulisce le variabili ereditate, blocca
le connessioni tramite le API Python e i processi esterni; il driver nativo
PostgreSQL si collega alla porta locale indicata. Non è una sandbox di
sistema: la rete Docker utilizzata può consentire traffico in uscita.

```powershell
.\.venv\Scripts\python.exe -I -B .\tests\esegui_stanze_postgres_isolato.py <porta>
```

Il comando va usato esclusivamente con un database di prova dedicato e vuoto,
configurato con l'utente e il database fittizi previsti nel test; crea tabelle
e dati e non è adatto a database esistenti o di produzione.
È riuscita una prova che esercita le funzioni dell'app con due transazioni:
ultimo posto, indisponibilità sopravvenuta, conferma obsoleta e attivazione
dell'edizione in entrambi gli ordini. Ogni scenario controlla che una
transazione sia effettivamente in attesa di un blocco. I risultati non
garantiscono il comportamento dell'installazione online.

## Disponibilita multiple e bozze delle edizioni

Backend, calcolo e attivazione, sul runner isolato:

```powershell
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_gestione_stanze*.py'
.\.venv\Scripts\python.exe -I -B .\tests\esegui_isolati.py 'test_edizioni_*.py'
```

Le prove concorrenti PostgreSQL restano saltate senza un database temporaneo
dedicato; SQLite non verifica i blocchi concorrenti di PostgreSQL.

Su una nuova istanza del server isolato, con le variabili locali indicate sopra:

```powershell
npm test --prefix .\browser-tests -- disponibilita_bozze configurazione_stanze --grep-invert 'senza fonte'
```

Copre griglia a 390px e tastiera, blocchi residui, copia esplicita di due edifici
su tre inventati, input pendenti conservati, salvataggi atomici, nuova tariffa
con zero senza duplicati, errori simulati di rete, invii sovrapposti, modifiche
durante la richiesta e form senza JavaScript.
Per `viste_stanze` usare un'altra istanza pulita: la configurazione aggiunge
stanze che interferiscono con i selettori preesistenti di quelle prove.

Per il caso senza fonte, avviare separatamente il server con
`--senza-edizione-attiva`, aggiornare `CUN_TEST_URL` alla sua porta e usare:

```powershell
$env:CUN_TEST_SENZA_FONTE = 'confermato'
npm test --prefix .\browser-tests -- disponibilita_bozze --grep 'senza fonte'
Remove-Item Env:\CUN_TEST_SENZA_FONTE
```

Questa opzione cambia soltanto lo stato dell'edizione inventata in SQLite
prima dell'avvio; non chiude edizioni reali. Le prove non verificano il sito
online, Supabase, l'aspetto completo Bootstrap o l'effettiva consegna email.

## Prova di traffico locale

Questa prova è separata dai test browser e non viene attivata da `npm test`.
Non avviare un altro server: il comando prepara e arresta il proprio server
locale, usa dati inventati e un database SQLite temporaneo con connessioni
distinte, poi elimina il database temporaneo. Mantiene i blocchi di rete e
le email simulate descritti sopra.

```powershell
.\.venv\Scripts\python.exe -I -B .\browser-tests\traffico.py --traffico
```

La prova invia prima 50 richieste per ottenere la pagina del modulo, poi 50
iscrizioni individuali diverse. Sono richieste HTTP dirette, non 50 browser:
non caricano immagini o altri file della pagina e non simulano persone che
compilano il modulo. Ogni richiesta ha un limite di 30 secondi e non viene
ripetuta automaticamente. Per ogni fase vengono riportati il picco di
richieste inviate e ancora in attesa di risposta, successi, numero entro
cinque secondi, tempo del 95% e tempo massimo; i tempi partono dopo
l'apertura delle connessioni. La prova controlla anche che le 50 iscrizioni
e i relativi identificativi siano distinti e presenti nel database temporaneo.

Nell'esecuzione locale effettuata: aperture 50/50, tutte entro 0,300 secondi;
invii 50/50, tutti entro 2,195 secondi (95% entro 1,973 secondi); picco 50
richieste in entrambe le fasi e 50 iscrizioni distinte salvate. Nessun errore
registrato. Sono risultati di questa singola prova su questo computer: SQLite,
rete, email simulate e carico limitato non rappresentano il sito pubblico,
il suo database o il traffico prolungato.

Strumenti: Playwright Test 1.66.0, TypeScript 7.0.2 e tipi Node.js 24.19.5.
