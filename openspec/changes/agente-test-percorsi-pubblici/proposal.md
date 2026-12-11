# Proposal

## Why

Prima dell'apertura pubblica serve esercitare i percorsi effettivamente disponibili a famiglie e partecipanti, anche con combinazioni e condizioni limite che i test simulati esistenti non coprono attraverso un browser. Le prove devono essere ripetibili e non devono coinvolgere dati o sistemi reali per errore.

## What Changes

- Predisporre un agente di esplorazione e test browser adattando gli agenti ufficiali Playwright per VS Code, senza accesso diretto al browser e con una skill di progetto e verifiche ripetibili dei percorsi pubblici tramite un'interfaccia controllata.
- Coprire iscrizione di singoli e nuclei, aggiunta a un nucleo esistente, validazione, annullamento tramite link e caricamento di ricevute fittizie quando consentito. La modifica di iscrizioni esistenti è attualmente un percorso operatore autenticato, non self-service, ed è esclusa.
- Stabilire controlli verificabili su destinazione, isolamento, dati inventati, numero di invii e arresto sicuro; separare la preparazione dall'autorizzazione alle prove effettive.
- Produrre risultati comprensibili, distinguendo prove riuscite, fallimenti, casi non eseguiti e integrazioni simulate; le modifiche automatiche ai test richiedono revisione.
- Non cambiare le regole applicative, eseguire prove di carico o sicurezza, cancellare edizioni, né attivare servizi o installare strumenti senza conferma.

## Capabilities

### New Capabilities

- `test-percorsi-pubblici`: esecuzione controllata e rendicontazione delle prove browser sui percorsi pubblici.

### Modified Capabilities

Nessuna: i requisiti dell'applicazione restano invariati.

## Impact

- Nuova configurazione e dipendenze di sviluppo Playwright, test browser TypeScript separati dai test Python, istruzioni per agente e documentazione di utilizzo.
- La futura esecuzione può coinvolgere database, Gmail, Supabase Storage e Drive; è subordinata alla verifica di isolamento e alle autorizzazioni appropriate, senza leggere credenziali o dati personali.
- La suite Python isolata esistente non avvia il server e non costituisce da sola un ambiente browser isolato.
