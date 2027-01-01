"""Add new entries from the TDS Wiki Update Log to UPDATES.md."""
import html
import json
import re
import urllib.request
from pathlib import Path

API = "https://tds.wiki/api.php?action=parse&page=Update_Log&prop=text&format=json&formatversion=2"
OUTPUT = Path("UPDATES.md")
HEADER = (
    "# TDS update log\n\n"
    "Source: [TDS Wiki](https://tds.wiki/w/Update_Log) (CC BY-SA 4.0)\n\n"
)
ENTRY = re.compile(
    r"((?:Overhaul |Release |BETA )?v\d+\.\d+\.\d+[a-z]?)\s*•\s*"
    r"(\d{1,2} [A-Z][a-z]+ \d{4})"
)


def fetch_entries():
    request = urllib.request.Request(API, headers={"User-Agent": "tds-update-tracker/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        page = json.load(response)["parse"]["text"]
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return [f"- {version} • {date}" for version, date in ENTRY.findall(text)]


def main():
    entries = fetch_entries()
    if not entries:
        raise SystemExit("No entries found. The page layout may have changed.")

    old = []
    if OUTPUT.exists():
        lines = OUTPUT.read_text(encoding="utf-8").splitlines()
        old = [line for line in lines if line.startswith("- ")]

    seen = set(old)
    new = [entry for entry in dict.fromkeys(entries) if entry not in seen]
    if not new:
        print("No new updates.")
        return

    OUTPUT.write_text(HEADER + "\n".join(new + old) + "\n", encoding="utf-8")
    print(f"Added {len(new)} entries.")


if __name__ == "__main__":
    main()
