"""HTML facts the converter relies on. Subset of the full html_spec.py."""


# Indentation unit for one nesting level. One space keeps the structural
# overhead minimal while staying unambiguous (depth = count of leading spaces).
INDENT = " "


# Elements that never have a closing tag or children.
VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "source", "track", "wbr",
}


# Elements whose content is raw and must not be re-parsed as HTML.
# These use the indented block form in HTLLM.
RAW_BLOCK_ELEMENTS = {"script", "style"}


# Elements where internal whitespace is significant.
PRE_ELEMENTS = {"pre", "textarea"}


# Attributes that are true by presence alone (rendered without a value).
BOOLEAN_ATTRIBUTES = {
    "allowfullscreen", "async", "autofocus", "autoplay", "checked",
    "controls", "default", "defer", "disabled", "formnovalidate",
    "hidden", "inert", "ismap", "itemscope", "loop", "multiple",
    "muted", "nomodule", "novalidate", "open", "playsinline", "readonly",
    "required", "reversed", "selected",
}