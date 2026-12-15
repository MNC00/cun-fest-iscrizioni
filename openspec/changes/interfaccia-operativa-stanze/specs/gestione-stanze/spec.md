# Spec Delta

## ADDED Requirements

### Requirement: Sintesi tabellare delle sistemazioni

Il sistema MUST offrire una sintesi tabellare per edificio e notte con occupazione, capacità disponibile, criticità e numero di persone con almeno una notte ancora da sistemare.

#### Scenario: Occupazione diversa per notte
- **WHEN** la disponibilità o l'occupazione di un edificio varia durante il festival
- **THEN** la sintesi mostra i valori pertinenti per ciascuna notte e distingue i posti indisponibili da quelli liberi

#### Scenario: Persona parzialmente sistemata
- **WHEN** una persona ha più notti mancanti o solo parte del soggiorno assegnata
- **THEN** viene conteggiata una sola volta tra le persone ancora da sistemare e l'operatore può consultare le notti mancanti

#### Scenario: Assegnazioni in una stanza indisponibile
- **WHEN** una stanza occupata diventa indisponibile
- **THEN** la sintesi rende riconoscibile la criticità e non presenta gli occupanti come posti disponibili

### Requirement: Consultazione tabellare per edificio

Il sistema MUST permettere agli operatori autorizzati di aprire una pagina per edificio con stanze raggruppate per piano e occupazione e disponibilità per notte.

#### Scenario: Dettaglio di una stanza
- **WHEN** l'operatore seleziona una stanza nella pagina dell'edificio
- **THEN** può consultare occupanti, notti, criticità e azioni disponibili senza aprire i dettagli di tutte le altre stanze

#### Scenario: Navigazione contestuale
- **WHEN** l'operatore passa dalla sintesi a un edificio
- **THEN** può riconoscere edificio e piano consultati e tornare alla sintesi

### Requirement: Accesso alle persone da sistemare

Il sistema MUST offrire una lista tabellare consultabile e ricercabile delle persone o dei nuclei con notti mancanti o criticità, con accesso ai dettagli e alle proposte.

#### Scenario: Nucleo con esigenze diverse
- **WHEN** i membri di un nucleo hanno notti mancanti differenti
- **THEN** il dettaglio distingue persone e notti da sistemare senza assumere soggiorni identici

#### Scenario: Preferenze riservate
- **WHEN** l'operatore consulta la lista sintetica
- **THEN** le note e le preferenze non sono esposte automaticamente e restano accessibili intenzionalmente agli autorizzati

### Requirement: Assegnazione da stanza e da persona

Il sistema MUST consentire agli operatori autorizzati di avviare un'assegnazione sia dal dettaglio di una stanza sia dalla persona o dal nucleo, mostrando le notti coinvolte prima della conferma.

#### Scenario: Percorsi equivalenti
- **WHEN** l'operatore avvia la stessa assegnazione da uno dei due percorsi
- **THEN** il sistema applica gli stessi controlli di autorizzazione, soggiorno, disponibilità, capienza, concorrenza e conferma delle eccezioni

#### Scenario: Situazione cambiata
- **WHEN** disponibilità o assegnazioni cambiano prima della conferma
- **THEN** il sistema rivalida la richiesta, segnala il conflitto e non salva parzialmente

### Requirement: Creazione multipla di stanze per piano

Il sistema MUST permettere agli amministratori di preparare più stanze di un piano tramite gruppi di quantità e capienza, con numerazione configurabile per piano e anteprima modificabile prima del salvataggio.

#### Scenario: Gruppi con capienze diverse
- **WHEN** l'amministratore prepara per uno stesso piano gruppi con capienze differenti
- **THEN** l'anteprima elenca ogni stanza con nome e capienza e mostra i totali prima della conferma

#### Scenario: Nomi personalizzati
- **WHEN** l'amministratore modifica nell'anteprima il nome numerico generato per una stanza
- **THEN** può assegnarle un nome specifico senza cambiare automaticamente i nomi delle altre

#### Scenario: Duplicato o dato non valido
- **WHEN** l'anteprima contiene un nome già usato nello stesso piano, un duplicato interno o una capienza non valida
- **THEN** il sistema segnala il problema e non crea solo una parte delle stanze

#### Scenario: Limite di una creazione multipla
- **WHEN** l'amministratore prepara o invia più di 500 stanze in una sola operazione
- **THEN** il sistema rifiuta l'operazione e segnala il limite, consentendo successive operazioni distinte

### Requirement: Copia delle strutture tra edizioni

Il sistema MUST consentire a un amministratore di copiare gli edifici mancanti da una precedente edizione in quella attiva, senza modificare edifici già presenti e senza copiare assegnazioni o indisponibilità.

#### Scenario: Edifici già presenti
- **WHEN** l'edizione attiva contiene già un edificio corrispondente a uno dell'origine
- **THEN** il sistema non lo sovrascrive e mostra quali edifici saranno aggiunti o esclusi prima della conferma

#### Scenario: Contenuto della copia
- **WHEN** viene confermata la copia di un edificio mancante
- **THEN** sono copiati i suoi piani, nomi, stanze, capienze e impostazioni di zona giovani, senza copiare indisponibilità annuali o per notte né assegnazioni di persone

#### Scenario: Copia non riuscita
- **WHEN** la copia non supera i controlli o si verifica un errore
- **THEN** il sistema segnala l'errore e non lascia una copia parziale

### Requirement: Verifica delle disponibilità degli edifici copiati

Il sistema MUST contrassegnare ogni edificio copiato come da verificare e impedire nuove assegnazioni alle sue stanze finché un amministratore non conferma esplicitamente la verifica delle disponibilità per quell'edizione.

#### Scenario: Blocco prima della verifica
- **WHEN** un operatore tenta un'assegnazione in un edificio copiato non verificato
- **THEN** il sistema la rifiuta anche tramite richiesta diretta e indica che la verifica è necessaria

#### Scenario: Verifica edificio per edificio
- **WHEN** un amministratore conferma la verifica di un edificio copiato
- **THEN** quell'edificio diventa utilizzabile per assegnazioni che rispettano gli altri vincoli, senza sbloccare gli altri edifici non verificati

#### Scenario: Consultazione e configurazione durante la verifica
- **WHEN** un edificio copiato è ancora da verificare
- **THEN** gli autorizzati possono consultarlo e l'amministratore può registrare le indisponibilità prima della conferma

### Requirement: Tabelle utilizzabili su dispositivi diversi

Il sistema MUST rendere consultabili tabelle, dettagli e operazioni su computer, tablet e telefono senza dipendere esclusivamente dal colore per trasmettere stati o criticità.

#### Scenario: Tabella più larga dello schermo
- **WHEN** una tabella con le notti non entra nello schermo
- **THEN** l'operatore può raggiungere tutte le colonne mantenendo riconoscibile l'edificio o la stanza della riga

#### Scenario: Stato di una stanza
- **WHEN** una stanza è indisponibile, da verificare o presenta un conflitto
- **THEN** lo stato è riconoscibile anche tramite testo o un'alternativa non basata solo sul colore
