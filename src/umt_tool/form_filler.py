"""Playwright automation for filling and (only when approved) submitting the Microsoft Form."""

from __future__ import annotations

import re
import threading
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

from .config import SCREENSHOTS_DIR, VN_TZ, ensure_data_dirs
from .schema import FORM_FIELDS, MS_FORM_URL, AdmissionRecord, FormFieldSpec
from .validator import validate_record


@dataclass
class FormFillResult:
    """Outcome of a preview or approved submit Playwright run."""

    success: bool
    mode: Literal["preview", "submitted"]
    screenshot_path: str = ""
    confirmation_text: str = ""
    filled_fields: dict[str, str] = field(default_factory=dict)
    browser_used: str = ""
    error: str = ""


def _norm_title(text: str) -> str:
    cleaned = unicodedata.normalize("NFC", text or "")
    return re.sub(r"\s+", " ", cleaned).strip().upper()


def _find_question_locator(page, spec: FormFieldSpec):
    """Find the [data-automation-id="questionItem"] block matching a FormFieldSpec."""
    items = page.locator('[data-automation-id="questionItem"]')
    count = items.count()

    # Keyword anchor extracted from ms_title without leading "N."
    title_core = re.sub(r"^\d+\s*\.\s*", "", _norm_title(spec.ms_title))
    expected_prefix_re = re.compile(rf"^{spec.number}\s*\.")

    for idx in range(count):
        item = items.nth(idx)
        title_loc = item.locator('[data-automation-id="questionTitle"]').first
        if title_loc.count() == 0:
            continue
        raw_title = _norm_title(title_loc.inner_text())
        if expected_prefix_re.search(raw_title) and title_core in raw_title:
            return item

    # Secondary fallback by question number only
    for idx in range(count):
        item = items.nth(idx)
        title_loc = item.locator('[data-automation-id="questionTitle"]').first
        if title_loc.count() == 0:
            continue
        raw_title = _norm_title(title_loc.inner_text())
        if expected_prefix_re.search(raw_title):
            return item

    # Final fallback by index if total matches 15
    if count >= spec.number:
        return items.nth(spec.number - 1)

    raise RuntimeError(f"Không tìm thấy câu hỏi #{spec.number} ({spec.ms_title}) trên Microsoft Form.")


def _launch_browser(playwright, *, headless: bool, preferred_channel: str = "auto"):
    """Launch Chromium or fallback cleanly to installed Windows Edge/Chrome."""
    launch_args = ["--start-maximized"] if not headless else []
    attempts: list[tuple[str, dict]] = []
    if preferred_channel == "chromium":
        attempts = [("chromium", {"headless": headless, "args": launch_args})]
    elif preferred_channel in ("msedge", "chrome"):
        attempts = [
            (preferred_channel, {"channel": preferred_channel, "headless": headless, "args": launch_args}),
            ("chromium", {"headless": headless, "args": launch_args}),
        ]
    else:
        attempts = [
            ("chromium", {"headless": headless, "args": launch_args}),
            ("msedge", {"channel": "msedge", "headless": headless, "args": launch_args}),
            ("chrome", {"channel": "chrome", "headless": headless, "args": launch_args}),
        ]

    last_exc: Exception | None = None
    for label, kwargs in attempts:
        try:
            browser = playwright.chromium.launch(**kwargs)
            return browser, label
        except Exception as exc:
            last_exc = exc
            continue
    raise RuntimeError(f"Không thể khởi chạy trình duyệt Playwright: {last_exc}")


def _fill_text_question(question_loc, value: str) -> None:
    input_loc = question_loc.locator('[data-automation-id="textInput"]').first
    input_loc.scroll_into_view_if_needed()
    input_loc.click()
    input_loc.fill(value)
    actual = input_loc.input_value()
    if actual != value:
        raise RuntimeError(
            f"Giá trị sau khi điền không khớp ('{actual}' != '{value}')."
        )


def _fill_radio_question(question_loc, spec: FormFieldSpec, value: str) -> None:
    # Strategy 1: ARIA radio role with exact name
    radio = question_loc.get_by_role("radio", name=value, exact=True)
    if radio.count() > 0:
        target = radio.first
        target.scroll_into_view_if_needed()
        target.click()
        if target.is_checked():
            return

    # Strategy 2: choiceItem matching exact normalized label text
    choices = question_loc.locator('[data-automation-id="choiceItem"]')
    target_norm = unicodedata.normalize("NFC", value).strip()
    for idx in range(choices.count()):
        choice = choices.nth(idx)
        text = unicodedata.normalize("NFC", choice.inner_text()).strip()
        if text == target_norm:
            choice.scroll_into_view_if_needed()
            choice.click()
            radio_input = choice.locator('input[type="radio"]').first
            if radio_input.count() == 0 or radio_input.is_checked():
                return

    # Strategy 3: radio group name + value attribute
    if spec.radio_group_name:
        by_name = question_loc.locator(
            f'input[type="radio"][name="{spec.radio_group_name}"][value="{value}"]'
        )
        if by_name.count() > 0:
            by_name.first.scroll_into_view_if_needed()
            by_name.first.click(force=True)
            if by_name.first.is_checked():
                return

    raise RuntimeError(
        f"Không thể chọn đáp án '{value}' cho câu hỏi '{spec.display_label}'."
    )


def _populate_all_fields(page, record: AdmissionRecord) -> dict[str, str]:
    """Fill all 15 questions on the loaded Microsoft Form and verify values."""
    data = record.model_dump()
    filled: dict[str, str] = {}
    for spec in FORM_FIELDS:
        val = str(data.get(spec.key, "")).strip()
        if not val:
            continue
        q_loc = _find_question_locator(page, spec)
        if spec.field_type == "text":
            _fill_text_question(q_loc, val)
        else:
            _fill_radio_question(q_loc, spec, val)
        filled[spec.key] = val
    return filled


def fill_microsoft_form(
    record: AdmissionRecord,
    *,
    submit: bool = False,
    approved_by_user: bool = False,
    headless: bool = False,
    browser_channel: str = "auto",
    item_id: str = "manual",
    keep_open_for_preview: bool = False,
    on_preview_ready: threading.Event | None = None,
    preview_holder: dict | None = None,
    preview_timeout_seconds: int = 600,
) -> FormFillResult:
    """
    Fill the live UMT Microsoft Form using Playwright.

    SAFETY GATE:
    - `submit=True` ALWAYS requires `approved_by_user=True` AND valid required fields.
    - When `submit=False`, the form is populated and verified WITHOUT clicking Submit.
    """
    if submit and not approved_by_user:
        raise PermissionError(
            "CHẶN AN TOÀN: Không được phép bấm Submit khi chưa có xác nhận tường minh từ người dùng (approved_by_user=True)."
        )

    report = validate_record(record)
    if submit and not report.is_valid_to_submit:
        err_msgs = "; ".join(i.message for i in report.issues if i.level == "error")
        raise ValueError(f"Dữ liệu chưa hợp lệ để gửi form: {err_msgs}")

    ensure_data_dirs()
    ts = datetime.now(VN_TZ).strftime("%Y%m%d_%H%M%S")
    prefix = "submit" if submit else "preview"
    screenshot_file = SCREENSHOTS_DIR / f"{prefix}_{item_id}_{ts}.png"

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser, browser_used = _launch_browser(
            p,
            headless=headless,
            preferred_channel=browser_channel,
        )
        context = browser.new_context(no_viewport=True) if not headless else browser.new_context(viewport={"width": 1280, "height": 900})
        page = context.new_page()
        if not headless:
            try:
                page.bring_to_front()
            except Exception:
                pass
        try:
            page.goto(MS_FORM_URL, wait_until="domcontentloaded", timeout=45000)
            page.locator('[data-automation-id="questionItem"]').first.wait_for(
                state="visible",
                timeout=30000,
            )

            filled = _populate_all_fields(page, record)

            if not submit:
                page.evaluate("window.scrollTo(0, 0)")
                page.screenshot(path=str(screenshot_file), full_page=True)
                result = FormFillResult(
                    success=True,
                    mode="preview",
                    screenshot_path=str(screenshot_file),
                    filled_fields=filled,
                    browser_used=browser_used,
                )
                if preview_holder is not None:
                    preview_holder["result"] = result
                if on_preview_ready is not None:
                    on_preview_ready.set()

                if keep_open_for_preview and not headless:
                    # Wait until user closes the browser window or timeout expires
                    deadline = time.monotonic() + preview_timeout_seconds
                    while (
                        time.monotonic() < deadline
                        and browser.is_connected()
                        and not page.is_closed()
                    ):
                        try:
                            page.wait_for_timeout(400)
                        except Exception:
                            break
                return result

            # Approved Submit Path
            submit_btn = page.locator('button[data-automation-id="submitButton"]').first
            submit_btn.scroll_into_view_if_needed()
            submit_btn.click()

            thank_you = page.locator('[data-automation-id="thankYouMessage"]').first
            confirm_text_loc = page.get_by_text(
                re.compile(
                    r"(Your response was submitted|Câu trả lời của bạn đã được ghi lại|Submit another response|Gửi phản hồi khác)",
                    re.IGNORECASE,
                )
            ).first

            confirmation_text = ""
            try:
                thank_you.wait_for(state="visible", timeout=20000)
                confirmation_text = thank_you.inner_text().strip()
            except Exception:
                confirm_text_loc.wait_for(state="visible", timeout=15000)
                confirmation_text = confirm_text_loc.inner_text().strip()

            page.screenshot(path=str(screenshot_file), full_page=True)
            return FormFillResult(
                success=True,
                mode="submitted",
                screenshot_path=str(screenshot_file),
                confirmation_text=confirmation_text or "Submitted successfully",
                filled_fields=filled,
                browser_used=browser_used,
            )
        finally:
            try:
                context.close()
            except Exception:
                pass
            try:
                browser.close()
            except Exception:
                pass
            if on_preview_ready is not None and not on_preview_ready.is_set():
                on_preview_ready.set()
