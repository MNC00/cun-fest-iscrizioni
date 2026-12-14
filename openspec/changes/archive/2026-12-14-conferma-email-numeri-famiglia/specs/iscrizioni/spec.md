# Spec Delta

## ADDED Requirements

### Requirement: Identificativi tecnici dei nuclei non mostrati

Il sistema MUST non mostrare il numero tecnico identificativo della famiglia
nelle schermate di conferma pubblica, operative e storiche; MUST mantenere
inalterati gli identificativi e i collegamenti esistenti.

#### Scenario: Conferma pubblica

- **WHEN** una nuova iscrizione o un'estensione del nucleo è registrata
- **THEN** la conferma non mostra il numero identificativo della famiglia

#### Scenario: Consultazione operativa e storica

- **WHEN** un operatore consulta o modifica un'iscrizione oppure un
  amministratore consulta lo storico
- **THEN** la schermata non mostra il numero identificativo della famiglia

#### Scenario: Dati già presenti

- **WHEN** la modifica viene applicata
- **THEN** i nuclei esistenti mantengono i propri identificativi e relazioni
  senza reset o rinumerazione

### Requirement: Risultato della conferma email comunicato con prudenza

Il sistema MUST conservare l'iscrizione registrata e comunicare in modo
veritiero eventuali problemi della conferma email, senza presentare come
fallito un invio il cui esito non è accertabile.

#### Scenario: Problema prima del tentativo di invio

- **WHEN** il sistema accerta che la conferma non è stata inviata
- **THEN** non annulla l'iscrizione e segnala che l'invio non è avvenuto

#### Scenario: Esito esterno incerto

- **WHEN** non è possibile accertare se l'invio sia avvenuto
- **THEN** il sistema segnala l'incertezza e non ritenta automaticamente

#### Scenario: Fornitore accetta l'invio

- **WHEN** il fornitore conferma l'accettazione dell'invio
- **THEN** il sistema non presenta l'accettazione come prova di consegna

### Requirement: Protezione delle operazioni email incerte

Il sistema MUST conservare la tracciabilità delle conferme dall'esito
incerto e non risolverle automaticamente senza accertamento.

#### Scenario: Esito non accertato

- **WHEN** una conferma resta dall'esito incerto
- **THEN** l'operazione rimane consultabile secondo i permessi previsti e
  continua a bloccare il passaggio di edizione secondo le regole esistenti
