"""Round-trip test plus char and token size comparison.

Fidelity is checked at the tree level (tags, attributes, text), not by
byte equality, since whitespace and attribute order are not preserved.

Token counting prefers tiktoken (run locally for exact numbers). If tiktoken
cannot load, it falls back to a bundled GPT-2 BPE proxy. Both are BPE
tokenizers and give directionally the same answer.

PLACE THIS FILE IN PARENT DIR OF HTLLM/ folder
"""

import os

from htllm import html_to_htllm, htllm_to_html
from htllm.tree import parse_html


def _make_token_counter():
    try:
        import tiktoken
        enc = tiktoken.get_encoding("o200k_base")
        return lambda s: len(enc.encode(s)), "tiktoken o200k_base"
    except Exception:
        pass
    try:
        from htllm.gpt2bpe import count_tokens
        count_tokens("warmup")
        print("gpt2 bpe proxy ready")
        return count_tokens, "gpt2 bpe proxy"
    except Exception as exc:
        return None, "unavailable ({0})".format(exc)


count_tokens, TOKENIZER = _make_token_counter()


def canon(node):
    if node.kind in ("text", "comment", "doctype"):
        return (node.kind, node.text)
    attrs = tuple(sorted((k, v) for k, v in node.attrs))
    return (node.tag, attrs, tuple(canon(c) for c in node.children))


SAMPLES = {
    "url with query string": '<a href="https://site.com/search?q=hi&lang=en">Go</a>',
    "base64 data uri": '<img src="data:image/png;base64,iVBORw0KGgoAAA==" alt="x">',
    "tailwind classes": '<div class="sm:flex text-sm/6 [mask:url()]">hi</div>',
    "inline js with braces": '<script>const x = { a: { b: 1 } }; if (a < b && c > d) f();</script>',
    "template syntax": '<p data-meta="{&quot;id&quot;:5}">{{ user.name }}</p>',
    "boolean attrs": '<input type="checkbox" checked disabled>',
    "nested mixed": '<p>Hello <b>bold</b> and <i>italic</i> world</p>',
    "void and comment": '<br><!-- a note --><hr>',
    "style block": '<style>.a { color: #fff; content: ">"; }</style>',
    "quotes in text": '<span title="he said \\"hi\\"">say "ok"</span>',
    "pre whitespace": '<pre>line 1\n  line 2\n    line 3</pre>',
    "full doc": (
        '<!DOCTYPE html><html lang="en"><head><title>T</title></head>'
        '<body><div id="main" class="wrap big"><a href="/x?a=1&b=2">link</a>'
        '</div></body></html>'
    ),
    "deep nesting": (
        '<div class="a"><div class="b"><section><article><div><div>'
        '<p class="lead">Deeply nested content here</p>'
        '</div></div></article></section></div></div>'
    ),
    "test file 1": open("./test_files/1.html").read(),
    "test file 2": open("./test_files/2.html").read(),
    "test file 3": open("./test_files/3.html").read(),
}

# Optional: drop a real page at this path to include it in the run.
EXTRA_FILE = "sample.html"
if os.path.exists(EXTRA_FILE):
    with open(EXTRA_FILE, encoding="utf-8") as fh:
        SAMPLES["full file"] = fh.read()


def main():
    print("tokenizer: {0}\n".format(TOKENIZER))
    use_tok = count_tokens is not None
    header = "{:<24}{:>7}{:>7}{:>7}".format("case", "h_ch", "t_ch", "ch%")
    if use_tok:
        header += "{:>7}{:>7}{:>7}".format("h_tok", "t_tok", "tok%")
    header += "  rt"
    print(header)
    print("-" * len(header))

    tot = {"hc": 0, "tc": 0, "ht": 0, "tt": 0, "ok": 0}
    for name, html in SAMPLES.items():
        htllm = html_to_htllm(html)
        back = htllm_to_html(htllm)
        ok = canon(parse_html(html)) == canon(parse_html(back))
        tot["ok"] += ok
        tot["hc"] += len(html)
        tot["tc"] += len(htllm)
        row = "{:<24}{:>7}{:>7}{:>6.0%}".format(
            name, len(html), len(htllm), 1 - len(htllm) / len(html))
        if use_tok:
            ht, tt = count_tokens(html), count_tokens(htllm)
            tot["ht"] += ht
            tot["tt"] += tt
            row += "{:>7}{:>7}{:>6.0%}".format(ht, tt, 1 - tt / ht if ht else 0)
        row += "  " + ("ok" if ok else "FAIL")
        print(row)

    print("-" * len(header))
    summary = "{}/{} round-trips ok\nchars  html={} htllm={} saved={:.0%}".format(
        tot["ok"], len(SAMPLES), tot["hc"], tot["tc"], 1 - tot["tc"] / tot["hc"])
    if use_tok:
        summary += "\ntokens html={} htllm={} saved={:.0%}".format(
            tot["ht"], tot["tt"], 1 - tot["tt"] / tot["ht"])
    print(summary)


if __name__ == "__main__":
    main()