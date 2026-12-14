# Proposal

## Why

Il modulo non adatta le scelte del pasto di partenza alla data selezionata e propone il pernottamento domenicale senza indicare che serve a restare per aiutare con lo smontaggio. Rendere le opzioni coerenti con l’ultimo giorno disponibile e chiarire il motivo del pernottamento riduce scelte non applicabili e rende esplicita la richiesta di aiuto.

## What Changes

- Nei moduli pubblico e operatore, mostrare la richiesta di pernottamento a Bosco solo quando la data di partenza coincide con l’ultima data ammessa dagli eventi selezionati.
- Sostituire l’etichetta con «Resto a Bosco domenica sera per dare una mano a smontare e sistemare lunedì».
- Per una partenza precedente all’ultima data ammessa, offrire come pasto di partenza «Prima di colazione», «Colazione», «Pranzo», «Cena» e «Dopo cena». Per l’ultimo giorno, offrire solo «Prima di colazione», «Colazione» e «Pranzo». L’elenco non include «Nessuno».
- Quando la data viene impostata sull’ultimo giorno e il pasto scelto non è più disponibile, impostare «Pranzo». Quando la partenza non è più l’ultimo giorno, nascondere e deselezionare la richiesta di pernottamento e cancellare la relativa scelta della cena.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `iscrizioni`: definisce le opzioni del pasto di partenza e la disponibilità della richiesta di pernottamento in funzione dell’ultima data ammessa, nei moduli pubblico e operatore.

## Impact

- Interfaccia pubblica: `templates/form_iscrizione.html` e `static/js/form_iscrizione.js`.
- Modifica operatore: `templates/modifica_iscrizione.html`.
- Comportamento condiviso delle date: `static/js/vincoli_date.js`.
- Specifica comportamentale: `openspec/specs/iscrizioni/spec.md`.
- Test browser di iscrizione e modifica operatore.
- Nessuna modifica prevista a API, modello dati o iscrizioni già salvate; la data massima deriva dai periodi degli eventi selezionati già disponibili nel modulo.
