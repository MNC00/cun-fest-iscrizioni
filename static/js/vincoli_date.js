"use strict";

window.creaControlloDate = function ({ arrivo, partenza, nota, periodi, eventi }) {
    let disponibile = false;
    let messaggioPeriodo = "";

    function formatta(data) {
        const [anno, mese, giorno] = data.split("-");
        return `${giorno}/${mese}/${anno}`;
    }

    function verifica(mostraObbligatori = false) {
        let errore = "";
        if (!disponibile) {
            errore = messaggioPeriodo;
        } else if (mostraObbligatori && (!arrivo.value || !partenza.value)) {
            errore = "Inserisci la data di arrivo e quella di partenza.";
        } else if ([arrivo, partenza].some((campo) =>
            campo.value && (campo.value < campo.min || campo.value > campo.max))) {
            errore = "Una data è fuori dal periodo consentito. Correggila prima di inviare.";
        } else if (arrivo.value && partenza.value && partenza.value < arrivo.value) {
            errore = "La data di partenza non può precedere la data di arrivo.";
        }

        nota.textContent = errore || messaggioPeriodo;
        [arrivo, partenza].forEach((campo) => {
            if (errore && disponibile) campo.setAttribute("aria-invalid", "true");
            else campo.removeAttribute("aria-invalid");
        });
        return !errore;
    }

    function aggiorna() {
        const selezionati = eventi();
        const intervalli = selezionati.map((tipo) => periodi[tipo]);
        disponibile = selezionati.length > 0 && intervalli.every((periodo) =>
            periodo && periodo.min && periodo.max && periodo.min <= periodo.max);

        const min = disponibile ? intervalli.map((p) => p.min).sort()[0] : "";
        const estremiFinali = disponibile ? intervalli.map((p) => p.max).sort() : [];
        const max = estremiFinali.length ? estremiFinali[estremiFinali.length - 1] : "";
        [arrivo, partenza].forEach((campo) => {
            campo.disabled = !disponibile;
            campo.min = min;
            campo.max = max;
        });
        if (!selezionati.length) {
            messaggioPeriodo = "Seleziona almeno un evento per scegliere le date.";
        } else if (!disponibile) {
            messaggioPeriodo = "Il periodo di un evento selezionato non è disponibile. Contatta gli organizzatori.";
        } else {
            messaggioPeriodo = `Date consentite dal ${formatta(min)} al ${formatta(max)}.`;
        }
        verifica();
    }

    [arrivo, partenza].forEach((campo) => {
        campo.addEventListener("input", () => verifica());
        campo.addEventListener("change", () => verifica());
    });
    return { aggiorna, valida: () => verifica(true) };
};

window.creaControlloPartenza = function ({
    partenza,
    pasto,
    checkboxBosco,
    campoBosco,
    messaggioBosco,
    campoCena,
}) {
    const opzioniComplete = [
        { valore: "prima_colazione", etichetta: "Prima di colazione" },
        { valore: "colazione", etichetta: "Colazione" },
        { valore: "pranzo", etichetta: "Pranzo" },
        { valore: "cena", etichetta: "Cena" },
        { valore: "dopo_cena", etichetta: "Dopo cena" },
    ];

    function aggiorna() {
        const ultimoGiorno = Boolean(partenza.value && partenza.max && partenza.value === partenza.max);
        const valoreSelezionato = pasto.value;
        const opzioniDisponibili = ultimoGiorno ? opzioniComplete.slice(0, 3) : opzioniComplete;
        const nessunoLegacy = valoreSelezionato === "nessuno" &&
            pasto.querySelector('option[value="nessuno"][data-legacy="true"]');

        pasto.replaceChildren(...opzioniDisponibili.map(({ valore, etichetta }) => new Option(etichetta, valore)));
        if (nessunoLegacy) {
            const opzioneLegacy = new Option("Nessuno (storico)", "nessuno");
            opzioneLegacy.hidden = true;
            opzioneLegacy.disabled = true;
            opzioneLegacy.dataset.legacy = "true";
            pasto.add(opzioneLegacy);
        }

        if (ultimoGiorno && ["cena", "dopo_cena"].includes(valoreSelezionato)) {
            pasto.value = "pranzo";
        } else if (nessunoLegacy) {
            pasto.value = "nessuno";
        } else if (opzioniDisponibili.some(({ valore }) => valore === valoreSelezionato)) {
            pasto.value = valoreSelezionato;
        } else {
            pasto.value = ultimoGiorno ? "pranzo" : "prima_colazione";
        }

        campoBosco.classList.toggle("d-none", !ultimoGiorno);
        if (!ultimoGiorno) checkboxBosco.checked = false;
        const boscoAttivo = ultimoGiorno && checkboxBosco.checked;
        if (messaggioBosco) messaggioBosco.classList.toggle("d-none", !boscoAttivo);
        campoCena.classList.toggle("d-none", !boscoAttivo);
        campoCena.querySelectorAll("input").forEach((radio) => {
            radio.disabled = !boscoAttivo;
            if (!boscoAttivo) radio.checked = false;
        });
    }

    partenza.addEventListener("input", aggiorna);
    partenza.addEventListener("change", aggiorna);
    checkboxBosco.addEventListener("change", aggiorna);
    aggiorna();

    return { aggiorna };
};
