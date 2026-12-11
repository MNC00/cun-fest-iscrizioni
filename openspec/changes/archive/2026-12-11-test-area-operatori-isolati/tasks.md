# Tasks

## 1. Ambiente e accesso

- [x] 1.1 Preparare nell'ambiente locale un operatore e dati inventati, conservando i blocchi di rete e servizi esterni; verificare configurazione e isolamento prima di avviare app o test.
- [x] 1.2 Preparare ed eseguire prove browser di accesso non autorizzato, dati di accesso errati, accesso riuscito e uscita con l'operatore fittizio; controllare gli esiti visibili.

## 2. Operazioni di consultazione

- [x] 2.1 Preparare ed eseguire prove su ricerca e filtri della dashboard con partecipanti inventati, verificando risultati presenti e assenti.
- [x] 2.2 Preparare ed eseguire prove di consultazione di pagamenti e report pasti con dati fittizi, verificando contenuti e filtri pertinenti senza inviare comunicazioni, gestire file o cancellare dati.
- [x] 2.3 Aggiornare le istruzioni della suite con i casi e i limiti aggiunti, verificare i tipi e ripetere tutte le prove locali; riportare comandi, esiti e difetti senza servizi reali.

## 3. Traffico contemporaneo locale

- [x] 3.1 Preparare una prova isolata, senza retry, con 50 aperture e 50 invii fittizi simultanei nelle rispettive fasi, usando connessioni al database adatte alla concorrenza; verificare isolamento e dati inventati prima dell'avvio.
- [x] 3.2 Eseguire la prova con timeout di 30 secondi per richiesta; verificare 50 richieste effettivamente in volo per fase, tutte riuscite, 95% entro cinque secondi per fase e 50 iscrizioni distinte salvate. Riportare esiti, tempi, errori e limiti rispetto al sito pubblico.
- [x] 3.3 Documentare comandi, risultati e limiti della prova di traffico e verificare che la suite funzionale resti eseguibile senza attivarla automaticamente.
