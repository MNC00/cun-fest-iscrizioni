import { randomUUID } from "node:crypto";
import type { Locator, Page } from "@playwright/test";
import { expect, test } from "./fixtures";

const ETICHETTA_PERNOTTAMENTO =
  "Resto a Bosco domenica sera per dare una mano a smontare e sistemare lunedì";

test("la homepage collega l'informativa privacy pubblica", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Informativa privacy" })).toHaveAttribute(
    "href",
    "https://sites.google.com/view/pgstimm/privacy?authuser=1",
  );
});

async function compilaPartecipante(
  blocco: Locator,
  nome: string,
  evento = "CunFest",
  partenzaUltimoGiorno = false,
) {
  await blocco.locator('[data-field="nome"]').fill(nome);
  await blocco.locator('[data-field="cognome"]').fill("Prova");
  await blocco.locator('[data-field="genere"]').selectOption("non_indicato");
  await blocco.getByLabel(evento, { exact: true }).check();

  const arrivo = blocco.locator('[data-field="data_arrivo"]');
  const partenza = blocco.locator('[data-field="data_partenza"]');
  await expect(arrivo).toBeEnabled();
  const primoGiorno = await arrivo.getAttribute("min");
  if (!primoGiorno) {
    throw new Error("Il periodo dell'evento non è disponibile nell'ambiente di prova.");
  }
  await arrivo.fill(primoGiorno);
  const giornoPartenza = partenzaUltimoGiorno
    ? await partenza.getAttribute("max")
    : primoGiorno;
  if (!giornoPartenza) {
    throw new Error("La data massima di partenza non è disponibile nell'ambiente di prova.");
  }
  await partenza.fill(giornoPartenza);
}

async function inviaIscrizione(page: Page, numeroPartecipanti: number) {
  const risposta = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/iscriviti" &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Invia iscrizione" }).click();
  const risultato = await risposta;
  expect(risultato.ok()).toBeTruthy();
  await expect(page.getByRole("alert")).toContainText(
    `partecipanti registrati: ${numeroPartecipanti}`,
  );
  await expect(page.getByRole("alert")).not.toContainText(/famiglia\s*#/i);
  return risultato;
}

test("iscrizione singola", async ({ page }) => {
  await page.goto("/iscriviti");
  await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
  await compilaPartecipante(page.locator(".partecipante-block").first(), "Alfa");
  await inviaIscrizione(page, 1);
});

test("mostra un partecipante iniziale senza errori JavaScript", async ({ page }) => {
  const erroriPagina: string[] = [];
  page.on("pageerror", (errore) => erroriPagina.push(errore.message));
  await page.route(/\/js\/(?:vincoli_date|form_iscrizione)\.js\?v=(?:1|7)$/, (route) =>
    route.fulfill({ contentType: "application/javascript", body: "" }),
  );

  await page.goto("/iscriviti");

  await expect(page.locator(".partecipante-block")).toHaveCount(1);
  expect(erroriPagina).toEqual([]);
});

test("aggiunta e rimozione dipendono dal tipo di iscrizione", async ({ page }) => {
  await page.goto("/iscriviti");
  const blocchi = page.locator(".partecipante-block");
  const aggiungi = page.getByRole("button", { name: "Aggiungi partecipante" });
  const rimuovi = (indice: number) =>
    blocchi.nth(indice).locator(".btn-rimuovi-partecipante");

  await expect(blocchi).toHaveCount(1);
  await expect(aggiungi).toBeHidden();
  await expect(rimuovi(0)).toBeHidden();
  await expect(rimuovi(0)).toBeDisabled();

  await page.getByLabel("Nucleo familiare (più persone)").check();
  await expect(aggiungi).toBeVisible();
  await aggiungi.click();
  await aggiungi.click();
  await expect(blocchi).toHaveCount(3);

  await rimuovi(2).click();
  await expect(blocchi).toHaveCount(2);
  await rimuovi(1).click();
  await expect(blocchi).toHaveCount(1);
  await expect(rimuovi(0)).toBeHidden();

  await page.getByLabel("Aggiungi persone a un nucleo già iscritto").check();
  await aggiungi.click();
  await aggiungi.click();
  await expect(blocchi).toHaveCount(3);

  await page.getByLabel("Iscrizione singola (una sola persona)").check();
  await expect(blocchi).toHaveCount(1);
  await expect(aggiungi).toBeHidden();
  await expect(rimuovi(0)).toBeHidden();
});

test("pasti di partenza e pernottamento dipendono dall'ultimo giorno", async ({ page }) => {
  await page.goto("/iscriviti");
  const blocco = page.locator(".partecipante-block").first();
  await blocco.getByLabel("CunFest", { exact: true }).check();

  const partenza = blocco.locator('[data-field="data_partenza"]');
  const min = await partenza.getAttribute("min");
  const max = await partenza.getAttribute("max");
  if (!min || !max || min >= max) {
    throw new Error("Il test richiede un periodo isolato con più giorni.");
  }
  const giornoPrima = new Date(new Date(`${max}T00:00:00Z`).getTime() - 86400000)
    .toISOString()
    .slice(0, 10);
  const pasto = blocco.locator('[data-field="pasto_partenza"]');
  const opzioni = pasto.locator("option");

  await expect(opzioni).toHaveText([
    "Prima di colazione",
    "Colazione",
    "Pranzo",
    "Cena",
    "Dopo cena",
  ]);
  await partenza.fill(giornoPrima);
  await pasto.selectOption("dopo_cena");
  await expect(blocco.getByLabel(ETICHETTA_PERNOTTAMENTO)).toBeHidden();

  await partenza.fill(max);
  await expect(pasto).toHaveValue("pranzo");
  await expect(opzioni).toHaveText(["Prima di colazione", "Colazione", "Pranzo"]);

  const pernottamento = blocco.getByLabel(ETICHETTA_PERNOTTAMENTO);
  await expect(pernottamento).toBeVisible();
  await pernottamento.check();
  await blocco.getByLabel("Al ristorante").check();

  await partenza.fill(giornoPrima);
  await expect(pernottamento).toBeHidden();
  await expect(pernottamento).not.toBeChecked();
  await expect(blocco.locator('[data-field="flag_cena_ristorante_domenica"][value="true"]'))
    .not.toBeChecked();
  await expect(opzioni).toHaveText([
    "Prima di colazione",
    "Colazione",
    "Pranzo",
    "Cena",
    "Dopo cena",
  ]);
});

for (const avviso of [
  "Iscrizione registrata, ma l'email di conferma non è stata inviata. Contatta gli organizzatori.",
  "Iscrizione registrata, ma l'esito dell'email di conferma non è certo. Contatta gli organizzatori.",
]) {
  test(`avviso senza numero famiglia: ${avviso}`, async ({ page }) => {
    await page.route("**/iscriviti", async (route) => {
      if (route.request().method() !== "POST") {
        await route.fallback();
        return;
      }
      await route.fulfill({
        json: { status: "ok", famiglia_id: 987654, partecipanti_ids: [123], avviso_email: avviso },
      });
    });
    await page.goto("/iscriviti");
    await page.locator('[name="referente_email"]').fill("prova@example.org");
    await compilaPartecipante(page.locator(".partecipante-block").first(), "Alfa");
    await inviaIscrizione(page, 1);
    await expect(page.getByRole("alert")).toContainText(avviso);
    await expect(page.getByRole("alert")).toHaveClass(/alert-warning/);
    await expect(page.getByRole("alert")).not.toContainText("987654");
  });
}

test("iscrizione familiare", async ({ page }) => {
  await page.goto("/iscriviti");
  await page.getByLabel("Nucleo familiare (più persone)").check();
  await page.locator('[name="referente_nome"]').fill("Referente");
  await page.locator('[name="referente_cognome"]').fill("Prova");
  await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
  await page.getByRole("button", { name: "Aggiungi partecipante" }).click();

  const blocchi = page.locator(".partecipante-block");
  await expect(blocchi).toHaveCount(2);
  await compilaPartecipante(blocchi.nth(0), "Alfa");
  await compilaPartecipante(blocchi.nth(1), "Beta");
  await inviaIscrizione(page, 2);
});

test("scelte della cena indipendenti e associate ai familiari nell'invio", async ({ page }) => {
  await page.goto("/iscriviti");
  await page.getByLabel("Nucleo familiare (più persone)").check();
  await page.locator('[name="referente_nome"]').fill("Referente");
  await page.locator('[name="referente_cognome"]').fill("Prova");
  await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
  await page.getByRole("button", { name: "Aggiungi partecipante" }).click();
  const blocchi = page.locator(".partecipante-block");
  await compilaPartecipante(blocchi.nth(0), "Alfa", "CunFest", true);
  await compilaPartecipante(blocchi.nth(1), "Beta", "CunFest", true);
  const primo = blocchi.nth(0);
  const secondo = blocchi.nth(1);
  await primo.getByLabel(ETICHETTA_PERNOTTAMENTO).check();
  await secondo.getByLabel(ETICHETTA_PERNOTTAMENTO).check();
  await primo.getByLabel("Al ristorante").check();
  await secondo.getByLabel("Mi organizzo autonomamente").check();
  await primo.getByLabel("Mi organizzo autonomamente").check();
  await expect(primo.getByLabel("Al ristorante")).not.toBeChecked();
  await expect(secondo.getByLabel("Mi organizzo autonomamente")).toBeChecked();
  await primo.getByLabel("Al ristorante").check();
  await primo.getByLabel(ETICHETTA_PERNOTTAMENTO).uncheck();
  await expect(primo.locator('[data-field="flag_cena_ristorante_domenica"][value="true"]')).not.toBeChecked();
  await expect(secondo.getByLabel("Mi organizzo autonomamente")).toBeChecked();
  await primo.getByLabel(ETICHETTA_PERNOTTAMENTO).check();
  await primo.getByLabel("Al ristorante").check();

  const risposta = await inviaIscrizione(page, 2);
  const dati = risposta.request().postDataJSON() as {
    partecipanti: Array<{ nome: string; flag_cena_ristorante_domenica: boolean | null }>;
  };
  expect(dati.partecipanti.map(({ nome, flag_cena_ristorante_domenica }) => ({
    nome,
    flag_cena_ristorante_domenica,
  }))).toEqual([
    { nome: "Alfa", flag_cena_ristorante_domenica: true },
    { nome: "Beta", flag_cena_ristorante_domenica: false },
  ]);
  const { partecipanti_ids } = await risposta.json() as { partecipanti_ids: number[] };
  expect(partecipanti_ids).toHaveLength(2);
  const salvati = await page.evaluate(async (ids) => {
    const partecipanti = [];
    for (const id of ids) {
      const risposta = await fetch(`/__test/partecipanti/${id}`);
      if (!risposta.ok) throw new Error("Impossibile leggere il partecipante fittizio.");
      partecipanti.push(await risposta.json());
    }
    return partecipanti;
  }, partecipanti_ids);
  expect(salvati).toEqual([
    { nome: "Alfa", flag_cena_ristorante_domenica: true },
    { nome: "Beta", flag_cena_ristorante_domenica: false },
  ]);
});

for (const scelta of [
  { etichetta: "Al ristorante", valore: true },
  { etichetta: "Mi organizzo autonomamente", valore: false },
]) {
  test(`cena per iscrizione singola: ${scelta.etichetta}`, async ({ page }) => {
    await page.goto("/iscriviti");
    await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
    const blocco = page.locator(".partecipante-block").first();
    await compilaPartecipante(blocco, "Alfa", "CunFest", true);
    await blocco.getByLabel(ETICHETTA_PERNOTTAMENTO).check();
    await blocco.getByLabel(scelta.etichetta).check();
    const risposta = await inviaIscrizione(page, 1);
    const dati = risposta.request().postDataJSON() as {
      partecipanti: Array<{ flag_cena_ristorante_domenica: boolean | null }>;
    };
    expect(dati.partecipanti[0]?.flag_cena_ristorante_domenica).toBe(scelta.valore);
  });
}

for (const evento of ["PreCunFest", "Campo Famiglie"]) {
  test(`iscrizione a ${evento}`, async ({ page }) => {
    await page.goto("/iscriviti");
    await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
    await compilaPartecipante(page.locator(".partecipante-block").first(), "Alfa", evento);
    await inviaIscrizione(page, 1);
  });

  test(`iscrizione a ${evento} insieme a CunFest`, async ({ page }) => {
    await page.goto("/iscriviti");
    await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
    const blocco = page.locator(".partecipante-block").first();
    await compilaPartecipante(blocco, "Alfa", evento);
    await blocco.getByLabel("CunFest", { exact: true }).check();
    await inviaIscrizione(page, 1);
  });
}

test("iscrizione al solo pranzo", async ({ page }) => {
  await page.goto("/iscriviti");
  await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
  const blocco = page.locator(".partecipante-block").first();
  await blocco.locator('[data-field="nome"]').fill("Alfa");
  await blocco.locator('[data-field="cognome"]').fill("Prova");
  await blocco.locator('[data-field="genere"]').selectOption("non_indicato");
  await blocco.getByLabel("Solo pranzo CUN", { exact: true }).check();
  await inviaIscrizione(page, 1);
});

test("preferenze e genere restano distinti per nucleo e partecipante", async ({ page }) => {
  await page.goto("/iscriviti");
  await page.getByLabel("Nucleo familiare (più persone)").check();
  await page.locator('[name="referente_nome"]').fill("Referente");
  await page.locator('[name="referente_cognome"]').fill("Prova");
  await page.locator('[name="referente_email"]').fill(`prova-${randomUUID()}@example.org`);
  await expect(page.getByText("Non serve indicare che i membri del nucleo")).toBeVisible();
  await page.getByLabel("Preferenze di stanza del nucleo (facoltativo)").fill("Richiesta comune");
  await page.getByRole("button", { name: "Aggiungi partecipante" }).click();
  const blocchi = page.locator(".partecipante-block");
  await compilaPartecipante(blocchi.nth(0), "Alfa");
  await compilaPartecipante(blocchi.nth(1), "Beta");
  await blocchi.nth(0).locator('[data-field="genere"]').selectOption("F");
  await blocchi.nth(1).locator('[data-field="genere"]').selectOption("M");
  await blocchi.nth(0).getByLabel("Preferenze di stanza personali (facoltativo)").fill("Richiesta individuale");
  const risposta = await inviaIscrizione(page, 2);
  const dati = risposta.request().postDataJSON() as {
    preferenza_stanza_nucleo: string;
    partecipanti: Array<{ genere: string; preferenza_stanza: string | null }>;
  };
  expect(dati.preferenza_stanza_nucleo).toBe("Richiesta comune");
  expect(dati.partecipanti.map(({ genere, preferenza_stanza }) => ({ genere, preferenza_stanza }))).toEqual([
    { genere: "F", preferenza_stanza: "Richiesta individuale" },
    { genere: "M", preferenza_stanza: null },
  ]);
});

test("il genere è obbligatorio per ciascun partecipante", async ({ page }) => {
  await page.goto("/iscriviti");
  const email = `prova-${randomUUID()}@example.org`;
  await page.locator('[name="referente_email"]').fill(email);
  const blocco = page.locator(".partecipante-block").first();
  await compilaPartecipante(blocco, "Alfa");
  await blocco.locator('[data-field="genere"]').selectOption("");
  await page.getByRole("button", { name: "Invia iscrizione" }).click();
  await expect(page.getByRole("alert")).toContainText("Seleziona il genere");

  await blocco.locator('[data-field="genere"]').selectOption("non_indicato");
  await inviaIscrizione(page, 1);
  const risultato = await page.evaluate(async (emailNucleo) => {
    const conteggi = async () => {
      const risposta = await fetch("/__test/conteggi-iscrizioni");
      if (!risposta.ok) throw new Error("Impossibile leggere i conteggi fittizi.");
      return risposta.json();
    };
    const iniziali = await conteggi();
    const errori = [];
    for (const estensione of [false, true]) {
      for (const genere of [undefined, "altro"]) {
        const risposta = await fetch("/iscriviti", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...(estensione
              ? { famiglia_esistente_email: emailNucleo }
              : { referente: { nome: "Prova", cognome: "Prova", email: "prova@example.org" } }),
            preferenza_stanza_nucleo: "Richiesta fittizia",
            partecipanti: [
              { nome: "Alfa", cognome: "Prova", genere: "F", flag_solo_pranzo_cun: true },
              { nome: "Beta", cognome: "Prova", genere, flag_solo_pranzo_cun: true },
            ],
          }),
        });
        const corpo = await risposta.json();
        errori.push({ status: risposta.status, loc: corpo.detail[0].loc });
      }
    }
    return { iniziali, finali: await conteggi(), errori };
  }, email);
  expect(risultato.finali).toEqual(risultato.iniziali);
  for (const errore of risultato.errori) {
    expect(errore).toEqual({ status: 422, loc: ["body", "partecipanti", 1, "genere"] });
  }
});

test("aggiunge una persona a un nucleo già iscritto", async ({ page }) => {
  const email = `prova-${randomUUID()}@example.org`;
  await page.goto("/iscriviti");
  await page.getByLabel("Nucleo familiare (più persone)").check();
  await page.locator('[name="referente_nome"]').fill("Referente");
  await page.locator('[name="referente_cognome"]').fill("Prova");
  await page.locator('[name="referente_email"]').fill(email);
  await compilaPartecipante(page.locator(".partecipante-block").first(), "Alfa");
  await page.getByLabel("Preferenze di stanza del nucleo (facoltativo)").fill("Richiesta precedente fittizia");
  const prima = await inviaIscrizione(page, 1);
  const famigliaIniziale = await prima.json() as { famiglia_id: number };

  await page.getByLabel("Aggiungi persone a un nucleo già iscritto").check();
  await page.locator('[name="famiglia_esistente_email"]').fill(email.toUpperCase());
  await expect(page.getByLabel("Preferenze di stanza del nucleo (facoltativo)")).toHaveValue("");
  await expect(page.getByText("Richiesta precedente fittizia")).toHaveCount(0);
  await compilaPartecipante(page.locator(".partecipante-block").first(), "Beta");
  const seconda = await inviaIscrizione(page, 1);
  const famigliaEstesa = await seconda.json() as { famiglia_id: number };
  expect(famigliaEstesa.famiglia_id).toBe(famigliaIniziale.famiglia_id);
});

test("non aggiunge persone a un nucleo inesistente", async ({ page }) => {
  await page.goto("/iscriviti");
  await page.getByLabel("Aggiungi persone a un nucleo già iscritto").check();
  await page.locator('[name="famiglia_esistente_email"]').fill(`assente-${randomUUID()}@example.org`);
  await compilaPartecipante(page.locator(".partecipante-block").first(), "Alfa");
  await page.getByRole("button", { name: "Invia iscrizione" }).click();
  await expect(page.getByRole("alert")).toContainText("Nessun nucleo familiare trovato");
});

test("email non valida viene segnalata", async ({ page }) => {
  await page.goto("/iscriviti");
  await page.locator('[name="referente_email"]').fill("email-non-valida");
  await compilaPartecipante(page.locator(".partecipante-block").first(), "Alfa");
  await page.getByRole("button", { name: "Invia iscrizione" }).click();
  await expect(page.getByRole("alert")).toContainText("indirizzo email valido");
});
