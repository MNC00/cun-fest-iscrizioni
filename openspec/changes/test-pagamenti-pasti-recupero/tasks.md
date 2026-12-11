# Tasks

## 1. Preparazione sicura

- [x] 1.1 Verificare che runner, configurazione, database e servizi siano isolati e che le fixture usino solo dati inventati; documentare il comando sicuro e i limiti prima di avviare app o test.

## 2. Prezzi e pasti

- [x] 2.1 Aggiungere ed eseguire prove con importi attesi calcolati indipendentemente per solo pranzo, soggiorno con notti e pasti, tariffe per evento e fascia, fallback, sconto giovani ai limiti, tetto, tariffa mancante e combinazione di eventi; documentare i casi e segnalare ogni discrepanza.
- [x] 2.2 Aggiungere ed eseguire prove del report pasti per stati inclusi ed esclusi, estremi dei pasti, filtro per evento e giorni senza pasti secondo le specifiche; verificare i conteggi esatti e documentare i casi.

## 3. Pagamenti

- [x] 3.1 Aggiungere ed eseguire prove isolate su prezzo non noto, prezzo zero, importo dovuto e stato iniziale; controllare i dati salvati e documentare i casi.
- [x] 3.2 Aggiungere ed eseguire prove sulla registrazione di un pagamento fittizio, importo e stato salvati, accesso negato e identificativo inesistente, senza gestire ricevute; documentare casi e risultati.

## 4. Errori e recupero locale

- [x] 4.1 Simulare ed eseguire prove di tariffa mancante, errore prima del salvataggio e conferma email simulata fallita dopo il salvataggio; verificare avvisi o registri disponibili e consistenza dei dati, documentando cosa è osservabile.
- [x] 4.2 Provare con un database temporaneo di soli dati inventati il recupero dopo una transazione interrotta e la riapertura di una connessione indipendente; verificare dati confermati e assenza di modifiche parziali senza leggere o creare backup, e documentare i limiti.

## 5. Verifica complessiva

- [x] 5.1 Eseguire i test mirati, il controllo dei tipi e la suite browser ordinaria in ambiente isolato e fresco, senza attivare il traffico o gestire ricevute; riferire comandi, esiti, difetti e limiti del sito pubblico.

## Workflow follow-up

- Dopo i risultati chiedere separatamente all'utente se pubblicare su GitHub le modifiche in sospeso; non pubblicare senza conferma.
