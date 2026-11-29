"""Demo 2 (browser-use): add a product to the cart and report the total.

Logs in to ShopDemo, adds the product named Wireless Headphones to the
cart, opens the cart, and reports the cart total. That is the whole
demo: login, one add, one readout.

The login uses the public ShopDemo demo account (demo@shop.test /
demo123), which the ShopDemo login page itself shows. It is not a real
account and not a secret. The cart requires a session, so the login
step is part of the task, not a shortcut.

Expected answer on the current ShopDemo catalog: one Wireless
Headphones at $79.99, shipping free (the order is over $50), total
$79.99. The script prints what the agent reports; it does not assert.

Run from the browser-use directory, with ShopDemo and Ollama running:
    python demo_add_to_cart.py
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone

from browser_use import Agent, Browser

from config import OLLAMA_MODEL, SHOP_URL, USE_VISION
from ollama_llm import build_llm
from report import ReportAnswer, ReportData, ReportStep, write_report

PRODUCT_NAME = "Wireless Headphones"

# The interaction steps are spelled out because the model otherwise
# reaches for js() with hallucinated selectors: on 2026-11-29 it set
# input[placeholder='Email'] (no such attribute on the login page),
# then dumped the full page HTML and accessibility tree, stalling one
# run and derailing the next. The login form is plain HTML, so the
# prescribed focus-and-type path works.
TASK = (
    f"Open {SHOP_URL}/login and log in with the demo account "
    "demo@shop.test and password demo123. "
    f"Then open the product named {PRODUCT_NAME} and add it to the cart. "
    "Then open the cart and report the cart total, exactly as shown. "
    "Your final message must be one line: the product name, the subtotal, "
    "the shipping, and the total. "
    "How to use the forms: get the accessibility tree, find the backend "
    "node IDs of the Email textbox, the Password textbox, and the Log in "
    "button, focus each input with cdp('DOM.focus', backendNodeId=n) and "
    "type into it with type_text, and click the button with click_at_xy "
    "from its box model. Use the same focus-and-click approach for the "
    "Add to cart button. Do not set input values with js(), and do not "
    "print the full page HTML or the full accessibility tree."
)


async def main() -> None:
    browser = Browser(kind="chromium", headless=False)
    # Vision is the default, so pass use_vision only when it is off:
    # browser-use 1.0 warns that use_vision=True is ignored, while
    # use_vision=False is the one value that does anything.
    agent_kwargs = {} if USE_VISION else {"use_vision": False}
    agent = Agent(task=TASK, llm=build_llm(), browser=browser, **agent_kwargs)
    started = time.monotonic()
    started_utc = datetime.now(timezone.utc)
    history = None
    error = None
    try:
        history = await agent.run(max_steps=30)
    except Exception as exc:  # noqa: BLE001 - the report records the error, then the run still fails
        error = exc
    finished_utc = datetime.now(timezone.utc)
    seconds = round(time.monotonic() - started, 1)
    answer = ""
    status = "error"
    if history is not None:
        status = history.status
        print(f"steps: {history.number_of_steps()}")
        print(f"seconds: {seconds}")
        print(f"successful: {history.is_successful()}")
        print(f"answer: {history.final_result()}")
        answer = history.final_result() or ""
    # The report records the run; it never fails it. A failure to
    # write it is printed, not thrown.
    if error is not None:
        outcome = "error"
        run_error = f"{type(error).__name__}: {error}"
    elif status != "completed":
        outcome = "error"
        run_error = history.error if history is not None and history.error else f"run ended with status {status}"
    elif "$79.99" in answer and "$0.00" in answer:
        outcome = "matched"
        run_error = ""
    else:
        outcome = "mismatched"
        run_error = ""
    try:
        path = write_report(
            ReportData(
                tool="browser-use",
                demo="demo-add-to-cart",
                demo_name="Demo 2: add a product to the cart and report the total",
                model=OLLAMA_MODEL,
                started_utc=started_utc,
                finished_utc=finished_utc,
                answers=[
                    ReportAnswer(
                        "total",
                        "Wireless Headphones, subtotal $79.99, shipping $0.00, total $79.99",
                        answer,
                    )
                ],
                outcome=outcome,
                steps=[
                    ReportStep(
                        kind="agent run",
                        instruction="Log in, add Wireless Headphones to the cart, report the total",
                        seconds=seconds,
                        status="ok" if outcome != "error" else "error",
                        note=f"{history.number_of_steps()} model requests"
                        if history is not None
                        else "",
                    )
                ],
                error=run_error,
            )
        )
        print(f"report: {path}")
    except Exception as exc:  # noqa: BLE001 - a report failure must not fail the demo
        print(f"could not write run report: {exc}")
    if error is not None:
        raise error


if __name__ == "__main__":
    asyncio.run(main())
