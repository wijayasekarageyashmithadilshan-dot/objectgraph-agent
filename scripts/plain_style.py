"""Plain-style rewrite for body paragraphs (supervisor's checklist item 13).

Splits semicolon-joined independent clauses into sentences, turns explanatory colons into sentence breaks,
replaces long dashes with commas, and leaves lists, parentheses, brackets, inline markup ({i:...}) and run-in
paragraph heads untouched. Applied only to body paragraphs at build time; tables, references and front matter are
not changed.
"""
import re

_MARK = re.compile(r"\{(?:i|b|bi|sup|sub|cite|N):")


def _depth_map(s):
    """1 where the character sits inside (), [] or {} markup, else 0."""
    d, out = 0, []
    for ch in s:
        if ch in "([{":
            d += 1
        out.append(d > 0)
        if ch in ")]}" and d > 0:
            d -= 1
    return out


def _cap(m):
    return m.group(1) + m.group(2).upper()


def _split_sentences(text):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z{])", text)


def plain(text: str) -> str:
    text = text.replace(" — ", ", ").replace("—", ", ")
    out = []
    for sent in _split_sentences(text):
        inside = _depth_map(sent)
        semis = [i for i, ch in enumerate(sent) if ch == ";" and not inside[i]]
        is_list = bool(re.search(r";\s+(and|or)\s", sent)) or len(semis) >= 3
        chars = list(sent)
        if semis and not is_list:
            for i in semis:
                left = sent[:i].split(); right = sent[i + 1:].split()
                if len(left) >= 4 and len(right) >= 4 and re.match(r"[A-Za-zλ]", sent[i + 1:].lstrip()):
                    chars[i] = "."
        elif semis and is_list:
            for i in semis:
                chars[i] = ","
        sent = "".join(chars)
        # explanatory colon -> full stop (not markup, not inside brackets, not a run-in head)
        inside = _depth_map(sent)
        chars = list(sent)
        for m in re.finditer(r":\s+(?=[a-z])", sent):
            i = m.start()
            if inside[i] or _MARK.search(sent[max(0, i - 4):i + 1]):
                continue
            nxt = sent[i + 1:].split()
            starters = {"the", "one", "it", "its", "this", "these", "they", "every", "each", "all",
                        "both", "neither", "no", "none", "teams", "random", "large", "repeated", "agents"}
            if len(sent[:i].split()) >= 5 and len(nxt) >= 4 and nxt[0].lower() in starters:
                chars[i] = "."
        sent = "".join(chars)
        sent = re.sub(r"([.]\s+)([a-z])", _cap, sent)
        out.append(sent)
    return " ".join(out)
