import { expect, test } from "./fixtures";

test("annullamento di un'iscrizione singola", async ({ page }) => {
  const token = process.env.CUN_TEST_ANNULLAMENTO_TOKEN;
  test.skip(!token, "Token di annullamento di prova non fornito.");
  if (!token || !/^[a-f0-9]{32}$/.test(token)) {
    throw new Error("Il token di annullamento di prova non è valido.");
  }

  try {
    await page.goto(`/annulla/${token}`);
  } catch {
    throw new Error("Impossibile aprire il link di annullamento di prova.");
  }
  await page.getByRole("button", { name: "Annulla la mia sola iscrizione" }).click();
  await expect(page.locator(".alert")).toContainText("annullamento");
  await expect(page.locator(".alert")).toContainText("registrato");
  await page.goto(`/annulla/${token}`);
  await expect(page.locator(".alert")).toContainText("risulta già annullata");
});

test("un link inesistente non permette l'annullamento", async ({ page }) => {
  const risposta = await page.goto(`/annulla/${"f".repeat(32)}`);
  expect(risposta?.status()).toBe(404);
  await expect(page.locator("body")).toContainText("Link di annullamento non valido");
});

test("il referente può annullare tutto il nucleo", async ({ page }) => {
  await page.goto(`/annulla/${"b".repeat(32)}`);
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Annulla tutto il nucleo" }).click();
  await expect(page.locator(".alert")).toContainText("annullamento è stato registrato");
  await page.goto(`/annulla/${"c".repeat(32)}`);
  await expect(page.locator(".alert")).toContainText("risulta già annullata");
});

test("il referente può annullare solo se stesso indicando un nuovo referente", async ({ page }) => {
  await page.goto(`/annulla/${"d".repeat(32)}`);
  await page.getByPlaceholder("Nome nuovo referente", { exact: true }).fill("Altro");
  await page.getByPlaceholder("Cognome nuovo referente").fill("Prova");
  await page.getByPlaceholder("Email nuovo referente").fill("nuovo@example.org");
  await page.getByRole("button", { name: "Annulla la mia sola iscrizione" }).click();
  await expect(page.locator(".alert")).toContainText("annullamento è stato registrato");
  await page.goto(`/annulla/${"e".repeat(32)}`);
  await expect(page.getByRole("button", { name: "Annulla la mia sola iscrizione" })).toBeVisible();
  await expect(page.locator(".alert")).toHaveCount(0);
});
