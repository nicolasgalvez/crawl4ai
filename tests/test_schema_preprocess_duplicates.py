"""preprocess_html_for_schema drops repeated elements, but never an element nested in an
identical wrapper (same tag, class and text): that is the element itself, not a copy.

React's `display: contents` wrappers produce that shape; LinkedIn's job search wraps each job
card in two `div.ay9ay3.ay9l5p`, and every card was deleted before the LLM saw the page.
"""

from crawl4ai.utils import preprocess_html_for_schema


def cards(count: int) -> str:
    return "".join(
        f'<div class="wrap"><div class="pad"><div class="wrap">'
        f'<div class="card"><p class="title">Job {n}</p></div>'
        f"</div></div></div>"
        for n in range(count)
    )


def test_an_element_nested_in_an_identical_wrapper_is_kept():
    html = f"<html><body><main>{cards(3)}</main></body></html>"

    cleaned = preprocess_html_for_schema(html)

    assert all(f"Job {n}" in cleaned for n in range(3))


def test_attributes_a_selector_can_use_are_kept():
    card = (
        '<div role="button" aria-label="Job 1" componentkey="job-card-component-ref-1">'
        '<a href="/jobs/view/1/" title="Job 1">Job 1</a></div>'
    )

    cleaned = preprocess_html_for_schema(f"<html><body>{card}</body></html>")

    for kept in ('role="button"', 'aria-label="Job 1"', 'componentkey="job-card-component-ref-1"',
                 'href="/jobs/view/1/"', 'title="Job 1"'):
        assert kept in cleaned


def test_inline_styles_and_event_handlers_are_dropped():
    html = '<html><body><div class="x" style="color:red" onclick="go()">Text</div></body></html>'

    cleaned = preprocess_html_for_schema(html)

    assert "style=" not in cleaned and "onclick=" not in cleaned
    assert 'class="x"' in cleaned


def test_repeated_siblings_are_still_reduced_to_one():
    same = '<li class="item">Same</li>'
    html = f"<html><body><ul>{same * 5}</ul></body></html>"

    cleaned = preprocess_html_for_schema(html)

    assert cleaned.count(">Same<") == 1
