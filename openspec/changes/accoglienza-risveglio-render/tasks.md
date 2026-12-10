# Tasks

## 1. Preparazione delle verifiche isolate

- [x] 1.1 Individuare configurazione e comandi di test esistenti, verificare che usino solo dati inventati e che app, database e rete verso servizi esterni siano isolati prima di avviarli; documentare i limiti dell'isolamento adottato.

## 2. Stato dell'app

- [x] 2.1 Aggiungere la rotta di stato con risposta JSON riconoscibile e `Cache-Control: no-store`; verificare con test isolati contenuto e assenza di accessi al database o dati riservati.
- [x] 2.2 Limitare il CORS della rotta all'origine configurata del sito statico, senza credenziali, e verificare origine ammessa, origine diversa, `Vary: Origin` e assenza di modifiche alle altre rotte.

## 3. Pagina di accoglienza

- [x] 3.1 Preparare la pagina statica accessibile e coerente con l'identità visiva, con indirizzo app configurabile, messaggio di attesa e link diretto; verificare anche la fruibilità senza JavaScript e la destinazione alla homepage.
- [x] 3.2 Implementare il controllo immediato e distanziato dello stato, senza credenziali e senza seguire redirect; con risposte simulate verificare JSON valido, HTTP 200 con pagina intermedia, redirect, errori, contenuto inatteso e rete assente.
- [x] 3.3 Limitare la verifica a 120 secondi effettivi, interrompere richieste e tentativi allo scadere e offrire «Riprova»; verificare con orologi e rete simulati timeout, risposta tardiva, ripresa dopo sospensione della pagina e nuovo ciclo.
- [x] 3.4 Documentare configurazione della pagina e significato dello stato; verificare che la documentazione distingua risposta dell'app e disponibilità del database.

## 4. Controllo stagionale Render

- [x] 4.1 Preparare un controllo indipendente che invii una `GET` alla homepage con tempi limitati, senza credenziali né corpi di risposta nei log; con rete simulata verificare successo del contatto, risposta intermedia, errore e timeout senza dichiarare pronta l'app.
- [x] 4.2 Implementare la guardia `Europe/Rome` prima di ogni tentativo; verificare con orari inventati 1° gennaio, 29 febbraio bisestile, 30 e 31 agosto, 07:59, 08:00, 21:50, 22:00, cambio ora legale e job o tentativi ritardati.
- [x] 4.3 Preparare un workflow separato con programmazione di copertura ogni 10 minuti e permessi minimi; verificare staticamente che tutte le finestre italiane siano coperte e che il workflow Supabase resti invariato.
- [x] 4.4 Documentare fascia, ritardi possibili, quote stimate, esiti e disattivazione; verificare che siano distinti contatto, app pronta e disponibilità Supabase.

## 5. Verifica complessiva

- [x] 5.1 Eseguire le verifiche pertinenti nell'ambiente isolato e controllare che i collegamenti esistenti mantengano le loro destinazioni; riportare comandi, risultati e limiti senza chiamate reali.
- [x] 5.2 Riesaminare coerenza di proposta, specifiche, progetto, documentazione e comportamento implementato; segnalare eventuali differenze prima della revisione umana.

## Workflow follow-up

- Richiedere conferma esplicita separata prima di pubblicare o attivare il workflow, creare o modificare servizi, eseguire deploy o effettuare chiamate reali.
- Dopo revisione e completamento, valutare con l'utente l'aggiornamento delle specifiche principali e l'archiviazione della modifica.
