"""Turn a TDS Wiki version page into Markdown release notes (notes.txt)."""
import json
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

WIKI = "https://tds.wiki"
VOID = {"img", "br", "hr", "meta", "link", "input", "source", "wbr", "area", "col"}
SKIP_TAGS = {"script", "style"}
SKIP_CLASSES = {"toc", "mw-editsection", "navbox", "noprint", "reference"}


class Markdown(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out = []
        self.skip = []  # open tags inside a skipped block
        self.lists = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if self.skip or tag in SKIP_TAGS or classes & SKIP_CLASSES or attrs.get("id") == "toc":
            if tag not in VOID:
                self.skip.append(tag)
            return
        if tag in ("h1", "h2", "h3", "h4"):
            self.out.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag in ("ul", "ol"):
            self.lists += 1
        elif tag == "li":
            self.out.append("\n" + "  " * max(self.lists - 1, 0) + "- ")
        elif tag in ("p", "div", "tr", "br", "table"):
            self.out.append("\n\n" if tag != "br" else "  \n")
        elif tag in ("td", "th"):
            self.out.append(" ")
        elif tag == "img":
            width = attrs.get("width") or "999"
            src = attrs.get("src")
            if src and width.isdigit() and int(width) >= 100:
                self.out.append(f"\n\n![image]({urllib.parse.urljoin(WIKI, src)})\n\n")

    def handle_endtag(self, tag):
        if self.skip:
            if tag in self.skip:
                while self.skip.pop() != tag:
                    pass
            return
        if tag in ("ul", "ol"):
            self.lists -= 1
            self.out.append("\n")
        elif tag in ("h1", "h2", "h3", "h4", "p"):
            self.out.append("\n\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(re.sub(r"\s+", " ", data))


def convert(page_html):
    parser = Markdown()
    parser.feed(page_html)
    text = "".join(parser.out)
    text = re.sub(r"(?m)^[ \t]+(?![ \t]*- )", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def main(version):
    match = re.search(r"v(\d+\.\d+)\.", version)
    if not match:
        raise SystemExit(f"No version page for {version}")
    title = f"V{match.group(1)}.0"
    url = (f"{WIKI}/api.php?action=parse&page={title}&prop=text"
           "&format=json&formatversion=2&redirects=1")
    request = urllib.request.Request(url, headers={"User-Agent": "tds-update-tracker/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        notes = convert(json.load(response)["parse"]["text"])
    footer = f"\n\n---\nSource: [TDS Wiki]({WIKI}/w/{title}) (CC BY-SA 4.0)\n"
    with open("notes.txt", "w", encoding="utf-8") as file:
        file.write(notes[:120000] + footer)


if __name__ == "__main__":
    main(sys.argv[1])
