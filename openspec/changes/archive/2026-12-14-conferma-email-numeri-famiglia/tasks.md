# Tasks

## 1. Numeri famiglia

- [x] 1.1 Eliminare i numeri famiglia dalla conferma pubblica, dalla ricerca
  condivisa con lo storico e dalla modifica, preservando gli ID tecnici;
  verificare le schermate con dati inventati e gli identificativi invariati.
- [x] 1.2 Coprire anche l'estensione di un nucleo e verificare che le route
  e la risposta tecnica continuino a usare gli identificativi corretti.

## 2. Diagnosi e affidabilità email

- [x] 2.1 Verificare l'isolamento del runner e riprodurre con test fittizi i
  guasti di costruzione, configurazione, autenticazione, rete e risposta Gmail;
  documentare quali cause sono dimostrate e quali restano sconosciute.
- [x] 2.2 Correggere i difetti riprodotti e distinguere i fallimenti sicuramente
  precedenti all'invio dagli esiti incerti; verificare messaggi, iscrizione
  conservata e assenza di reinvii con test mirati.
- [x] 2.3 Verificare il registro e il blocco del cambio edizione per gli esiti
  incerti, oltre alla compatibilità degli altri flussi email interessati.
- [x] 2.4 Aggiornare le istruzioni operative con controlli rispettosi della
  privacy e limiti della verifica, senza includere credenziali o dati reali.

## 3. Integrazione

- [x] 3.1 Eseguire i test pertinenti in isolamento e controllare il diff;
  riportare esplicitamente le verifiche non effettuate sui servizi reali.

Verifiche locali: 87 test Python isolati e 13 test browser superati;
`npm run build --prefix .\browser-tests`, `git diff --check` e
`openspec validate conferma-email-numeri-famiglia --strict` riusciti.
La causa della prova online resta non accertata; nessun invio reale,
accesso alla configurazione reale, migrazione o deploy effettuato.
