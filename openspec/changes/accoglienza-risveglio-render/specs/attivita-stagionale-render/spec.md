# Spec Delta

## Purpose

Ridurre la probabilità che il web service Render si sospenda nei momenti concordati, senza modificarne il controllo Supabase.

## ADDED Requirements

### Requirement: Programmazione stagionale dei ping

Il sistema MUST programmare una richiesta ogni 10 minuti dal 1° gennaio al 30 agosto inclusi, nella fascia dalle 08:00 incluse alle 22:00 escluse del fuso `Europe/Rome`. I ritardi o la mancata esecuzione del fornitore restano possibili.

#### Scenario: Prima e ultima esecuzione della fascia

- **WHEN** si verificano gli orari programmati delle 08:00 e delle 21:50 in un giorno del periodo attivo
- **THEN** il sistema tenta di avviare un ping per ciascun orario

#### Scenario: Date di confine e anno bisestile

- **WHEN** si verifica un orario programmato il 1° gennaio, il 29 febbraio di un anno bisestile o il 30 agosto
- **THEN** il sistema tenta di avviare un ping

### Requirement: Guardia su data e ora effettive

Il sistema MUST verificare la data e l'ora italiane prima di ogni richiesta programmata, inclusi eventuali tentativi successivi, e MUST NOT avviare richieste fuori dalla finestra consentita.

#### Scenario: Job ritardato oltre la fascia

- **WHEN** un job programmato viene eseguito alle 22:00 o successivamente
- **THEN** non avvia richieste a Render

#### Scenario: Job ritardato oltre la stagione

- **WHEN** un job programmato viene eseguito il 31 agosto
- **THEN** non avvia richieste a Render

#### Scenario: Fine della finestra durante un controllo

- **WHEN** un tentativo non riesce e la finestra termina prima di un eventuale nuovo tentativo
- **THEN** il sistema non avvia ulteriori richieste e non dichiara riuscito il controllo fallito

### Requirement: Ping senza accesso al database

Il ping programmato MUST usare una richiesta di sola lettura alla pagina principale dell'app, che nel codice attuale non legge il database. MUST NOT inviare moduli o modificare dati, né cambiare la programmazione del controllo Supabase.

#### Scenario: Ping effettuato

- **WHEN** il controllo invia una richiesta programmata
- **THEN** non invia dati di iscrizione e non richiede la pagina di iscrizione o credenziali Supabase

### Requirement: Esito e protezione delle informazioni

Il controllo MUST usare attese limitate e segnalare gli errori senza registrare credenziali, risposte complete o dati personali. Una risposta intermedia di Render MUST NOT essere dichiarata prova che l'app o il database siano pronti.

#### Scenario: Risposta di avvio

- **WHEN** il ping riceve la pagina di avvio di Render
- **THEN** non registra che l'app o il database siano pronti

#### Scenario: Errore o timeout

- **WHEN** una richiesta non può essere effettuata entro i limiti previsti
- **THEN** il job segnala un esito riconoscibile senza stampare il corpo della risposta
