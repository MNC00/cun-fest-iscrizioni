# Architettura

## Struttura progetto

```
app/
  main.py           rotte FastAPI (pagine + API)
  auth.py           hashing password, sessione cookie firmata (itsdangerous)
  database.py       engine SQLAlchemy, SessionLocal, get_db()
  models.py         modelli ORM (tabelle DB)
  schemas.py        Pydantic models per l'API di iscrizione
  calcolo.py        calcolo prezzo/pasti per partecipante
  pagamenti.py       sincronizzazione pagamento <-> prezzo
  email_service.py  invio email via Gmail API (OAuth2) + builder HTML
  storage_service.py upload/download ricevute di pagamento via Supabase Storage
  drive_service.py  copia ricevute su Google Drive via OAuth2
templates/          viste Jinja2 (Bootstrap)
static/             CSS/JS
sql/                script SQL da applicare manualmente su Supabase
```

Non è usato un ORM migration tool: le modifiche di schema sono script SQL in `sql/`, da eseguire a mano.

## Modelli (`app/models.py`)

- **Famiglia**: referente iscrizione (nome, cognome, email, telefono) — 1:N con `Partecipante`.
- **Partecipante**: dati soggiorno (date, pasti, fascia prezzo), stato iscrizione (`Da_calcolare` → `Attiva` al calcolo del prezzo; `Annullata`), prezzo calcolato.
- **Tariffa**: listino prezzi per fascia, con validità temporale.
- **Pagamento**: 1:1 con `Partecipante`, importo dovuto/pagato, stato pagamento.
- **Operatore**: utenti che accedono alla dashboard.
- **ImpostazioneApp**: valori applicativi configurabili dagli amministratori, inclusa la cartella Google Drive delle ricevute.
- **RicevutaPagamento** / **RicevutaPartecipante**: ricevute di bonifico caricate dalle famiglie (file su Supabase Storage, metadati su Postgres); relazione N:N con `Partecipante` perché una ricevuta può coprire uno, alcuni o tutti i partecipanti dello stesso nucleo. Verifica manuale dell'operatore (`verificata`/`verificata_da`/`verificata_il`), mai automatica.
- **LogEvento**: audit log generico (`oggetto_tipo`, `oggetto_id`, `azione`, `operatore`, `dettagli` JSON) scritto ad ogni azione rilevante.

## Flussi principali

**Iscrizione** (`POST /iscriviti`)
Crea `Famiglia` + `Partecipante`(i), poi calcola i prezzi applicabili e riallinea i pagamenti. Un errore tariffario per un partecipante non annulla l'iscrizione del nucleo; viene comunicato nel riepilogo. Invia una sola email per invio, con tutti i partecipanti e i rispettivi importi disponibili.

Per ogni nuovo elemento di `partecipanti` il campo `genere` è obbligatorio e
accetta `M`, `F` o `non_indicato`, anche quando si usa
`famiglia_esistente_email`. Un valore assente o diverso viene rifiutato con
HTTP 422 prima di salvare l'invio. `preferenza_stanza` su ogni partecipante e
`preferenza_stanza_nucleo` sulla richiesta sono facoltativi. Una nuova
preferenza comune viene aggiunta alle precedenti; queste non sono mostrate nel
modulo pubblico di estensione.

Le iscrizioni precedenti possono mantenere `genere` nullo. La pagina di
modifica consente agli operatori attivi di consultare le richieste comuni e di
modificare genere e preferenza personale senza perdere le note esistenti.
La gestione delle stanze è in sviluppo: per uno schema esistente consultare
[la guida alla migrazione](sql/GUIDA_MIGRAZIONE_STANZE.md), senza applicarla
ai sistemi reali o distribuire il codice senza conferma.

**Configurazione strutture** (`/stanze/configurazione`)
Un amministratore attivo può creare e aggiornare edifici, piani e stanze
dell'edizione attiva, indicando capienza positiva, zona giovani e
indisponibilità per l'intero evento. Per un intervallo seleziona la prima e
l'ultima notte inclusa e sceglie se aggiungere o rimuovere l'indisponibilità
del livello selezionato. Gli intervalli devono rientrare nelle date dei periodi
configurati per l'edizione. La disponibilità mostrata per una stanza considera
anche le indisponibilità del piano e dell'edificio: rimuovere un intervallo
dalla stanza non annulla quelli dei livelli superiori.

La configurazione appartiene all'edizione attiva: verificare ogni anno con il
custode strutture, capienze e disponibilità. Non sono previste applicazioni di
migrazioni o modifiche ai sistemi reali senza conferma esplicita.

**Gestione sistemazioni** (`/stanze`)
Gli operatori attivi possono cercare persone, consultare la mappa per notte e
valutare le proposte per nucleo. Le proposte non salvano nulla finché non
vengono selezionate; la condivisione segnalata richiede conferma esplicita.
È possibile assegnare manualmente una persona o spostarla selezionando
l'opzione apposita. Arrivo è incluso e partenza esclusa.

Indisponibilità, capienza ridotta, cambi di date, annullamenti e indicazione
«dorme altrove» non cancellano le assegnazioni: le notti incoerenti restano
visibili come da verificare. L'operatore può spostare le notti compatibili o
rimuovere esplicitamente una singola notte; la rimozione non cambia
l'iscrizione né le altre notti. Il pernottamento per lo smontaggio va
concordato separatamente.

Il riepilogo stampabile e l'Excel riportano i soli dati di sistemazione;
le assegnazioni da verificare sono mostrate separatamente nel riepilogo e
omesse dall'Excel. I file e le stampe contengono dati personali: proteggerli,
limitarne la diffusione e verificare che siano aggiornati. Possono diventare
obsoleti e l'app non può cancellare le copie già scaricate o stampate.
Le scritture sulle stanze bloccano l'edizione attiva; anche modifica e
annullamento delle iscrizioni richiedono il blocco dell'edizione prima di
intervenire sui partecipanti. Le prove con due transazioni su PostgreSQL
temporaneo verificano capacità, disponibilità, conferme e cambio edizione;
non verificano il database online.

**Calcolo prezzo** (`calcola_prezzo_partecipante`, in `calcolo.py`)
Da date arrivo/partenza + pasti dovuti + tariffa attiva della fascia → `prezzo_lordo`, sconto età, `prezzo_netto`. Applica il tetto di spesa della fascia. Scrive un `LogEvento` e fa il commit. Ogni chiamata è seguita da `sincronizza_pagamento()` per allineare l'importo dovuto.

**Report pasti** (`genera_report_pasti`, in `calcolo.py`)
Per ogni partecipante con iscrizione non annullata e date di arrivo e partenza presenti, anche se `Da_calcolare`, `calcola_pasti_per_giorno()` determina i pasti dovuti giorno per giorno (stessa logica del calcolo prezzo, a granularità giornaliera); i conteggi vengono aggregati sull'intero intervallo di date del festival.

**Email** (`app/email_service.py`)
Funzioni `costruisci_email_*` generano `{oggetto, html, testo}` per i vari casi, fedeli nei contenuti al vecchio sistema Apps Script. La conferma d'iscrizione è aggregata per invio; gli aggiornamenti prezzo restano per singolo partecipante. `invia_email()` usa la Gmail API con OAuth. Il consenso richiesto include `gmail.send` e `drive.file`; il refresh token si ottiene con `scripts/gmail_oauth_setup.py`. Errori email vengono loggati senza bloccare l'operazione DB già commit-ata.

Per la conferma iniziale, un errore accertato prima della richiesta di invio
conclude il tentativo come `non_avvenuto` e produce un avviso di mancato invio.
Un errore durante la richiesta o una risposta senza conferma valida resta
prudenzialmente incerto e bloccante, senza reinvii automatici. L'accettazione
richiede una risposta HTTP riuscita e un ID messaggio, e non prova la consegna.
La diagnostica della conferma evita destinatari e corpi di risposta del fornitore.
I numeri famiglia restano chiavi tecniche globali, non mostrate nelle schermate
pubbliche, operative e storiche; non viene introdotto un progressivo annuale.

**Annullamento self-service** (`GET/POST /annulla/{token}`)
Ogni partecipante riceve un `token_annullamento` univoco alla creazione, usato in un link incluso nelle email di conferma/aggiornamento (nessun login richiesto). Da quella pagina può annullare solo la propria iscrizione (indicando un nuovo referente per il nucleo, se restano altri iscritti) oppure annullare in un'unica soluzione tutto il nucleo familiare (un'unica email di recap con l'elenco di chi è stato annullato).

**Ricevute di pagamento** (`GET/POST /ricevute/{token}`, `app/storage_service.py`)
Ogni `Famiglia` ha un `token_ricevute` univoco usato nel link pubblico alle conferme email. La famiglia carica file PDF/JPG/PNG (max 8MB), associandoli ai partecipanti coperti. La copia canonica resta nel bucket privato Supabase; `app/drive_service.py` ne carica una copia nella cartella scelta in Configurazione dagli amministratori (con `GOOGLE_DRIVE_FOLDER_ID` come fallback). La cartella viene creata con `scripts/gdrive_folder_setup.py` e condivisa manualmente da Drive; l'app non abilita accesso pubblico. ID e stato della copia sono registrati su `RicevutaPagamento`. In caso di errore, l'originale resta disponibile su Supabase e gli operatori possono riprovare da `/pagamenti`. Note, stato e verifica manuale sono visibili agli operatori; il download continua a passare dal backend.

**Interfaccia responsive**
Tutti i template pubblici e operatore usano Bootstrap e gli stili condivisi in `static/css/style.css`. Le tabelle dense sono contenute in wrapper `table-responsive`; le navigazioni si riadattano agli schermi stretti senza richiedere nuovi framework.

**Autenticazione operatori** (`app/auth.py`)
Password hashate con bcrypt. Sessione: token firmato (`itsdangerous`, scadenza 8h) salvato in cookie httponly. `get_current_operatore_username(request)` legge il cookie in ogni rotta protetta; se assente/non valido → redirect a `/login`.

## Convenzioni

- Tutte le rotte operatore verificano il login manualmente a inizio funzione (nessun middleware/dependency dedicato ad oggi).
- I template protetti includono `_nav.html` (menu operatore); le pagine pubbliche includono `_nav_pubblica.html`.
- Le azioni con effetti (pagamento, annullamento, email di massa, modifica iscrizione) scrivono sempre un `LogEvento` nella stessa transazione.
