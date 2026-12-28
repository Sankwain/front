"""Extract complete entries from the offline Python 3.14.6 HTML manual."""
import json
import re
import sys
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = Path(sys.base_prefix)
URL = "https://docs.python.org/3.14/library/pathlib.html#"
TITLE = "pathlib — Object-oriented filesystem paths"


def plain(html):
    html = re.sub(r'<a class="headerlink".*?</a>', '', html, flags=re.S)
    html = re.sub(r'</(?:dt|p|pre|li|div|h[1-6])>', '\n', html)
    text = unescape(re.sub(r'<[^>]+>', '', html))
    return re.sub(r'\n{3,}', '\n\n', text).strip()


def main():
    manual = (PYTHON / "Doc/html/library/pathlib.html").read_text(encoding="utf-8")
    if "Python 3.14.6 documentation" not in manual:
        raise ValueError("Expected the Python 3.14.6 offline manual")
    entries = []
    for match in re.finditer(r'<dt [^>]*id="(pathlib\.(?:PurePath|Path)\.\w+)">', manual):
        anchor = match[1]
        depth = 1
        for tag in re.finditer(r'</?dl\b[^>]*>', manual[match.start():]):
            depth += -1 if tag[0].startswith("</") else 1
            if not depth:
                block = manual[match.start():match.start() + tag.start()]
                break
        else:
            raise ValueError(anchor)
        text = plain(block)
        if len(text.encode()) > 1500:
            continue
        entries.append(dict(id=f"F{len(entries)+1:02}", text=text,
                            source=f"{TITLE} · {anchor} · {URL}{anchor}"))
    assert 50 <= len(entries) <= 100
    (ROOT / "corpus.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2)
                                      + "\n", encoding="utf-8")
    license_text = (PYTHON / "LICENSE.txt").read_text(encoding="utf-8")
    terms = license_text.split("B. TERMS AND CONDITIONS")[1].split("BEOPEN.COM LICENSE")[0]
    notice = ("Excerpts from the Python 3.14.6 documentation, pathlib.\n"
              "Copyright (c) 2001 Python Software Foundation; All Rights Reserved\n"
              "Selected entries, stripped HTML and navigation, added IDs and source URLs.\n")
    (ROOT / "NOTICE.txt").write_text(notice + "\nB. TERMS AND CONDITIONS" + terms.rstrip()
                                    + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
