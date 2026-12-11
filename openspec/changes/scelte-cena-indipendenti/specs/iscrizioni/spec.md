# Spec Delta

## ADDED Requirements

### Requirement: Scelta individuale della cena domenicale

Nel modulo pubblico il sistema MUST mantenere indipendente la scelta della cena domenicale di ciascun partecipante.

#### Scenario: Persone con scelte diverse

- **WHEN** due partecipanti scelgono rispettivamente «Al ristorante» e «Mi organizzo autonomamente»
- **THEN** entrambe le scelte restano visibili e, all'invio valido, sono associate ai rispettivi partecipanti

#### Scenario: Cambio della scelta di una persona

- **WHEN** viene cambiata la scelta della cena di un partecipante
- **THEN** le scelte degli altri partecipanti restano inalterate

#### Scenario: Disattivazione del pernottamento

- **WHEN** un partecipante deseleziona il pernottamento della domenica
- **THEN** viene cancellata soltanto la sua scelta della cena, senza alterare quelle degli altri partecipanti
