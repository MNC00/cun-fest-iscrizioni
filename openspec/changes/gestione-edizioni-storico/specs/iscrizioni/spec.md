# Spec Delta

## ADDED Requirements

### Requirement: Nuove iscrizioni nell'edizione attiva

Il sistema MUST associare ogni nuovo nucleo e partecipante all'edizione attiva e usare le date e tariffe di quell'edizione.

#### Scenario: Nuova iscrizione

- **WHEN** viene inviata un'iscrizione valida mentre esiste un'edizione attiva
- **THEN** i nuovi dati appartengono a quell'edizione e non alle bozze o alle edizioni chiuse

#### Scenario: Estensione di un nucleo

- **WHEN** una richiesta cerca un nucleo esistente da estendere
- **THEN** il sistema considera solo i nuclei dell'edizione attiva

#### Scenario: Indirizzo presente in una vecchia edizione

- **WHEN** l'indirizzo di un nucleo esiste solo in un'edizione chiusa
- **THEN** non viene usato come nucleo esistente dell'edizione attiva

### Requirement: Operazioni ordinarie isolate per edizione

Le viste e le operazioni ordinarie di iscrizioni, pagamenti e comunicazioni MUST usare solo i dati dell'edizione attiva.

#### Scenario: Visualizzazione operativa

- **WHEN** un operatore consulta dashboard o pagamenti
- **THEN** vede solo i dati dell'edizione attiva

#### Scenario: Comunicazione

- **WHEN** un operatore invia una comunicazione ai destinatari selezionati
- **THEN** il sistema seleziona destinatari solo nell'edizione attiva

#### Scenario: Identificativo di un'edizione chiusa

- **WHEN** viene inviata direttamente una richiesta operativa che identifica un'iscrizione, pagamento o ricevuta di un'edizione chiusa
- **THEN** il sistema rifiuta l'operazione senza modificarne i dati o esporne i file

### Requirement: Link personali delle edizioni chiuse

Il sistema MUST disabilitare i link personali di annullamento e di gestione delle ricevute riferiti a un'edizione chiusa.

#### Scenario: Vecchio link di annullamento

- **WHEN** viene aperto o usato un link di annullamento di un'edizione chiusa
- **THEN** il sistema non permette l'annullamento e mostra una risposta comprensibile

#### Scenario: Vecchio link delle ricevute

- **WHEN** viene aperto o usato un link delle ricevute di un'edizione chiusa
- **THEN** il sistema non espone le ricevute e non accetta caricamenti

### Requirement: Passaggio sicuro tra edizioni

Il sistema MUST impedire che il passaggio a una nuova edizione mescoli o attribuisca erroneamente dati ed effetti delle operazioni in corso.

#### Scenario: Invio durante l'attivazione

- **WHEN** un'iscrizione o un'operazione viene eseguita contemporaneamente all'attivazione di una nuova edizione
- **THEN** viene elaborata coerentemente per una sola edizione oppure rifiutata a causa del passaggio senza salvare dati parziali o inviare comunicazioni per l'edizione errata; gli esiti distinti dei file e le regole esistenti sui fallimenti restano applicabili

#### Scenario: Effetto esterno dall'esito incerto

- **WHEN** l'esito di un invio o caricamento non è accertato
- **THEN** il sistema non ritenta silenziosamente l'effetto e mantiene bloccata l'attivazione fino all'accertamento

### Requirement: Riferimenti per la verifica degli effetti esterni

Il sistema MUST registrare prima di ogni tentativo esterno un identificativo tecnico distinto e i riferimenti minimi necessari per riconoscerlo, anche negli invii multipli. Per i file MUST registrare il riferimento tecnico prima del caricamento; per le email MUST prevedere un identificativo del messaggio. La rintracciabilità presso i fornitori non è garantita.

#### Scenario: Interruzione dopo l'avvio di un tentativo

- **WHEN** l'applicazione si interrompe dopo l'avvio di un invio o caricamento
- **THEN** il riferimento del tentativo resta disponibile per la verifica amministrativa protetta e l'esito non viene assunto automaticamente

### Requirement: Esito distinto per ricevute multiple

Il sistema MUST distinguere gli esiti dei file inviati insieme, conservare i file il cui caricamento e riferimento sono confermati e comunicare chiaramente i fallimenti e gli eventuali esiti incerti. I file e i riferimenti conservati MUST appartenere alla stessa edizione dell'operazione.

#### Scenario: Alcuni file riescono e altri falliscono

- **WHEN** solo alcuni file di un invio multiplo sono caricati e registrati con esito confermato
- **THEN** il sistema conserva e indica i file riusciti, segnala quelli falliti e non presenta l'intero invio come riuscito

#### Scenario: Esito del file incerto

- **WHEN** non è accertato se un file sia stato caricato o correttamente registrato
- **THEN** il sistema segnala l'incertezza, non presenta il file come riuscito e mantiene bloccata l'attivazione fino all'accertamento

#### Scenario: Riferimento e dati incoerenti

- **WHEN** un file esterno e il suo riferimento nel database non sono riconciliati
- **THEN** il sistema non dichiara risolta l'operazione e non esegue recuperi o nuovi tentativi automatici

#### Scenario: Passaggio durante l'invio multiplo

- **WHEN** un'attivazione viene richiesta mentre è in corso un invio multiplo
- **THEN** l'attivazione viene rifiutata finché l'operazione è in corso o presenta esiti incerti, senza attribuire file o riferimenti a un'altra edizione
