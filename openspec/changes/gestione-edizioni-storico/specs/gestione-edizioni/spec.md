# Spec Delta

## Purpose

Consentire agli amministratori di preparare una nuova edizione e consultare in sicurezza i dati conservati delle edizioni precedenti.

## ADDED Requirements

### Requirement: Preparazione di una bozza

Il sistema MUST permettere a un amministratore di preparare una nuova edizione in bozza, specificandone l'anno e configurandone date e tariffe senza alterare l'edizione attiva.

#### Scenario: Nuova bozza

- **WHEN** un amministratore crea una bozza per una nuova edizione
- **THEN** la bozza parte con date e tariffe vuote e gli account operatore restano disponibili

#### Scenario: Modifica della bozza

- **WHEN** un amministratore modifica date o tariffe della bozza
- **THEN** le impostazioni e i flussi dell'edizione attiva restano invariati

#### Scenario: Operatore non amministratore

- **WHEN** un operatore senza privilegi amministrativi tenta di creare o modificare una bozza
- **THEN** il sistema nega l'operazione senza cambiare la configurazione

### Requirement: Attivazione separata e protetta

Il sistema MUST consentire l'attivazione di una bozza solo a un amministratore, dopo un avviso e una conferma esplicita, e MUST mantenere una sola edizione attiva.

#### Scenario: Attivazione con un evento utilizzabile e nessuna operazione bloccante

- **WHEN** un amministratore conferma l'attivazione di una bozza con almeno un evento dal periodo valido e non esistono operazioni bloccanti dell'edizione corrente
- **THEN** la bozza diventa l'unica edizione attiva e quella precedente viene chiusa

#### Scenario: Nessun periodo valido

- **WHEN** si tenta di attivare una bozza priva di eventi con un periodo valido
- **THEN** il sistema rifiuta l'attivazione con un messaggio chiaro e lascia attiva l'edizione precedente

#### Scenario: Tariffe non ancora configurate

- **WHEN** una bozza ha almeno un evento dal periodo valido ma non ha tariffe
- **THEN** la mancanza delle tariffe non impedisce di per sé l'attivazione

#### Scenario: Tentativi contemporanei

- **WHEN** più richieste tentano contemporaneamente di attivare edizioni
- **THEN** il sistema non lascia mai più di un'edizione attiva e segnala eventuali tentativi non riusciti

### Requirement: Attivazione e operazioni pendenti

Il sistema MUST impedire l'attivazione mentre un'operazione dell'edizione corrente è in corso o ha un esito esterno incerto. Il controllo MUST essere coordinato con l'avvio delle operazioni e gli esiti MUST rimanere tracciati anche in caso di interruzione dell'applicazione.

#### Scenario: Operazione in corso

- **WHEN** un amministratore tenta l'attivazione mentre un'operazione dell'edizione corrente è in corso
- **THEN** il sistema rifiuta l'attivazione con una spiegazione e mantiene attiva l'edizione precedente

#### Scenario: Esito esterno incerto

- **WHEN** l'esito di un invio o caricamento dell'edizione corrente non è accertato, anche dopo un'interruzione o un timeout
- **THEN** il sistema mantiene bloccata l'attivazione e non considera l'operazione conclusa per il solo trascorrere del tempo

#### Scenario: Risoluzione accertata

- **WHEN** l'esito è stato accertato e non esistono altre operazioni bloccanti
- **THEN** l'attivazione può essere riprovata rispettando gli altri controlli previsti

### Requirement: Verifica protetta delle operazioni incerte

Il sistema MUST riservare la consultazione e la risoluzione delle operazioni bloccanti agli amministratori attualmente attivi, mostrando solo le informazioni necessarie. La risoluzione MUST essere tracciata e protetta contro richieste da altri siti.

#### Scenario: Accesso senza privilegi

- **WHEN** un utente non autorizzato tenta direttamente di consultare o risolvere un'operazione bloccante
- **THEN** il sistema nega l'accesso e non modifica lo stato dell'operazione

#### Scenario: Esito non accertabile

- **WHEN** non è possibile accertare se l'effetto esterno sia terminato o sia avvenuto
- **THEN** l'operazione resta bloccante e non viene ritentata o risolta automaticamente

#### Scenario: Attestazione incompleta

- **WHEN** un amministratore tenta la risoluzione senza attestare l'accertamento dell'esito e la fine dell'operazione
- **THEN** il sistema rifiuta la risoluzione e mantiene il blocco

#### Scenario: Attestazione esplicita

- **WHEN** un amministratore registra la risoluzione di un'operazione
- **THEN** attesta esplicitamente di aver accertato l'esito e che l'operazione non sia ancora in corso; il sistema non può verificare autonomamente la veridicità dell'attestazione

### Requirement: Consultazione protetta dello storico

Il sistema MUST consentire solo agli amministratori la consultazione in sola lettura delle iscrizioni e dei dati di pagamento per ciascuna edizione chiusa. La cancellazione integrale esplicita di un'edizione chiusa è un'operazione amministrativa distinta, soggetta ai requisiti di `eliminazione-edizioni`, e non consente la modifica dei singoli dati storici.

#### Scenario: Consultazione amministratore

- **WHEN** un amministratore apre una vecchia edizione
- **THEN** vede le relative iscrizioni e i relativi importi e stati di pagamento senza mescolarli a quelli delle altre edizioni

#### Scenario: Accesso senza privilegi

- **WHEN** un operatore non amministratore o una persona non autenticata tenta di accedere allo storico
- **THEN** il sistema nega l'accesso anche se la richiesta punta direttamente a un dato storico

#### Scenario: Tentativo di modifica

- **WHEN** viene inviata direttamente una richiesta per modificare singoli dati di un'edizione chiusa
- **THEN** il sistema rifiuta la modifica e conserva i dati già presenti

#### Scenario: Cancellazione integrale esplicita

- **WHEN** un amministratore attivo richiede la cancellazione integrale di un'edizione chiusa
- **THEN** il sistema applica la procedura protetta di `eliminazione-edizioni`, distinta dalla consultazione storica

### Requirement: Riservatezza delle ricevute nello storico

Il sistema MUST escludere ricevute e collegamenti ai relativi file dalla consultazione storica, conservando i riferimenti esistenti senza cancellare automaticamente i file.

#### Scenario: Visualizzazione dell'edizione chiusa

- **WHEN** un amministratore consulta una vecchia edizione
- **THEN** la consultazione non mostra ricevute né collegamenti ai loro file

#### Scenario: Passaggio a una nuova edizione

- **WHEN** un'edizione viene chiusa
- **THEN** i riferimenti già presenti nel database sono conservati e nessun file viene cancellato automaticamente da Drive o Storage

### Requirement: Conservazione senza cancellazione automatica

Il sistema MUST conservare iscrizioni e dati di pagamento delle edizioni chiuse senza eliminarli automaticamente al passaggio di edizione.

#### Scenario: Attivazione successiva

- **WHEN** viene attivata una nuova edizione
- **THEN** le iscrizioni e i dati di pagamento dell'edizione precedente restano disponibili nello storico secondo i permessi previsti

### Requirement: Anno dell'edizione per lo sconto giovani

Il sistema MUST usare l'anno dell'edizione attiva per i nuovi calcoli dello sconto giovani senza ricalcolare automaticamente i prezzi delle edizioni chiuse.

#### Scenario: Calcolo della nuova edizione

- **WHEN** si calcola un nuovo prezzo per l'edizione attiva
- **THEN** l'età usata per lo sconto è determinata rispetto all'anno di quell'edizione

#### Scenario: Prezzi storici

- **WHEN** viene attivata una nuova edizione
- **THEN** i prezzi già salvati per le edizioni chiuse non vengono ricalcolati automaticamente

### Requirement: Associazione iniziale dei dati esistenti

Il sistema MUST prevedere l'associazione dei dati preesistenti a un'unica edizione iniziale, senza cancellarli automaticamente.

#### Scenario: Preparazione della migrazione

- **WHEN** si prepara l'introduzione delle edizioni in un'installazione esistente
- **THEN** anno e associazione all'edizione iniziale sono definiti dopo verifica dei presupposti e prima di qualsiasi esecuzione reale
