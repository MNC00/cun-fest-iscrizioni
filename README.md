# CUN Fest Iscrizioni

App FastAPI per la gestione delle iscrizioni al CUN Fest: form pubblico di iscrizione, calcolo prezzi, pagamenti, comunicazioni email e dashboard per gli operatori.

## Stack

Python 3, FastAPI, SQLAlchemy, PostgreSQL (Supabase) + Supabase Storage (ricevute di pagamento), Jinja2 + Bootstrap, Gmail API via OAuth2 (email transazionali).

## Interfaccia

Le pagine pubbliche e l'area operatori condividono l'identità grafica PgSTIMM. I loghi sono risorse locali in `static/img/`; Bootstrap continua a essere caricato dal CDN indicato nei template.

## Setup locale

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # compila le variabili (vedi sotto)
uvicorn app.main:app --reload
```

App su `http://127.0.0.1:8000`.

## Test locali isolati

Da PowerShell, con le dipendenze già presenti nell'ambiente virtuale:

```powershell
.\.venv\Scripts\python.exe -I -B tests\esegui_isolati.py
```

Il comando pulisce le variabili ereditate, disabilita il caricamento di
`.env`, configura SQLite in memoria e blocca connessioni e processi esterni
tramite le normali API Python. I test devono usare dati inventati e simulare
le integrazioni. Per un solo file si può aggiungere, ad esempio,
`test_report_pasti_template.py` come argomento.

Queste protezioni non costituiscono una sandbox del sistema operativo: non
impediscono ogni possibile accesso effettuato da codice nativo o con altri
meccanismi. Esaminare i test e verificare separatamente il contesto prima di
eseguire codice non noto; il comando non avvia il server dell'app.

## Variabili d'ambiente (`.env`)

| Variabile | Descrizione |
|---|---|
| `DATABASE_URL` | Connection string PostgreSQL (Supabase) |
| `SECRET_KEY` | Chiave per firmare i cookie di sessione operatore |
| `GMAIL_CLIENT_ID` / `GMAIL_CLIENT_SECRET` | Credenziali OAuth create su Google Cloud Console (vedi `scripts/gmail_oauth_setup.py`) |
| `GMAIL_REFRESH_TOKEN` | Ottenuto eseguendo `scripts/gmail_oauth_setup.py` con gli scope Gmail e Drive |
| `GMAIL_SENDER_EMAIL` | Mittente, es. `CUN Fest <iscrizionicunfest@gmail.com>` |
| `BASE_URL` | URL base dell'app (usato nei link email) |
| `SUPABASE_URL` | URL del progetto Supabase (Project Settings → API), per le ricevute di pagamento |
| `SUPABASE_SERVICE_ROLE_KEY` | Service role key del progetto Supabase (segreta: bypassa le RLS, va usata solo dal backend) |
| `SUPABASE_STORAGE_BUCKET` | Nome del bucket di Storage per le ricevute (default `ricevute-pagamento`, va creato come bucket **privato** su Supabase) |
| `GOOGLE_DRIVE_FOLDER_ID` | ID cartella Drive usato come fallback se non è stata scelta dalla configurazione amministrativa |

## Database

Lo schema è definito in `sql/schema.sql` (idempotente, unica fonte di verità
per una installazione nuova). Migrazioni incrementali successive sono in
`sql/*.sql` con nome descrittivo, da eseguire nel SQL Editor di Supabase.

Per il reset annuale (nuova edizione del festival) vedi
[NUOVA_EDIZIONE.md](NUOVA_EDIZIONE.md).

Gli stati di un'iscrizione sono solo `Attiva` (prezzo calcolato), `Da_calcolare` e `Annullata`. Su un database esistente esegui `sql/alter_partecipanti_stati_iscrizione.sql` **prima** di distribuire questa versione: riclassifica i vecchi stati e aggiunge il vincolo che ammette solo questi tre valori.

### Stanze: copia e verifica degli edifici

Un amministratore può scegliere un'edizione precedente chiusa in
**Strutture**, consultare l'anteprima e copiare gli edifici mancanti.
Edifici già presenti non vengono modificati; assegnazioni e indisponibilità
non vengono copiate. Ogni edificio copiato è «Da verificare»: prima di
confermarlo singolarmente, registrare le nuove indisponibilità anche per
piano, stanza o notte. Fino alla conferma non è possibile assegnarvi persone.

Su un database esistente occorre applicare una sola volta
`sql/alter_stanze_verifica_edifici.sql` **prima** di distribuire il codice;
gli edifici preesistenti restano utilizzabili e non sono dichiarati
verificati. L'istruzione di migrazione è stata provata su SQLite e PostgreSQL
isolati con dati inventati; ciò non garantisce la compatibilità con un database
esistente. Operazioni reali, backup, migrazione e distribuzione richiedono
conferma esplicita e devono essere eseguiti da un responsabile.

Prima di intervenire, predisporre un backup verificabile secondo le procedure
del servizio. Se occorre ripristinare, fermare prima le scritture e concordare
il ripristino con il responsabile: tornare al codice precedente non annulla
copie, verifiche o assegnazioni già salvate. Il vecchio codice non applica il
blocco «Da verificare»; non rimetterlo in esercizio con edifici non verificati
senza una procedura che impedisca nuove assegnazioni. Non eliminare la colonna
alla cieca: si perderebbe lo stato di verifica.

### Stanze: indisponibilita multiple

Per gestire le indisponibilita rapidamente, aprire **Gestisci disponibilita di
piu stanze** dalla configurazione o dalla pagina dell'edificio. Scegliere il
piano, selezionare le stanze e applicare il comando a **Intero evento** o a un
intervallo con prima e ultima notte incluse. Rimuovere l'intero evento elimina
tutti i blocchi propri delle stanze selezionate; rimuovere un intervallo non
elimina il loro blocco generale. I blocchi di piano/edificio e la verifica
richiesta restano attivi e sono indicati nella griglia. Le assegnazioni non
vengono cancellate: quelle coinvolte sono indicate come da ricollocare.
Le operazioni multiple richiedono JavaScript e privilegi amministrativi.

### Bozze: edifici, date e tariffe

In **Edizioni > Modifica bozza**, il riepilogo distingue gli edifici gia presenti
dai candidati dell'edizione attiva. Le caselle partono vuote: **Copia edifici
selezionati** copia solo nomi, piani, stanze, capienze e zone giovani. Non copia
assegnazioni o indisponibilita e marca gli edifici **Da verificare**. La copia
non salva date o tariffe e non ne perde gli input pendenti. Il riepilogo e
visibile anche prima dell'attivazione, senza aggiungere nuovi prerequisiti.
Dopo l'attivazione gli edifici copiati conservano gli ID e vanno verificati in
**Strutture** prima di poter assegnare persone.

Con JavaScript, **Salva date [evento]** e **Salva tariffa** salvano solo il
rispettivo modulo, senza navigazione. **Salva tutto: date e tariffe** salva
insieme tutti i moduli in una sola transazione: se un dato non e valido non
salva nulla. Non copia edifici e non attiva la bozza. La nuova tariffa intatta
e vuota e omessa; uno zero inserito esplicitamente e un valore da salvare.
Dopo la creazione, gli invii successivi aggiornano la stessa tariffa.

Gli esiti compaiono accanto ai comandi e le modifiche ancora pendenti sono
indicate per sezione; abbandonando la pagina si riceve un avviso. Non viene
salvato nulla automaticamente nel browser. In caso di timeout o risposta
inattesa l'esito e **incerto**: annotare gli input e ricaricare per verificare
prima di riprovare, senza reinvii automatici. Senza JavaScript restano i form
singoli, ma il loro caricamento perde gli input non salvati delle altre
sezioni: un messaggio esplicita il limite. Copia e Salva tutto non sono attivi.
Non sono richiesti SQL o migrazioni per questi miglioramenti.

### Stanze: nomi e ordine dei piani

I nomi numerici suggeriti in configurazione sono modificabili; hanno almeno
due cifre e, negli edifici con un solo piano, includono il nome dell'edificio.
La Villa mostra Piano Nobile, Purgatorio, Paradiso; la Serenissima mostra Piano
terra, Primo piano. Gli altri piani seguono in ordine alfabetico.

Per la configurazione concordata dell'edizione attiva 1900 è disponibile
[`sql/rinomina_stanze_1900.sql`](sql/rinomina_stanze_1900.sql). Il responsabile
deve verificare progetto, edizione e backup prima di eseguirlo personalmente
nel SQL Editor di Supabase. Non usare il vecchio script che ricrea le strutture.
Lo script controlla i 5 edifici, 8 piani e 41 nomi attesi, rinomina 29 stanze
senza ricrearle e si interrompe atomicamente se rileva dati inattesi o conflitti.
Non cambia assegnazioni, capienze o indisponibilità; non modifica altre edizioni.

Per ripristinare **solo i nomi precedenti**, verificare nuovamente progetto,
backup e struttura, fermare le modifiche concorrenti ed eseguire una copia dello
stesso script con `ripristino BOOLEAN := TRUE;` al posto di `FALSE`. Anche il
ripristino si interrompe se i nomi non corrispondono: non forzarlo. Questa
procedura non sostituisce un backup né ripristina altri dati. Rinomina e
ripristino sono stati provati su PostgreSQL isolato con dati inventati, non
sul database online.

## Storage (ricevute di pagamento)

Render (piano free) ha un filesystem effimero: i file caricati non
sopravvivono a un riavvio/deploy. Le ricevute vengono quindi salvate su
**Supabase Storage** (incluso nello stesso progetto/piano gratuito del DB):

1. Supabase → Storage → New bucket → nome uguale a `SUPABASE_STORAGE_BUCKET`
   (default `ricevute-pagamento`) → **Public bucket = NO** (privato: l'accesso
   passa sempre dal backend con la service role key, mai direttamente dal
   browser).
2. Recupera `SUPABASE_URL` e la **service role key** (Project Settings → API,
   non la `anon` key) e impostale nelle variabili d'ambiente.

Su un'installazione esistente, esegui anche `sql/alter_ricevute_pagamento.sql`.

### Copia condivisibile su Google Drive

1. Esegui nuovamente `python scripts/gmail_oauth_setup.py` e autorizza l'account Google. Il consenso include `gmail.send` e `drive.file`; aggiorna `GMAIL_REFRESH_TOKEN` negli ambienti di esecuzione con il nuovo token.
2. Esegui `python scripts/gdrive_folder_setup.py` con le credenziali aggiornate per creare la cartella e ottenere ID/link.
3. In **Configurazione → Google Drive**, un amministratore può incollare l'ID o il link della cartella. In alternativa, imposta `GOOGLE_DRIVE_FOLDER_ID` come fallback.
4. Condividi la cartella da Google Drive con le persone o gli account esterni desiderati. L'app non rende pubblici i file né genera link anonimi.
5. Su database esistenti, esegui `sql/alter_ricevute_google_drive.sql` e `sql/create_impostazioni_app.sql` prima di distribuire la versione aggiornata.

Supabase resta lo storage privato usato dall'app. Se la copia Drive fallisce, il caricamento originale resta disponibile e l'operatore può riprovare da `/pagamenti`.

## Funzionalità principali

- **Iscrizione pubblica** (`/iscriviti`): form famiglia + partecipanti, salva `Famiglia`/`Partecipante`.
- **Login operatori** (`/login`): sessione via cookie firmato.
- **Dashboard** (`/dashboard`): elenco famiglie/partecipanti, azioni rapide (modifica, ricalcolo prezzo, annullamento).
- **Modifica iscrizione** (`/modifica-iscrizione/{id}`): aggiorna dati partecipante e ricalcola il prezzo.
- **Pagamenti** (`/pagamenti`): stato pagamento per partecipante, segna come pagato.
- **Comunicazioni di massa** (`/comunicazioni`): invio email filtrato per provenienza (Nord/Centro/Sud), stato iscrizione (Attiva/Annullata/Da calcolare) ed eventi (anche più eventi insieme: almeno uno oppure tutti).
- **Report pasti** (`/report-pasti`): conteggio giornaliero colazioni/pranzi/cene, export CSV.
- **Ricevute di pagamento** (`/ricevute/{token}`, pubblica): le famiglie caricano le ricevute dei bonifici (uno o più file per un unico bonifico dell'intero nucleo, oppure ricevute separate per bonifici parziali); il link è incluso nelle email di conferma/aggiornamento prezzo. I file sono salvati su Supabase Storage privato e copiati nella cartella Drive configurata. Gli operatori vedono note, stato copia e verifica da `/pagamenti`; la verifica dell'importo resta manuale.
- **Configurazione** (`/configurazione`, solo operatori amministratori — flag `Operatore.is_admin`): gestione di date evento, tariffe e account operatore da interfaccia web.

Per le iscrizioni normali ogni evento selezionato deve avere un periodo completo e valido. Arrivo e partenza devono rientrare nell'intervallo continuo dal primo all'ultimo giorno degli eventi scelti; la partenza non può precedere l'arrivo. Per «Solo pranzo CUN» è necessaria la data iniziale: se manca soltanto la fine, viene usata la data iniziale per entrambe. Il server controlla queste regole anche nelle modifiche operatore e rifiuta l'invio se non può verificarle. Le iscrizioni già salvate non vengono modificate automaticamente.

I moduli usano il calendario nativo del dispositivo: la visualizzazione dei giorni non selezionabili può variare. Se un periodo non è disponibile o una data scelta non è più valida, il modulo lo segnala; una data già inserita rimane visibile per poterla correggere.

Ogni azione rilevante viene tracciata in `log_eventi`.

## Accoglienza durante l'avvio di Render

La pagina in `accoglienza/` è progettata per essere pubblicata separatamente
come Render Static Site. Quando viene aperta tenta subito di contattare
`/stato-avvio`, anche fuori dalla fascia dei ping; se riconosce l'app, apre
la homepage. Dopo 120 secondi offre **Riprova**. Senza JavaScript la pagina
invita ad attivarlo per proseguire. I link esistenti all'app non cambiano.

Lo stato è un piccolo JSON senza dati personali e non legge il database:
indica che l'app ha risposto, **non** che Supabase o le iscrizioni funzionino.
L'app ammette la lettura dal browser solo dall'origine HTTPS configurata con
`ORIGINE_ACCOGLIENZA`, ad esempio `https://accoglienza.esempio.invalid`
senza percorso né barra finale. Senza questa variabile non viene abilitato
l'accesso da altre origini; una configurazione non valida produce un errore
sulla rotta di stato. CORS non è un'autenticazione.

La preparazione del sito richiede Python e la variabile `CUN_FEST_URL` con
l'indirizzo HTTPS base pubblico dell'app, senza credenziali, percorso o
parametri. Il comando `python -m scripts.prepara_accoglienza` genera i file
in `dist/accoglienza`, inserendo l'indirizzo usato dal reindirizzamento;
una configurazione assente o non valida interrompe la preparazione. Il
comando non pubblica né contatta servizi. Verificare che l'ambiente di build
del sito statico disponga di Python prima di configurarlo.

Creare il sito statico, impostare variabili sui servizi e pubblicare
richiedono una conferma esplicita separata. Il sito pubblico potrebbe essere
visitato e risvegliare il web service anche fuori stagione o prima della
diffusione del link. Verificare preventivamente quote e possibili costi.

## Attività stagionale Render

Il workflow separato `.github/workflows/attivita-stagionale-render.yml` è
predisposto per contattare la homepage ogni 10 minuti dalle 08:00 incluse
alle 22:00 escluse, ora italiana, dal 1° gennaio al 30 agosto inclusi. Una
guardia ricontrolla l'orario prima della richiesta: un job ritardato fuori
fascia non contatta Render. È previsto un solo tentativo, con tempo massimo;
non è previsto un avvio manuale fuori fascia.

Il controllo usa la variabile GitHub `CUN_FEST_URL` già descritta per il
controllo Supabase. Non invia credenziali, non segue redirect e non pubblica
la risposta nei log. Un contatto HTTP riuscito **non prova** che l'app sia
pronta: potrebbe rispondere una pagina intermedia di Render. Non prova nemmeno
che Supabase sia disponibile. Errori e timeout sono segnalati nel job; GitHub
può ritardare, saltare o disabilitare esecuzioni programmate.

Sono previsti circa 84 ping al giorno; 14 ore giornaliere per 31 giorni
equivalgono a circa 434 ore, più il tempo dopo l'ultimo ping, altre visite e
altri servizi nel workspace. Sono stime, non quote disponibili o garanzie di
assenza di costi. Controllare i limiti e i consumi effettivi prima di
un'eventuale attivazione. Pubblicare il workflow sul ramo predefinito può
attivare automaticamente la programmazione: occorre una conferma esplicita
separata. Per sospenderlo, un responsabile può disabilitarlo da **Actions**.
Il controllo stagionale Supabase rimane indipendente.

## Controllo stagionale Supabase

Il workflow predisposto in `.github/workflows/controllo-stagionale.yml` prova a
ridurre il rischio che Supabase Free vada in pausa per inattività. Non mantiene
Render sempre attivo e **non garantisce** che Supabase consideri sufficiente
l'attività. GitHub può ritardare o saltare le esecuzioni.

- Pianificazione: 08:17, 14:17 e 20:17, ora italiana, dal 1° gennaio al
  30 agosto inclusi, ogni anno. Fuori periodo le esecuzioni programmate non
  avviano richieste ai servizi, anche se un job è in ritardo.
- Il controllo richiede `/iscriviti`, che attualmente legge i periodi dal
  database. Accetta solo una pagina completa con il form riconoscibile, non
  segue redirect e non pubblica la risposta nei log. Se il form cambia,
  occorre aggiornare il controllo e le relative prove.
- Sono previsti fino a tre tentativi di 60 secondi, separati da 20 secondi.
  Un errore è visibile in **Actions** su GitHub; le notifiche email dipendono
  dalle impostazioni personali e non sono garantite.

**Prima della pubblicazione o attivazione serve una decisione esplicita:**
un workflow pubblicato sul ramo predefinito potrebbe iniziare a essere
eseguito secondo la pianificazione. Dopo l'approvazione, in **Settings →
Secrets and variables → Actions → Variables** si configura la variabile di
repository `CUN_FEST_URL` con l'indirizzo HTTPS pubblico di base dell'app,
ad esempio `https://esempio.invalid`. Non inserire credenziali, parametri o
percorsi. Senza una variabile valida il controllo fallisce senza chiamate.
Non sono richieste credenziali Supabase a GitHub.

### Avvio manuale

Dopo la pubblicazione del workflow aggiornato, dalla scheda **Actions**
seleziona **Controllo stagionale database**, poi **Run workflow**. Durante la
stagione puoi avviarlo senza selezionare altre opzioni. Fuori stagione, per
effettuare una prova reale devi selezionare **Consento il controllo reale fuori
stagione** e confermare **Run workflow**: la scelta è disattivata inizialmente
e vale solo per quell'esecuzione. Senza la spunta, il job segnala l'assenza
di conferma e non contatta i servizi.

L'avvio manuale può risvegliare Render, leggere il database di produzione e
consumare risorse del piano. Le richieste restano soggette ai limiti e alle
protezioni descritti sopra; la prova non garantisce che Supabase eviti la
pausa. Controlla l'esito nella pagina dell'esecuzione su GitHub.

Per sospendere il controllo, un responsabile può disabilitare il workflow
nella pagina **Actions**; i workflow pianificati di repository pubbliche
possono anche essere disabilitati da GitHub dopo 60 giorni di inattività
della repository. Consultare periodicamente gli esiti.

Se Supabase è già in pausa, il controllo non lo riattiva: accedere al pannello
Supabase e seguire le istruzioni disponibili per ripristinare manualmente il
progetto. Un esito positivo non certifica tutte le funzionalità dell'app.

I runner standard di GitHub Actions sono generalmente gratuiti per repository
pubbliche; restano da verificare quote, fatturazione e disponibilità effettive.
Le richieste possono risvegliare Render e consumare risorse del relativo piano.
Le prove locali su Windows usano `tzdata`, incluso in `requirements.txt` solo
per Windows, per riconoscere il fuso italiano.

## Script di supporto

- `scripts/crea_operatore.py` — crea/aggiorna un account operatore (password, nome, stato attivo).
- `scripts/gmail_oauth_setup.py` — da eseguire una tantum in locale per ottenere `GMAIL_REFRESH_TOKEN` (vedi commenti nello script per il setup su Google Cloud Console).
- `scripts/gdrive_folder_setup.py` — crea la cartella Drive da usare per le ricevute e stampa l'ID da configurare.

Per i dettagli tecnici (modelli, moduli, flussi) vedi [ARCHITECTURE.md](ARCHITECTURE.md).
