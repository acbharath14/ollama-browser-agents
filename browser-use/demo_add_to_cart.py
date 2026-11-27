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

from browser_use import Agent, Browser

from config import SHOP_URL, USE_VISION
from ollama_llm import build_llm

PRODUCT_NAME = "Wireless Headphones"

TASK = (
    f"Open {SHOP_URL}/login and log in with the demo account "
    "demo@shop.test and password demo123. "
    f"Then open the product named {PRODUCT_NAME} and add it to the cart. "
    "Then open the cart and report the cart total, exactly as shown. "
    "Your final message must be one line: the product name, the subtotal, "
    "the shipping, and the total."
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
