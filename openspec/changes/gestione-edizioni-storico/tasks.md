# Tasks

## 1. Preparazione sicura e modello dati

- [x] 1.1 Esaminare runner, configurazione e percorsi di test prima di eseguirli; verificare isolamento da database, email, Drive e Storage reali e documentarne i limiti.
- [x] 1.2 Definire edizioni, stati e relazioni di nuclei, periodi e tariffe; verificare con test su dati inventati integrità, separazione della configurazione e unicità dell'edizione attiva.
- [x] 1.3 Preparare migrazione non distruttiva, incluse le strutture del registro delle operazioni, e guida di verifica/ripristino con anno iniziale esplicito; provarle solo in un PostgreSQL dimostrabilmente isolato e con dati inventati, verificando la conservazione di iscrizioni, pagamenti e riferimenti alle ricevute.

## 2. Bozza e attivazione

- [x] 2.1 Implementare creazione e modifica della bozza per amministratori con date e tariffe inizialmente vuote; verificare con test che gli operatori non amministratori siano respinti e la configurazione attiva non cambi.
- [x] 2.2 Implementare conferma e attivazione transazionale con almeno un evento valido e tariffe facoltative; verificare casi validi, incompleti, privilegi revocati, richieste da altri siti e attivazioni concorrenti in ambiente isolato.
- [x] 2.3 Implementare l'uso dell'anno dell'edizione nei nuovi calcoli; verificare con date di nascita inventate che il cambio bozza non modifichi i prezzi attivi o storici e che i nuovi calcoli usino l'anno corretto.

## 3. Isolamento dei flussi operativi

- [x] 3.1 Limitare nuove iscrizioni, ricerca del nucleo esistente e dashboard all'edizione attiva; verificare con dati inventati indirizzi ripetuti in edizioni diverse e richieste dirette a dati chiusi.
- [x] 3.2 Limitare calcoli, pagamenti e operazioni sulle ricevute all'edizione attiva; verificare con test che identificativi storici non consentano lettura di file o modifiche e che i riferimenti conservati non vengano cancellati.
- [x] 3.3 Disabilitare i link personali delle edizioni chiuse e limitare le comunicazioni all'edizione attiva; verificare con token inventati e invii simulati che nessun destinatario storico sia contattato.
- [x] 3.4 Limitare report pasti e CSV all'edizione attiva; verificare con test che dati storici e periodi della bozza non influenzino conteggi o righe.
- [x] 3.5 Coordinare atomicamente scritture, avvio delle operazioni e attivazione, riesaminando i commit intermedi e l'attivazione già implementata; verificare su PostgreSQL isolato che il passaggio non produca dati incoerenti o attribuiti all'edizione errata.
- [x] 3.6 Implementare il registro persistente con identificativi distinti e riferimenti minimi registrati prima dei tentativi, e la verifica amministrativa protetta con attestazione esplicita degli esiti accertati e della fine dell'operazione; verificare interruzioni, attestazioni incomplete, accessi diretti, richieste da altri siti e blocco dell'attivazione per operazioni in corso o incerte, senza sblocchi basati sul tempo o tentativi silenziosi.
- [x] 3.7 Gestire esiti distinti dei file in un invio multiplo, registrando i riferimenti tecnici prima del caricamento, conservando i successi confermati e segnalando fallimenti e incertezze; verificare con servizi simulati che l'edizione resti coerente, che dati e riferimenti incoerenti non siano dichiarati risolti e che gli esiti incerti impediscano l'attivazione.
- [x] 3.8 Verificare insieme scritture ed effetti esterni durante l'attivazione, con test concorrenti su PostgreSQL isolato e invii e caricamenti simulati, inclusi errori e interruzioni; riportare i limiti non verificati della rintracciabilità presso i fornitori e conservare le regole sulle iscrizioni registrate e sulle tariffe mancanti.

## 4. Storico e documentazione

- [x] 4.1 Realizzare la consultazione storica in sola lettura per amministratori; verificare separazione delle edizioni, accessi diretti non autorizzati, impossibilità di modifica e assenza di ricevute o collegamenti ai file.
- [x] 4.2 Aggiornare la guida annuale e la documentazione interessata; verificare che descrivano bozza, attivazione, operazioni bloccanti e verifica degli esiti, periodi obbligatori, conservazione e limiti della procedura di migrazione.

## 5. Verifica integrata

- [x] 5.1 Eseguire i test mirati e i controlli di progetto dopo aver confermato l'isolamento; riportare comandi, risultati e limiti, distinguendo simulazioni da test su PostgreSQL isolato.
- [x] 5.2 Verificare insieme il percorso completo con sole informazioni inventate: edizione iniziale, bozza, attivazione, nuova iscrizione e consultazione dello storico; segnalare eventuali verifiche non eseguibili.
