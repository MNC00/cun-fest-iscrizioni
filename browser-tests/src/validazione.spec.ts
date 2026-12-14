import { expect, test } from "./fixtures";

test.beforeEach(async ({ page }) => {
  await page.goto("/iscriviti");
});

test("senza evento le date sono disabilitate", async ({ page }) => {
  const blocco = page.locator(".partecipante-block").first();
  await expect(blocco.locator('[data-field="data_arrivo"]')).toBeDisabled();
  await expect(blocco.locator('[data-field="data_partenza"]')).toBeDisabled();
  await expect(blocco.getByRole("status")).toContainText("Seleziona almeno un evento");
});

test("l'ultimo partecipante non può essere rimosso", async ({ page }) => {
  const blocchi = page.locator(".partecipante-block");
  const rimuovi = blocchi.first().locator(".btn-rimuovi-partecipante");

  await expect(blocchi).toHaveCount(1);
  await expect(rimuovi).toBeHidden();
  await expect(rimuovi).toBeDisabled();
  await expect(blocchi).toHaveCount(1);
});

test("senza date l'invio è bloccato", async ({ page }) => {
  const blocco = page.locator(".partecipante-block").first();
  await blocco.getByLabel("CunFest", { exact: true }).check();
  await page.getByRole("button", { name: "Invia iscrizione" }).click();
  await expect(page.getByRole("alert")).toContainText("Controlla le date");
  await expect(blocco.getByRole("status")).toContainText("Inserisci la data di arrivo");
});

test("una data fuori periodo resta visibile e blocca l'invio", async ({ page }) => {
  const blocco = page.locator(".partecipante-block").first();
  await blocco.getByLabel("CunFest", { exact: true }).check();
  await blocco.locator('[data-field="data_arrivo"]').fill("2030-07-31");
  await blocco.locator('[data-field="data_partenza"]').fill("2030-08-01");
  await page.getByRole("button", { name: "Invia iscrizione" }).click();
  await expect(blocco.locator('[data-field="data_arrivo"]')).toHaveValue("2030-07-31");
  await expect(blocco.getByRole("status")).toContainText("fuori dal periodo");
  await expect(page.getByRole("alert")).toContainText("Controlla le date");
});

test("la partenza precedente all'arrivo blocca l'invio", async ({ page }) => {
  const blocco = page.locator(".partecipante-block").first();
  await blocco.getByLabel("CunFest", { exact: true }).check();
  await blocco.locator('[data-field="data_arrivo"]').fill("2030-08-03");
  await blocco.locator('[data-field="data_partenza"]').fill("2030-08-02");
  await page.getByRole("button", { name: "Invia iscrizione" }).click();
  await expect(blocco.getByRole("status")).toContainText("non può precedere");
  await expect(page.getByRole("alert")).toContainText("Controlla le date");
});

test("PreCunFest e Campo Famiglie si escludono", async ({ page }) => {
  const blocco = page.locator(".partecipante-block").first();
  const precun = blocco.getByLabel("PreCunFest", { exact: true });
  const campo = blocco.getByLabel("Campo Famiglie", { exact: true });
  await precun.check();
  await campo.check();
  await expect(campo).toBeChecked();
  await expect(precun).not.toBeChecked();
});

test("solo pranzo nasconde le date e permette il ritorno alla modalità normale", async ({ page }) => {
  const blocco = page.locator(".partecipante-block").first();
  await blocco.getByLabel("Solo pranzo CUN", { exact: true }).check();
  await expect(blocco.locator('[data-field="data_arrivo"]')).toBeHidden();
  await expect(blocco.locator(".blocco-pranzo-cun")).toBeVisible();
  await blocco.getByLabel("Iscrizione normale", { exact: true }).check();
  await expect(blocco.locator('[data-field="data_arrivo"]')).toBeVisible();
  await expect(blocco.locator(".blocco-pranzo-cun")).toBeHidden();
});

test("tornando a iscrizione singola resta un solo partecipante", async ({ page }) => {
  await page.getByLabel("Nucleo familiare (più persone)").check();
  await page.getByRole("button", { name: "Aggiungi partecipante" }).click();
  await expect(page.locator(".partecipante-block")).toHaveCount(2);
  await page.getByLabel("Iscrizione singola (una sola persona)").check();
  await expect(page.locator(".partecipante-block")).toHaveCount(1);
});

test("ogni familiare può scegliere indipendentemente la cena della domenica", async ({ page }) => {
  await page.getByLabel("Nucleo familiare (più persone)").check();
  await page.getByRole("button", { name: "Aggiungi partecipante" }).click();
  const blocchi = page.locator(".partecipante-block");
  for (const blocco of [blocchi.nth(0), blocchi.nth(1)]) {
    await blocco.getByLabel("CunFest", { exact: true }).check();
    const partenza = blocco.locator('[data-field="data_partenza"]');
    const ultimoGiorno = await partenza.getAttribute("max");
    if (!ultimoGiorno) {
      throw new Error("La data massima di partenza non è disponibile nell'ambiente di prova.");
    }
    await partenza.fill(ultimoGiorno);
    await blocco.getByLabel(
      "Resto a Bosco domenica sera per dare una mano a smontare e sistemare lunedì",
    ).check();
  }
  await blocchi.nth(0).getByLabel("Al ristorante").check();
  await blocchi.nth(1).getByLabel("Mi organizzo autonomamente").check();
  await expect(blocchi.nth(0).getByLabel("Al ristorante")).toBeChecked();
  await expect(blocchi.nth(1).getByLabel("Mi organizzo autonomamente")).toBeChecked();
});
