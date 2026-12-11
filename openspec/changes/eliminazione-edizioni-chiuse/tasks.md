# Tasks

## 1. Inventario e protezioni

- [x] 1.1 Definire e implementare l'inventario dei dati e dei log attribuibili tramite identificativi tipizzati; verificare con dati inventati che log ambigui e record di altre edizioni restino intatti.
- [x] 1.2 Implementare i controlli preventivi su collegamenti, percorsi e operazioni pendenti; verificare che incongruenze e operazioni incerte blocchino ogni cancellazione.
- [x] 1.3 Preparare un riepilogo identificato per ID e anno, visibile solo ad amministratori attivi; verificare anche edizioni con lo stesso anno e accessi diretti non autorizzati.
- [x] 1.4 Richiedere token valido e anno digitato, rifiutando edizioni attive e bozze; verificare richieste false, ruoli revocati e conferme errate senza effetti.

## 2. Storage e ripresa

- [x] 2.1 Implementare stato persistente per procedura e singoli file, esclusione delle richieste concorrenti e recupero dopo riavvio; verificare con test isolati che un solo processo avvii la cancellazione.
- [x] 2.2 Eliminare i file Storage uno alla volta, registrando l'esito prima di passare al successivo; verificare successi, errori, timeout e interruzioni con servizio simulato.
- [x] 2.3 Implementare verifica protetta degli esiti incerti e ripresa esplicita, senza retry automatici; verificare attestazione, autorizzazioni e conservazione dei successi precedenti.
- [x] 2.4 Verificare e gestire la semantica delle risposte Storage, distinguendo file assente da configurazione errata; coprire i casi con risposte simulate, senza contattare servizi reali.
- [x] 2.5 Verificare esplicitamente lo stato `DISABLED` del versionamento prima dell'avvio, della ripresa, di ogni file e della finalizzazione; testare stati attivo, sospeso, assente, errore e variazioni con risposte simulate.

## 3. Finalizzazione e interfaccia

- [x] 3.1 Eliminare i dati e i registri attribuibili in una transazione finale, dopo la conferma dei file; verificare rollback SQL, ripresa e conservazione delle altre edizioni.
- [x] 3.2 Mostrare avanzamento, esiti parziali e limiti di Drive, backup, esportazioni, messaggi e rimborsi; verificare che nessuna risposta dichiari un successo completo in caso di incertezza.
- [x] 3.3 Aggiornare la guida amministrativa con conferma, gestione manuale Drive, log non attribuibili e procedura di verifica degli errori; controllare coerenza con l'interfaccia e le specifiche.
- [x] 3.4 Preparare l'eventuale migrazione per lo stato persistente e istruzioni di distribuzione e ripristino; verificare schema e migrazione solo su database isolato con dati inventati.

## 4. Integrazione e specifiche

- [x] 4.1 Confrontare e, previa conferma dell'utente, riconciliare la specifica della precedente modifica `gestione-edizioni-storico` con l'eccezione di cancellazione completa; verificare che le modifiche individuali dello storico restino vietate.
- [x] 4.2 Eseguire i test locali isolati e le prove PostgreSQL necessarie su ambiente temporaneo isolato, verificando concorrenza, interruzioni e assenza di accessi a servizi reali.
- [x] 4.3 Validare la modifica OpenSpec in modalità strict e controllare il diff; riportare risultati, limiti e necessità di autorizzazione separata per database reale e pubblicazione.
