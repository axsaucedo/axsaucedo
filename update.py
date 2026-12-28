"""Draw the line of figures above the graph, total, best week and best day:  python3 update.py axsaucedo

It reads the public contributions page of GitHub and writes figures/{wide,phone}-{light,dark}.svg. The day
of the run is left out, since it is not over. It needs no token and no package.
"""
import datetime
import pathlib
import re
import sys
import urllib.request

COLORS = {"light": ("#1f2328", "#59636e"), "dark": ("#f0f6fc", "#9198a1")}
SHAPES = {"wide": (846, [0, 230, 460]), "phone": (358, [0, 118, 256])}


def read(user):
    page = urllib.request.urlopen(f"https://github.com/users/{user}/contributions", timeout=60).read().decode()
    dates = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
        dates[re.search(r'id="([^"]+)"', cell)[1]] = re.search(r'data-date="([^"]+)"', cell)[1]
    days = {}
    for cell, count in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(No|[\d,]+) contribution', page):
        days[datetime.date.fromisoformat(dates[cell])] = 0 if count == "No" else int(count.replace(",", ""))
    if len(days) < 365 or len(days) != len(dates):
        sys.exit(f"the page has changed: {len(dates)} days, {len(days)} counts")
    today = datetime.datetime.now(datetime.timezone.utc).date()
    return {day: n for day, n in sorted(days.items()) if day < today}


def date(day):
    return f"{day.day} {day:%b}"


def figures(days):
    weeks = {}  # from Sunday to Saturday, as the columns of the graph
    for day, n in days.items():
        sunday = day - datetime.timedelta((day.weekday() + 1) % 7)
        weeks[sunday] = weeks.get(sunday, 0) + n
    week, best = max(weeks, key=weeks.get), max(days, key=days.get)
    return [(sum(days.values()), f"total, year to {date(max(days))}"),
            (weeks[week], f"best week, from {date(week)}"), (days[best], f"best day, {date(best)}")]


def draw(rows, width, places, strong, soft):
    parts = [f'<text x="{x}" y="22" font-size="22" font-weight="600" fill="{strong}">{n:,}</text>'
             f'<text x="{x}" y="39" font-size="11" fill="{soft}">{words}</text>' for x, (n, words) in zip(places, rows)]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 44" width="{width}" height="44" '
            'font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif">'
            + "".join(parts) + "</svg>\n")


rows = figures(read(sys.argv[1]))
folder = pathlib.Path(__file__).parent / "figures"
folder.mkdir(exist_ok=True)
for shape, (width, places) in SHAPES.items():
    for name, colors in COLORS.items():
        (folder / f"{shape}-{name}.svg").write_text(draw(rows, width, places, *colors))
print(rows)
