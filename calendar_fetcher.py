from urllib.request import Request, urlopen
from html.parser import HTMLParser
from fetch_rate_limit import reserve_fetch_slot

CALENDAR_URL = (
    "https://testcisia.it/calendario.php"
    "?l=gb&lingua=inglese&tolc=cents"
)

class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = []
        self.cell_text = ""
        self.in_row = False
        self.in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.in_row = True
            self.row = []
        elif tag in ("td", "th") and self.in_row:
            self.in_cell = True
            self.cell_text = ""

    def handle_data(self, data):
        if self.in_cell:
            self.cell_text += data

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.in_cell:
            self.row.append(" ".join(self.cell_text.split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.row:
                self.rows.append(self.row)
            self.in_row = False

def fetch_calendar():
    reserve_fetch_slot()
    request = Request(
        CALENDAR_URL,
        headers={"User-Agent": "CEnT-S-Sentinel/2.0"}
    )

    with urlopen(request, timeout=20) as response:
        if response.status != 200:
            raise RuntimeError(
                f"Calendar returned HTTP {response.status}"
            )
        html = response.read().decode("utf-8", errors="replace")

    parser = CalendarParser()
    parser.feed(html)

    if not parser.rows:
        raise RuntimeError("No calendar table found")

    headers = parser.rows[0]
    entries = []

    for row in parser.rows[1:]:
        if len(row) != len(headers):
            continue

        entry = dict(zip(headers, row))
        entries.append(entry)

    return entries

if __name__ == "__main__":
    print("Direct calendar fetching is disabled.")
    print("Use scheduler.py to control calendar monitoring.")
