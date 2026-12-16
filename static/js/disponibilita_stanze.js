(() => {
    const form = document.getElementById("disponibilita-multiple");
    const comandi = document.getElementById("comandi-disponibilita");
    const esito = document.getElementById("esito-disponibilita");
    const tutte = document.getElementById("seleziona-stanze");
    const stanze = Array.from(form.querySelectorAll('[name="stanza"]'));
    let occupato = false;
    function aggiorna() {
        const numero = stanze.filter(s => s.checked).length;
        const intervallo = form.elements.ambito.value === "intervallo";
        document.getElementById("date-disponibilita").hidden = !intervallo;
        form.elements.inizio.required = intervallo;
        form.elements.fine.required = intervallo;
        tutte.checked = numero > 0 && numero === stanze.length;
        tutte.indeterminate = numero > 0 && numero < stanze.length;
        document.getElementById("riepilogo-disponibilita").textContent =
            `${numero} stanze selezionate · ${form.elements.azione.selectedOptions[0].textContent} · ` +
            (intervallo ? `${form.elements.inizio.value} - ${form.elements.fine.value} (notti incluse)` : "Intero evento");
    }
    comandi.disabled = false;
    tutte.addEventListener("change", () => { stanze.forEach(s => { s.checked = tutte.checked; }); aggiorna(); });
    form.addEventListener("change", aggiorna);
    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (occupato) return;
        const ids = stanze.filter(s => s.checked).map(s => Number(s.value));
        if (!ids.length) { esito.textContent = "Seleziona almeno una stanza."; return; }
        occupato = true;
        comandi.disabled = true;
        esito.textContent = "Salvataggio in corso...";
        try {
            const risposta = await fetch("/stanze/indisponibilita/multiple", {
                method: "POST", headers: { "Content-Type": "application/json" },
                signal: AbortSignal.timeout(30000),
                body: JSON.stringify({
                    piano_id: Number(form.dataset.piano), stanze_ids: ids, token: form.dataset.token,
                    ambito: form.elements.ambito.value, azione: form.elements.azione.value,
                    inizio: form.elements.inizio.value || null, fine: form.elements.fine.value || null,
                }),
            });
            if (!risposta.headers.get("content-type")?.includes("application/json")) throw new Error("Risposta inattesa");
            const dati = await risposta.json();
            if (!risposta.ok) {
                esito.textContent = typeof dati.detail === "string" ? dati.detail : "Controlla selezione e date.";
                return;
            }
            if (dati.stanze_aggiornate !== ids.length) throw new Error("Conferma non valida");
            const pagina = await fetch(window.location.href, { signal: AbortSignal.timeout(30000) });
            if (!pagina.ok || pagina.redirected) throw new Error("Aggiornamento non riuscito");
            const html = new DOMParser().parseFromString(await pagina.text(), "text/html");
            const tabella = html.querySelector('form#disponibilita-multiple table');
            if (!tabella) throw new Error("Tabella mancante");
            for (const riga of tabella.tBodies[0].rows) {
                const attuale = form.querySelector(`tr[data-stanza="${riga.dataset.stanza}"]`);
                if (!attuale) throw new Error("Struttura cambiata");
                const selezionata = attuale.querySelector("input").checked;
                attuale.innerHTML = riga.innerHTML;
                attuale.querySelector("input").checked = selezionata;
            }
            stanze.splice(0, stanze.length, ...form.querySelectorAll('[name="stanza"]'));
            esito.textContent = `Aggiornate ${dati.stanze_aggiornate} stanze. Controlla i blocchi residui di stanza, piano, edificio o verifica.`;
        } catch (errore) {
            esito.textContent = "Esito non certo o vista non aggiornata. Ricarica e verifica prima di riprovare.";
        } finally {
            occupato = false;
            comandi.disabled = false;
            aggiorna();
        }
    });
    aggiorna();
})();
