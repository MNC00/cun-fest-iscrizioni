# Report pasti

## Purpose

Descrivere il conteggio giornaliero dei pasti, il filtro per evento e l'esportazione del report per gli operatori.

## Requirements

### Requirement: Conteggio giornaliero dei pasti

Il report MUST conteggiare colazioni, pranzi e cene per giorno considerando le iscrizioni non annullate con date di arrivo e partenza presenti, comprese quelle Da_calcolare.

**Fonti:** [codice](../../../app/calcolo.py), [documentazione](../../../ARCHITECTURE.md), decisione dell'utente sugli stati inclusi. Non sono stati trovati test dedicati.

#### Scenario: Iscrizione da calcolare

- **WHEN** una persona con iscrizione Da_calcolare arriva e riparte lo stesso giorno, dal pranzo alla cena inclusi
- **THEN** contribuisce al conteggio di un pranzo e una cena, ma non di una colazione per quel giorno

#### Scenario: Iscrizione annullata

- **WHEN** un'iscrizione è annullata
- **THEN** i pasti di quel partecipante non contribuiscono al report

### Requirement: Calendario continuo del report

Quando sono disponibili gli estremi del report, il report MUST mostrare una riga per ogni giorno dell'intervallo continuo che comprende i periodi configurati degli eventi considerati e i giorni con pasti conteggiati. I giorni senza pasti MUST riportare zero per colazioni, pranzi e cene.

**Fonti:** [codice](../../../app/calcolo.py), decisione dell'utente sui giorni intermedi. Non sono stati trovati test dedicati.

#### Scenario: Giorni vuoti tra eventi

- **WHEN** gli eventi considerati si svolgono dall'1 al 3 e dal 7 al 9 agosto e non sono conteggiati pasti dal 4 al 6 agosto
- **THEN** il report include anche il 4, il 5 e il 6 agosto, ciascuno con zero colazioni, pranzi e cene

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

### Requirement: Messaggio per report pasti senza righe

Quando il report pasti non contiene righe, la pagina MUST mostrare il messaggio «Nessun dato disponibile per il report con il filtro selezionato.».

#### Scenario: Report senza righe

- **WHEN** un operatore autenticato visualizza un report pasti senza righe
- **THEN** la pagina mostra «Nessun dato disponibile per il report con il filtro selezionato.»

#### Scenario: Report con righe

- **WHEN** un operatore autenticato visualizza un report pasti con almeno una riga
- **THEN** la pagina non mostra il messaggio previsto per il report senza righe
