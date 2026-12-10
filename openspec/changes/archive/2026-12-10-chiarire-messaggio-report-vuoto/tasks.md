# Tasks

## 1. Preparazione sicura

- [x] 1.1 Esaminare il comando e le dipendenze del test di rendering e verificare che configurazione, database e servizi esterni non siano coinvolti; se non è verificabile, fermarsi e riferire il limite.

## 2. Messaggio e verifiche

- [x] 2.1 Aggiungere test di rendering con contesto inventato per un report senza righe e uno con righe; verificare che il caso vuoto rilevi il messaggio attuale non conforme.
- [x] 2.2 Sostituire il messaggio nel solo ramo vuoto del template e verificare che entrambi i test passino senza avviare l'app o contattare servizi reali.
- [x] 2.3 Validare rigorosamente la modifica OpenSpec e rivedere il diff per confermare che calcoli, filtri, CSV e autenticazione non siano cambiati.

## Workflow follow-up

- Presentare risultati e limiti all'utente; archiviare la modifica e aggiornare la specifica principale solo dopo revisione e conferma.
