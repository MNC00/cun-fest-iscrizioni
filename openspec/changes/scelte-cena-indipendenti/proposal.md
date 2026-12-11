# Proposal

## Why

Nel modulo familiare, la scelta della cena della domenica di una persona può cancellare quella di un'altra. Il problema è stato riprodotto con un test browser locale e può causare la registrazione di scelte incomplete.

## What Changes

- Rendere indipendente la scelta della cena per ciascun partecipante.
- Verificare che le scelte visibili siano inviate per le rispettive persone e che il comportamento per una persona singola rimanga invariato.
- Ripetere le verifiche locali con dati inventati ed email simulate; non modificare iscrizioni già salvate.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `iscrizioni`: scelta indipendente della cena domenicale per ogni partecipante nel modulo pubblico.

## Impact

- Modulo pubblico e test browser locali; nessuna modifica prevista a database, prezzi, servizi esterni o invio email.
- Le iscrizioni già registrate non vengono modificate né corrette automaticamente.
