import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

const ETICHETTA_PERNOTTAMENTO =
  "Resto a Bosco domenica sera per dare una mano a smontare e sistemare lunedì";

async function accedi(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Username").fill("operatore-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

async function apriModifica(page: Page, nome: string) {
  await accedi(page);
  const riga = page.locator("tbody tr").filter({ hasText: nome });
  await expect(riga).toHaveCount(1);
  await riga.getByRole("link", { name: "Modifica" }).click();
  await expect(page.locator("#data_partenza")).toBeVisible();
}

test("modifica operatore aggiorna pasti e pernottamento in base alla partenza", async ({ page }) => {
  await apriModifica(page, "RicercaAlfa");

  const partenza = page.locator("#data_partenza");
  const pasto = page.locator("#pasto_partenza");
  const opzioni = pasto.locator("option");
  await expect(partenza).toHaveValue("2030-08-05");
  await expect(opzioni).toHaveText(["Prima di colazione", "Colazione", "Pranzo"]);

  const pernottamento = page.getByLabel(ETICHETTA_PERNOTTAMENTO);
  await expect(pernottamento).toBeVisible();
  await partenza.fill("2030-08-04");
  await expect(opzioni).toHaveText([
    "Prima di colazione",
    "Colazione",
    "Pranzo",
    "Cena",
    "Dopo cena",
  ]);
  await expect(pernottamento).toBeHidden();

  await pasto.selectOption("cena");
  await partenza.fill("2030-08-05");
  await expect(pasto).toHaveValue("pranzo");
  await expect(pernottamento).toBeVisible();
  await pernottamento.check();
  await page.getByLabel("Al ristorante").check();

  await partenza.fill("2030-08-04");
  await expect(pernottamento).toBeHidden();
  await expect(pernottamento).not.toBeChecked();
  await expect(page.locator("#cena_ristorante")).not.toBeChecked();
});

test("la modifica operatore conserva il valore storico Nessuno al caricamento", async ({ page }) => {
  await apriModifica(page, "StoricoNessuno");

  const pasto = page.locator("#pasto_partenza");
  await expect(pasto).toHaveValue("nessuno");
  await expect(pasto.locator("option:not([hidden])")).toHaveText([
    "Prima di colazione",
    "Colazione",
    "Pranzo",
    "Cena",
    "Dopo cena",
  ]);

  await page.locator("#data_partenza").fill("2030-08-04");
  await expect(pasto).toHaveValue("nessuno");
});
