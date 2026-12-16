(() => {
    "use strict";
    const editor = document.getElementById("editor-bozza");
    if (!editor) return;
    const endpoint = editor.dataset.endpoint;
    const token = editor.dataset.token;
    const globale = document.getElementById("salva-tutto-bozza");
    const stato = document.getElementById("stato-bozza");
    const importi = ["prezzo_notte", "prezzo_colazione", "prezzo_pranzo", "prezzo_cena",
        "tetto_spesa_fascia", "sconto_giovani_percentuale"];
    const originali = new Map();
    let occupato = false;
    let incerto = false;
    let sequenza = 0;
    const forms = () => [...editor.querySelectorAll("form[data-periodo], form[data-tariffa]")];
    function datiForm(form) {
        const dati = new FormData(form);
        if (form.hasAttribute("data-periodo")) return {
            tipo_evento: form.dataset.periodo,
            data_inizio: dati.get("data_inizio") || null, data_fine: dati.get("data_fine") || null,
        };
        return {
            tariffa_id: dati.get("tariffa_id") ? Number(dati.get("tariffa_id")) : null,
            tipo_evento: dati.get("tipo_evento"), fascia: dati.get("fascia"),
            ...Object.fromEntries(importi.map(nome => [nome, dati.get(nome)])),
            attivo: dati.has("attivo"),
        };
    }
    const serializza = form => JSON.stringify(datiForm(form));
    const modificato = form => serializza(form) !== originali.get(form);
    function aggiorna() {
        for (const form of forms()) {
            form.dataset.modificato = String(modificato(form));
            form.querySelector(".stato-sezione").textContent = modificato(form) ? "Modifiche non salvate." : "";
        }
        const pendenti = forms().filter(modificato).length;
        stato.textContent = pendenti ? `${pendenti} sezioni con modifiche non salvate.` : "Nessuna modifica pendente.";
        editor.querySelectorAll('button[type="submit"], #salva-tutto-bozza').forEach(button => {
            button.disabled = occupato || incerto;
        });
    }
    function registra(form) {
        originali.set(form, serializza(form));
        form.addEventListener("submit", event => { event.preventDefault(); salva([form], form.querySelector(".esito-sezione")); });
    }
    class EsitoIncerto extends Error {}
    async function invia(url, payload) {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 30000);
        try {
            const risposta = await fetch(url, {
                method: "POST", headers: { "Content-Type": "application/json", "Accept": "application/json" },
                body: JSON.stringify({ ...payload, token }), signal: controller.signal,
            });
            if (risposta.redirected || !risposta.headers.get("content-type")?.includes("application/json"))
                throw new EsitoIncerto("Risposta inattesa.");
            const dati = await risposta.json();
            if (!risposta.ok) {
                if (risposta.status >= 500) throw new EsitoIncerto("Errore del server.");
                throw new Error(typeof dati.detail === "string" ? dati.detail : "Dati non validi: controlla tutti i campi.");
            }
            if (dati.ok !== true) throw new EsitoIncerto("Conferma del server non valida.");
            return dati;
        } catch (errore) {
            if (errore instanceof TypeError || errore.name === "AbortError" || errore instanceof SyntaxError)
                throw new EsitoIncerto("Connessione interrotta o risposta non valida.");
            throw errore;
        } finally { clearTimeout(timer); }
    }
    function mostraErrore(elemento, errore) {
        if (errore instanceof EsitoIncerto) {
            incerto = true;
            elemento.textContent = `${errore.message} Esito incerto: nessun nuovo invio automatico. Annota gli input pendenti e ricarica per verificare prima di riprovare.`;
        } else elemento.textContent = errore.message;
    }
    function nuovaTariffa(form, id) {
        form.elements.namedItem("tariffa_id").value = String(id);
        form.querySelector(".titolo-tariffa").textContent = `Tariffa #${id}`;
        for (const input of form.querySelectorAll("[id]")) {
            const precedente = input.id;
            input.id = `${precedente}-salvata-${++sequenza}`;
            const label = form.querySelector(`label[for="${precedente}"]`);
            if (label) label.htmlFor = input.id;
        }
        document.getElementById("nessuna-tariffa")?.remove();
        const modello = document.getElementById("modello-tariffa");
        const clone = modello.content.firstElementChild.cloneNode(true);
        modello.before(clone);
        registra(clone);
    }
    async function salva(selezione, esito) {
        if (occupato || incerto) return;
        const scelte = selezione.filter(form => {
            if (!form.hasAttribute("data-tariffa")) return true;
            const dati = datiForm(form);
            return dati.tariffa_id || modificato(form) || importi.some(nome => dati[nome].trim() !== "");
        });
        if (!scelte.every(form => form.reportValidity())) return;
        const snapshot = scelte.map(form => ({ form, dati: datiForm(form) }));
        const tariffe = snapshot.filter(s => s.form.hasAttribute("data-tariffa"));
        const periodi = snapshot.filter(s => s.form.hasAttribute("data-periodo"));
        occupato = true; aggiorna(); esito.textContent = "Salvataggio in corso...";
        try {
            const risposta = await invia(`${endpoint}/configurazione`, {
                periodi: periodi.map(s => s.dati), tariffe: tariffe.map(s => s.dati),
            });
            if (!Array.isArray(risposta.tariffe_ids) || risposta.tariffe_ids.length !== tariffe.length ||
                new Set(risposta.tariffe_ids).size !== tariffe.length ||
                risposta.tariffe_ids.some((id, i) => !Number.isInteger(id) || id <= 0 ||
                    (tariffe[i].dati.tariffa_id !== null && tariffe[i].dati.tariffa_id !== id)))
                throw new EsitoIncerto("Identificativi tariffe non confermati.");
            tariffe.forEach((s, indice) => {
                const id = risposta.tariffe_ids[indice];
                if (s.dati.tariffa_id === null) nuovaTariffa(s.form, id);
                s.dati.tariffa_id = id;
            });
            snapshot.forEach(s => {
                originali.set(s.form, JSON.stringify(s.dati));
                s.form.querySelector(".esito-sezione").textContent =
                    modificato(s.form) ? "Salvato l'invio precedente; ci sono nuove modifiche pendenti." : "Salvato.";
            });
            esito.textContent = snapshot.some(s => modificato(s.form)) ?
                "Salvato l'invio precedente; ci sono nuove modifiche pendenti." : "Salvataggio completato.";
        } catch (errore) { mostraErrore(esito, errore); }
        finally { occupato = false; aggiorna(); }
    }
    editor.addEventListener("input", aggiorna);
    editor.addEventListener("change", aggiorna);
    forms().forEach(registra);
    globale.hidden = false;
    globale.addEventListener("click", () => salva(forms(), document.getElementById("esito-globale")));
    editor.addEventListener("submit", async event => {
        if (event.target.id !== "copia-strutture-bozza") return;
        event.preventDefault();
        if (occupato || incerto) return;
        const form = event.target;
        const edifici_ids = [...form.querySelectorAll('input[name="edificio"]:checked')].map(input => Number(input.value));
        const esito = document.getElementById("esito-copia");
        if (!edifici_ids.length) { esito.textContent = "Seleziona almeno un edificio."; return; }
        occupato = true; aggiorna(); esito.textContent = "Copia in corso...";
        try {
            const risposta = await invia(`${endpoint}/strutture/copia`, { origine_id: Number(form.dataset.origine), edifici_ids });
            if (risposta.copiati !== edifici_ids.length) throw new EsitoIncerto("Copia non confermata.");
            const pagina = await fetch(window.location.href, { headers: { "Accept": "text/html" }, signal: AbortSignal.timeout(30000) });
            const documento = new DOMParser().parseFromString(await pagina.text(), "text/html");
            const riepilogo = documento.getElementById("riepilogo-strutture");
            if (!pagina.ok || pagina.redirected || !riepilogo) throw new EsitoIncerto("Impossibile aggiornare il riepilogo.");
            document.getElementById("riepilogo-strutture").replaceChildren(...riepilogo.childNodes);
            esito.textContent = `Copiati ${risposta.copiati} edifici. Da verificare per la nuova edizione.`;
        } catch (errore) {
            mostraErrore(esito, errore instanceof TypeError || errore.name === "TimeoutError" ?
                new EsitoIncerto("Riepilogo non aggiornato.") : errore);
        } finally { occupato = false; aggiorna(); }
    });
    window.addEventListener("beforeunload", event => {
        if (occupato || incerto || forms().some(modificato)) { event.preventDefault(); event.returnValue = ""; }
    });
    aggiorna();
})();
