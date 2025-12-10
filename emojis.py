import requests
from typing import List, Tuple

_UNICODE_BASE = "https://www.unicode.org/Public/emoji"

def _get_file_url(version: str) -> str:
    return f"{_UNICODE_BASE}/{version}/emoji-test.txt"

def _codepoints_to_emoji(codepoints: str) -> str:
    chars = []
    for cp in codepoints.split():
        chars.append(chr(int(cp, 16)))
    return "".join(chars)

def _parse_emoji_test(text: str) -> List[Tuple[str, str]]:
    results = []

    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        if "#" not in line:
            continue

        left, comment = line.split("#", 1)

        left = left.split(";")[0].strip()

        if ".." in left:
            continue

        emoji_char = _codepoints_to_emoji(left)

        parts = comment.split(" ", 1)
        if len(parts) < 2:
            continue

        description = parts[1].strip()

        results.append((emoji_char, description))

    return results

def get_all_emojis(version: str = "15.1") -> List[Tuple[str, str]]:
    url = _get_file_url(version)
    res = requests.get(url)
    res.raise_for_status()
    return _parse_emoji_test(res.text)