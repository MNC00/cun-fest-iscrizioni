# Design

## Context

Il server browser di prova avvia l'app con database SQLite in memoria, ambiente ripulito e rete limitata. L'accesso usa un operatore nel database e un cookie di sessione firmato; le pagine di ricerca, pagamenti e report richiedono l'accesso.

## Goals / Non-Goals

**Goals:** prove ripetibili che usano l'interfaccia, con aspettative osservabili e dati di prova.

**Non-Goals:** verificare la sicurezza completa, la capacità dei servizi reali o l'aspetto completo del sito.

## Decisions

- Creare un operatore e partecipanti fittizi soltanto nel server locale, senza leggere credenziali reali. Eseguire l'accesso tramite il modulo, invece di aggirarlo con un cookie preimpostato.
- Controllare accesso negato senza sessione, errore con dati inventati errati, accesso e uscita; verificare ricerca, filtri e pagine consultabili con risultati espliciti.
- Non inviare comunicazioni, non gestire file di ricevute e non eseguire cancellazioni. Limitare le richieste del browser all'origine locale e mantenere le protezioni del server.
- Ripristinare il server tra esecuzioni complete per riportare i dati iniziali allo stato fittizio noto.
- Eseguire un'unica prova locale in due fasi: 50 aperture del modulo e 50 invii distinti, simultanei nella rispettiva fase, con dati inventati ed email simulate. Misurare il numero di richieste effettivamente in volo, gli esiti e i tempi separatamente per fase; non ripetere automaticamente le richieste.
- Per la prova concorrente usare una configurazione di database temporaneo isolato adatta a connessioni distinte, senza condividere impropriamente una singola connessione tra scritture simultanee. Verificare che ogni invio riuscito corrisponda a un'iscrizione distinta; segnalare eventuali errori o risultati incerti, senza modificarli né nasconderli.
- L'obiettivo locale è il 100% di richieste riuscite e almeno il 95% entro cinque secondi in ciascuna fase. Applicare un timeout esplicito di 30 secondi per richiesta e riportare anche il massimo delle richieste simultaneamente in volo; non considerare soddisfatta la concorrenza se il picco non raggiunge 50.

## Risks / Trade-offs

- [Il server locale non replica completamente produzione] → Evidenziare le differenze e non dichiarare verificati servizi reali, capacità o sicurezza.
- [Un'azione operatore può invocare un servizio esterno] → Escludere le azioni non necessarie e verificare isolamento e simulazioni prima di eseguire.
- [SQLite e il computer locale non rappresentano il database e l'infrastruttura pubblici] → Riportare la differenza; un successo o errore locale non dimostra la capacità del sito online.

## Migration Plan

Nessun deploy, migrazione o intervento sui dati reali.
