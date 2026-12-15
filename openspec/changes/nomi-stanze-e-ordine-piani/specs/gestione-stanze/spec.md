# Spec Delta

## ADDED Requirements

### Requirement: Proposte di nomi per nuove stanze

Il sistema MUST proporre nomi numerici con almeno due cifre nella creazione delle stanze, lasciando all'amministratore la possibilità di modificarli prima del salvataggio.

#### Scenario: Numero inferiore a dieci
- **WHEN** l'amministratore prepara una nuova stanza numerica con numero 1
- **THEN** il numero proposto è 01, senza alterare i numeri di almeno due cifre

#### Scenario: Edificio con un solo piano
- **WHEN** l'amministratore prepara una nuova stanza numerica in un edificio con un solo piano
- **THEN** il nome proposto usa il nome dell'edificio e il numero, ad esempio «Fattoria #01»

#### Scenario: Nome personalizzato
- **WHEN** l'amministratore modifica il nome proposto
- **THEN** il sistema conserva il nome scelto, se valido, senza imporre la convenzione numerica

#### Scenario: Creazione multipla
- **WHEN** l'amministratore prepara un gruppo numerico di stanze
- **THEN** l'anteprima propone i nomi coerenti e modificabili, conservando i controlli di unicità e capienza

### Requirement: Ordinamento fisico dei piani

Il sistema MUST presentare i piani della Villa e della Serenissima nell'ordine fisico concordato nelle viste e nei riepiloghi ordinati per piano.

#### Scenario: Piani della Villa
- **WHEN** sono mostrati i piani della Villa
- **THEN** Piano Nobile precede Purgatorio, che precede Paradiso

#### Scenario: Piani della Serenissima
- **WHEN** sono mostrati i piani della Serenissima
- **THEN** Piano terra precede Primo piano

#### Scenario: Altri edifici e piani
- **WHEN** un edificio o un piano non corrisponde a quelli con ordine concordato
- **THEN** resta visibile con un ordinamento deterministico, senza perdere stanze o confonderne l'occupazione

### Requirement: Rinomina conservativa delle stanze esistenti

La rinomina delle stanze esistenti MUST preservare identificativi, assegnazioni, capienze e indisponibilità e fermarsi senza modifiche parziali in caso di conflitto.

#### Scenario: Nomi numerici dell'edizione concordata
- **WHEN** viene eseguita la rinomina autorizzata sull'edizione concordata
- **THEN** i numeri a una cifra diventano a due cifre anche nei nomi con suffissi e le stanze numeriche di Corridoio padre, Fattoria e Primula usano il nome dell'edificio

#### Scenario: Nome di destinazione già presente
- **WHEN** una rinomina produrrebbe un duplicato nel piano o i dati non corrispondono alle precondizioni previste
- **THEN** l'operazione segnala il conflitto e non cambia alcuna stanza

#### Scenario: Assegnazioni e altre edizioni
- **WHEN** una stanza assegnata viene rinominata
- **THEN** le sue assegnazioni e indisponibilità restano collegate e le altre edizioni rimangono inalterate
