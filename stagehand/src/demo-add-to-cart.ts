/**
 * Demo 2 (Stagehand): add a product to the cart and report the total.
 *
 * Logs in to ShopDemo, adds the product named Wireless Headphones to
 * the cart with `act`, opens the cart, and reads the totals with
 * `extract`. That is the whole demo: login, one add, one readout.
 *
 * The login uses the public ShopDemo demo account (demo@shop.test /
 * demo123), which the ShopDemo login page itself shows. It is not a
 * real account and not a secret. The cart requires a session, so the
 * login steps are part of the demo, not a shortcut.
 *
 * Stagehand v4 runs as a Chrome extension inside a real Chrome you
 * already have, so the browser window stays visible. It cannot run
 * headless, which is why `headless` is false below and always stays
 * false in these demos.
 *
 * Expected answer on the current ShopDemo catalog: one Wireless
 * Headphones, subtotal $79.99, shipping $0.00 (free over $50), total
 * $79.99. The script prints what `extract` returns; it does not
 * assert.
 *
 * Run from the stagehand directory, with ShopDemo, Ollama, and Chrome:
 *   npm run demo:add-to-cart
 */
import { Stagehand, localBrowser } from "@browserbasehq/stagehand";
import { z } from "zod";
import { CHROME_PATH, OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT_MS, SHOP_URL } from "./config.js";
import { ollamaClient } from "./ollama-client.js";

const cartSchema = z.object({
  subtotal: z.string().describe("The cart subtotal, exactly as shown, for example $79.99"),
  shipping: z.string().describe("The shipping charge, exactly as shown, for example $0.00"),
  total: z.string().describe("The cart total, exactly as shown, for example $79.99"),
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
    await page.goto(`${SHOP_URL}/login`);
    await stagehand.act("type demo@shop.test into the email field");
    await stagehand.act("type demo123 into the password field");
    await stagehand.act("click the Log in button");
    await page.goto(`${SHOP_URL}/products/wireless-headphones`);
    await stagehand.act("click the Add to cart button");
    await page.goto(`${SHOP_URL}/cart`);
    const result = await stagehand.extract(
      "the subtotal, shipping, and total shown on the cart page",
      cartSchema,
    );
    console.log(`subtotal: ${result.data.subtotal}`);
    console.log(`shipping: ${result.data.shipping}`);
    console.log(`total: ${result.data.total}`);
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
