# Proposal

## Why

Quando il report pasti non contiene righe, la pagina attribuisce il risultato all'assenza di partecipanti attivi con date valide. La spiegazione può essere fuorviante: il report include anche iscrizioni `Da_calcolare` e le righe dipendono anche dai periodi configurati.

## What Changes

- Mostrare un messaggio neutro e concordato quando il report non contiene righe.
- Verificare con dati inventati il messaggio nel caso vuoto e la sua assenza quando sono presenti righe.
- Lasciare invariati calcolo dei pasti, filtri, esportazione CSV e autenticazione.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `report-pasti`: specificare il messaggio mostrato nella pagina quando il report è vuoto.

## Impact

- La modifica applicativa prevista riguarda `templates/report_pasti.html` e i relativi test locali.
- Non sono previste nuove dipendenze, modifiche al database o interazioni con servizi esterni.
