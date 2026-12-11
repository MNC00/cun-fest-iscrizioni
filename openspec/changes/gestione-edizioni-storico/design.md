# Design

## Context

La proposta e le specifiche descrivono obiettivi e comportamenti. Il modello attuale non distingue le edizioni: ad esempio `periodi_evento.tipo_evento` è unico globalmente, diverse viste interrogano tutte le iscrizioni e lo sconto giovani usa un anno fisso. Esistono collegamenti tra nuclei, partecipanti, pagamenti e ricevute; i file risiedono anche presso servizi esterni.

## Goals / Non-Goals

**Goals:**

- Separare la configurazione della bozza, l'operatività corrente e i dati chiusi, con controlli anche sulle richieste dirette.
- Preservare i dati preesistenti e impedire che il passaggio crei risultati misti o duplicati.
- Consentire verifiche ripetibili con dati inventati e ambienti isolati.

**Non-Goals:**

- Cancellare automaticamente dati storici, riferimenti o file; gestire la pulizia di Drive o Storage.
- Definire un termine di conservazione o dichiarare conformità normativa.
- Eseguire migrazioni, deploy o test contro sistemi reali senza autorizzazioni successive.

## Decisions

### Modello per edizione

Introdurre un'identità di edizione con anno e stato; collegare a essa i nuclei e la configurazione di periodi e tariffe. Ricavare l'edizione di partecipanti, pagamenti e ricevute tramite le relazioni esistenti, mantenendo integrità referenziale e isolamento tra edizioni. Adattare i vincoli attualmente globali affinché i tipi di evento possano esistere per più edizioni. Gli account operatore restano condivisi. Conservare anche la configurazione precedente per non usare le nuove date o tariffe nelle informazioni storiche.

Alternativa scartata: esportare e poi svuotare le tabelle, perché lo storico non sarebbe consultabile nell'app e aumenterebbe il rischio di perdita o separazione dai pagamenti.

### Bozza e attivazione

Consentire agli amministratori di configurare esplicitamente la bozza, mantenendo i percorsi ordinari associati all'edizione attiva. All'attivazione, verificare sul server anno, stato e almeno un periodo valido secondo le regole già definite per eventi normali e pranzo. Mostrare un riepilogo e richiedere una conferma esplicita. Eseguire il cambio di stato in una transazione con vincoli e coordinamento sul database affinché non possano risultare due edizioni attive.

Alternativa scartata: sostituire subito la configurazione corrente con valori vuoti, perché fermerebbe le iscrizioni durante la preparazione.

### Isolamento dei flussi e operazioni concorrenti

Individuare e adeguare letture e scritture di iscrizioni, estensione nucleo, dashboard, pagamenti, ricevute, report, calcolo prezzi e comunicazioni. Le query operative e i controlli per identificativo o token devono verificare l'edizione sul server; il filtro grafico non è una barriera sufficiente. I dati della bozza non entrano nei calcoli della stagione attiva.

Ogni operazione acquisisce un contesto di edizione coerente; coordinare la transizione con le scritture in corso e verificare lo stato prima degli effetti non reversibili. Prezzi, destinatari e messaggi devono restare associati alla stessa edizione anche quando il cambio avviene durante la richiesta. Progettare e testare esplicitamente i confini tra transazioni e invio email, che non può essere annullato con un rollback del database.

Usare un registro persistente nel database per le operazioni che attraversano più transazioni o coinvolgono servizi esterni, associando ciascuna all'edizione e registrandone lo stato con il minimo di informazioni necessario. Coordinare atomicamente l'avvio di un'operazione e il controllo dell'attivazione, così che nessuna operazione dell'edizione precedente possa iniziare dopo il controllo e prima del cambio. Le scritture interamente transazionali devono essere coordinate con l'attivazione anche quando non necessitano di un registro duraturo. Riesaminare i commit intermedi e le operazioni già implementate: un blocco di transazione termina al commit.

L'attivazione viene rifiutata con una spiegazione se esistono operazioni in corso o dall'esito incerto; resta attiva l'edizione precedente. Un'interruzione o un timeout non dimostrano che un effetto esterno sia terminato o fallito. Non sbloccare sulla sola base del tempo, non ritentare silenziosamente e non trattare un'operazione potenzialmente ancora in corso come conclusa. Prevedere una consultazione riservata agli amministratori attualmente attivi, con informazioni minime e controlli server anche sulle richieste dirette, per accertare gli esiti prima di registrarne la risoluzione. Se non è possibile accertare l'esito, il blocco permane. Le azioni amministrative che modificano lo stato del registro richiedono protezione contro richieste da altri siti e tracciamento.

Le ricevute inviate insieme hanno esiti distinti: conservare i file il cui caricamento e riferimento sono confermati, segnalare quelli falliti e distinguere quelli incerti. Un file eventualmente presente nel servizio esterno ma non registrato nel database non è un successo confermato. Nessuna cancellazione o recupero automatici sono garantiti. La conservazione di file riusciti non autorizza a mescolare edizioni o a presentare come completo un invio solo parzialmente riuscito.

Il registro non è una coda di invio e non introduce un servizio aggiuntivo. Un blocco del database non rende atomici database, email, Storage e Drive, né garantisce la consegna o l'assenza di duplicati in ogni guasto. Restano valide le regole esistenti: l'iscrizione registrata non viene annullata se la conferma email fallisce e una tariffa mancante non annulla l'iscrizione.

Prima di ciascun tentativo di effetto esterno registrare un identificativo tecnico distinto e i soli riferimenti necessari a riconoscerlo; un invio multiplo deve permettere di distinguere i singoli tentativi. Per un file registrare il riferimento tecnico prima del caricamento; per un'email prevedere un identificativo del messaggio. La possibilità di rintracciare tali identificativi presso i fornitori deve essere verificata e non è garantita. Non richiedere nuovi permessi di lettura Gmail per questa modifica. Identificativi e riferimenti collegabili a iscrizioni restano potenzialmente dati personali e sono consultabili solo dagli amministratori autorizzati.

La risoluzione manuale richiede che l'amministratore attesti esplicitamente di aver accertato sia l'esito sia che l'operazione non sia ancora in corso; l'attestazione è protetta e tracciata. Il sistema non può verificare autonomamente la veridicità dell'attestazione. Il solo timeout non è una prova. Per una ricevuta, l'esito non è risolto se dati e riferimento restano incoerenti; se non è possibile accertare o riconciliare il caso, il blocco permane. Non prevedere recuperi o nuovi tentativi automatici.

### Storico e protezioni

Creare viste storiche dedicate, di sola lettura, che mostrino iscrizioni e importi/stati di pagamento senza ricevute o collegamenti ai file. Controllare i permessi sul server per tutte le richieste, non solo nella navigazione. Per le nuove operazioni sensibili e le viste storiche verificare che l'operatore sia ancora attivo e amministratore: il ruolo nell'attuale cookie può restare valido fino al successivo login. Prevedere protezioni contro invii involontari o richieste da altri siti per l'attivazione. I link pubblici delle edizioni chiuse non devono consentire annullamenti, visualizzazione o caricamento di ricevute.

Alternativa scartata: nascondere pulsanti mantenendo le vecchie route accessibili, perché non renderebbe lo storico effettivamente protetto o di sola lettura.

### Anno di calcolo

Usare l'anno dell'edizione associata ai dati di cui si calcola il prezzo, eliminando la dipendenza dalla costante globale. Non ricalcolare automaticamente gli importi storici. Verificare che un cambio di bozza non alteri i calcoli dell'edizione attiva.

## Risks / Trade-offs

- [Dati mescolati o esposti] → Coprire con test anche accessi diretti per identificativo, token, comunicazioni e report, oltre alle schermate.
- [Cambio durante un invio o una email] → Definire transazioni e coordinamento con gli effetti esterni; simulare concorrenza e fallimenti senza inviare messaggi reali.
- [Operazione interrotta o esito non accertabile] → Mantenere il blocco dell'attivazione e richiedere verifica amministrativa; non assumere che un timeout provi il fallimento o che l'esito sia sempre ricostruibile.
- [Registro collegabile a persone] → Limitare dati e accessi, evitare contenuti di email e file e non considerare anonimi gli identificativi collegabili alle iscrizioni.
- [Ruolo amministratore revocato ma cookie ancora valido] → Verifica attuale del ruolo sul server nelle nuove operazioni sensibili.
- [Ricevute conservate ma non visibili] → Mantenere i riferimenti senza cancellare file; non assumere che tutte le copie Drive siano complete.
- [Conservazione dei dati personali] → Nessuna cancellazione automatica; definire separatamente la politica di conservazione e valutarne gli aspetti legali.
- [Database diverso nei test] → Distinguere i test simulati da quelli su PostgreSQL isolato; non dichiarare verificate transazioni e concorrenza PostgreSQL se non provate.

## Migration Plan

Preparare uno schema di migrazione non distruttivo, comprensivo delle strutture per il registro delle operazioni, e testarlo con dati inventati. L'anno iniziale e l'ipotesi che i dati esistenti appartengano a una sola edizione richiedono verifica e conferma umana prima di ogni esecuzione reale; in caso contrario fermarsi. Documentare prerequisiti, controlli, ripristino e sequenza applicazione/database evitando una finestra in cui codice e schema siano incompatibili. Non promettere il ripristino senza una procedura verificata.

Aggiornare la guida annuale, eliminando l'affermazione obsoleta secondo cui date mancanti non bloccano le iscrizioni. Migrazione e pubblicazione reali richiedono una decisione separata; nessuna operazione di produzione è autorizzata dalla sola pianificazione.
