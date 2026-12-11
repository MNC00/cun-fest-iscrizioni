# Spec Delta

## ADDED Requirements

### Requirement: Report operativo per l'edizione attiva

Il report pasti ordinario e la sua esportazione MUST usare solo i partecipanti e i periodi dell'edizione attiva.

#### Scenario: Dati di più edizioni

- **WHEN** esistono iscrizioni e periodi sia nell'edizione attiva sia in edizioni chiuse
- **THEN** il report ordinario e il CSV conteggiano soltanto i dati dell'edizione attiva

#### Scenario: Preparazione di una bozza

- **WHEN** un amministratore modifica i periodi di una bozza
- **THEN** il report dell'edizione attiva non cambia per effetto della bozza
