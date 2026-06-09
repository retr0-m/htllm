"""HTLLM: a compact, lossless-ish text form of HTML for LLMs.

Public API:
    html_to_htllm(html) -> str
    htllm_to_html(text) -> str
"""

from .tree import parse_html, to_html
from .encode import encode
from .decode import decode
from .gpt2bpe import count_tokens

__all__ = ["html_to_htllm", "htllm_to_html", "count_tokens"]


def html_to_htllm(html):
    return encode(parse_html(html))


def htllm_to_html(text):
    return to_html(decode(text))

