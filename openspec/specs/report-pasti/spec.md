# Report pasti

## Purpose

Descrivere il conteggio giornaliero dei pasti, il filtro per evento e l'esportazione del report per gli operatori.

## Requirements

### Requirement: Conteggio giornaliero dei pasti

Il report MUST conteggiare colazioni, pranzi e cene per giorno considerando le iscrizioni non annullate con date di arrivo e partenza presenti, comprese quelle Da_calcolare.

**Fonti:** [codice](../../../app/calcolo.py), [documentazione](../../../ARCHITECTURE.md), decisione dell'utente sugli stati inclusi. La documentazione parla di partecipanti attivi; non sono stati trovati test dedicati.

#### Scenario: Iscrizione da calcolare

- **WHEN** una persona con iscrizione Da_calcolare arriva e riparte lo stesso giorno, dal pranzo alla cena inclusi
- **THEN** contribuisce al conteggio di un pranzo e una cena, ma non di una colazione per quel giorno

#### Scenario: Iscrizione annullata

- **WHEN** un'iscrizione è annullata
- **THEN** i pasti di quel partecipante non contribuiscono al report

### Requirement: Filtro per evento

Con un evento selezionato, il report MUST includere le persone iscritte a quell'evento e conteggiare i pasti del loro intero soggiorno.

**Fonti:** [codice](../../../app/calcolo.py), decisione dell'utente sul filtro. Non sono stati trovati test dedicati.

#### Scenario: Partecipante iscritto a più eventi

- **WHEN** una persona è iscritta all'evento selezionato e il suo soggiorno comprende anche giorni di un altro evento
- **THEN** il report considera i pasti dell'intero soggiorno della persona

### Requirement: Esportazione del report

Il sistema MUST consentire a un operatore autenticato di esportare in CSV le righe del report con il filtro selezionato.

**Fonti:** [codice](../../../app/main.py), [documentazione](../../../README.md). Non sono stati trovati test dedicati.

#### Scenario: Esportazione CSV

- **WHEN** un operatore autenticato esporta il report
- **THEN** il CSV contiene data, colazioni, pranzi e cene per le righe del report richiesto
