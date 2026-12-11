# Spec Delta

## Purpose

Consentire la cancellazione selettiva e consapevole delle edizioni chiuse,
proteggendo le altre edizioni e gestendo esplicitamente gli effetti esterni.

## ADDED Requirements

### Requirement: Accesso limitato alla cancellazione

Il sistema MUST consentire la cancellazione solo a un amministratore
attualmente attivo e solo per un'edizione chiusa identificata in modo
univoco. Le richieste MUST essere protette contro azioni da altri siti.

#### Scenario: Edizione chiusa

- **WHEN** un amministratore attivo apre la procedura per un'edizione chiusa
- **THEN** il sistema presenta il riepilogo di quell'edizione

#### Scenario: Edizione attiva o bozza

- **WHEN** si tenta anche direttamente di cancellare un'edizione attiva o in bozza
- **THEN** il sistema rifiuta la richiesta senza eliminare dati o file

#### Scenario: Utente non autorizzato

- **WHEN** un utente anonimo, non amministratore o non più attivo tenta la procedura
- **THEN** il sistema rifiuta l'accesso senza eliminare dati o file

#### Scenario: Richiesta non valida

- **WHEN** una richiesta di cancellazione non presenta una protezione valida contro azioni da altri siti
- **THEN** il sistema rifiuta la richiesta senza eliminare dati o file

### Requirement: Conferma informata e identificazione

Il sistema MUST mostrare un riepilogo dell'edizione, indicare gli effetti
irreversibili e richiedere la digitazione dell'anno corretto prima di
qualsiasi cancellazione.

#### Scenario: Conferma corretta

- **WHEN** l'amministratore conferma digitando l'anno dell'edizione selezionata
- **THEN** il sistema può iniziare la procedura solo dopo tutti gli altri controlli

#### Scenario: Anno errato o mancante

- **WHEN** l'anno digitato è assente o diverso dall'anno dell'edizione selezionata
- **THEN** il sistema rifiuta la richiesta senza eliminare dati o file

#### Scenario: Più edizioni con lo stesso anno

- **WHEN** esistono più edizioni con lo stesso anno
- **THEN** il riepilogo distingue l'edizione selezionata e la conferma riguarda solo il suo identificativo

#### Scenario: Avviso sui servizi esterni

- **WHEN** l'amministratore consulta il riepilogo
- **THEN** vede che i file Drive rimangono da gestire manualmente, che l'app perderà i loro riferimenti e che non sono previsti rimborsi bancari

### Requirement: Ambito della cancellazione riuscita

Il sistema MUST eliminare solo i dati attribuiti all'edizione selezionata e
i file delle sue ricevute registrate su Supabase Storage, senza alterare
altre edizioni o gli account condivisi.

#### Scenario: Cancellazione completata

- **WHEN** tutti i file interessati risultano rimossi e la cancellazione dei dati termina correttamente
- **THEN** l'edizione, i suoi nuclei, partecipanti, pagamenti, ricevute, periodi, tariffe e registri attribuibili sono eliminati e l'esito è mostrato all'amministratore

#### Scenario: Altra edizione e operatori

- **WHEN** viene cancellata un'edizione chiusa
- **THEN** le altre edizioni, i loro dati e gli account operatore condivisi restano invariati

#### Scenario: File Drive

- **WHEN** viene cancellata un'edizione chiusa
- **THEN** nessun file viene eliminato automaticamente da Drive e l'amministratore deve individuarlo e gestirlo autonomamente

#### Scenario: Registro non attribuibile

- **WHEN** registrazioni di attività non sono attribuibili con certezza all'edizione
- **THEN** il sistema non le elimina automaticamente e segnala che potrebbero restare dati nei registri

### Requirement: Verifica preventiva di coerenza

Il sistema MUST rifiutare l'avvio se non può determinare in sicurezza
l'appartenenza dei dati e dei file da eliminare o se sono presenti
operazioni pertinenti in corso o dall'esito incerto.

#### Scenario: Collegamento incoerente

- **WHEN** un riferimento necessario è mancante, ambiguo o associato a un'altra edizione
- **THEN** il sistema interrompe la procedura prima di eliminare file o dati e spiega che serve una verifica

#### Scenario: Operazione pendente

- **WHEN** un'operazione pertinente è in corso o il suo esito esterno è incerto
- **THEN** il sistema non avvia la cancellazione e segnala il blocco all'amministratore

### Requirement: Versionamento Storage disattivato

Il sistema MUST verificare che lo stato di versionamento del bucket sia
esplicitamente `DISABLED` prima di cancellare file o finalizzare i dati.
MUST fermarsi se lo stato è diverso o non verificabile.

#### Scenario: Versionamento disattivato

- **WHEN** il servizio conferma esplicitamente lo stato `DISABLED`
- **THEN** la procedura può proseguire solo se sono soddisfatti tutti gli altri controlli

#### Scenario: Versionamento attivo o sospeso

- **WHEN** lo stato è `ENABLED` o `SUSPENDED`
- **THEN** la procedura si ferma e informa l'amministratore che le versioni potrebbero restare

#### Scenario: Stato sconosciuto o errore di verifica

- **WHEN** lo stato è assente, non riconosciuto o non verificabile
- **THEN** la procedura si ferma senza dichiarare i file cancellati

#### Scenario: Stato cambiato durante la procedura

- **WHEN** una verifica successiva rileva uno stato diverso da `DISABLED` o non verificabile
- **THEN** il sistema interrompe la procedura, conserva i dati nel database e segnala l'eventuale esito parziale dei file

### Requirement: Gestione degli errori di Storage

Il sistema MUST fermarsi se un file non può essere eliminato o il suo esito
è incerto, conservando i dati dell'edizione nel database e segnalando che
eventuali file già rimossi non sono ripristinati automaticamente.

#### Scenario: Errore dopo un successo

- **WHEN** un file viene eliminato e un successivo tentativo fallisce
- **THEN** la procedura si ferma, i dati dell'edizione rimangono nel database e l'esito parziale viene segnalato

#### Scenario: Timeout o interruzione

- **WHEN** un tentativo di eliminazione ha esito non accertato o l'app si interrompe durante il tentativo
- **THEN** il sistema non dichiara completata la cancellazione e mantiene le informazioni necessarie per verificare l'esito

#### Scenario: Esito non verificato

- **WHEN** non è stato accertato se l'operazione esterna sia terminata e quale sia stato il suo esito
- **THEN** il sistema non ripete automaticamente il tentativo e non elimina i dati dell'edizione

#### Scenario: Ripresa dopo verifica

- **WHEN** un amministratore ha accertato e attestato esito e termine dell'operazione incerta
- **THEN** può riprendere esplicitamente la procedura senza perdere gli esiti già confermati

### Requirement: Completamento atomico e concorrenza

Il sistema MUST impedire che richieste concorrenti o interruzioni producano
una cancellazione parziale dei dati nel database o coinvolgano altre edizioni.

#### Scenario: Richieste contemporanee

- **WHEN** due richieste tentano contemporaneamente di cancellare la stessa edizione
- **THEN** una sola procedura può operare e l'altra riceve un esito esplicito senza duplicare le operazioni esterne

#### Scenario: Errore nel database

- **WHEN** la cancellazione finale dei dati nel database fallisce
- **THEN** le modifiche ai dati dell'edizione vengono annullate e l'amministratore viene informato dell'eventuale cancellazione dei file già avvenuta

### Requirement: Limiti della cancellazione

Il sistema MUST distinguere la cancellazione dell'app dalla gestione di
copie esterne, backup, esportazioni e messaggi già inviati.

#### Scenario: Copie fuori dal perimetro

- **WHEN** viene mostrato il risultato della procedura
- **THEN** il sistema non dichiara cancellati Drive, backup, esportazioni o messaggi già inviati e ne ricorda la gestione separata
