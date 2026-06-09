"""Encode a document tree into HTLLM text."""

import re

from .spec import RAW_BLOCK_ELEMENTS, BOOLEAN_ATTRIBUTES, INDENT
from .logger import get_logger

log = get_logger(__name__)

# A class/id token usable in shorthand form (.foo / #foo).
_SIMPLE_TOKEN = re.compile(r"^[A-Za-z0-9_-]+$")

# An attribute value safe to write unquoted: no whitespace, no quote char.
_SAFE_VALUE = re.compile(r'^[^\s"]+$')


def _quote(value):
    """Wrap a string in double quotes with minimal escaping."""
    value = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + value + '"'


def _attr_token(key, value):
    if value is None:
        return key
    if _SAFE_VALUE.match(value):
        return key + "=" + value
    return key + "=" + _quote(value)


def _head_tokens(node):
    """Build the tag, class, id, and attribute tokens for an element line."""
    tokens = [node.tag]
    classes = []
    leftover_attrs = []

    for key, value in node.attrs:
        if key == "class" and value:
            parts = value.split()
            if parts and all(_SIMPLE_TOKEN.match(p) for p in parts):
                classes.extend(parts)
                continue
            leftover_attrs.append((key, value))
        elif key == "id" and value and _SIMPLE_TOKEN.match(value):
            tokens.append("#" + value)
        else:
            leftover_attrs.append((key, value))

    for cls in classes:
        tokens.append("." + cls)

    for key, value in leftover_attrs:
        if value is None or key in BOOLEAN_ATTRIBUTES:
            tokens.append(key if value is None else _attr_token(key, value))
        else:
            tokens.append(_attr_token(key, value))

    return tokens


def encode(root):
    lines = []
    for child in root.children:
        _emit(child, 0, lines)
    return "\n".join(lines)


def _emit(node, depth, lines):
    pad = INDENT * depth

    if node.kind == "text":
        lines.append(pad + _quote(node.text))
        return
    if node.kind == "comment":
        lines.append(pad + "! " + _quote(node.text))
        return
    if node.kind == "doctype":
        lines.append(pad + "!doctype " + _quote(node.text))
        return

    tokens = _head_tokens(node)

    if node.tag in RAW_BLOCK_ELEMENTS:
        raw = "".join(c.text for c in node.children if c.kind == "text")
        lines.append(pad + " ".join(tokens) + " |")
        block_pad = INDENT * (depth + 1)
        for raw_line in raw.split("\n"):
            lines.append(block_pad + raw_line)
        return

    # Single text child collapses onto the element line.
    if len(node.children) == 1 and node.children[0].kind == "text":
        lines.append(pad + " ".join(tokens) + " " + _quote(node.children[0].text))
        return

    lines.append(pad + " ".join(tokens))
    for child in node.children:
        _emit(child, depth + 1, lines)