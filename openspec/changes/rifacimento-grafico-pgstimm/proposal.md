# Proposal

## Why

L'interfaccia attuale usa componenti e colori generici. Il progetto necessita di un'identità visiva coerente con PgSTIMM, accogliente e leggibile, senza cambiare il funzionamento dell'app.

## What Changes

- Rinnovare l'aspetto delle pagine pubbliche e dell'area operatori, procedendo per passi e mantenendo navigazione e funzionalità.
- Usare il logo originale fornito dall'utente, il blu ricavato dall'immagine e la dicitura `PgSTIMM` nei testi esterni al logo.
- Rivedere insieme il risultato grafico, inclusa l'area operatori, e verificare presentazione, adattamento agli schermi e interazioni esistenti con dati inventati.
- Non modificare regole di iscrizione, pasti o pagamenti, autenticazione, database, servizi esterni o permessi.

## Capabilities

### New Capabilities

- `identita-visiva`: identità grafica condivisa, leggibilità e adattamento delle pagine pubbliche e degli operatori.

### Modified Capabilities

Nessuna: le specifiche esistenti sulle iscrizioni e sul report pasti restano valide e non cambiano nei requisiti funzionali.

## Impact

- Pagine Jinja in `templates/`, stili condivisi in `static/css/style.css` e risorse grafiche locali; eventuali modifiche ai test e alla documentazione direttamente interessata.
- Le pagine usano già Bootstrap; non sono previste nuove dipendenze o integrazioni.
- Le verifiche saranno locali e con dati inventati, senza accedere a sistemi reali.
