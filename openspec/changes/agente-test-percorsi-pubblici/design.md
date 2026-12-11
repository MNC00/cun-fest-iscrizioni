# Design

## Context

Vedere la motivazione in `proposal.md`. Il form pubblico effettua invii a `/iscriviti`, che usa l'edizione attiva; i link pubblici con token permettono annullamento e caricamento ricevute. La modifica di iscrizioni salvate richiede un operatore. Il runner Python esistente blocca connessioni e processi e non fornisce un server per i test browser. L'isolamento dei servizi attualmente collegati non è stato verificato.

## Goals / Non-Goals

**Goals:**

- Rendere l'esplorazione e le successive prove ripetibili, osservabili e separate dai test Python.
- Prevenire l'avvio e le scritture se i prerequisiti documentati nella specifica non sono soddisfatti, senza trattare una dichiarazione come prova tecnica di isolamento.

**Non-Goals:**

- Modificare le funzionalità dell'app o stabilire che un ambiente remoto è isolato basandosi sul solo nome dell'edizione o dell'host.
- Usare credenziali personali o leggere dati reali, esercitare l'area operatore, fare test di carico o ripulire i servizi.

## Decisions

### Playwright e skill locale

Usare Playwright Test TypeScript in un perimetro di sviluppo dedicato e adattare le istruzioni degli agenti ufficiali per VS Code, con una skill locale che richiami regole, percorsi autorizzati e revisione. Gli agenti generati ufficialmente dispongono di strumenti browser e MCP diretti che possono aggirare i guardrail: le definizioni adattate non devono esporli e devono usare solo l'interfaccia controllata. Rispetto a un agente solo esplorativo, i test salvati sono ripetibili. Le installazioni e la generazione delle definizioni richiedono conferma esplicita; MCP e CI non vanno abilitati senza necessità e conferma separata.

### Preflight e limitazione delle azioni

Un'unica entry point controllata valida prima dell'avvio browser un'attestazione esplicita, specifica della campagna, di destinazione approvata e isolamento effettivamente verificato di configurazione, database, email, storage e Drive interessati. L'attestazione deve riportare le evidenze non sensibili disponibili e non sostituisce la verifica indipendente. Una configurazione mancante, scaduta, contraddittoria o non verificabile blocca l'esecuzione.

La suite limita richieste e redirect a origini esplicitamente autorizzate e consente solo metodi e percorsi pubblici previsti; non considera questi controlli una sandbox contro codice arbitrario o connessioni server-server. L'agente deve utilizzare esclusivamente l'entry point e non esplorare direttamente la destinazione aggirando tali controlli. Le definizioni adattate non registrano strumenti browser diretti né server MCP incorporati; verificare anche gli strumenti effettivamente assegnati dall'ambiente e fermarsi se non è possibile escludere accessi alternativi. Rispetto a una sola istruzione testuale, i controlli nella suite riducono gli errori accidentali ma non dimostrano l'isolamento dei servizi backend.

L'identità dell'edizione attiva deve poter essere confrontata con quella approvata prima delle scritture senza leggere dati personali o credenziali. Il codice attuale seleziona l'edizione attiva internamente e non si assume che esista una verifica pubblica affidabile: se non è disponibile un metodo indipendente, autorizzato e non invasivo per accertarla e rilevare cambi successivi, le scritture restano bloccate. Non aggiungere endpoint o modificare l'app implicitamente per aggirare il vincolo.

### Budget, concorrenza ed effetti

Per ogni campagna si usa un registro locale persistente, atomico e protetto da esecuzioni concorrenti: riservare un tentativo prima di ogni richiesta di iscrizione, anche se la risposta non arriva. Massimo 50 tentativi complessivi, un solo worker, niente retry e interruzione immediata sugli errori o sull'incertezza. Il registro deve rimanere tra riavvii, non deve contenere token o dati personali e non è ripristinato automaticamente. Il doppio invio è un caso esplicito, non un retry, e consuma due tentativi. I limiti si applicano anche all'esplorazione, non soltanto ai test generati.

### Dati e integrazioni

Usare solo identità, file e dati fittizi. Per le email usare esclusivamente un recapito di test controllato e approvato, in ambiente isolato, senza assumere che un dominio inventato sia recapitabile o sicuro. L'acquisizione dei link necessari ad annullamento e ricevute va progettata solo tramite un meccanismo isolato approvato, senza lettura di caselle o messaggi personali; se manca, segnalare la copertura come non verificata. Quando un servizio è simulato, dichiararlo: non equivale a verificarne l'integrazione reale.

### Scenari e risultati

Usare le specifiche iscrizioni e risultati attesi concordati come riferimento, non l'output dell'app come unica fonte di verità. Prevedere iscrizioni individuali, familiari e a nucleo esistente, combinazioni date/eventi, correzioni, annullamento singolo o familiare e ricevute fittizie, solo se i prerequisiti li rendono possibili. Distinguere comportamento osservato e verifiche impossibili. Disabilitare o sanitizzare tracce, screenshot, video, log e URL con token; preferire report minimali. L'healer non può alterare asserzioni o nascondere fallimenti senza revisione.

## Risks / Trade-offs

- [Servizio apparentemente di prova ma collegato a dati reali] → Verifica indipendente prima di avvio e blocco in caso di dubbio.
- [Cambio dell'edizione tra controllo e invio] → Verifica affidabile prima di ogni scrittura; se non è realizzabile senza rischio, bloccare e concordare una soluzione prima dell'uso.
- [Invii duplicati per timeout o processi concorrenti] → Prenotazione persistente prima dell'invio, un solo worker, blocco di campagna e nessun retry.
- [Leak di token o dati in tracce] → Evidenze minimali e sanificazione verificata; mai salvare contenuti reali.
- [Autocorrezione nasconde un difetto] → Revisione umana di patch, asserzioni e test saltati.
- [Mancanza di parità con produzione] → Evidenziare le differenze e non estendere le conclusioni oltre l'ambiente verificato.

## Migration Plan

Introdurre i soli file di sviluppo e documentazione, senza migrazioni o deploy. Prima concordare l'installazione e verificare localmente i guardrail con dati inventati e senza servizi esterni; eseguire un campione reale solo dopo ulteriori autorizzazioni e verifiche dell'isolamento. Il rollback consiste nel non usare la suite e nel rimuovere soltanto i file e dipendenze di sviluppo introdotti, previa conferma per eventuali cancellazioni; nessuna modifica automatica ai dati o ai servizi.
