import re

_NUMBER_RE = re.compile(r"\d[\d,\. ]*\d|\d")
_SKILL_RE = re.compile(r"\b[A-Z][A-Za-z0-9]*[A-Z][A-Za-z0-9+#]*\b|\b[A-Z]{2,6}\b")
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#]*")


def _normalize_number(token: str) -> str:
    return token.replace(",", "").replace(" ", "").rstrip(".").lower()


def _numbers(text: str) -> set[str]:
    return {_normalize_number(m) for m in _NUMBER_RE.findall(text)}


def _skill_supported(token_lc: str, source_tokens: set[str]) -> bool:
    if token_lc in source_tokens:
        return True
    if len(token_lc) >= 3:
        for s in source_tokens:
            if len(s) >= 3 and (token_lc.startswith(s) or s.startswith(token_lc)):
                return True
    return False


def check(tailored_text: str, source_texts: list[str]) -> dict[str, list[str]]:
    source = "\n".join(source_texts)
    src_numbers = _numbers(source)
    src_tokens = {m.lower() for m in _WORD_RE.findall(source)}

    bad_numbers = sorted(
        {m.strip() for m in _NUMBER_RE.findall(tailored_text)
         if _normalize_number(m) not in src_numbers}
    )
    bad_acronyms = sorted(
        {m for m in _SKILL_RE.findall(tailored_text)
         if not _skill_supported(m.lower(), src_tokens)}
    )
    return {"numbers": bad_numbers, "acronyms": bad_acronyms}


def has_warnings(result: dict[str, list[str]]) -> bool:
    return bool(result["numbers"] or result["acronyms"])
