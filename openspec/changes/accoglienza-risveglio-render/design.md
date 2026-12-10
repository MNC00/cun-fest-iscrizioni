# Design

## Context

La homepage `/` non legge il database; `/iscriviti` invece legge i periodi configurati. Il controllo Supabase esistente usa quest'ultima pagina ed è indipendente dal nuovo controllo Render. Per motivazione e requisiti vedere la proposta e le due specifiche della modifica.

La pagina statica e l'app avranno origini distinte: il browser applica restrizioni alle richieste tra origini diverse. Non sono state verificate le quote residue né la configurazione effettiva dei servizi.

## Goals / Non-Goals

**Goals:**

- Rendere riconoscibile la risposta dell'app senza consultare il database.
- Mantenere separati esperienza di attesa, controlli Render e controllo Supabase.
- Rendere verificabili localmente orari, risposte ed errori senza contattare servizi reali.

**Non-Goals:**

- Garantire disponibilità continua o verificare la salute di tutte le funzionalità.
- Forzare i vecchi collegamenti a passare dalla nuova pagina.
- Attivare servizi, pubblicare o effettuare richieste reali come parte della sola progettazione.

## Decisions

### Accoglienza separata

Usare una pagina HTML statica, pubblicata come Render Static Site con un proprio indirizzo. La pagina è indipendente dal web service e mostra subito il messaggio di attesa. Quando lo stato è valido apre la homepage esistente; i collegamenti diretti rimangono invariati.

Un'alternativa è GitHub Pages: può ospitare contenuti statici, ma aggiunge un'altra piattaforma alla gestione. Ospitare l'attesa nell'app non risolve il problema iniziale, perché l'app sospesa potrebbe non consegnarla subito. Il sito statico ha comunque quote e disponibilità proprie: non è una garanzia assoluta.

### Stato minimo e richieste tra origini

Prevedere nell'app una rotta pubblica di sola lettura, dedicata allo stato, che restituisce un piccolo JSON con identificatore e valore costanti riconoscibili, senza consultare il database o esporre configurazione, credenziali e dati personali. Includere `Cache-Control: no-store`; la pagina richiede una risposta non memorizzata. La risposta indica soltanto che l'app ha risposto.

Consentire la lettura dal browser solo all'origine HTTPS configurata del sito statico, senza credenziali; limitare tale politica alla rotta di stato e gestire correttamente `Vary: Origin` se la risposta dipende dall'origine. La pagina non invia cookie o credenziali. Questa politica CORS regola la lettura da parte dei browser: non è autenticazione né protezione per informazioni riservate, che quindi non devono essere presenti.

La pagina accetta solo una risposta diretta riuscita, con formato e contenuto attesi: rifiuta redirect, HTML, risposta incompleta, errore o contenuto diverso. Un generico HTTP 200 non basta, perché potrebbe essere la pagina intermedia di Render. Un controllo della homepage sarebbe più semplice, ma non distinguerebbe in modo affidabile tale pagina dalla risposta dell'app.

### Attesa con limite e alternative

La visita avvia subito la prima verifica anche fuori stagione o fascia; eventuali verifiche successive sono distanziate, con un limite complessivo di 120 secondi e richieste interrompibili. Allo scadere si interrompono richieste e tentativi, si mostra un messaggio accessibile con «Riprova» e si mantiene visibile un link diretto. «Riprova» avvia un nuovo intervallo limitato. Senza JavaScript resta disponibile il link.

Se il browser sospende temporaneamente la pagina, l'aggiornamento visivo dipende dalla sua ripresa: al ritorno si controlla il tempo effettivamente trascorso, senza continuare automaticamente oltre il limite. Nessuna verifica persistente in background o invio di dati è necessario.

### Ping Render separati

Preparare un workflow GitHub Actions distinto da quello Supabase. Il cron deve coprire tutti gli orari utili anche al cambio tra ora solare e legale; una guardia calcola data e ora effettive in `Europe/Rome` prima di ogni tentativo, impedendo richieste fuori stagione o dalla fascia `[08:00, 22:00)`. Eventuali avvii di copertura fuori finestra non devono contattare Render.

Il ping usa una richiesta `GET` alla homepage, senza inviare dati o credenziali. Si impostano attese finite, permessi minimi e messaggi di esito espliciti, senza stampare corpi di risposta. Una risposta intermedia può indicare che il contatto è avvenuto, ma non dimostra che l'app sia pronta; errori e timeout non sono presentati come successi. Il controllo non altera quello Supabase. Non è prevista una deroga manuale agli orari per il nuovo workflow.

L'alternativa di pingare anche di notte richiederebbe più risorse senza una necessità concordata. Usare il controllo Supabase per tenere sveglio Render legherebbe invece due obiettivi e frequenze differenti.

## Risks / Trade-offs

- **Job ritardati o saltati** → la guardia blocca quelli fuori finestra, ma GitHub Actions non garantisce esecuzioni puntuali né continue.
- **Quote gratuite** → 84 ping previsti al giorno equivalgono a circa 2.604 richieste in 31 giorni; 14 ore giornaliere equivalgono a circa 434 ore mensili, più tempo dopo l'ultimo ping, visite fuori fascia e altri servizi. I job di copertura senza richiesta sono ulteriori esecuzioni. Le ore gratuite Render sono condivise nel workspace; consumi, quote residue e possibili costi non sono stati verificati.
- **App pronta ma database indisponibile** → esplicitare che lo stato non prova il funzionamento di Supabase o delle iscrizioni.
- **Rete, cache, CORS o risposta intermedia** → verificare formato e contenuto, non seguire redirect, richiedere `no-store` e offrire il collegamento diretto. Gli intermediari potrebbero comunque non rispettare le indicazioni di cache.
- **Origine configurata in modo errato** → il browser non può leggere lo stato e mostra le alternative; documentare la configurazione esatta e verificare sia origine ammessa sia origine diversa.
- **Pagina statica raggiungibile fuori fascia** → ogni visita può risvegliare il web service e consumare risorse anche senza ping programmati.
- **Test non isolati** → usare solo dati inventati e rete simulata; il precontrollo esistente non è una sandbox di sistema. Verificare configurazione e isolamento prima di avviare app o test.

## Migration Plan

1. Preparare codice, verifiche isolate e documentazione, senza attivare servizi o eseguire chiamate reali.
2. Far revisionare comportamento, sicurezza, orari e risultati; chiedere una conferma separata prima di pubblicare il workflow o modificare Render, configurazioni e servizi esterni.
3. Solo dopo autorizzazione, creare e configurare il sito statico e l'origine ammessa dall'app, quindi pubblicare e verificare con richieste reali solo se separatamente autorizzate. Un sito pubblico può ricevere visite e risvegliare l'app anche prima che il suo link venga diffuso.
4. Per sospendere i ping, disabilitare il nuovo workflow; per tornare all'esperienza precedente, smettere di distribuire il link statico e usare i collegamenti diretti esistenti. Eventuali modifiche o rimozioni dei servizi richiedono conferma. Non sono previste migrazioni dati.
