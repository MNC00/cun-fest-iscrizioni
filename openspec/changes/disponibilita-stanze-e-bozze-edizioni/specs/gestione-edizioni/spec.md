# Spec Delta

## Purpose

Consentire agli amministratori di preparare date, tariffe e strutture di una nuova edizione senza alterare quella attiva, con salvataggi espliciti e comprensibili.

## ADDED Requirements

### Requirement: Salvataggio delle date del singolo evento

Il sistema MUST offrire per ciascun evento della bozza un comando riconoscibile che salva solo le sue date, senza perdere le modifiche ancora non salvate negli altri eventi o nelle tariffe. Le regole di validazione delle date MUST restare coerenti con quelle gia applicate alle bozze.

#### Scenario: Salvataggio mirato
- **WHEN** l'amministratore modifica piu sezioni e salva le date di un solo evento
- **THEN** soltanto quelle date vengono salvate, gli altri valori inseriti restano nel modulo e il sistema distingue l'esito del salvataggio dalle modifiche pendenti

#### Scenario: Errore nelle date
- **WHEN** il salvataggio dell'evento contiene date non valide
- **THEN** il sistema non salva quell'evento, segnala il campo problematico e conserva i valori inseriti in tutta la pagina

### Requirement: Salvataggio globale della configurazione della bozza

Il sistema MUST offrire un comando Salva tutto che salva insieme date e tariffe inserite nella bozza, solo dopo averle validate tutte. Un errore MUST impedire ogni modifica della richiesta, mostrare il problema e conservare i valori inseriti. Il comando MUST restare distinto dall'attivazione e dalla copia degli edifici.

#### Scenario: Date e tariffe valide
- **WHEN** l'amministratore conferma Salva tutto con modifiche valide a piu periodi e tariffe
- **THEN** tutti i valori inviati sono salvati insieme e il sistema conferma il successo senza attivare l'edizione

#### Scenario: Una tariffa non valida
- **WHEN** una tariffa del salvataggio globale contiene un valore non valido anche se le date sono valide
- **THEN** non vengono salvate ne date ne tariffe della richiesta e i valori restano correggibili nel modulo

#### Scenario: Modulo nuova tariffa vuoto
- **WHEN** la sezione Aggiungi tariffa non contiene importi o altre modifiche rispetto ai valori iniziali
- **THEN** Salva tutto non crea una tariffa vuota

#### Scenario: Nuova tariffa compilata
- **WHEN** l'amministratore compila la nuova tariffa e usa Salva tutto
- **THEN** la tariffa viene validata e creata nella stessa operazione delle altre modifiche

#### Scenario: Salvataggio individuale della tariffa
- **WHEN** l'amministratore salva una singola tariffa
- **THEN** soltanto quella tariffa viene salvata senza perdere le modifiche pendenti a date o altre tariffe

#### Scenario: Destinazione o autorizzazione non valida
- **WHEN** la richiesta riguarda un'edizione non piu in bozza, una tariffa di un'altra edizione, un utente non autorizzato o una richiesta non protetta
- **THEN** il sistema rifiuta l'intera operazione e non modifica alcuna edizione

#### Scenario: Errore durante il salvataggio
- **WHEN** si verifica un errore prima del completamento dell'operazione
- **THEN** non restano modifiche parziali e il sistema non mostra un successo

### Requirement: Riepilogo delle strutture nella bozza

Il sistema MUST mostrare nella bozza e nel riepilogo di attivazione gli edifici gia presenti nella destinazione con nomi, piani, stanze, posti e stato di verifica, distinguendoli dagli edifici della fonte ancora disponibili per la copia.

#### Scenario: Strutture gia copiate
- **WHEN** l'amministratore riapre una bozza dopo aver copiato edifici
- **THEN** vede gli edifici effettivamente presenti nella bozza e i loro totali senza dover attivare l'edizione

#### Scenario: Nessuna struttura presente
- **WHEN** la bozza non contiene edifici
- **THEN** il riepilogo lo dichiara senza far credere che le strutture della fonte verranno trasferite automaticamente

#### Scenario: Conferma di attivazione
- **WHEN** l'amministratore consulta il riepilogo prima di attivare
- **THEN** vede le strutture della bozza e quali richiedono ancora verifica, senza modificare le condizioni esistenti di attivazione
