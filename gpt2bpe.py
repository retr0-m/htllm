
"""Pure-Python GPT-2 byte-level BPE tokenizer.

Used as a fallback token counter when tiktoken is unavailable (for example
in a sandbox that cannot download tiktoken's vocab). On first use it caches
the GPT-2 vocab files next to this module.

Requires the third-party 'regex' module for correct pretokenization.
"""

import json
import os
import urllib.request

import regex as re

PAT = re.compile(
    r"""'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
)

_BASE = "https://raw.githubusercontent.com/latitudegames/GPT-3-Encoder/master/"
_DIR = os.path.join(os.path.dirname(__file__), ".gpt2_cache")


def _cached(name):
    os.makedirs(_DIR, exist_ok=True)
    path = os.path.join(_DIR, name)
    if not os.path.exists(path):
        urllib.request.urlretrieve(_BASE + name, path)
    return path


def _bytes_to_unicode():
    bs = (list(range(ord("!"), ord("~") + 1))
          + list(range(ord("\xa1"), ord("\xac") + 1))
          + list(range(ord("\xae"), ord("\xff") + 1)))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {b: chr(c) for b, c in zip(bs, cs)}


class Encoder:
    def __init__(self):
        json.load(open(_cached("encoder.json")))  # touch to ensure download
        self.byte_encoder = _bytes_to_unicode()
        merges = open(_cached("vocab.bpe"), encoding="utf-8").read().split("\n")[1:-1]
        self.ranks = {tuple(m.split()): i for i, m in enumerate(merges)}
        self.cache = {}

    def _bpe(self, token):
        if token in self.cache:
            return self.cache[token]
        word = tuple(token)
        pairs = {(word[i], word[i + 1]) for i in range(len(word) - 1)}
        while pairs:
            bigram = min(pairs, key=lambda p: self.ranks.get(p, 1e10))
            if bigram not in self.ranks:
                break
            first, second = bigram
            new = []
            i = 0
            while i < len(word):
                if i < len(word) - 1 and word[i] == first and word[i + 1] == second:
                    new.append(first + second)
                    i += 2
                else:
                    new.append(word[i])
                    i += 1
            word = tuple(new)
            if len(word) == 1:
                break
            pairs = {(word[i], word[i + 1]) for i in range(len(word) - 1)}
        self.cache[token] = word
        return word

    def count(self, text):
        n = 0
        for tok in re.findall(PAT, text):
            piece = "".join(self.byte_encoder[b] for b in tok.encode("utf-8"))
            n += len(self._bpe(piece))
        return n


_enc = None


def count_tokens(text):
    global _enc
    if _enc is None:
        _enc = Encoder()
    return _enc.count(text)