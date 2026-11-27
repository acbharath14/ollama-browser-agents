"""The demo scripts: they parse, import without side effects, and their
tasks name the real ShopDemo product and URL. Nothing here runs a
browser or a model."""
import asyncio
import importlib
import inspect
import pathlib
import py_compile

import demo_add_to_cart
import demo_find_price

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_demo_scripts_compile():
    for name in ("demo_find_price.py", "demo_add_to_cart.py"):
        py_compile.compile(
            str(ROOT / "browser-use" / name), doraise=True
        )


def test_find_price_task_names_the_real_product():
    assert "Wireless Headphones" in demo_find_price.TASK
    assert "http://127.0.0.1:4322/products" in demo_find_price.TASK
    assert "price" in demo_find_price.TASK.lower()


def test_add_to_cart_task_logs_in_then_reads_the_total():
    task = demo_add_to_cart.TASK
    assert "demo@shop.test" in task
    assert "Wireless Headphones" in task
    assert "cart" in task.lower()
    assert "total" in task.lower()


def test_demo_mains_are_coroutines():
    assert asyncio.iscoroutinefunction(demo_find_price.main)
    assert asyncio.iscoroutinefunction(demo_add_to_cart.main)


def test_demos_pass_the_vision_switch_to_the_agent():
    for name in ("demo_find_price.py", "demo_add_to_cart.py"):
        text = (ROOT / "browser-use" / name).read_text(encoding="utf-8")
        assert "USE_VISION" in text, name
        assert '"use_vision": False' in text, name


def test_demo_modules_import_cleanly():
    # Re-importing must not start a browser or an agent: main only runs
    # under __main__.
    reloaded = importlib.reload(demo_find_price)
    assert inspect.iscoroutinefunction(reloaded.main)
