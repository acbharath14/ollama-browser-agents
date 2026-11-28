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
import { timeStep, writeReport, type ReportStep } from "./report.js";

const priceSchema = z.object({
  price: z
    .string()
    .describe("The price of the product, exactly as shown, for example $79.99"),
});

async function main(): Promise<void> {
  const started = Date.now();
  const startedUtc = new Date();
  const browser = await localBrowser.launch({
    headless: false,
    ...(CHROME_PATH ? { executablePath: CHROME_PATH } : {}),
  });
  const stagehand = await Stagehand.create({
    browser,
    model: ollamaClient(OLLAMA_MODEL, OLLAMA_BASE_URL, OLLAMA_TIMEOUT_MS),
  });
  const steps: ReportStep[] = [];
  let price = "";
  let runError: string | null = null;
  try {
    const page = await stagehand.browser.context.newPage();
    await stagehand.browser.context.setActivePage(page);
    await timeStep(steps, "navigate", `Open ${SHOP_URL}/products`, () =>
      page.goto(`${SHOP_URL}/products`),
    );
    await timeStep(
      steps,
      "observe",
      "the product named Wireless Headphones and its price",
      () => stagehand.observe("the product named Wireless Headphones and its price"),
    );
    const result = await timeStep(
      steps,
      "extract",
      "the price of the product named Wireless Headphones",
      () =>
        stagehand.extract(
          "the price of the product named Wireless Headphones",
          priceSchema,
        ),
    );
    price = result.data.price;
    if (!price) {
      // A blank extract is not a clean result: the step is incomplete,
      // so the report shows it as such instead of an empty value.
      const extractStep = steps[steps.length - 1];
      extractStep.status = "incomplete";
      extractStep.note = "no price extracted";
    }
    console.log(`price: ${price}`);
    console.log(`seconds: ${Math.round((Date.now() - started) / 1000)}`);
  } catch (error) {
    runError = error instanceof Error ? error.message : String(error);
    throw error;
  } finally {
    // stagehand.close() only ends the Stagehand session: it tells
    // the extension to shut down and releases the browser claim,
    // which is a flag flip. The Chrome this demo launched stays open,
    // and its CDP socket keeps Node alive, so the browser handle is
    // closed here too; without it the script prints its answer and
    // then never exits.
    await stagehand.close();
    await browser.close();
    // The report records the run; it never fails it. A failure to
    // write it is printed, not thrown.
    try {
      const finishedUtc = new Date();
      const outcome = runError ? "error" : price === "$79.99" ? "matched" : "mismatched";
      const path = writeReport({
        tool: "stagehand",
        demo: "demo-find-price",
        demoName: "Demo 1: find a product and report its price",
        model: OLLAMA_MODEL,
        startedUtc,
        finishedUtc,
        answers: [{ label: "price", expected: "$79.99", actual: price }],
        outcome,
        steps,
        ...(runError ? { error: runError } : {}),
      });
      console.log(`report: ${path}`);
    } catch (reportError) {
      console.error(
        "could not write run report:",
        reportError instanceof Error ? reportError.message : String(reportError),
      );
    }
  }
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
