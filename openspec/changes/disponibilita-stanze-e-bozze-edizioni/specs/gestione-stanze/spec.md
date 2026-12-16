# Spec Delta

## ADDED Requirements

### Requirement: Gestione multipla delle indisponibilita delle stanze

Il sistema MUST consentire a un amministratore attivo di selezionare piu stanze di un piano dell'edizione attiva e applicare o rimuovere le loro indisponibilita per intero evento o intervallo di notti, in un'unica operazione atomica protetta.

#### Scenario: Intervallo su piu stanze
- **WHEN** l'amministratore seleziona stanze e un intervallo valido con prima e ultima notte incluse
- **THEN** l'operazione modifica soltanto le indisponibilita proprie delle stanze selezionate nelle notti indicate senza duplicare blocchi gia presenti

#### Scenario: Intero evento
- **WHEN** l'amministratore applica l'indisponibilita per intero evento alle stanze selezionate
- **THEN** queste restano indisponibili per tutto l'evento anche se successivamente cambiano le date

#### Scenario: Rimozione completa dei blocchi propri
- **WHEN** l'amministratore rimuove l'indisponibilita per intero evento
- **THEN** vengono rimossi il blocco generale e quelli per notte delle sole stanze selezionate, senza modificare blocchi di edificio o piano

#### Scenario: Richiesta non valida
- **WHEN** la selezione e vuota, contiene stanze estranee al piano o all'edizione, oppure l'intervallo e invertito o esterno ai periodi configurati
- **THEN** il sistema segnala il problema e non modifica alcuna stanza

#### Scenario: Nessuna data configurata
- **WHEN** mancano i periodi necessari per determinare le notti
- **THEN** il sistema spiega perche griglia e operazioni su intervallo non sono disponibili senza inventare date, mantenendo utilizzabile il blocco per intero evento

#### Scenario: Permessi o stato cambiati
- **WHEN** una richiesta proviene da un utente non autorizzato, ha una protezione non valida o riguarda un'edizione non piu attiva
- **THEN** il sistema rifiuta l'intera modifica anche tramite richiesta diretta

### Requirement: Griglia consultabile delle indisponibilita

Il sistema MUST mostrare per edificio e piano una griglia di stanze e notti, distinguendo disponibilita effettiva, blocchi propri, blocchi ereditati, verifica richiesta e occupazione coinvolta. La selezione delle stanze e i comandi su intervallo MUST essere utilizzabili anche da telefono e tastiera senza affidarsi solo al colore.

#### Scenario: Blocco ereditato
- **WHEN** una stanza e bloccata dal suo edificio o piano
- **THEN** la griglia mostra l'origine del blocco e rimuovere un blocco proprio non viene presentato come ripristino della disponibilita effettiva

#### Scenario: Blocco generale e rimozione parziale
- **WHEN** viene rimosso un intervallo ma resta un blocco generale della stanza
- **THEN** il blocco generale resta attivo e il sistema spiega che la stanza e ancora indisponibile

#### Scenario: Occupanti coinvolti
- **WHEN** viene registrata un'indisponibilita su stanze con assegnazioni
- **THEN** le assegnazioni restano collegate e il sistema rende riconoscibili le notti e le occupazioni da ricollocare senza spostarle automaticamente

#### Scenario: Navigazione e conferma
- **WHEN** l'amministratore seleziona stanze e un'azione
- **THEN** prima dell'invio vede quantita selezionata, piano, ambito temporale e operazione; dopo il salvataggio resta nello stesso contesto e vede lo stato aggiornato

### Requirement: Copia selettiva delle strutture nella bozza

Il sistema MUST consentire a un amministratore attivo di scegliere gli edifici dell'edizione attuale da copiare in una bozza, senza sovrascrivere strutture gia presenti e senza copiare assegnazioni o indisponibilita. Ogni edificio copiato MUST richiedere verifica delle disponibilita.

#### Scenario: Scelta esplicita
- **WHEN** l'amministratore consulta una bozza con un'edizione attiva disponibile
- **THEN** puo scegliere gli edifici mancanti mostrando nomi, numero di piani, stanze e posti senza copiarli automaticamente

#### Scenario: Copia confermata
- **WHEN** conferma la copia di alcuni edifici ancora mancanti
- **THEN** sono copiati solo quegli edifici con piani, stanze, nomi, capienze e zone giovani; tutti i blocchi di disponibilita sono azzerati, le assegnazioni non sono copiate e gli edifici restano da verificare

#### Scenario: Duplicato o selezione divenuta non valida
- **WHEN** un edificio selezionato e gia presente nella bozza, non appartiene piu all'edizione attuale o la destinazione non e piu una bozza
- **THEN** l'intera operazione viene rifiutata con un messaggio esplicito, senza duplicati o copie parziali

#### Scenario: Fonte assente
- **WHEN** non esiste un'edizione attiva da cui copiare
- **THEN** la bozza mostra le proprie strutture e spiega che la copia non e disponibile

#### Scenario: Attivazione successiva
- **WHEN** viene attivata una bozza con edifici copiati
- **THEN** quegli edifici e le loro stanze restano gli stessi e le assegnazioni restano bloccate fino alla verifica esplicita di ciascun edificio

#### Scenario: Accesso non autorizzato
- **WHEN** un utente privo dei privilegi attuali o con richiesta non protetta tenta di copiare strutture nella bozza
- **THEN** il sistema non copia nulla e segnala il rifiuto
