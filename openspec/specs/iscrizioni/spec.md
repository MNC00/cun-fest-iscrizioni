# Iscrizioni

## Purpose

Descrivere la registrazione di un nuovo nucleo familiare, il tentativo di calcolo dei prezzi e la conferma dell'invio.

## Requirements

### Requirement: Registrazione di un nuovo nucleo

Per una richiesta valida di nuovo nucleo elaborata con successo, il sistema MUST registrare il nucleo e i suoi partecipanti e tentare di calcolare il prezzo di ciascuno.

**Fonti:** [codice](../../../app/main.py), [documentazione](../../../ARCHITECTURE.md), [test simulato](../../../tests/test_signup_flow.py), perimetro confermato dall'utente. Il test non verifica un database reale.

#### Scenario: Registrazione elaborata con successo

- **WHEN** viene inviata una richiesta valida per un nuovo nucleo e la registrazione viene completata
- **THEN** il nucleo e i partecipanti sono registrati e viene tentato il calcolo del prezzo per ciascun partecipante

### Requirement: Tariffa mancante

Se una tariffa mancante impedisce il calcolo del prezzo di un partecipante, il sistema MUST conservare l'iscrizione già registrata e continuare a elaborare gli altri partecipanti.

**Fonti:** [codice](../../../app/main.py), [documentazione](../../../ARCHITECTURE.md), [test simulato](../../../tests/test_signup_flow.py), perimetro confermato dall'utente. Il test sostituisce il database e il calcolo.

#### Scenario: Tariffa mancante per un partecipante

- **WHEN** il prezzo di un partecipante non è calcolabile per una tariffa mancante
- **THEN** l'iscrizione già registrata non viene annullata e l'elaborazione degli altri partecipanti continua

### Requirement: Conferma dell'invio familiare

Il sistema MUST tentare una sola email di conferma per l'invio familiare e non annullare l'iscrizione già registrata se l'invio fallisce.

**Fonti:** [codice](../../../app/main.py), [documentazione](../../../ARCHITECTURE.md), [test simulato](../../../tests/test_signup_flow.py), perimetro confermato dall'utente. Il test verifica la chiamata simulata, non la consegna o il caso di errore.

#### Scenario: Tentativo di conferma per il nucleo

- **WHEN** l'elaborazione dei partecipanti dell'invio è terminata
- **THEN** il sistema tenta una sola email di conferma per il nucleo

#### Scenario: Invio della conferma fallito

- **WHEN** il tentativo di invio della conferma fallisce
- **THEN** l'iscrizione già registrata non viene annullata
