# Tasks

## 1. Selezione e permessi

- [x] 1.1 Definire la selezione condivisa per edizione, partecipante e referente, con controlli server per edizione attiva e storico; verificare isolamento tra edizioni, accessi diretti e ruoli revocati con dati inventati.
- [x] 1.2 Implementare e validare ricerche nominative separate e filtri combinabili per evento, stato iscrizione, pagamento, provenienza, date ed età; verificare intervalli inclusivi, età alla data di arrivo, valori mancanti, pagamenti multipli e input non validi.
- [x] 1.3 Implementare ordinamenti crescenti e decrescenti e contatori sui soli risultati, incluse le iscrizioni annullate quando visualizzate; verificare stabilità, famiglie parzialmente corrispondenti e combinazioni di filtri.

## 2. Dashboard e storico

- [x] 2.1 Integrare ricerche, filtri, ordinamenti e contatori nella dashboard dell'edizione attiva senza perdere le azioni esistenti; verificare risultati, azioni e visualizzazione su schermi ridotti.
- [x] 2.2 Integrare gli stessi strumenti nello storico riservato agli amministratori, mantenendo la sola lettura; verificare accessi diretti, assenza di modifiche e separazione tra edizioni.

## 3. Esportazione Excel

- [x] 3.1 Chiedere conferma per aggiungere e installare la dipendenza Excel scelta; dopo l'eventuale autorizzazione, aggiornare la dipendenza e verificarne la disponibilità nell'ambiente di test isolato.
- [x] 3.2 Implementare selezione dei soli pernottanti non annullati, esclusione e conteggio dei casi con date non determinabili e avvisi sui dati mancanti; verificare date uguali, invertite, assenti e `notti_calcolate` assente.
- [x] 3.3 Generare e scaricare l'Excel in memoria con le quattro colonne concordate, completo o filtrato e senza formule eseguibili; verificare il contenuto effettivo del file con dati inventati e i permessi anche per URL diretti.
- [x] 3.4 Mostrare i due download e gli avvisi nella dashboard e nello storico autorizzato; aggiornare la guida d'uso con limiti, gestione offline e protezione dei file scaricati, verificando la coerenza con l'interfaccia.

## 4. Integrazione

- [x] 4.1 Eseguire i test mirati e la suite locale appropriata dopo aver verificato isolamento di database e servizi, usando solo dati inventati; riportare risultati e limiti.
- [x] 4.2 Validare la modifica OpenSpec in modalità strict e controllare il diff; distinguere ciò che è verificato localmente dalle verifiche e autorizzazioni necessarie per pubblicazione e servizi reali.
