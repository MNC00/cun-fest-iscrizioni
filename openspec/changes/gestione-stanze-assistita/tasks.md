# Tasks

## 1. Modello e migrazione

- [x] 1.1 Definire modelli e vincoli per strutture, disponibilità e assegnazioni per edizione; verificare con dati inventati capienza positiva, identificazioni e unicità persona/notte.
- [x] 1.2 Preparare script SQL non distruttivi per i nuovi dati e il genere nullable; verificarli su uno schema di prova isolato, inclusi dati preesistenti senza genere.
- [x] 1.3 Documentare prerequisiti, compatibilità, verifiche e procedura di ripristino senza eseguire migrazioni reali; controllare la coerenza con gli script preparati.

## 2. Iscrizioni e preferenze

- [x] 2.1 Validare M, F e preferisco non indicarlo per ogni nuovo partecipante, anche nelle estensioni; verificare sul server rifiuto atomico di scelta assente o non valida.
- [x] 2.2 Aggiornare il modulo pubblico per scelta obbligatoria e preferenze facoltative individuali e comuni; verificare con test browser isolati l'invio singolo e multiplo e il messaggio sul nucleo.
- [x] 2.3 Conservare le preferenze comuni successive senza sovrascrivere le precedenti; verificare estensioni con e senza nuova preferenza e assenza di divulgazione delle richieste precedenti nel modulo pubblico.
- [x] 2.4 Aggiornare modifica e consultazione operatore preservando note e dati mancanti precedenti; verificare che una vecchia iscrizione rimanga modificabile senza genere.
- [x] 2.5 Aggiornare la documentazione dei campi e delle modifiche all'API; verificare che descriva l'obbligo per nuovi partecipanti e la compatibilità dei dati precedenti.

## 3. Permessi e configurazione

- [x] 3.1 Introdurre controlli server distinti per consultazione, assegnazione e configurazione; verificare richieste dirette di utenti anonimi, operatori, amministratori e ruoli revocati.
- [x] 3.2 Implementare configurazione di edifici, piani, stanze e zone giovani; verificare creazione, identificazioni, capienza e separazione per edizione.
- [x] 3.3 Gestire disponibilità per notte a livello edificio, piano e stanza; verificare intervalli parziali e precedenza delle indisponibilità.
- [x] 3.4 Proteggere le nuove scritture da richieste provenienti da altri siti; verificare richieste senza protezione valida e con operatore non autorizzato.
- [x] 3.5 Documentare la configurazione delle strutture e la verifica delle disponibilità a ogni edizione; controllare che le istruzioni non prevedano modifiche a sistemi reali senza conferma.

## 4. Assegnazioni e criticità

- [x] 4.1 Calcolare le notti ordinarie e i posti liberi; verificare arrivo incluso, partenza esclusa, date uguali, mancanti e incoerenti.
- [x] 4.2 Implementare assegnazioni e spostamenti per intervalli con transazioni atomiche; verificare cambi stanza, rifiuto di doppie assegnazioni e operazioni parziali.
- [x] 4.3 Applicare capienza e disponibilità anche in concorrenza; verificare con due transazioni su PostgreSQL di prova isolato l'ultimo posto e la rivalidazione di proposte obsolete.
- [x] 4.4 Gestire indisponibilità e capienza cambiate dopo l'assegnazione; verificare che i conflitti restino visibili senza cancellazioni o spostamenti automatici.
- [x] 4.5 Segnalare variazioni di date, annullamenti e scelta di dormire altrove; verificare notti parzialmente coperte e conservazione delle assegnazioni incoerenti fino all'intervento operatore.
- [x] 4.6 Segnalare separatamente il pernottamento per lo smontaggio; verificare che non generi un'assegnazione automatica né cambi il calcolo tariffario.
- [x] 4.7 Documentare interventi su conflitti e spostamenti; verificare che siano distinti da assegnazioni automaticamente confermate.

## 5. Suggerimenti e area operatori

- [x] 5.1 Preparare elenco da sistemare e mappa per notte con ricerca e stati parziali; verificare con dati inventati posti, occupazioni e criticità.
- [x] 5.2 Proporre sistemazioni spiegabili privilegiando nuclei più vincolati e coesione familiare; verificare nuclei numerosi, date diverse e assenza di stanze adatte.
- [x] 5.3 Applicare la preferenza di zona per 18–35 anni usando l'età all'arrivo; verificare estremi, età assente, alternativa fuori zona e nucleo non diviso automaticamente.
- [x] 5.4 Segnalare condivisione M/F fra persone di nuclei diversi e richiedere conferma esplicita anche in presenza di familiari; verificare nucleo misto, dato non indicato e rivalidazione dopo modifiche concorrenti.
- [x] 5.5 Rendere consultabili le preferenze e le note esistenti solo agli operatori autorizzati senza interpretarle automaticamente; verificare accessi diretti e testo ambiguo.
- [x] 5.6 Aggiornare navigazione e istruzioni operative; verificare su browser isolato che un operatore possa trovare, proporre e confermare una sistemazione.

## 6. Esportazione e ciclo di vita

- [x] 6.1 Realizzare vista stampabile e file Excel in memoria con i soli campi concordati; verificare cambi stanza, testo simile a formule, avviso di copia obsoleta e assenza di note, preferenze e genere.
- [x] 6.2 Evidenziare le sistemazioni non regolari prima di stampa e download; verificare che i conflitti non siano presentati come assegnazioni confermate.
- [x] 6.3 Coordinare le scritture con l'attivazione delle edizioni; verificare che la chiusura non mescoli assegnazioni o permetta modifiche allo storico.
- [x] 6.4 Integrare la cancellazione esplicita delle edizioni chiuse con i nuovi dati; verificare in ambiente isolato l'eliminazione selettiva e la conservazione delle altre edizioni.
- [x] 6.5 Documentare limiti, protezione e obsolescenza delle copie scaricate; verificare che non siano promesse cancellazioni delle copie esterne.

## 7. Verifiche integrate

- [x] 7.1 Verificare l'isolamento effettivo di configurazione, database e servizi prima dei test; eseguire regressioni mirate con soli dati inventati e registrare i comandi e i risultati.
- [x] 7.2 Eseguire i percorsi browser isolati pertinenti e verificare iscrizione, assegnazione, conflitto e stampa senza invii o servizi reali.
- [x] 7.3 Eseguire le prove concorrenti su PostgreSQL solo se disponibile e isolato; altrimenti registrare esplicitamente il limite senza dichiararle superate.
- [x] 7.4 Rivedere coerenza di documentazione e delta OpenSpec rispetto ai comportamenti realizzati, senza sincronizzare le specifiche principali senza conferma.
