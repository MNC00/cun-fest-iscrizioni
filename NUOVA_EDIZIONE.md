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

## Storico e verifiche

Da **Edizioni**, un amministratore attivo può consultare lo storico di
un'edizione chiusa in sola lettura: iscrizioni e importi/stati di pagamento
sono separati dalle altre edizioni. Ricevute e collegamenti ai file non sono
mostrati nello storico; i riferimenti esistenti non vengono cancellati
automaticamente.

Eseguire prove solo con dati inventati e dopo aver verificato che database,
email, Drive e Storage non siano quelli reali. Non usare iscrizioni di prova
su sistemi reali né cancellarle via SQL come scorciatoia. Una prova locale
non dimostra la configurazione o il funzionamento dei servizi esterni reali.
