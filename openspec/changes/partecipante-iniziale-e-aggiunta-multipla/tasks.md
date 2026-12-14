# Tasks

## 1. Inizializzazione del partecipante e cache

- [x] 1.1 Incrementare la versione cache di `vincoli_date.js` nei template pubblico e operatore; aggiungere un test browser che apra il modulo e verifichi un partecipante visibile prima di qualsiasi clic e l'assenza di errori di inizializzazione.

## 2. Numero di partecipanti per tipo

- [x] 2.1 Aggiornare i controlli di aggiunta e rimozione per mantenere sempre almeno un partecipante, consentendo blocchi multipli per nucleo familiare ed estensione e uno solo per iscrizione singola; verificare con test browser aggiunta, rimozione e cambio del tipo.

## 3. Verifica integrata

- [x] 3.1 Eseguire `npm run build`, i test browser pertinenti in `browser-tests` con `CUN_TEST_ISOLATO=confermato` e `openspec validate partecipante-iniziale-e-aggiunta-multipla --strict --no-interactive`; confermare che tutti i test usano dati inventati e servizi isolati.
