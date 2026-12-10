"use strict";

(() => {
    const link = document.getElementById("link-app");
    const stato = document.getElementById("stato");
    const riprova = document.getElementById("riprova");
    const limite = 120000;
    const intervallo = 5000;
    let ciclo;

    function trascorsi(c) {
        return Math.max(Date.now() - c.inizio, performance.now() - c.inizioMonotono);
    }

    function termina(c) {
        if (ciclo !== c || c.finito) return;
        c.finito = true;
        clearTimeout(c.scadenza);
        clearTimeout(c.prossimo);
        c.controller.abort();
        stato.textContent = "Il sito non è ancora pronto. Puoi riprovare o aprirlo direttamente.";
        riprova.hidden = false;
    }

    async function verifica(c) {
        if (ciclo !== c || c.finito) return;
        if (trascorsi(c) >= limite) {
            termina(c);
            return;
        }
        try {
            const risposta = await fetch(new URL("/stato-avvio", link.href), {
                method: "GET",
                mode: "cors",
                credentials: "omit",
                redirect: "error",
                cache: "no-store",
                signal: c.controller.signal,
            });
            if (risposta.ok && !risposta.redirected && risposta.headers.get("content-type")?.split(";")[0].trim().toLowerCase() === "application/json") {
                const dati = await risposta.json();
                if (ciclo !== c || c.finito) return;
                if (trascorsi(c) >= limite) {
                    termina(c);
                    return;
                }
                if (dati && dati.servizio === "cun-fest-iscrizioni" && dati.stato === "pronto") {
                    c.finito = true;
                    clearTimeout(c.scadenza);
                    window.location.assign(link.href);
                    return;
                }
            }
        } catch (errore) {
            if (ciclo !== c || c.finito) return;
        }
        if (trascorsi(c) >= limite) {
            termina(c);
        } else {
            c.prossimo = setTimeout(() => verifica(c), Math.min(intervallo, limite - trascorsi(c)));
        }
    }

    function inizia() {
        if (ciclo && !ciclo.finito) return;
        const c = {
            inizio: Date.now(),
            inizioMonotono: performance.now(),
            controller: new AbortController(),
            finito: false,
        };
        ciclo = c;
        riprova.hidden = true;
        stato.textContent = "Il sito potrebbe impiegare qualche istante ad avviarsi. Attendi, ti accompagneremo alla pagina iniziale.";
        c.scadenza = setTimeout(() => termina(c), limite);
        verifica(c);
    }

    riprova.addEventListener("click", inizia);
    document.addEventListener("visibilitychange", () => {
        if (ciclo && !ciclo.finito && trascorsi(ciclo) >= limite) termina(ciclo);
    });
    inizia();
})();
