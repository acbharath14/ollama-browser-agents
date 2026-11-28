"""Demo 1 (browser-use): find a product and report its price.

Opens the ShopDemo catalog, finds the product named Wireless
Headphones, and reports its price. That is the whole demo: the agent
drives the browser, the model reads the page, and the answer is the
price on the page.

Expected answer on the current ShopDemo catalog: $79.99. The script
prints what the agent reports; it does not assert. If the number
differs, the agent misread the page or the catalog changed, and the
README says which one to check.

Run from the browser-use directory, with ShopDemo and Ollama running:
    python demo_find_price.py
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

TASK = (
    f"Open {SHOP_URL}/products and find the product named {PRODUCT_NAME}. "
    "Report its price exactly as shown on the page. "
    "Your final message must be one line: the product name and its price."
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
    elif "$79.99" in answer:
        outcome = "matched"
        run_error = ""
    else:
        outcome = "mismatched"
        run_error = ""
    try:
        path = write_report(
            ReportData(
                tool="browser-use",
                demo="demo-find-price",
                demo_name="Demo 1: find a product and report its price",
                model=OLLAMA_MODEL,
                started_utc=started_utc,
                finished_utc=finished_utc,
                answers=[ReportAnswer("price", "$79.99", answer)],
                outcome=outcome,
                steps=[
                    ReportStep(
                        kind="agent run",
                        instruction="Find the price of Wireless Headphones on the ShopDemo catalog",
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
