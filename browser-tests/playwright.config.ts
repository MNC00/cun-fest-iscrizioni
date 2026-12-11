import { defineConfig } from "@playwright/test";

const indirizzo = process.env.CUN_TEST_URL;
if (!indirizzo || process.env.CUN_TEST_ISOLATO !== "confermato") {
  throw new Error("Indicare CUN_TEST_URL e confermare la verifica dell'isolamento.");
}

const destinazione = new URL(indirizzo);
if (
  destinazione.protocol !== "http:" ||
  destinazione.hostname !== "127.0.0.1" ||
  destinazione.username ||
  destinazione.password ||
  destinazione.pathname !== "/" ||
  destinazione.search ||
  destinazione.hash
) {
  throw new Error("CUN_TEST_URL deve essere un'origine HTTP locale su 127.0.0.1.");
}

export default defineConfig({
  testDir: "./src",
  workers: 1,
  retries: 0,
  reporter: "list",
  use: {
    baseURL: destinazione.origin,
    browserName: "chromium",
    trace: "off",
    screenshot: "off",
    video: "off",
  },
});
