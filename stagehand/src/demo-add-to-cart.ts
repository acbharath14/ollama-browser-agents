/**
 * Demo 2 (Stagehand): add a product to the cart and report the total.
 *
 * Logs in to ShopDemo with `act`, adds the product named Wireless
 * Headphones to the cart with a direct click on the Add to cart
 * button, opens the cart, and reads the totals with `extract`. That
 * is the whole demo: login, one add, one readout.
 *
 * The add is a direct click, not a model act: the model act missed
 * the button three times, reporting done while the cart count stayed
 * 0, and the verify run named it ("expected cart count 1 after
 * adding, saw 0"). The button is a plain form submit with a stable
 * test id, so Playwright clicks it directly. Login, observation,
 * and extraction still run through the model.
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
 * The demo does not trust the model for the two steps that decide
 * the result: after login it checks the nav shows the demo account
 * email, and after the add it checks the cart count is 1. Both are
 * deterministic reads of the page, not model calls, and both appear
 * as verify steps in the report. A failed check stops the run before
 * the extract, and the report records it as an error naming the
 * check that failed.
 *
 * Run from the stagehand directory, with ShopDemo, Ollama, and Chrome:
 *   npm run demo:add-to-cart
 */
import { Stagehand, localBrowser } from "@browserbasehq/stagehand";
import { z } from "zod";
import { CHROME_PATH, OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT_MS, SHOP_URL } from "./config.js";
import { ollamaClient } from "./ollama-client.js";
import { timeStep, verifyStep, writeReport, type ReportStep } from "./report.js";

const cartSchema = z.object({
  subtotal: z.string().describe("The cart subtotal, exactly as shown, for example $79.99"),
  shipping: z.string().describe("The shipping charge, exactly as shown, for example $0.00"),
  total: z.string().describe("The cart total, exactly as shown, for example $79.99"),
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
  let subtotal = "";
  let shipping = "";
  let total = "";
  let runError: string | null = null;
  try {
    const page = await stagehand.browser.context.newPage();
    await stagehand.browser.context.setActivePage(page);
    await timeStep(steps, "navigate", `Open ${SHOP_URL}/login`, () =>
      page.goto(`${SHOP_URL}/login`),
    );
    await timeStep(steps, "act", "type demo@shop.test into the email field", () =>
      stagehand.act("type demo@shop.test into the email field"),
    );
    await timeStep(steps, "act", "type demo123 into the password field", () =>
      stagehand.act("type demo123 into the password field"),
    );
    await timeStep(steps, "act", "click the Log in button", () =>
      stagehand.act("click the Log in button"),
    );
    // The cart is per-session: a login that did not take leaves the
    // demo on the login page with an empty cart, and the extract
    // would then report nothing. Check the login worked before going
    // on: ShopDemo shows the account email in the nav only when
    // logged in.
    await verifyStep(
      steps,
      "login took effect (user email shown in the nav)",
      async () => {
        const email = await page
          .locator('[data-testid="user-email"]')
          .textContent({ timeout: 5000 })
          .catch(() => null);
        const shown = (email ?? "").trim();
        if (shown !== "demo@shop.test") {
          throw new Error(
            `expected the nav to show demo@shop.test after login, saw ${
              shown ? JSON.stringify(shown) : "no user email (not logged in)"
            }`,
          );
        }
        return "nav shows demo@shop.test";
      },
    );
    await timeStep(steps, "navigate", `Open ${SHOP_URL}/products/wireless-headphones`, () =>
      page.goto(`${SHOP_URL}/products/wireless-headphones`),
    );
    // The model act missed this button three times: it reported done
    // while the cart count stayed 0. The button is a plain form submit
    // with a stable test id, so click it directly instead of asking
    // the model. The submit posts to /cart/add and the shop redirects
    // to /cart, so wait for that redirect to land before the cart
    // check runs; the click alone does not prove the form went
    // through. Stagehand's Page has no waitForURL, so the redirect
    // is polled for against a deadline, never a fixed sleep.
    await timeStep(
      steps,
      "act",
      "click the Add to cart button directly (data-testid=add-to-cart)",
      async () => {
        await page.locator('[data-testid="add-to-cart"]').click({ timeout: 10000 });
        const deadline = Date.now() + 10000;
        for (;;) {
          if ((await page.url()).endsWith("/cart")) return;
          if (Date.now() > deadline) {
            const landed = await page.url();
            throw new Error(
              `expected the add to redirect to /cart within 10s, ended on ${landed}`,
            );
          }
          await page.waitForTimeout(200);
        }
      },
    );
    // Same problem one step later: an act that reports done does not
    // prove the item is in the cart. Ask the shop directly, from the
    // page context, before opening the cart and extracting.
    await verifyStep(steps, "cart holds 1 item after adding", async () => {
      const count = await page.evaluate(async () => {
        const res = await fetch("/api/cart-count");
        const data = (await res.json()) as { count: number };
        return data.count;
      });
      if (count !== 1) {
        throw new Error(`expected cart count 1 after adding, saw ${count}`);
      }
      return "cart count is 1";
    });
    await timeStep(steps, "navigate", `Open ${SHOP_URL}/cart`, () =>
      page.goto(`${SHOP_URL}/cart`),
    );
    const result = await timeStep(
      steps,
      "extract",
      "the subtotal, shipping, and total shown on the cart page",
      () =>
        stagehand.extract(
          "the subtotal, shipping, and total shown on the cart page",
          cartSchema,
        ),
    );
    subtotal = result.data.subtotal;
    shipping = result.data.shipping;
    total = result.data.total;
    const blank = ["subtotal", "shipping", "total"].filter(
      (field) => !result.data[field as "subtotal" | "shipping" | "total"],
    );
    if (blank.length > 0) {
      // A blank extract is not a clean result: the step is incomplete,
      // so the report shows it as such instead of empty values.
      const extractStep = steps[steps.length - 1];
      extractStep.status = "incomplete";
      extractStep.note = `no values extracted for: ${blank.join(", ")}`;
    }
    console.log(`subtotal: ${subtotal}`);
    console.log(`shipping: ${shipping}`);
    console.log(`total: ${total}`);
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
      const outcome = runError
        ? "error"
        : subtotal === "$79.99" && shipping === "$0.00" && total === "$79.99"
          ? "matched"
          : "mismatched";
      const path = writeReport({
        tool: "stagehand",
        demo: "demo-add-to-cart",
        demoName: "Demo 2: add a product to the cart and report the total",
        model: OLLAMA_MODEL,
        startedUtc,
        finishedUtc,
        answers: [
          { label: "subtotal", expected: "$79.99", actual: subtotal },
          { label: "shipping", expected: "$0.00", actual: shipping },
          { label: "total", expected: "$79.99", actual: total },
        ],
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
