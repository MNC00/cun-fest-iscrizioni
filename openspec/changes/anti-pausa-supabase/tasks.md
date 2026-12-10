# Tasks

## 1. Preparazione

- [x] 1.1 Concordare gli orari italiani, i limiti di attesa e tentativi e la modalità di segnalazione; verificare che siano compatibili con frequenza e periodo approvati.
- [x] 1.2 Verificare visibilità della repository, quote e possibili costi con informazioni non riservate, senza attivare Actions o servizi a pagamento; riferire i limiti all'utente.
- [x] 1.3 Predisporre prove locali con dati inventati e rete bloccata o risposte simulate; verificare che non possano raggiungere servizi reali prima di eseguirle.

## 2. Programmazione e controllo

- [x] 2.1 Preparare il workflow per tre controlli giornalieri stagionali e la guardia sulla data effettiva; verificare con date simulate inizio e fine inclusi, fuori periodo, anno bisestile e fuso italiano.
- [x] 2.2 Preparare il controllo della pagina di iscrizione con attese limitate, verifica della risposta dell'app ed errori espliciti; verificare con risposte simulate successo, pagina di risveglio, errore database, redirect inatteso e timeout.
- [x] 2.3 Verificare nelle prove simulate che il controllo non effettui scritture, non registri risposte o credenziali e usi i soli permessi necessari.
- [x] 2.4 Documentare periodo, costi e limiti, consultazione degli esiti e ripristino manuale di Supabase; verificare la coerenza con le scelte approvate.

## 3. Revisione integrata

- [x] 3.1 Eseguire i test pertinenti dopo il precontrollo, validare la modifica OpenSpec e rivedere il diff; riferire risultati e limiti senza chiamare servizi reali.

## 4. Avvio manuale controllato

- [x] 4.1 Aggiungere l'avvio manuale con conferma fuori stagione disattivata per impostazione iniziale; applicare la deroga soltanto a un evento manuale esplicitamente confermato.
- [x] 4.2 Verificare con date e risposte simulate gli avvii manuali in stagione e fuori stagione, con e senza conferma, e l'impossibilità per gli avvii programmati di usare la deroga; mantenere i controlli prima di ogni tentativo.
- [x] 4.3 Aggiornare la guida con l'uso del pulsante, la conferma fuori stagione, i rischi e i limiti; eseguire le verifiche locali isolate e validare OpenSpec senza chiamate reali.

## Workflow follow-up

- Presentare il risultato e ottenere una conferma separata prima di pubblicare o attivare il workflow e prima di chiamate ai servizi reali.
- Dopo la revisione dell'utente, concordare sincronizzazione e archiviazione delle specifiche.
