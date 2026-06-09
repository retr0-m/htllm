# htllm

**Compact, lossless HTML serialization for LLM context windows.**

HTLLM converts HTML into a readable, indentation-based format that strips structural noise (closing tags, redundant quotes, attribute boilerplate) while preserving every byte of content. Tested on real pages: **~29% fewer tokens**, **~18% fewer characters**, full round-trip fidelity.

```
html                              htllm
─────────────────────────────   ──────────────────────────────
<div class="card" id="main">    div .card #main
  <h2>Title</h2>          →      h2 "Title"
  <p>Hello <b>world</b></p>      p
</div>                             "Hello "
                                   b "world"
```

## Why

Every token sent to an LLM costs money and eats context. HTML is verbose by design — closing tags, quoted attribute syntax, and deeply nested structure add tokens that carry no semantic value for the model. HTLLM removes the overhead while keeping the document fully reconstructable.

Measured on a real 24KB production page (GPT-2-family BPE tokenizer):

| metric  | HTML   | HTLLM  | saved |
|---------|--------|--------|-------|
| chars   | 24,910 | 20,304 | 18%   |
| tokens  | 11,868 | 8,466  | 29%   |

Round-trip: ✅ lossless (tree-level fidelity — tag names, attributes, text, comments, doctype).

## Install

```bash
pip install htllm
```

Requires Python 3.9+, stdlib only.

## Usage

```python
from htllm import html_to_htllm, htllm_to_html

htllm = html_to_htllm(html_string)   # compress before sending to LLM
html  = htllm_to_html(htllm_string)  # reconstruct from LLM output
```

## Format

```
tag .class1 .class2 #id key=value flag "inline text"
  child
  child key="value with spaces or ?special=chars"
  script |
    const raw = { js: true };   // raw blocks use indentation, not delimiters
```

Rules:

- **Structure** = 1-space indentation, no closing tags
- **Classes** = `.name` shorthand for simple tokens; `class="..."` for complex ones (Tailwind `sm:flex`, `text-sm/6`)
- **IDs** = `#name` shorthand for simple tokens
- **Attribute values** = unquoted when safe, `"double-quoted"` otherwise
- **One escape rule** everywhere: inside `"..."`, escape `"` as `\"` and `\` as `\\`
- **Raw blocks** (`script`, `style`) = indented literal block after `|`; zero escaping needed
- **Booleans** = bare flag (`disabled`, `checked`), no `=value`
- **Comments** = `! "comment text"`
- **Doctype** = `!doctype "html"`

## Benchmarks

Run the included test to measure chars and tokens on your own content:

```bash
cp yourpage.html sample.html
python3 test_roundtrip.py
```

Token counting uses `tiktoken` if installed (`pip install tiktoken`), otherwise falls back to a bundled GPT-2 BPE proxy. For exact numbers matching Claude's tokenizer, install tiktoken locally.

## Use cases

- **RAG pipelines** — feed scraped pages into the context window at 70% of the token cost
- **Agentic browsing** — pass page state to an agent with less context pressure
- **LLM output** — have a model emit HTLLM instead of HTML (experimental; models haven't been fine-tuned on this format yet)

## Limitations

- Whitespace normalization: insignificant whitespace between elements is dropped (standard HTML behavior, but not byte-identical)
- Inline mixed content (`<p>text <b>bold</b> more text</p>`) is slightly larger in HTLLM than in HTML due to text nodes becoming separate lines
- Not designed for `<svg>` internals or MathML — those are passed through as raw text
- LLM generation fidelity is untested; evaluate before using as an output format

## Project layout

```
htllm/
  __init__.py    public API: html_to_htllm, htllm_to_html
  tree.py        HTML parser -> node tree, and tree -> HTML serializer
  encode.py      node tree -> HTLLM text
  decode.py      HTLLM text -> node tree
  spec.py        HTML facts (void elements, raw blocks, boolean attrs)
  logger.py      shared logger
test_roundtrip.py  round-trip + size benchmark
gpt2bpe.py         offline token counting fallback
```


## Examples

chars  html=100119 htllm=75354 saved=25%
tokens html=56645 htllm=37477 saved=34%

Here saved 34% in tokens by compressing the following files:
case                       h_ch   t_ch    ch%  h_tok  t_tok   tok%  rt
----------------------------------------------------------------------
url with query string        53     48    9%     24     21   12%  ok
base64 data uri              58     52   10%     28     25   11%  ok
tailwind classes             52     47   10%     23     20   13%  ok
inline js with braces        68     61   10%     30     27   10%  ok
template syntax              53     42   21%     28     18   36%  ok
boolean attrs                40     36   10%     10      7   30%  ok
nested mixed                 48     52   -8%     24     24    0%  ok
void and comment             23     18   22%     10      9   10%  ok
style block                  48     42   12%     19     17   11%  ok
quotes in text               44     42    5%     17     16    6%  ok
pre whitespace               37     34    8%     18     17    6%  ok
full doc                    147    111   24%     58     53    9%  ok
deep nesting                148     95   36%     44     41    7%  ok
test file 1               24910  20304   18%  11868   8466   29%  ok
test file 2               67717  48985   28%  40762  25965   36%  ok
test file 3                6673   5385   19%   3682   2751   25%  ok
----------------------------------------------------------------------

## License

MIT