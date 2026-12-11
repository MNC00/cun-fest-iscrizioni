# Design

## Context

Il progetto dispone di test `unittest` con isolamento della rete, di un server browser locale e di alcune prove su tariffe, pagamenti e report pasti. Le specifiche di iscrizione e report descrivono i comportamenti da rispettare; la segnalazione di un pagamento è già presente nell'area operatori. Non è stato individuato un meccanismo applicativo di ripristino da backup da poter dichiarare verificato.

## Goals / Non-Goals

**Goals:** aumentare la copertura dei percorsi indicati nella proposta con risultati controllabili e dati esclusivamente inventati; distinguere errori riconosciuti, dati conservati e limiti delle prove.

**Non-Goals:** modificare regole o dati reali, leggere o usare backup e ricevute, simulare un servizio di monitoraggio non presente, verificare ripristino o avvisi dell'ambiente pubblico, garantire tutte le combinazioni possibili.

## Decisions

- Riutilizzare il runner isolato Python e il server browser esistenti, verificando prima dell'avvio configurazione, database e protezioni. Usare nuove fixture indipendenti e dati fittizi, senza rete esterna e servizi reali; evitare dipendenze o infrastrutture nuove. Alternativa: provare direttamente il sito online, esclusa perché non autorizzata.
- Per prezzi e pasti verificare risultati numerici noti e calcolati indipendentemente: solo pranzo, soggiorno con pasti e notti, tariffe per evento e fascia con fallback, soglia dello sconto giovani, tetto di spesa, tariffa mancante e combinazione di eventi. Per il report verificare inclusione ed esclusione degli stati, estremi dei pasti, filtro per evento e giorni senza pasti, secondo le specifiche. Non cambiare aspettative per far passare il codice: un conflitto fra comportamento e regole è un difetto o una decisione da discutere.
- Per i pagamenti verificare importo dovuto, prezzo non noto e prezzo zero, stato iniziale, segnalazione come pagato da operatore e conservazione dell'importo registrato; verificare anche accesso negato e identificativo inesistente. Usare esclusivamente movimenti inventati, senza aprire, creare o elaborare ricevute e senza contattare servizi esterni.
- Simulare errori in punti deterministici: errore durante una transazione prima del salvataggio, tariffa mancante e conferma email simulata fallita dopo il salvataggio. Verificare risposta o avviso osservabile e i dati salvati o annullati secondo il punto in cui avviene l'errore; non assumere che un messaggio di successo garantisca il buon esito di ogni operazione.
- Per il recupero locale usare un database temporaneo creato dai test con sole righe inventate: registrare uno stato iniziale, provocare l'interruzione di una transazione, chiudere e riaprire una connessione indipendente e verificare la presenza dei dati confermati e l'assenza di modifiche parziali. Non leggere, creare o ripristinare file di backup. Questa prova misura la consistenza e il recupero della connessione locale, non dimostra un ripristino da backup.
- Cercare e verificare solo i messaggi e registri effettivamente prodotti nei casi simulati, senza affermare che esista un sistema di allerta automatica. Documentare ciò che è osservabile e ciò che manca.
- Eseguire i test mirati, il controllo dei tipi e la suite browser ordinaria in ambiente fresco; riferire numero di prove riuscite, fallimenti e comandi. Non eseguire automaticamente la prova di traffico né test che gestiscono file di ricevute. Dopo i risultati chiedere separatamente all'utente se pubblicare le modifiche GitHub in sospeso.

## Risks / Trade-offs

- [SQLite e servizi simulati non replicano il sistema pubblico] → mantenere aperte le verifiche di monitoraggio, backup e ripristino online.
- [Le regole economiche non sono tutte descritte nelle specifiche] → ricavare aspettative dal comportamento documentato e chiedere quando la regola è ambigua; non inventare valori aziendali.
- [Un difetto scoperto richiede modifiche applicative o alle specifiche] → fermarsi, riferire il difetto e richiedere approvazione prima di cambiare comportamento.
- [Dati e servizi reali] → non leggere backup o ricevute, non avviare test prima del controllo di isolamento, non pubblicare o attivare servizi senza una nuova conferma.
