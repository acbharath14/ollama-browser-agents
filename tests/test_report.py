"""The HTML run report: both builders write one file per run, and the
demos wire it in without letting a report failure fail the run."""
import re
from datetime import datetime, timezone
from pathlib import Path

import report
from report import ReportAnswer, ReportData, ReportStep, write_report

ROOT = Path(__file__).resolve().parent.parent


def _data(**overrides):
    data = {
        "tool": "browser-use",
        "demo": "demo-find-price",
        "demo_name": "Demo 1: find a product and report its price",
        "model": "qwen2.5-coder:7b",
        "started_utc": datetime(2026, 11, 28, 19, 30, 0, tzinfo=timezone.utc),
        "finished_utc": datetime(2026, 11, 28, 19, 32, 47, tzinfo=timezone.utc),
        "answers": [ReportAnswer("price", "$79.99", "Wireless Headphones $79.99")],
        "outcome": "matched",
        "steps": [
            ReportStep(
                kind="agent run",
                instruction="Find the price of Wireless Headphones on the ShopDemo catalog",
                seconds=167.0,
                status="ok",
                note="1 model requests",
            )
        ],
    }
    data.update(overrides)
    return ReportData(**data)


def test_report_file_name_and_contents(tmp_path):
    path = write_report(_data(), reports_dir=tmp_path)
    assert re.fullmatch(r"browser-use-demo-find-price-\d{8}-\d{6}Z\.html", path.name)
    text = path.read_text(encoding="utf-8")
    assert "Demo 1: find a product and report its price" in text
    assert "qwen2.5-coder:7b" in text
    assert "browser-use" in text
    assert "$79.99" in text
    assert "agent run" in text
    assert "167.0" in text
    assert 'class="banner matched"' in text


def test_report_creates_the_reports_dir(tmp_path):
    nested = tmp_path / "reports"
    assert not nested.exists()
    write_report(_data(), reports_dir=nested)
    assert nested.is_dir()
    assert len(list(nested.iterdir())) == 1


def test_report_outcomes_render_their_banners():
    matched = report.build_report_html(_data(outcome="matched"))
    assert 'class="banner matched"' in matched
    mismatched = report.build_report_html(
        _data(outcome="mismatched", answers=[ReportAnswer("price", "$79.99", "$89.99")])
    )
    assert 'class="banner mismatched"' in mismatched
    assert "$89.99" in mismatched
    errored = report.build_report_html(
        _data(outcome="error", error="HeadersTimeoutError: Headers Timeout Error")
    )
    assert 'class="banner error"' in errored
    assert "HeadersTimeoutError" in errored


def test_report_marks_an_incomplete_extract_step():
    # 2026-11-28: the Stagehand demo 2 extract came back with blank
    # fields and Stagehand logged "Extraction incomplete after
    # processing all data". The report must show the step as
    # incomplete, not just print empty values.
    data = _data(
        demo="demo-add-to-cart",
        demo_name="Demo 2: add a product to the cart and report the total",
        outcome="mismatched",
        answers=[
            ReportAnswer("subtotal", "$79.99", ""),
            ReportAnswer("shipping", "$0.00", ""),
            ReportAnswer("total", "$79.99", ""),
        ],
        steps=[
            ReportStep(kind="extract", instruction="the totals on the cart page", seconds=27.5, status="incomplete", note="no values extracted for: subtotal, shipping, total"),
        ],
    )
    text = report.build_report_html(data)
    assert "incomplete" in text
    assert "(not extracted)" in text
    assert 'class="banner mismatched"' in text


def test_report_escapes_model_text():
    text = report.build_report_html(
        _data(answers=[ReportAnswer("price", "$79.99", "<script>alert(1)</script>")])
    )
    assert "<script>" not in text
    assert "&lt;script&gt;" in text


def test_report_is_self_contained():
    text = report.build_report_html(_data())
    assert "<!DOCTYPE html>" in text
    assert "<style>" in text
    assert "http://" not in text
    assert "https://" not in text
    assert "cdn" not in text.lower()
    assert "<script" not in text


def test_demos_write_a_report():
    for name in ("demo_find_price.py", "demo_add_to_cart.py"):
        text = (ROOT / "browser-use" / name).read_text(encoding="utf-8")
        assert "from report import" in text, name
        assert "write_report(" in text, name
        assert 'print(f"report: {path}")' in text, name
        assert "could not write run report" in text, name
