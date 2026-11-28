/**
 * Demo 1 (Stagehand): find a product and report its price.
 *
 * Opens the ShopDemo catalog, locates the product named Wireless
 * Headphones with `observe`, and reads its price with `extract`.
 * That is the whole demo: two primitives, one readout.
 *
 * Stagehand v4 runs as a Chrome extension inside a real Chrome you
 * already have, so the browser window stays visible. It cannot run
 * headless, which is why `headless` is false below and always stays
 * false in these demos.
 *
 * Expected answer on the current ShopDemo catalog: $79.99. The script
 * prints what `extract` returns; it does not assert. If the number
 * differs, the model misread the page or the catalog changed, and the
 * README says which one to check.
 *
 * Run from the stagehand directory, with ShopDemo, Ollama, and Chrome:
 *   npm run demo:find-price
 */
import { Stagehand, localBrowser } from "@browserbasehq/stagehand";
import { z } from "zod";
import { CHROME_PATH, OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT_MS, SHOP_URL } from "./config.js";
import { ollamaClient } from "./ollama-client.js";

const priceSchema = z.object({
  price: z
    .string()
    .describe("The price of the product, exactly as shown, for example $79.99"),
});

async function main(): Promise<void> {
  const started = Date.now();
  const browser = await localBrowser.launch({
    headless: false,
    ...(CHROME_PATH ? { executablePath: CHROME_PATH } : {}),
  });
  const stagehand = await Stagehand.create({
    browser,
    model: ollamaClient(OLLAMA_MODEL, OLLAMA_BASE_URL, OLLAMA_TIMEOUT_MS),
  });
  try {
    const page = await stagehand.browser.context.newPage();
    await stagehand.browser.context.setActivePage(page);
    await page.goto(`${SHOP_URL}/products`);
    await stagehand.observe("the product named Wireless Headphones and its price");
    const result = await stagehand.extract(
      "the price of the product named Wireless Headphones",
      priceSchema,
    );
    console.log(`price: ${result.data.price}`);
    console.log(`seconds: ${Math.round((Date.now() - started) / 1000)}`);
  } finally {
    // stagehand.close() only ends the Stagehand session: it tells
    // the extension to shut down and releases the browser claim,
    // which is a flag flip. The Chrome this demo launched stays open,
    // and its CDP socket keeps Node alive, so the browser handle is
    // closed here too; without it the script prints its answer and
    // then never exits.
    await stagehand.close();
    await browser.close();
  }
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
