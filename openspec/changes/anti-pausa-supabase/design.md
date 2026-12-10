# Design

## Context

La pagina pubblica `/iscriviti` legge la configurazione dei periodi dal database prima di restituire il modulo. La pagina `/` non svolge questa lettura. Non è stato verificato che le visite automatiche siano conteggiate da Supabase come attività sufficiente a evitare la pausa.

## Goals / Non-Goals

**Goals:**

- Usare l'infrastruttura già presente e verificare i casi limite senza chiamare servizi reali.
- Rendere visibili gli errori senza pubblicare risposte o credenziali.

**Non-Goals:**

- Garantire disponibilità continua, ripristino automatico o assenza di pause.
- Tenere Render sempre attivo o creare una schermata di caricamento personalizzata.
- Modificare le regole di iscrizione, autenticazione, pagamenti o dati.

## Decisions

- **Programmazione:** usare un workflow GitHub Actions alle 08:17, 14:17 e 20:17 nel fuso `Europe/Rome`, dal 1° gennaio al 30 agosto inclusi. Il cron non contiene l'anno: il periodo si ripete ogni anno. Un controllo della data locale prima di ogni tentativo impedisce chiamate programmate fuori periodo anche in caso di ritardo o attraversamento della mezzanotte.
- **Avvio manuale:** aggiungere `workflow_dispatch` con una conferma booleana disattivata per impostazione iniziale. Fuori stagione la deroga richiede sia l'evento manuale sia la conferma esplicita per quella singola esecuzione; un valore di conferma non può autorizzare un evento programmato. Senza conferma, il job manuale fuori stagione segnala il mancato consenso e non chiama i servizi. La verifica della data resta applicata prima di ogni tentativo, salvo la deroga manuale autorizzata; rimangono invariati i limiti di attesa, il numero di tentativi e le protezioni dei dati.
- **Dati del fuso:** usare i dati IANA di sistema su Linux; per le verifiche locali Windows, aggiungere la dipendenza condizionale `tzdata`, autorizzata dall'utente, perché il Python disponibile non disponeva di `Europe/Rome`. Non è necessaria su Linux.
- **Richiesta:** usare la pagina `/iscriviti`, già esistente, anziché aggiungere un endpoint pubblico o distribuire credenziali Supabase a GitHub. La pagina legge i periodi tramite il database; la sua risposta non deve essere stampata nei log. La configurazione dell'indirizzo e la verifica dell'accesso non devono richiedere nuove credenziali.
- **Esecuzione locale del controllo:** ogni tentativo avvia un processo Python separato, fermato dopo 60 secondi se necessario. La risposta viene letta fino a un massimo di 1 MiB e analizzata senza scriverla nei log; non si segue alcun redirect. L'indirizzo base pubblico è configurabile tramite la variabile GitHub `CUN_FEST_URL`, senza credenziali, percorso o parametri.
- **Esito:** verificare una risposta riuscita dell'applicazione e un elemento stabile del modulo, ad esempio l'identificatore del form esistente. Una pagina di caricamento, un redirect inatteso, una risposta incompleta, un errore o un timeout non sono un successo. Sono previsti al massimo tre tentativi di 60 secondi ciascuno, separati da pause di 20 secondi: circa 3 minuti e 40 secondi complessivi, escluso l'avvio del job. Se non riesce, il job termina in errore visibile in GitHub Actions; le eventuali notifiche email dipendono dalle impostazioni dell'utente e non sono state verificate.
- **Privacy:** non inviare moduli, non modificare dati, non seguire redirect verso destinazioni inattese e non registrare corpi delle risposte o credenziali. Limitare i permessi del workflow al minimo necessario.
- **Ripristino:** documentare la riattivazione manuale dal pannello Supabase e la verifica dell'esito in GitHub Actions; non presumere che l'utente riceva una notifica email senza configurazione e verifica.

## Risks / Trade-offs

- **Pausa non evitata** → Supabase non pubblica una soglia certa; il controllo riduce il rischio ma non dimostra che il progetto non verrà messo in pausa.
- **Prima chiamata lenta** → Render può richiedere circa un minuto per riavviarsi; prevedere attese limitate e non interpretare la sua pagina intermedia come successo.
- **Supabase già in pausa** → l'utente lo riattiva manualmente; l'automazione non lo ripristina.
- **Esecuzioni tardive o mancanti** → GitHub Actions non garantisce puntualità; nelle repository pubbliche i workflow pianificati possono essere disabilitati dopo 60 giorni senza attività. Verificare periodicamente gli esiti e la configurazione.
- **Dipendenza dal modulo** → se la pagina o il suo identificatore cambiano, il controllo può fallire anche con database funzionante; documentare il legame e testarlo. Il successo indica solo che quella richiesta è stata elaborata, non la salute di tutte le funzionalità.
- **Risposta memorizzata** → viene richiesta una risposta non memorizzata, ma non è dimostrato che tutti gli intermediari rispettino questa indicazione; una pagina in cache potrebbe compromettere l'attendibilità del controllo.
- **Costi e consumo** → tre chiamate giornaliere possono risvegliare Render brevemente e usare minuti Actions; verificare visibilità della repository, quote e fatturazione prima dell'attivazione. I servizi gratuiti non garantiscono continuità operativa.
- **Prove manuali fuori stagione** → la conferma esplicita autorizza chiamate reali e può risvegliare Render o consumare risorse; non ripristina automaticamente Supabase e non garantisce assenza di pause.

La visibilità pubblica della repository è stata verificata tramite i metadati pubblici GitHub; l'utente ha indicato GitHub Free e una protezione contro spese aggiuntive. GitHub documenta come gratuito l'uso dei runner standard nelle repository pubbliche. Non sono stati verificati consumi, quote residue o fatturazione effettivi; verificare quelli di Render prima dell'attivazione.

## Migration Plan

1. Preparare workflow e prove locali con risposte e dati fittizi, senza connettersi ai servizi reali.
2. Far revisionare codice, esiti e configurazione, inclusi orari, limiti dei tentativi e modalità di segnalazione concordati.
3. Chiedere una conferma separata prima di pubblicare o attivare il workflow e prima di qualsiasi chiamata ai servizi reali.
4. Per sospendere l'automazione, disabilitare il workflow da GitHub dopo decisione dell'utente; non sono necessarie migrazioni dati.
