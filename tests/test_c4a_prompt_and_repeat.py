"""C4A-Script: the examples generate_script's prompt teaches compile, and REPEAT with a condition
loops while the condition holds (checked before each round), as the c4a-script reference says.

Compiled scripts run here the way crawl4ai runs js_code: each inside an async function."""

import re

import pytest
from playwright.async_api import async_playwright

from crawl4ai.prompts import GENERATE_SCRIPT_PROMPT
from crawl4ai.script.c4a_compile import C4ACompiler

C4A_EXAMPLES = [
    body for lang, body in re.findall(r"```(\w*)\n(.*?)```", GENERATE_SCRIPT_PROMPT, re.S) if lang != "javascript"
]


@pytest.mark.parametrize("example", C4A_EXAMPLES, ids=lambda body: body.strip().splitlines()[0][:40])
def test_every_c4a_example_in_the_generate_script_prompt_compiles(example):
    result = C4ACompiler.compile(example)

    assert result.success, result.first_error.simple_message


async def run(script: str) -> int:
    result = C4ACompiler.compile(script)
    assert result.success, result.first_error.simple_message
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            for js in result.js_code:
                await page.evaluate(f"(async () => {{ {js} }})()")
            return await page.evaluate("window.rounds")
        finally:
            await browser.close()


COUNT_ROUNDS = "EVAL `window.rounds = 0`\nPROC round\n  EVAL `window.rounds++`\n  WAIT 0.01\nENDPROC\n"


@pytest.mark.asyncio
async def test_repeat_with_a_condition_runs_while_it_holds():
    assert await run(COUNT_ROUNDS + "REPEAT (round, `window.rounds < 5`)") == 5


@pytest.mark.asyncio
async def test_repeat_with_a_condition_that_is_false_at_first_does_not_run():
    assert await run(COUNT_ROUNDS + "REPEAT (round, `window.rounds > 0`)") == 0


@pytest.mark.asyncio
async def test_repeat_with_a_condition_that_never_turns_false_stops_at_the_cap():
    assert await run(COUNT_ROUNDS.replace("WAIT 0.01", "WAIT 0") + "REPEAT (round, `true`)") == 1000


@pytest.mark.asyncio
async def test_repeat_with_a_number_still_counts():
    assert await run(COUNT_ROUNDS + "REPEAT (round, 3)") == 3


@pytest.mark.asyncio
async def test_repeat_with_an_expression_that_is_a_number_counts_it():
    assert await run(COUNT_ROUNDS + "EVAL `window.times = 4`\nREPEAT (round, `window.times`)") == 4
