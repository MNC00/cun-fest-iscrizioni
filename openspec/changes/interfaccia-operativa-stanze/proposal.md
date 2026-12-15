# Proposal

## Why

La gestione delle stanze funziona, ma la configurazione ripetitiva e le pagine molto lunghe rendono difficile mantenere il contesto e lavorare rapidamente. Gli operatori organizzano il lavoro per edificio e hanno bisogno di una visione d'insieme e di dettagli facilmente consultabili anche da telefono.

## What Changes

- Introdurre una sintesi tabellare per edificio e notte, con persone ancora da sistemare e criticità raggiungibili dai rispettivi dettagli.
- Organizzare la consultazione e le operazioni in pagine dedicate agli edifici, con piani e stanze in tabelle.
- Consentire l'assegnazione sia partendo dalla stanza sia dalla persona o dal nucleo, mantenendo controlli e conferme esistenti.
- Velocizzare la configurazione con creazione multipla per piano e capienza, numerazione configurabile e anteprima modificabile.
- Copiare gli edifici mancanti da una precedente edizione senza copiarne indisponibilità o assegnazioni; bloccare le assegnazioni nei nuovi edifici fino alla verifica da parte di un amministratore, edificio per edificio.
- Rendere i percorsi utilizzabili da computer, tablet e telefono e verificarli su un prototipo con dati inventati.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `gestione-stanze`: sintesi e navigazione per edificio, percorsi di assegnazione, configurazione multipla e riutilizzo verificato della struttura.

## Impact

- Interfaccia operatori e amministratori, template, eventuali componenti JavaScript, route e servizi di gestione delle stanze.
- Possibili modifiche alle operazioni di configurazione e copia tra edizioni; necessità di preservare autorizzazioni, isolamento dei dati, concorrenza e controlli di assegnazione.
- Nessuna modifica prevista alle regole di iscrizione, ai pagamenti o ai servizi esterni; non sono richieste nuove dipendenze in questa fase.
- Le specifiche principali e l'eventuale rilascio saranno aggiornati solo dopo conferma dell'utente.
