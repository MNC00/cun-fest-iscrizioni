# Spec Delta

## ADDED Requirements

### Requirement: Partecipante iniziale presente

Nel modulo pubblico il sistema MUST mostrare un partecipante compilabile appena il modulo viene aperto, senza richiedere un'interazione con il pulsante di aggiunta.

#### Scenario: Apertura del modulo di iscrizione

- **WHEN** una persona apre il modulo pubblico per una nuova iscrizione
- **THEN** è visibile un blocco partecipante compilabile prima di qualsiasi clic su «Aggiungi partecipante»

### Requirement: Numero di partecipanti in base al tipo di iscrizione

Il modulo pubblico MUST consentire più partecipanti per «Nucleo familiare» e «Aggiungi persone a un nucleo già iscritto», mantenendo sempre almeno un partecipante.

#### Scenario: Iscrizione singola

- **WHEN** è selezionato «Iscrizione singola»
- **THEN** è presente un solo partecipante, l'aggiunta di altri non è disponibile e l'unico partecipante non può essere rimosso

#### Scenario: Nucleo familiare

- **WHEN** è selezionato «Nucleo familiare» e la persona usa «Aggiungi partecipante»
- **THEN** viene mostrato un ulteriore blocco compilabile e se ne possono aggiungere altri

#### Scenario: Estensione di un nucleo esistente

- **WHEN** è selezionato «Aggiungi persone a un nucleo già iscritto» e la persona usa «Aggiungi partecipante»
- **THEN** viene mostrato un ulteriore blocco compilabile e se ne possono aggiungere altri

#### Scenario: Ritorno all'iscrizione singola

- **WHEN** si passa da «Nucleo familiare» o dall'estensione di un nucleo a «Iscrizione singola»
- **THEN** resta un solo partecipante e il controllo per aggiungerne altri non è disponibile
