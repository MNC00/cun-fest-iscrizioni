# Spec Delta

## Purpose

Definire un'identità visiva coerente, leggibile e utilizzabile nelle pagine pubbliche e dell'area operatori di CUN Fest.

## ADDED Requirements

### Requirement: Identità coordinata nelle pagine

Le pagine pubbliche e dell'area operatori MUST presentare uno stile coordinato, moderno e accogliente, con il blu derivato dal logo e sfondi leggibili. La navigazione pubblica e l'intestazione operatori MUST mostrare il logo originale fornito dall'utente, senza modificarlo.

#### Scenario: Navigazione pubblica e area operatori

- **WHEN** una persona visualizza una pagina con navigazione pubblica o un operatore visualizza una pagina con intestazione operatori
- **THEN** vede il logo originale e uno stile coerente con la direzione visiva approvata

#### Scenario: Pagine senza navigazione condivisa

- **WHEN** una persona visualizza una pagina pubblica che non usa la navigazione condivisa
- **THEN** la pagina mantiene un aspetto coerente senza aggiungere accessi o funzionalità non previsti

### Requirement: Dicitura PgSTIMM

Quando l'organizzazione è nominata nei testi dell'interfaccia, inclusi i testi alternativi delle immagini, il sistema MUST usare la dicitura `PgSTIMM`. Il logo originale MUST restare invariato, inclusa la scritta che già contiene.

#### Scenario: Nome accanto al logo

- **WHEN** il nome viene mostrato o associato al logo come testo alternativo
- **THEN** la dicitura usata è `PgSTIMM` e l'immagine originale non viene modificata

### Requirement: Leggibilità e adattamento agli schermi

Le pagine MUST mantenere testo e controlli leggibili e raggiungibili su schermi larghi e stretti. Il testo normale MUST avere contrasto almeno 4,5:1 e il testo grande almeno 3:1 rispetto allo sfondo; lo stato di focus MUST essere visibile durante la navigazione da tastiera.

#### Scenario: Pagina a larghezza ridotta

- **WHEN** una pagina viene visualizzata a 320 pixel di larghezza
- **THEN** contenuti e controlli restano leggibili e raggiungibili senza scorrimento orizzontale dell'intera pagina; le tabelle ampie possono scorrere nel proprio contenitore

#### Scenario: Uso da tastiera

- **WHEN** una persona naviga tra i controlli interattivi con la tastiera
- **THEN** il controllo con focus è visibile e utilizzabile

### Requirement: Funzioni esistenti preservate

Il rifacimento MUST preservare campi, validazioni, navigazione, autorizzazioni e azioni esistenti, comprese iscrizioni, pagamenti, ricevute e report.

#### Scenario: Modulo di iscrizione

- **WHEN** una persona cambia il tipo di iscrizione e aggiunge o rimuove partecipanti nei casi previsti
- **THEN** i campi e le interazioni continuano a comportarsi come prima del rifacimento

#### Scenario: Funzioni operatore

- **WHEN** un operatore autorizzato usa filtri, azioni o esportazione nelle pagine ridisegnate
- **THEN** le funzioni restano disponibili con gli stessi permessi e comportamenti precedenti
