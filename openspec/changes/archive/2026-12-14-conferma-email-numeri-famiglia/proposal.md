# Proposal

## Why

Una prova ha mostrato una conferma di iscrizione con esito email incerto e un
numero famiglia globale che non rappresenta un conteggio della nuova edizione.
La causa dell'esito email non è ancora nota e il messaggio non dimostra che
l'invio sia fallito.

## What Changes

- Indagare il percorso email con prove isolate e correggere eventuali difetti
  riproducibili, distinguendo gli esiti accertati da quelli incerti.
- Non mostrare il numero tecnico della famiglia nelle schermate pubbliche,
  operative e storiche; conservare identificativi, relazioni e dati esistenti.
- Mantenere la registrazione e le protezioni per gli effetti esterni incerti,
  senza ripetere automaticamente invii potenzialmente già eseguiti.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `iscrizioni`: presentazione della conferma e gestione verificabile dell'esito
  dell'email, senza esporre numeri tecnici nelle schermate dei nuclei.

## Impact

Sono interessati il percorso iscrizioni, il servizio email, le schermate di
conferma, ricerca e modifica, i test e la documentazione operativa. Gli ID
globali e i contratti tecnici rimangono invariati. Nessun reset, migrazione,
accesso ai servizi reali o invio effettivo è compreso in questa modifica.
