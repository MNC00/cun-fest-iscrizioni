import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

async function accedi(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Username").fill("operatore-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

for (const percorso of ["/dashboard", "/pagamenti", "/report-pasti"]) {
  test(`accesso non autenticato a ${percorso}`, async ({ page }) => {
    await page.goto(percorso);
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByRole("button", { name: "Accedi" })).toBeVisible();
  });
}

test("dati di accesso errati sono rifiutati", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Username").fill("operatore-fittizio");
  await page.getByLabel("Password").fill("errata-fittizia");
  await page.getByRole("button", { name: "Accedi" }).click();
  await expect(page.getByRole("alert")).toContainText("Username o password non validi");
});

test("accesso e uscita dell'operatore", async ({ page }) => {
  await accedi(page);
  await expect(page.getByRole("heading", { name: "Dashboard operatori" }).first()).toBeVisible();
  await page.getByRole("link", { name: "Logout" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login$/);
});

test("ricerca un partecipante presente e uno assente", async ({ page }) => {
  await accedi(page);
  await page.getByLabel("Cerca partecipante").fill("RicercaAlfa");
  await page.getByRole("button", { name: "Applica filtri" }).click();
  await expect(page.locator("tbody")).toContainText("RicercaAlfa Prova");
  await expect(page.locator("tbody")).not.toContainText("RicercaBeta Prova");
  await page.getByLabel("Cerca partecipante").fill("NessunPartecipanteFittizio");
  await page.getByRole("button", { name: "Applica filtri" }).click();
  await expect(page.getByText("Nessun partecipante corrisponde ai criteri selezionati.")).toBeVisible();
});

test("filtro della dashboard per evento", async ({ page }) => {
  await accedi(page);
  await page.locator("#filtri-ricerca").getByLabel("Evento", { exact: true }).selectOption("precun");
  await page.getByRole("button", { name: "Applica filtri" }).click();
  await expect(page.locator("tbody")).toContainText("RicercaBeta Prova");
  await expect(page.locator("tbody")).not.toContainText("RicercaAlfa Prova");
});

test("consultazione e filtro dei pagamenti", async ({ page }) => {
  await accedi(page);
  await page.getByRole("link", { name: "Pagamenti", exact: true }).click();
  await expect(page.locator("tbody")).toContainText("RicercaAlfa Prova");
  await expect(page.locator("tbody")).toContainText("RicercaBeta Prova");
  await page.getByLabel("Filtra per stato").selectOption("pagati");
  await expect(page).toHaveURL(/stato=pagati/);
  await expect(page.locator("tbody")).toContainText("RicercaAlfa Prova");
  await expect(page.locator("tbody")).not.toContainText("RicercaBeta Prova");
});

test("consultazione e filtro del report pasti", async ({ page }) => {
  await accedi(page);
  await page.getByRole("link", { name: "Report pasti", exact: true }).click();
  const giorno = page.getByRole("row").filter({ hasText: "2030-08-04" });
  await page.getByRole("link", { name: "PreCunFest", exact: true }).click();
  await expect(giorno.locator("td")).toHaveText(["2030-08-04", "0", "1", "1"]);
  await page.getByRole("link", { name: "Campo Famiglie", exact: true }).click();
  await expect(giorno.locator("td")).toHaveText(["2030-08-04", "0", "0", "0"]);
});
