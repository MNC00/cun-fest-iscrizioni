# Spec Delta

## ADDED Requirements

### Requirement: Periodi degli eventi selezionati

Per una nuova iscrizione o una modifica operatore relativa a eventi normali, il sistema MUST verificare che ogni evento selezionato abbia un periodo completo e con inizio non successivo alla fine, prima di salvare.

#### Scenario: Periodo assente o incompleto

- **WHEN** almeno un evento normale selezionato non ha un periodo, non ha l'inizio oppure non ha la fine
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro e non salva il nucleo, i partecipanti o la modifica interessata

#### Scenario: Periodo invertito

- **WHEN** almeno un evento normale selezionato ha la data di inizio successiva alla data di fine
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro e non salva il nucleo, i partecipanti o la modifica interessata

#### Scenario: Un evento completo non compensa un evento incompleto

- **WHEN** sono selezionati più eventi normali e almeno uno ha un periodo mancante, incompleto o invertito
- **THEN** il sistema rifiuta l'invio anche se un altro evento ha un periodo valido

### Requirement: Date entro l'intervallo degli eventi

Il sistema MUST accettare date di arrivo e partenza degli eventi normali solo se entrambe rientrano, estremi inclusi, nell'intervallo continuo dalla prima data iniziale all'ultima data finale degli eventi selezionati.

#### Scenario: Più eventi separati

- **WHEN** un partecipante seleziona eventi con periodi validi separati e sceglie una data nel giorno intermedio senza eventi
- **THEN** il sistema considera quella data entro l'intervallo ammesso

#### Scenario: Data esterna

- **WHEN** la data di arrivo o di partenza è esterna all'intervallo ammesso
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro prima di salvare il nucleo, i partecipanti o la modifica interessata

#### Scenario: Date agli estremi

- **WHEN** arrivo e partenza coincidono rispettivamente con il primo e l'ultimo giorno dell'intervallo ammesso
- **THEN** il sistema considera entrambe le date entro l'intervallo

### Requirement: Ordine delle date del soggiorno

Il sistema MUST rifiutare una partenza precedente all'arrivo prima di salvare una nuova iscrizione o una modifica operatore; arrivo e partenza nello stesso giorno sono ammessi.

#### Scenario: Partenza precedente all'arrivo

- **WHEN** almeno un partecipante ha una partenza precedente all'arrivo
- **THEN** il sistema segnala l'errore e non salva il nucleo o alcun partecipante dell'invio, né la modifica operatore interessata

#### Scenario: Arrivo e partenza nello stesso giorno

- **WHEN** arrivo e partenza coincidono e rispettano le altre regole applicabili
- **THEN** il sistema non rifiuta l'invio per l'ordine delle date

### Requirement: Date automatiche per Solo pranzo CUN

Per «Solo pranzo CUN» il sistema MUST usare le date configurate automaticamente e verificare il periodo prima di salvare una nuova iscrizione o una modifica operatore.

#### Scenario: Data iniziale mancante

- **WHEN** manca la data iniziale configurata per «Solo pranzo CUN»
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro prima di salvare il nucleo, i partecipanti o la modifica interessata

#### Scenario: Data finale mancante

- **WHEN** la data iniziale di «Solo pranzo CUN» è disponibile e quella finale manca
- **THEN** il sistema usa la data iniziale sia come arrivo sia come partenza

#### Scenario: Periodo invertito per il pranzo

- **WHEN** la data finale configurata per «Solo pranzo CUN» precede quella iniziale
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro prima di salvare il nucleo, i partecipanti o la modifica interessata

### Requirement: Indicazioni e disponibilità dei campi data

Nei moduli pubblico e operatore, per gli eventi normali il sistema MUST mantenere disabilitati i campi data finché non è selezionato almeno un evento e tutti i suoi periodi necessari non sono validi, spiegandone il motivo.

#### Scenario: Nessun evento selezionato

- **WHEN** non è selezionato alcun evento normale e non è attivo «Solo pranzo CUN»
- **THEN** i campi di arrivo e partenza sono disabilitati e il modulo invita a selezionare un evento

#### Scenario: Evento con periodo non disponibile

- **WHEN** un evento normale selezionato ha un periodo mancante, incompleto o invertito
- **THEN** il modulo mantiene selezionabile l'evento, disabilita i campi data, spiega che il periodo non è disponibile e blocca l'invio

#### Scenario: Periodi disponibili

- **WHEN** tutti gli eventi normali selezionati hanno periodi validi
- **THEN** i campi data sono abilitati con i limiti dell'intervallo ammesso e il modulo usa il selettore nativo del dispositivo

#### Scenario: Selezione del solo pranzo

- **WHEN** viene scelto «Solo pranzo CUN»
- **THEN** le date restano automatiche e non richiedono la selezione manuale

### Requirement: Conservazione delle date già inserite

Se una modifica degli eventi rende non valida una data già inserita, il sistema MUST lasciarla visibile, segnalare l'errore e impedire l'invio fino alla correzione.

#### Scenario: Cambio evento restringe l'intervallo

- **WHEN** una data inserita esce dall'intervallo dopo un cambio degli eventi selezionati
- **THEN** la data resta visibile, il modulo segnala il problema e blocca l'invio fino alla correzione

#### Scenario: Cambio evento rende il periodo non disponibile

- **WHEN** il nuovo insieme di eventi contiene un periodo mancante, incompleto o invertito
- **THEN** le date già inserite restano visibili, i campi sono disabilitati e l'invio è bloccato con una spiegazione

### Requirement: Iscrizioni esistenti non modificate automaticamente

Il sistema MUST lasciare inalterate le iscrizioni già salvate quando vengono applicate queste regole.

#### Scenario: Modifica successiva di una vecchia iscrizione

- **WHEN** un operatore tenta di salvare una vecchia iscrizione con date o periodi che non rispettano le nuove regole
- **THEN** il sistema rifiuta il salvataggio e conserva i dati già presenti
