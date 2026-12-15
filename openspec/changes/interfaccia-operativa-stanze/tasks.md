# Tasks

## 1. Prototipo e percorsi

- [x] 1.1 Preparare un prototipo navigabile con dati inventati per sintesi tabellare, pagina edificio, lista persone, dettaglio e configurazione; verificarne i percorsi da stanza e da persona.
- [x] 1.2 Mostrare il prototipo e raccogliere la conferma dell'utente prima dell'implementazione; verificare in particolare tabelle, navigazione e flussi su computer e telefono.

## 2. Dati di sintesi e navigazione

- [x] 2.1 Esporre dati per edificio e notte riutilizzando i calcoli esistenti; verificare con test isolati posti disponibili, occupanti, indisponibilità e conflitti.
- [x] 2.2 Calcolare persone con notti mancanti senza duplicati e distinguere i casi non determinabili; verificare soggiorni parziali, annullamenti e persone che dormono altrove con dati inventati.
- [x] 2.3 Realizzare sintesi, pagine per edificio e lista ricercabile di persone e nuclei; verificare navigazione, autorizzazioni e accesso intenzionale a preferenze e note.
- [x] 2.4 Rendere le tabelle accessibili su computer, tablet e telefono; verificare scorrimento delle notti, riconoscibilità delle righe, tastiera e stati non affidati solo al colore.

## 3. Assegnazioni dai due percorsi

- [x] 3.1 Consentire la selezione di persone e nuclei dal dettaglio stanza e la selezione della stanza dal dettaglio persona; verificare riepilogo di persone e notti prima della conferma.
- [x] 3.2 Riutilizzare l'operazione server di assegnazione e verificare per entrambi i percorsi permessi, notti, capienza, indisponibilità, eccezioni e assenza di salvataggi parziali.
- [x] 3.3 Preservare spostamenti, rimozioni, segnalazione «dorme altrove», preferenze e proposte; verificare i casi esistenti e la conservazione del contesto di navigazione.

## 4. Configurazione rapida

- [x] 4.1 Realizzare configurazione contestuale per edificio e piano, conservando modifica singola e indisponibilità; verificare i controlli amministratore e i comportamenti preesistenti.
- [x] 4.2 Realizzare gruppi di quantità e capienza, numerazione per piano e anteprima modificabile con totali; verificare gruppi misti, nomi personalizzati e numeri iniziali.
- [x] 4.3 Salvare la creazione multipla atomicamente con validazione server; verificare duplicati interni o preesistenti, capienze non valide e nessun inserimento parziale.

## 5. Copia e verifica degli edifici

- [x] 5.1 Preparare eventuale migrazione compatibile per lo stato di verifica per edificio; verificare su database isolato con dati inventati che gli edifici preesistenti mantengano il comportamento operativo.
- [x] 5.2 Realizzare anteprima e copia atomica degli edifici mancanti; verificare isolamento tra edizioni, edifici esistenti invariati, gerarchia e zone copiate, esclusione di indisponibilità e assegnazioni.
- [x] 5.3 Consentire agli amministratori di registrare le nuove indisponibilità e confermare la verifica di un singolo edificio; verificare permessi e indipendenza degli altri edifici.
- [x] 5.4 Bloccare sul server le assegnazioni agli edifici copiati non verificati e adeguare i suggerimenti; verificare richieste dirette, riabilitazione dopo conferma e conservazione dei vincoli esistenti.
- [x] 5.5 Documentare la procedura di copia, verifica, eventuale migrazione e ripristino; verificare che non richieda operazioni su ambienti reali senza conferma.

## 6. Verifica integrata

- [x] 6.1 Eseguire i test mirati e i percorsi browser con dati inventati in ambiente isolato, verificando configurazione, sintesi, entrambi i percorsi di assegnazione e copia.
- [x] 6.2 Verificare su PostgreSQL isolato la concorrenza tra assegnazioni, verifica e modifiche di disponibilità; segnalare esplicitamente eventuali prove non eseguite.
- [x] 6.3 Validare la change e riepilogare risultati e limiti; richiedere conferma separata prima di sincronizzare le specifiche principali o distribuire.
