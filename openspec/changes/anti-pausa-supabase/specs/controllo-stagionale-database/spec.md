# Spec Delta

## Purpose

Ridurre il rischio di pausa del database nella stagione delle iscrizioni tramite controlli programmati e riconoscibili.

## ADDED Requirements

### Requirement: Programmazione stagionale

Il sistema MUST programmare tre controlli al giorno dal 1° gennaio al 30 agosto inclusi, ogni anno, usando il fuso orario `Europe/Rome`. Le esecuzioni possono subire ritardi o non essere avviate dal fornitore.

#### Scenario: Giorno nel periodo attivo

- **WHEN** si verifica un orario programmato il 15 giugno
- **THEN** il sistema tenta di avviare un controllo del database

#### Scenario: Data finale inclusa

- **WHEN** si verifica un orario programmato il 30 agosto
- **THEN** il sistema tenta di avviare un controllo del database

#### Scenario: Esecuzione fuori periodo

- **WHEN** un'esecuzione programmata viene avviata o ritardata fuori dal periodo attivo
- **THEN** non effettua richieste a Render o Supabase

### Requirement: Esito attendibile del controllo

Il controllo MUST segnalare successo soltanto se verifica che l'applicazione abbia elaborato una richiesta che legge il database.

#### Scenario: Applicazione e database raggiungibili

- **WHEN** l'applicazione completa correttamente la lettura del database per il controllo
- **THEN** l'esecuzione registra un esito positivo

#### Scenario: Render in fase di risveglio

- **WHEN** la risposta proviene dalla pagina di risveglio di Render anziché dall'applicazione
- **THEN** il controllo non registra un esito positivo

#### Scenario: Database non disponibile

- **WHEN** la lettura del database non riesce o il controllo non può accertarla entro il tempo previsto
- **THEN** l'esecuzione termina con un errore riconoscibile nei risultati di GitHub Actions

### Requirement: Protezione dei dati nei controlli

Il controllo MUST evitare scritture sul database e MUST NOT registrare credenziali, risposte complete o dati personali nei log.

#### Scenario: Controllo eseguito

- **WHEN** il controllo riceve una risposta dall'applicazione
- **THEN** nei log registra solo informazioni diagnostiche necessarie, senza il corpo della risposta

### Requirement: Ripristino manuale

Il sistema MUST NOT riattivare automaticamente un progetto Supabase già in pausa; la documentazione MUST indicare il ripristino manuale e i limiti del controllo.

#### Scenario: Progetto già in pausa

- **WHEN** Supabase è già in pausa all'avvio della stagione
- **THEN** il controllo segnala il fallimento e l'utente può ripristinare il progetto dal pannello Supabase
