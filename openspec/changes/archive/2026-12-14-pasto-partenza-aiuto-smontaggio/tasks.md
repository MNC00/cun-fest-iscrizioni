# Tasks

## 1. Modulo pubblico e controllo condiviso

- [x] 1.1 Aggiornare `static/js/vincoli_date.js` per sincronizzare pasto di partenza e richiesta di pernottamento con la data massima, richiamando l’aggiornamento all’avvio e dopo i cambi di data/eventi; verificare i casi limite con i test browser del modulo pubblico.
- [x] 1.2 Aggiornare `templates/form_iscrizione.html` e `static/js/form_iscrizione.js` con le opzioni e l’etichetta concordate, preservando il versionamento cache corrente e le modifiche locali; aggiungere test browser per entrambe le liste, il reset a «Pranzo» e la deselezione del flag quando si lascia l’ultimo giorno, verificando con `npm test -- src/iscrizione.spec.ts` nell’ambiente isolato.

## 2. Modifica operatore

- [x] 2.1 Integrare il comportamento condiviso in `templates/modifica_iscrizione.html`, escludere «Nessuno» dalle nuove scelte senza alterare al caricamento i valori storici, e aggiungere test browser per opzioni, visibilità/reset della checkbox e compatibilità legacy; verificare con `npm test -- src/modifica_iscrizione.spec.ts` nell’ambiente isolato.

## 3. Verifica integrata

- [x] 3.1 Verificare compilazione TypeScript e test browser mirati con `npm run build` e `npm test -- src/iscrizione.spec.ts src/modifica_iscrizione.spec.ts` da `browser-tests`, dopo aver confermato `CUN_TEST_URL` su `127.0.0.1` e `CUN_TEST_ISOLATO=confermato`; eseguire `openspec validate pasto-partenza-aiuto-smontaggio --strict --no-interactive` dalla radice.
