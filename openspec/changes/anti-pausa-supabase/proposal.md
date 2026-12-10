# Proposal

## Why

Un progetto Supabase gratuito può essere messo in pausa per scarsa attività del database. Durante la stagione delle iscrizioni si vuole ridurre questa possibilità senza mantenere Render continuamente attivo.

## What Changes

- Proporre un controllo automatico tramite GitHub Actions tre volte al giorno, dal 1° gennaio al 30 agosto inclusi, ogni anno.
- Consentire l'avvio manuale da GitHub Actions; fuori stagione richiedere una conferma esplicita per ogni esecuzione.
- Usare l'ora italiana e segnalare i controlli falliti, senza presentare la risposta di risveglio di Render come prova di accesso al database.
- Prevedere il ripristino manuale di Supabase se è già in pausa; l'automazione non garantisce di impedirne la pausa.
- Non effettuare controlli programmati fuori periodo né controlli manuali fuori periodo senza conferma; non introdurre chiamate frequenti per mantenere sveglio Render.

## Capabilities

### New Capabilities

- `controllo-stagionale-database`: controlli stagionali dell'accesso al database e segnalazione degli esiti.

### Modified Capabilities

Nessuna: i requisiti esistenti di iscrizione e report pasti restano invariati.

## Impact

- Un futuro workflow GitHub Actions e documentazione per configurazione, costi, verifica degli esiti e ripristino manuale.
- L'approccio proposto usa una pagina già esistente che legge il database; deve essere verificato senza aggiungere credenziali o esporre dati personali nei log.
- Non sono incluse schermate per le date, avvisi grafici di caricamento, deploy, modifiche al database o attivazione di servizi a pagamento.
- La creazione della proposta non attiva Actions né autorizza chiamate ai servizi reali.
