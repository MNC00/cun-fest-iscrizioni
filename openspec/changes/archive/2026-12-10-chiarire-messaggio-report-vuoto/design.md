# Design

## Context

La rotta del report passa le `righe` al template, che mostra già un messaggio quando la lista è vuota. Per motivazione e comportamento atteso, vedere la proposta e la specifica delta.

## Goals / Non-Goals

**Goals:**

- Verificare la presentazione del messaggio senza dipendere da dati o servizi reali.

**Non-Goals:**

- Modificare la rotta, le regole del report, il CSV o l'autenticazione.
- Dimostrare con questo test il comportamento dei servizi esterni o l'isolamento dell'intero sistema.

## Decisions

- Sostituire il solo testo nel ramo vuoto del template esistente. Modificare il calcolo o introdurre una nuova logica sarebbe superfluo.
- Preferire un test del rendering Jinja con contesto inventato, senza importare o avviare l'applicazione: questo limita le dipendenze rispetto a una prova dell'intero server. Simulare le funzioni di contesto necessarie al template; verificare prima che configurazione, database e servizi esterni non vengano coinvolti.
- Controllare sia il caso senza righe sia quello con una riga inventata. I test coprono la presentazione, non l'autenticazione o i conteggi.

## Risks / Trade-offs

- Il rendering isolato non verifica l'integrazione completa della pagina → dichiarare esplicitamente il limite e non sostituirlo con una prova su servizi reali.
- Un test potrebbe caricare configurazioni o avviare connessioni indirette → ispezionare e verificare prima il comando e le dipendenze effettive; se l'isolamento non è accertabile, fermarsi e riferire il blocco.
