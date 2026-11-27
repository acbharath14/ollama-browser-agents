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

from browser_use import Agent, Browser

from config import SHOP_URL, USE_VISION
from ollama_llm import build_llm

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
    history = await agent.run(max_steps=30)
    print(f"steps: {history.number_of_steps()}")
    print(f"seconds: {round(time.monotonic() - started, 1)}")
    print(f"successful: {history.is_successful()}")
    print(f"answer: {history.final_result()}")


if __name__ == "__main__":
    asyncio.run(main())
