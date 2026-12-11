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
