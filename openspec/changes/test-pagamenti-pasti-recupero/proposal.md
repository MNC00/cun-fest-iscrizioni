# Proposal

## Why

Le prove locali svolte finora non coprono abbastanza i calcoli economici, i pasti e le operazioni di pagamento. Occorre anche capire quali errori sono riconoscibili e se i dati inventati possono essere recuperati in una prova isolata, senza confondere tale prova con il ripristino del sito pubblico.

## What Changes

- Ampliare i test locali di importi, sconti, tariffe, conteggi pasti e registrazione dei pagamenti, includendo casi limite e verifiche dei dati effettivamente salvati.
- Simulare errori e interruzioni significativi per iscrizioni e pagamenti, controllando messaggi o registrazioni osservabili e consistenza dei dati.
- Provare un recupero su dati esclusivamente inventati e isolati, distinguendo il risultato da una verifica di backup o ripristino dell'ambiente pubblico.
- Documentare casi, risultati, comandi e limiti; se emerge un difetto, fermarsi e concordare separatamente eventuali correzioni applicative.
- Non accedere a database, backup, ricevute o servizi reali; non inviare email, pubblicare o attivare servizi. Chiedere separatamente prima di pubblicare su GitHub.

## Capabilities

### New Capabilities

Nessuna: sono prove e documentazione, non nuove funzioni applicative.

### Modified Capabilities

Nessuna: non si cambiano le regole esistenti di iscrizioni, pasti o pagamenti.

## Impact

- Test Python isolati, test browser locali e relativa documentazione, riutilizzando gli strumenti presenti.
- Nessun intervento previsto sul codice applicativo, sui dati reali o sulle specifiche principali.
- Le prove locali non chiudono la verifica di monitoraggio e ripristino dell'ambiente pubblico.
