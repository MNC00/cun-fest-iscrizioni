# Spec Delta

## ADDED Requirements

### Requirement: Scelta del genere per nuovi partecipanti

Il sistema MUST richiedere per ciascun nuovo partecipante una scelta fra
«M», «F» e «Preferisco non indicarlo» e validarla anche sul server.

#### Scenario: Nuovo partecipante
- **WHEN** si iscrive un nuovo partecipante con una delle tre opzioni
- **THEN** il sistema registra la scelta insieme alla sua iscrizione

#### Scenario: Opzione mancante o non valida
- **WHEN** una nuova iscrizione contiene un partecipante senza una delle tre opzioni
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro senza salvare parzialmente il nucleo o i partecipanti dell'invio

#### Scenario: Aggiunta a un nucleo esistente
- **WHEN** si aggiunge un nuovo partecipante a un nucleo già iscritto
- **THEN** la scelta è richiesta anche per quel partecipante

### Requirement: Compatibilità delle iscrizioni preesistenti

Il sistema MUST conservare come non disponibile il genere assente nei
dati preesistenti e non bloccare per questo la modifica operatore.

#### Scenario: Modifica senza completamento
- **WHEN** un operatore modifica una vecchia iscrizione senza specificare il genere mancante
- **THEN** può salvarla se gli altri controlli sono soddisfatti e il dato resta da verificare

#### Scenario: Nessuna inferenza
- **WHEN** un'iscrizione preesistente non contiene il genere
- **THEN** il sistema non lo deduce da nome o altri dati

### Requirement: Preferenze facoltative di sistemazione

Il sistema MUST consentire preferenze di stanza facoltative in testo
libero per il nucleo e per ciascun partecipante, conservando le note esistenti.

#### Scenario: Richieste del nucleo e individuali
- **WHEN** chi iscrive compila una preferenza comune e una preferenza per una persona
- **THEN** il sistema conserva entrambe nelle rispettive associazioni

#### Scenario: Nessuna preferenza
- **WHEN** i campi di preferenza sono lasciati vuoti
- **THEN** l'assenza delle preferenze non impedisce l'iscrizione

#### Scenario: Note preesistenti
- **WHEN** una vecchia iscrizione contiene note generali
- **THEN** le note restano consultabili e non sono automaticamente reinterpretate o cancellate

### Requirement: Informazione sulla sistemazione del nucleo

Il sistema MUST spiegare nel modulo che non è necessario richiedere
esplicitamente che i membri del nucleo dormano insieme.

#### Scenario: Compilazione di un nucleo
- **WHEN** una persona compila le preferenze di sistemazione
- **THEN** vede che il sistema considera già il nucleo insieme nelle proposte, senza promettere la disponibilità di una stanza

### Requirement: Preferenze comuni nelle estensioni

Il sistema MUST conservare le precedenti preferenze comuni quando
un'estensione del nucleo aggiunge una nuova preferenza comune.

#### Scenario: Nuova preferenza comune
- **WHEN** un invio che aggiunge partecipanti contiene una preferenza comune
- **THEN** il sistema la aggiunge senza sovrascrivere le richieste comuni precedenti

#### Scenario: Estensione senza nuova preferenza
- **WHEN** l'invio non contiene una nuova preferenza comune
- **THEN** le preferenze comuni già registrate rimangono inalterate

### Requirement: Preferenze come richieste

Il sistema MUST rendere le preferenze disponibili agli operatori
autorizzati come testo da valutare, senza convertirle automaticamente
in vincoli o garantire che siano soddisfatte.

#### Scenario: Preferenza non interpretabile
- **WHEN** una preferenza contiene testo libero o una richiesta ambigua
- **THEN** il sistema la mostra per la valutazione umana senza creare un'assegnazione automatica
