# Spec Delta

## ADDED Requirements

### Requirement: Messaggio per report pasti senza righe

Quando il report pasti non contiene righe, la pagina MUST mostrare il messaggio «Nessun dato disponibile per il report con il filtro selezionato.».

#### Scenario: Report senza righe

- **WHEN** un operatore autenticato visualizza un report pasti senza righe
- **THEN** la pagina mostra «Nessun dato disponibile per il report con il filtro selezionato.»

#### Scenario: Report con righe

- **WHEN** un operatore autenticato visualizza un report pasti con almeno una riga
- **THEN** la pagina non mostra il messaggio previsto per il report senza righe
