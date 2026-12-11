# Proposal

## Why

Servono prove ripetibili che usino il sito come una famiglia, coprendo più percorsi e condizioni di errore senza realizzare un'infrastruttura per agenti autonomi.

## What Changes

- Preparare test Playwright per iscrizione singola, iscrizione familiare e annullamento pubblico quando è disponibile un link di prova.
- Ampliare i test funzionali locali a validazioni e combinazioni di date, eventi, partecipanti e pasti, estensione del nucleo e casi di annullamento pertinenti, sulla base dei comportamenti esistenti.
- Riutilizzare le dipendenze già installate, senza agenti, MCP, nuove integrazioni o test di carico.
- Usare esclusivamente dati inventati e un ambiente verificato come isolato prima di avviare app o test. Non inviare email reali, non modificare database o servizi esterni senza conferma esplicita.
- Non modificare comportamenti dell'applicazione o cancellare l'edizione di prova.

## Capabilities

### New Capabilities

Nessuna: sono test di comportamenti esistenti, non nuove funzionalità.

### Modified Capabilities

Nessuna: le regole applicative rimangono invariate.

## Impact

- Test e documentazione nella cartella di sviluppo browser già predisposta.
- Nessun intervento su produzione, database, servizi esterni o invio email durante la preparazione.
- La precedente proposta per l'agente resta sospesa e non va applicata.
