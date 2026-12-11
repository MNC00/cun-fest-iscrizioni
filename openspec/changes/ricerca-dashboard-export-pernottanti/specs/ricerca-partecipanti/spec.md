# Spec Delta

## Purpose

Consentire agli operatori autorizzati di trovare e ordinare i partecipanti
per edizione, con risultati e conteggi coerenti con i filtri applicati.

## ADDED Requirements

### Requirement: Accesso per edizione

Il sistema MUST limitare la ricerca dell'edizione attiva agli operatori
autenticati e quella delle edizioni chiuse agli amministratori attualmente
attivi. La consultazione storica MUST rimanere in sola lettura.

#### Scenario: Ricerca nell'edizione attiva

- **WHEN** un operatore autenticato cerca partecipanti nella dashboard
- **THEN** ottiene soltanto risultati dell'edizione attiva

#### Scenario: Ricerca nello storico

- **WHEN** un amministratore attivo cerca in un'edizione chiusa selezionata
- **THEN** ottiene soltanto i risultati di quell'edizione senza poterli modificare

#### Scenario: Accesso storico non autorizzato

- **WHEN** un operatore non amministratore o un utente anonimo tenta anche direttamente una ricerca nello storico
- **THEN** il sistema nega l'accesso senza esporre risultati

### Requirement: Ricerca per persona e referente

Il sistema MUST offrire campi distinti per cercare nome e cognome del
partecipante e del referente. MUST consentire la combinazione delle ricerche
con gli altri filtri e MUST NOT introdurre la ricerca per email.

#### Scenario: Ricerca del partecipante

- **WHEN** un operatore cerca un partecipante per nome o cognome
- **THEN** il sistema mostra solo i partecipanti corrispondenti

#### Scenario: Ricerca del referente

- **WHEN** un operatore cerca il referente di una famiglia
- **THEN** il sistema mostra i suoi partecipanti che soddisfano anche gli altri criteri

#### Scenario: Un solo familiare corrispondente

- **WHEN** solo un membro di un nucleo corrisponde ai criteri applicati
- **THEN** il sistema mostra solo quel partecipante, senza mostrare gli altri come risultati

### Requirement: Filtri combinabili

Il sistema MUST consentire di combinare filtri per evento, stato iscrizione,
stato pagamento, zona di provenienza, date di arrivo e partenza ed età.
Date ed età MUST supportare limiti minimo e massimo indipendenti, inclusivi.
Il sistema MUST NOT introdurre un filtro prezzo.

#### Scenario: Filtri combinati

- **WHEN** sono applicati più filtri
- **THEN** il sistema mostra solo i partecipanti che soddisfano tutti i criteri selezionati

#### Scenario: Intervallo con estremi

- **WHEN** viene indicato un intervallo di arrivo, partenza o età
- **THEN** il sistema include i valori pari agli estremi indicati

#### Scenario: Stati pagamento distinti

- **WHEN** si filtra lo stato del pagamento
- **THEN** il sistema distingue pagato, parzialmente pagato, non pagato e stato non disponibile

#### Scenario: Date o intervalli non validi

- **WHEN** un criterio contiene valori non validi o un minimo maggiore del massimo
- **THEN** il sistema segnala l'errore senza presentare risultati non filtrati come corrispondenti

### Requirement: Età alla data di arrivo

Il sistema MUST calcolare l'età alla data di arrivo usando la data di nascita
e MUST indicarla come non disponibile se non è determinabile.

#### Scenario: Età ai fini del filtro

- **WHEN** nascita e arrivo sono disponibili
- **THEN** il sistema usa gli anni compiuti alla data di arrivo

#### Scenario: Età non disponibile

- **WHEN** nascita o arrivo non sono disponibili
- **THEN** il sistema indica l'età non disponibile ed esclude il partecipante dai risultati di un filtro per età

### Requirement: Ordinamento dei risultati

Il sistema MUST consentire l'ordinamento crescente e decrescente per
partecipante, referente, data di arrivo, data di partenza e stato pagamento.
MUST mantenere i filtri applicati durante l'ordinamento.

#### Scenario: Ordinamento con filtri attivi

- **WHEN** un operatore ordina una colonna supportata dopo aver applicato filtri
- **THEN** gli stessi partecipanti rimangono selezionati e sono mostrati nell'ordine richiesto

### Requirement: Conteggi coerenti

Il sistema MUST calcolare i contatori sui partecipanti effettivamente
corrispondenti ai criteri, incluse le iscrizioni annullate quando visualizzate.
Una famiglia con un solo risultato conta come iscrizione singola.

#### Scenario: Un membro corrispondente

- **WHEN** una famiglia ha più membri ma solo uno è mostrato dopo i filtri
- **THEN** i contatori considerano un partecipante e un'iscrizione singola

#### Scenario: Iscrizioni annullate selezionate

- **WHEN** l'operatore sceglie di visualizzare iscrizioni annullate
- **THEN** i conteggi includono quelle effettivamente mostrate
