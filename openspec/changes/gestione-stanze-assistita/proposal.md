# Proposal

## Why

Organizzare i pernottamenti richiede di conciliare capacità e disponibilità
variabili con nuclei, preferenze e modifiche dell'ultimo momento. Gli
operatori hanno bisogno di uno strumento che renda visibili le criticità e
proponga soluzioni senza sostituirsi alle loro decisioni.

## What Changes

- Introdurre un'area operatori con edifici, piani, stanze, capienze e
  disponibilità per notte; gli amministratori configurano le strutture.
- Mostrare persone da sistemare e mappa delle stanze, suggerire alternative
  motivate e consentire assegnazioni, spostamenti e cambi stanza per notte
  solo su scelta dell'operatore.
- Favorire la sistemazione dei nuclei insieme e le zone giovani per la
  fascia 18–35 anni; segnalare conflitti, dati mancanti e sistemazioni che
  richiedono una decisione umana.
- Gestire le indisponibilità comunicate successivamente senza cancellare
  le assegnazioni interessate; distinguere chi dorme altrove e la notte
  dello smontaggio gestita separatamente con il custode.
- **BREAKING**: per ogni nuovo partecipante richiedere nell'iscrizione una
  scelta fra M, F e «Preferisco non indicarlo», validata anche dal server.
  Le iscrizioni preesistenti senza dato restano modificabili.
- Aggiungere preferenze di stanza facoltative in testo libero per nucleo
  e persona, mantenendo le note esistenti e conservando le preferenze comuni
  precedenti quando si aggiungono persone a un nucleo.
- Offrire una vista stampabile e un file scaricabile con soli edificio,
  piano, stanza, nomi e date di soggiorno.

Non rientrano nella prima versione l'assegnazione automatica complessiva,
nuovi ruoli granulari, comunicazioni automatiche al custode, variazioni
dei prezzi e sistemazione automatica della notte dello smontaggio.

## Capabilities

### New Capabilities

- `gestione-stanze`: configurazione, disponibilità, assegnazioni assistite,
  criticità e riepiloghi delle sistemazioni per edizione.

### Modified Capabilities

- `iscrizioni`: raccolta del genere e delle preferenze di sistemazione,
  compatibilità con iscrizioni preesistenti e nuclei estesi.

## Impact

- Modelli e schema PostgreSQL, script di migrazione non distruttivi,
  associazioni a edizioni e procedure di cancellazione storica.
- Modulo pubblico e API di iscrizione, modifica operatore, navigazione,
  nuove viste e operazioni protette dell'area operatori.
- Permessi server, gestione concorrenza, conservazione dei dati personali,
  stampa ed export; possibile riuso della libreria Excel già presente.
- Prove con dati inventati e ambienti isolati. Migrazioni effettive,
  distribuzione e accesso a servizi reali richiedono autorizzazioni distinte.
