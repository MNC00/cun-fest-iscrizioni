# Spec Delta

## ADDED Requirements

### Requirement: Opzioni del pasto di partenza in base alla data

Nei moduli pubblico e operatore, per le iscrizioni normali il sistema MUST mostrare le opzioni del pasto di partenza in base all’ultima data ammessa dagli eventi selezionati.

#### Scenario: Partenza prima dell’ultimo giorno ammesso
- **WHEN** la data di partenza è precedente all’ultima data ammessa
- **THEN** il selettore offre «Prima di colazione», «Colazione», «Pranzo», «Cena» e «Dopo cena», senza «Nessuno»

#### Scenario: Partenza nell’ultimo giorno ammesso
- **WHEN** la data di partenza coincide con l’ultima data ammessa
- **THEN** il selettore offre soltanto «Prima di colazione», «Colazione» e «Pranzo», senza «Nessuno»

#### Scenario: Cambio della partenza all’ultimo giorno ammesso
- **WHEN** la data viene cambiata all’ultimo giorno ammesso mentre il pasto selezionato è «Cena» o «Dopo cena»
- **THEN** il pasto di partenza viene impostato su «Pranzo»

### Requirement: Richiesta di pernottamento per l’aiuto allo smontaggio

Nei moduli pubblico e operatore, il sistema MUST mostrare la richiesta di pernottamento a Bosco soltanto quando la data di partenza coincide con l’ultima data ammessa.

#### Scenario: Partenza nell’ultimo giorno ammesso
- **WHEN** la data di partenza coincide con l’ultima data ammessa
- **THEN** è visibile una checkbox con l’etichetta «Resto a Bosco domenica sera per dare una mano a smontare e sistemare lunedì»

#### Scenario: Partenza diversa dall’ultimo giorno ammesso
- **WHEN** la data di partenza non coincide con l’ultima data ammessa
- **THEN** la checkbox del pernottamento non è visibile

#### Scenario: Cambio della partenza dall’ultimo giorno ammesso
- **WHEN** la checkbox del pernottamento è selezionata e la data di partenza viene cambiata a un giorno precedente
- **THEN** la checkbox viene nascosta e deselezionata e la scelta della cena domenicale viene cancellata
