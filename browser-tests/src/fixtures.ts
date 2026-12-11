import { test as base, expect } from "@playwright/test";

export const test = base.extend<{ bloccoRete: void }>({
  bloccoRete: [
    async ({ context, baseURL }, use) => {
      if (!baseURL) {
        throw new Error("Destinazione locale non configurata.");
      }
      const origine = new URL(baseURL).origin;
      await context.route("**/*", async (route) => {
        const url = new URL(route.request().url());
        if (url.href === "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css") {
          await route.fulfill({
            contentType: "text/css",
            body: ".d-none { display: none !important; }",
          });
        } else if (url.origin !== origine) {
          await route.abort("blockedbyclient");
        } else {
          await route.continue();
        }
      });
      await use();
    },
    { auto: true },
  ],
});

export { expect };
