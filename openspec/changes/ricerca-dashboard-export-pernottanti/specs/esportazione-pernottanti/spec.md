# Spec Delta

## Purpose

Preparare un elenco Excel essenziale dei partecipanti che risultano
pernottare, con accesso controllato e segnalazione delle informazioni mancanti.

## ADDED Requirements

### Requirement: Download autorizzato per edizione

Il sistema MUST consentire il download manuale agli operatori autenticati
per l'edizione attiva e solo agli amministratori attualmente attivi per una
specifica edizione chiusa. MUST negare le richieste non autorizzate anche
quando l'indirizzo viene usato direttamente.

#### Scenario: Download dell'edizione attiva

- **WHEN** un operatore autenticato richiede il file dell'edizione attiva
- **THEN** il sistema può generare il download relativo a quella sola edizione

#### Scenario: Download dello storico

- **WHEN** un amministratore attivo richiede il file di un'edizione chiusa
- **THEN** il sistema può generare il download relativo a quella sola edizione

#### Scenario: Accesso non autorizzato

- **WHEN** un utente anonimo o un operatore non amministratore tenta il download storico
- **THEN** il sistema nega l'accesso senza produrre il file

### Requirement: Partecipanti inclusi

Il sistema MUST includere solo i partecipanti non annullati con data di
partenza successiva alla data di arrivo. MUST escludere e segnalare
separatamente i partecipanti per i quali date assenti o incoerenti non
consentono di accertare il pernottamento.

#### Scenario: Pernottamento risultante dalle date

- **WHEN** un partecipante non annullato ha partenza successiva all'arrivo
- **THEN** il sistema lo considera per l'esportazione

#### Scenario: Nessuna notte o iscrizione annullata

- **WHEN** arrivo e partenza coincidono oppure l'iscrizione è annullata
- **THEN** il sistema non include il partecipante nel file

#### Scenario: Pernottamento non determinabile

- **WHEN** una data necessaria è mancante o la partenza precede l'arrivo
- **THEN** il sistema esclude il partecipante e segnala il numero di casi da verificare manualmente

### Requirement: Excel essenziale

Il sistema MUST produrre un file Excel con una riga per partecipante incluso
e le sole colonne nome, cognome, data di nascita e luogo di nascita.
MUST lasciare vuote le informazioni non disponibili e segnalarne la presenza.

#### Scenario: Informazioni complete

- **WHEN** viene scaricato l'elenco di partecipanti inclusi
- **THEN** il file contiene una riga per persona con le sole colonne previste

#### Scenario: Informazione anagrafica mancante

- **WHEN** la data o il luogo di nascita di un partecipante incluso non è disponibile
- **THEN** la rispettiva cella resta vuota e il sistema segnala che il file contiene dati mancanti

#### Scenario: Contenuto interpretato come formula

- **WHEN** un valore testuale inizia con caratteri interpretabili come formula
- **THEN** il file conserva il valore come testo senza eseguirlo come formula

### Requirement: Download completo o filtrato

Il sistema MUST consentire la scelta tra tutti i partecipanti idonei
dell'edizione e i soli partecipanti idonei che soddisfano i filtri di ricerca.
MUST applicare le stesse regole di selezione e autorizzazione lato server.

#### Scenario: Download dei risultati filtrati

- **WHEN** l'operatore sceglie il download filtrato
- **THEN** il file comprende solo le persone corrispondenti ai filtri e idonee per pernottamento e stato

#### Scenario: Download completo

- **WHEN** l'operatore sceglie il download completo
- **THEN** il file comprende tutte le persone idonee dell'edizione indipendentemente dai filtri della dashboard

### Requirement: Limiti del file

Il sistema MUST indicare che il file è un supporto operativo parziale,
non è una comunicazione alle autorità e non certifica che i dati siano
sufficienti agli adempimenti della struttura.

#### Scenario: Download disponibile

- **WHEN** l'operatore consulta l'opzione di download
- **THEN** vede l'avviso sui limiti del file prima di scaricarlo
