# Proposal

## Why

Nel modulo pubblico il partecipante viene creato dinamicamente e la sua inizializzazione può interrompersi se il browser usa una versione in cache non aggiornata del JavaScript condiviso. Il risultato è un modulo senza partecipanti e con il pulsante di aggiunta inefficace; il flusso deve invece essere immediatamente utilizzabile e rispettare il tipo di iscrizione scelto.

## What Changes

- Mostrare un partecipante compilabile appena si apre il modulo, senza richiedere un clic su «Aggiungi partecipante».
- Nell'iscrizione singola mantenere un solo partecipante e nascondere l'aggiunta di altri; non permettere di rimuovere l'unico partecipante.
- Nei tipi «Nucleo familiare» e «Aggiungi persone a un nucleo già iscritto» consentire l'aggiunta di più partecipanti, mantenendone almeno uno.
- Aggiornare la versione cache del JavaScript condiviso nei moduli che lo caricano, affinché il browser riceva l'implementazione richiesta dall'inizializzazione dei partecipanti.
- Aggiungere verifiche browser per l'inizializzazione e per i limiti di aggiunta/rimozione nei diversi tipi di iscrizione.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `iscrizioni`: definisce il partecipante iniziale e il numero di partecipanti consentito in base al tipo di iscrizione.

## Impact

- Modulo pubblico: `templates/form_iscrizione.html` e `static/js/form_iscrizione.js`.
- Cache del controllo JavaScript condiviso: `templates/form_iscrizione.html` e `templates/modifica_iscrizione.html`.
- Test browser in `browser-tests/`.
- Nessuna modifica prevista a API, modello dati, iscrizioni salvate o invio email.
