"""Document tree, HTML parsing, and HTML serialization."""

from html.parser import HTMLParser

from .spec import VOID_ELEMENTS, PRE_ELEMENTS, RAW_BLOCK_ELEMENTS
from .logger import get_logger

log = get_logger(__name__)


class Node:
    """A single node in the document tree.

    kind is one of: element, text, comment, doctype.
    For element: tag is the name, attrs is a list of (key, value) pairs
    where value is None for boolean attributes.
    For text/comment/doctype: text holds the string.
    """

    def __init__(self, kind, tag=None, attrs=None, text=None):
        self.kind = kind
        self.tag = tag
        self.attrs = attrs or []
        self.text = text
        self.children = []


class _Builder(HTMLParser):
    """Builds a Node tree from an HTML string."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("element", "#root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node("element", tag, list(attrs))
        self.stack[-1].children.append(node)
        if tag not in VOID_ELEMENTS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node("element", tag, list(attrs))
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        # Pop back to the matching open tag, tolerating bad nesting.
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(Node("text", text=data))

    def handle_comment(self, data):
        self.stack[-1].children.append(Node("comment", text=data))

    def handle_decl(self, decl):
        self.stack[-1].children.append(Node("doctype", text=decl))


def parse_html(html):
    """Parse HTML into a normalized tree rooted at a #root node."""
    builder = _Builder()
    builder.feed(html)
    builder.close()
    _normalize(builder.root)
    return builder.root


def _normalize(node):
    """Merge adjacent text and drop whitespace-only text between elements."""
    keep_ws = node.tag in PRE_ELEMENTS
    merged = []
    for child in node.children:
        if child.kind == "text" and merged and merged[-1].kind == "text":
            merged[-1].text += child.text
        else:
            merged.append(child)
    cleaned = []
    for child in merged:
        if child.kind == "text" and not keep_ws and not child.text.strip():
            continue
        cleaned.append(child)
        if child.kind == "element":
            _normalize(child)
    node.children = cleaned


# HTML serialization

_TEXT_ESCAPES = (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"))
_ATTR_ESCAPES = (("&", "&amp;"), ('"', "&quot;"))


def _escape(value, table):
    for raw, rep in table:
        value = value.replace(raw, rep)
    return value


def to_html(node):
    out = []
    _serialize(node, out)
    return "".join(out)


def _serialize(node, out):
    if node.kind == "text":
        out.append(_escape(node.text, _TEXT_ESCAPES))
        return
    if node.kind == "comment":
        out.append("<!--" + node.text + "-->")
        return
    if node.kind == "doctype":
        out.append("<!" + node.text + ">")
        return
    if node.tag == "#root":
        for child in node.children:
            _serialize(child, out)
        return
    out.append("<" + node.tag)
    for key, value in node.attrs:
        if value is None:
            out.append(" " + key)
        else:
            out.append(' {0}="{1}"'.format(key, _escape(value, _ATTR_ESCAPES)))
    out.append(">")
    if node.tag in VOID_ELEMENTS:
        return
    if node.tag in RAW_BLOCK_ELEMENTS:
        for child in node.children:
            if child.kind == "text":
                out.append(child.text)
        out.append("</" + node.tag + ">")
        return
    for child in node.children:
        _serialize(child, out)
    out.append("</" + node.tag + ">")