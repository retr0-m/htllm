"""Decode HTLLM text into a document tree."""

from .tree import Node
from .spec import VOID_ELEMENTS, RAW_BLOCK_ELEMENTS, INDENT
from .logger import get_logger

log = get_logger(__name__)


def _indent_depth(line):
    n = len(line) - len(line.lstrip(" "))
    return n // len(INDENT)


def _tokenize(text):
    """Split a line body into tokens, keeping quoted regions intact."""
    tokens = []
    cur = []
    i = 0
    in_quote = False
    while i < len(text):
        ch = text[i]
        if in_quote:
            cur.append(ch)
            if ch == "\\" and i + 1 < len(text):
                cur.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == '"':
            in_quote = True
            cur.append(ch)
        elif ch == " ":
            if cur:
                tokens.append("".join(cur))
                cur = []
        else:
            cur.append(ch)
        i += 1
    if cur:
        tokens.append("".join(cur))
    return tokens


def _unquote(token):
    body = token[1:-1] if token.startswith('"') and token.endswith('"') else token
    out = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            nxt = body[i + 1]
            out.append({"n": "\n", '"': '"', "\\": "\\"}.get(nxt, nxt))
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _parse_element(tokens):
    """Build an element node from its head tokens (tag already consumed)."""
    node = Node("element", tokens[0])
    classes = []
    inline_text = None
    for tok in tokens[1:]:
        if tok == "|":
            continue
        if tok.startswith('"'):
            inline_text = _unquote(tok)
        elif tok.startswith(".") and "=" not in tok:
            classes.append(tok[1:])
        elif tok.startswith("#") and "=" not in tok:
            node.attrs.append(("id", tok[1:]))
        elif "=" in tok:
            key, _, value = tok.partition("=")
            node.attrs.append((key, _unquote(value) if value.startswith('"') else value))
        else:
            node.attrs.append((tok, None))
    if classes:
        node.attrs.insert(0, ("class", " ".join(classes)))
    return node, inline_text


def decode(text):
    root = Node("element", "#root")
    stack = [(-1, root)]
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        depth = _indent_depth(line)
        tokens = _tokenize(line.strip())

        while stack and stack[-1][0] >= depth:
            stack.pop()
        parent = stack[-1][1]

        first = tokens[0]
        if first == "!doctype":
            parent.children.append(Node("doctype", text=_unquote(tokens[1])))
            i += 1
            continue
        if first == "!":
            parent.children.append(Node("comment", text=_unquote(tokens[1])))
            i += 1
            continue
        if first.startswith('"'):
            parent.children.append(Node("text", text=_unquote(first)))
            i += 1
            continue

        node, inline_text = _parse_element(tokens)
        parent.children.append(node)

        if node.tag in RAW_BLOCK_ELEMENTS and tokens[-1] == "|":
            block_pad = INDENT * (depth + 1)
            raw_lines = []
            i += 1
            while i < len(lines) and (not lines[i].strip() or _indent_depth(lines[i]) > depth):
                raw_lines.append(lines[i][len(block_pad):])
                i += 1
            node.children.append(Node("text", text="\n".join(raw_lines)))
            continue

        if inline_text is not None:
            node.children.append(Node("text", text=inline_text))

        if node.tag not in VOID_ELEMENTS:
            stack.append((depth, node))
        i += 1
    return root