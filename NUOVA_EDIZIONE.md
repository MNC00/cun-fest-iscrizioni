# Preparare una nuova edizione

> **Verificata solo in locale:** non usare questa procedura su dati reali
> prima della verifica della migrazione e di un'autorizzazione separata.
> Non eseguire il vecchio reset annuale: cancella dati invece di conservarli.

## Prima installazione della modifica

Per un database già esistente occorre una migrazione distinta dalla
pubblicazione dell'app. Prima di ogni esecuzione reale occorre verificare
schema, anno iniziale e appartenenza dei dati, nonché copia di sicurezza e
ripristino. La procedura e i suoi limiti sono descritti in
[GUIDA_MIGRAZIONE_EDIZIONI.md](sql/GUIDA_MIGRAZIONE_EDIZIONI.md).
La migrazione sperimentale non è un'istruzione a intervenire su Supabase.

## Preparare la bozza

1. Un amministratore attivo apre **Edizioni**, inserisce l'anno e crea la
   bozza. Date e tariffe iniziano vuote: l'edizione attiva non cambia.
2. In **Modifica bozza**, configura date e tariffe della nuova edizione.
   Gli account operatore restano condivisi.
3. Per attivare serve almeno un evento valido. Per gli eventi ordinari
   occorrono inizio e fine, in ordine; per il solo pranzo CUN è sufficiente
   l'inizio, con fine facoltativa. Un evento senza periodo valido non può
   essere usato per le iscrizioni.
4. Le tariffe possono essere aggiunte anche successivamente. Senza tariffa,
   l'iscrizione resta registrata e il prezzo può rimanere da calcolare.
   I nuovi calcoli usano l'anno dell'edizione associata; i prezzi storici
   non vengono ricalcolati automaticamente.

Gli amministratori gestiscono gli account anche da **Configurazione**.
Eventuali variazioni di dominio, mittente o configurazione dell'ambiente
richiedono una verifica separata: non riportare credenziali nella guida,
nei test o nelle comunicazioni.

## Controllare e attivare

L'amministratore apre il riepilogo di attivazione, verifica anno, date e
tariffe e conferma esplicitamente. La precedente edizione viene chiusa e
la bozza diventa attiva. Le iscrizioni e i pagamenti precedenti restano
conservati; i vecchi link personali non sono più utilizzabili.

L'attivazione viene rifiutata se vi sono operazioni in corso o con esito
incerto. Da **Controlla le operazioni in sospeso**, un amministratore attivo
può consultare i riferimenti tecnici. Il trascorrere del tempo o un timeout
non dimostrano che un'email, un caricamento o un'eliminazione siano conclusi.

Prima di registrare una risoluzione, l'amministratore deve accertare sia
l'esito sia che l'operazione non sia ancora in corso, quindi attestarlo
esplicitamente nella pagina protetta. Il sistema non può verificare la
veridicità dell'attestazione. Se non è possibile verificare l'esito, o se
file e dati risultano incoerenti, lasciare il blocco e non riprovare
automaticamente. L'identificativo email è un `Message-ID`; quello Drive è
inserito nelle proprietà tecniche del file. La possibilità di ritrovarli
presso i fornitori non è stata verificata né garantita.

Per invii multipli, controllare l'esito di ciascun file: quelli confermati
restano registrati anche se altri falliscono o sono incerti. Non ricaricare
un file dall'esito incerto senza prima accertare cosa sia avvenuto.

### Se manca la conferma email

L'iscrizione registrata rimane valida anche senza conferma email. Non inviare
una nuova iscrizione per provare a ottenere la mail: può creare duplicati.

- **Email non inviata:** il sistema ha accertato un errore precedente alla
  richiesta di invio, ad esempio preparazione del messaggio, configurazione
  assente o autenticazione Google non riuscita. Il tentativo viene conservato
  come concluso con esito `non_avvenuto`, senza bloccare il cambio edizione.
- **Esito incerto:** un problema durante la richiesta a Gmail o un errore
  inatteso non permette di accertare l'esito. Il blocco rimane e non si
  riprova automaticamente. Le risposte negative durante l'invio sono trattate
  prudenzialmente come da verificare.
- **Invio accettato:** non equivale alla consegna alla casella del destinatario.

Per una verifica manuale da parte dell'amministratore, senza condividere
contenuti dei messaggi, destinatari o segreti:

1. Verificare nel pannello dell'hosting soltanto la presenza e la correttezza
   della configurazione prevista per Gmail; non copiare valori nei log o in chat.
2. Controllare localmente la categoria dell'errore nel log della conferma:
   preparazione, configurazione, autenticazione, rete o codice HTTP. Le nuove
   segnalazioni di questo percorso non riportano corpi di risposta Google,
   destinatari o credenziali; i vecchi log possono contenerli e non vanno condivisi.
3. Per un errore di autenticazione verificare autonomamente stato e validità
   dell'autorizzazione OAuth nell'account amministrato. Il solo codice HTTP non
   dimostra quale impostazione sia errata. Riautorizzazioni o cambi ai servizi
   richiedono un intervento separato e autorizzato.
4. Per un esito incerto seguire l'accertamento descritto sopra prima di una
   risoluzione o di un eventuale reinvio manuale; il timeout non prova il mancato
   invio. La nuova classificazione non risolve operazioni incerte già presenti.

Le prove isolate riproducono gli errori citati ma non identificano la causa
della singola prova online né verificano configurazione o consegna Gmail.

## Storico e verifiche

Il numero tecnico della famiglia non viene mostrato nella conferma pubblica,
nella dashboard, nello storico o nella modifica iscrizione. Gli identificativi
interni restano globali e non vengono azzerati al cambio di edizione: servono a
conservare i collegamenti, non a contare i nuclei della stagione.

Da **Edizioni**, un amministratore attivo può consultare lo storico di
un'edizione chiusa in sola lettura: iscrizioni e importi/stati di pagamento
sono separati dalle altre edizioni. Ricevute e collegamenti ai file non sono
mostrati nello storico; i riferimenti esistenti non vengono cancellati
automaticamente.

### Ricerca ed elenco dei pernottanti

Nella dashboard si possono combinare ricerca per partecipante o referente,
evento, stato, pagamento, provenienza, date ed età all'arrivo. Premere
**Applica filtri** per aggiornare risultati e conteggi; l'ordinamento si può
scegliere anche nei filtri. Lo storico dispone degli stessi strumenti ed è
riservato agli amministratori attivi.

La sezione **Elenco pernottanti per Vito** consente di scaricare un Excel
completo dell'edizione oppure limitato ai risultati dei filtri applicati.
Contiene solo nome, cognome, data e luogo di nascita dei partecipanti non
annullati la cui partenza è successiva all'arrivo. Le date non dimostrano
dove la persona dorma effettivamente: gestire eventuali eccezioni offline.
Sono indicati separatamente i casi esclusi con date mancanti o incoerenti e
quelli inclusi con dati di nascita mancanti, da verificare manualmente.

Il file è soltanto un supporto parziale, non una comunicazione alle autorità
né una garanzia che i dati bastino per gli adempimenti della struttura.
Contiene dati personali: proteggerlo e condividerlo solo con destinatari
autorizzati. La generazione non crea un file persistente sul server, ma il
download resta sul dispositivo dell'operatore.

Eseguire prove solo con dati inventati e dopo aver verificato che database,
email, Drive e Storage non siano quelli reali. Non usare iscrizioni di prova
su sistemi reali né cancellarle via SQL come scorciatoia. Una prova locale
non dimostra la configurazione o il funzionamento dei servizi esterni reali.

## Eliminare un'edizione chiusa

La funzionalità richiede la pubblicazione della nuova versione dell'app e la
precedente applicazione autorizzata di
[alter_cancellazione_edizioni.sql](sql/alter_cancellazione_edizioni.sql).
Lo script aggiunge tabelle per tracciare la procedura; non è il vecchio reset
annuale e non cancella intenzionalmente dati esistenti. Preparare prima una
copia di sicurezza e verificarne separatamente il ripristino; eseguire lo
script reale solo dopo una verifica dello schema e un'autorizzazione
esplicita. Se l'esito è incerto, non rilanciarlo alla cieca.
Per interrompere la disponibilità della funzione si può ripristinare la
versione precedente dell'app, previo controllo di compatibilità con lo
schema; non eliminare le nuove tabelle se una procedura è in corso.
Ripristinare l'app non recupera dati o file già cancellati: un eventuale
recupero richiede copie di sicurezza e una procedura di ripristino verificata
separatamente, con specifica autorizzazione.

1. Da **Edizioni**, un amministratore attivo sceglie **Elimina edizione** per
   un'edizione chiusa. L'ID nel riepilogo distingue anche edizioni con lo
   stesso anno.
2. Controlla il riepilogo e gli avvisi, quindi digita l'anno e conferma.
   Iscrizioni, pagamenti, date, tariffe, ricevute e registri attribuibili
   all'edizione saranno eliminati. Non vengono effettuati rimborsi bancari.
3. I file delle ricevute registrate sono rimossi da Supabase Storage. L'app
   procede solo se Storage conferma che il versionamento del bucket è
   `DISABLED`; se è attivo, sospeso o non verificabile si ferma.
   Non cambiare la configurazione del bucket durante la procedura: l'app
   non può impedire modifiche esterne concomitanti.
4. Google Drive non viene modificato: individua ed elimina autonomamente i
   file che desideri rimuovere, anche dopo. L'app non conserverà i relativi
   riferimenti. Backup, esportazioni, messaggi già inviati e registri non
   attribuibili potrebbero ancora contenere dati e richiedono una verifica
   separata.

### Se la procedura si ferma

I dati applicativi dell'edizione rimangono nel database, ma eventuali file
già rimossi non vengono ripristinati automaticamente. La pagina mostra lo
stato e, per un file incerto, il percorso tecnico da verificare su Storage.
Non ripetere l'operazione alla cieca: accerta se la cancellazione sia
avvenuta e che non sia ancora in corso, quindi attesta l'esito nella pagina
protetta. Solo dopo puoi riprendere esplicitamente digitando nuovamente
l'anno. Se l'esito non è accertabile, lascia la procedura bloccata.
