"""Draw the graph of the last 6 months and the line of figures of the year above it:  python3 update.py axsaucedo

It reads the public contributions page of GitHub and writes figures/{wide,phone}-{light,dark}.svg, the figures,
and figures/graph-{wide,phone}.svg, the graph. The day of the run is left out, since it is not over. It needs no
token and no package.
"""
import datetime
import pathlib
import re
import sys
import urllib.request

COLORS = {"light": ("#1f2328", "#59636e"), "dark": ("#f0f6fc", "#9198a1")}
SHAPES = {"wide": (846, [0, 230, 460]), "phone": (358, [0, 118, 256])}
GREENS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]  # GitHub's level of a day, 0 to 4
WEEKS = 26
STRIPS = {"wide": (846, 1), "phone": (358, 2)}  # width, and strips below each other
FONT = "-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif"


def read(user):
    page = urllib.request.urlopen(f"https://github.com/users/{user}/contributions", timeout=60).read().decode()
    dates, levels = {}, {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
        day = datetime.date.fromisoformat(re.search(r'data-date="([^"]+)"', cell)[1])
        dates[re.search(r'id="([^"]+)"', cell)[1]] = day
        levels[day] = int(re.search(r'data-level="(\d)"', cell)[1])
    days = {}
    for cell, count in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(No|[\d,]+) contribution', page):
        days[dates[cell]] = 0 if count == "No" else int(count.replace(",", ""))
    if len(days) < 365 or len(days) != len(dates):
        sys.exit(f"the page has changed: {len(dates)} days, {len(days)} counts")
    today = datetime.datetime.now(datetime.timezone.utc).date()
    return {day: n for day, n in sorted(days.items()) if day < today}, levels


def date(day):
    return f"{day.day} {day:%b}"


def sunday(day):  # a week is from Sunday to Saturday, as the columns of the graph
    return day - datetime.timedelta((day.weekday() + 1) % 7)


def figures(days):
    weeks = {}
    for day, n in days.items():
        weeks[sunday(day)] = weeks.get(sunday(day), 0) + n
    week, best = max(weeks, key=weeks.get), max(days, key=days.get)
    return [(sum(days.values()), f"total, year to {date(max(days))}"),
            (weeks[week], f"best week, from {date(week)}"), (days[best], f"best day, {date(best)}")]


def draw(rows, width, places, strong, soft):
    parts = [f'<text x="{x}" y="22" font-size="14" font-weight="600" fill="{strong}">{n:,}</text>'
             f'<text x="{x}" y="39" font-size="11" fill="{soft}">{words}</text>' for x, (n, words) in zip(places, rows)]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 44" width="{width}" height="44" '
            f'font-family="{FONT}">' + "".join(parts) + "</svg>\n")


def graph(days, levels, width, strips):
    first = sunday(max(days)) - datetime.timedelta(7 * (WEEKS - 1))
    shown = {day: n for day, n in days.items() if day >= first}
    columns, left, top = WEEKS // strips, 29, 72
    step = (width - left - 6) / columns
    box = step - 2
    # all numbers have 1 size, at which the longest fits: a bold digit of Arial is .556 of its size wide
    size = (box - 2) / (.556 * max(4, len(str(max(shown.values())))))
    high = size * 1.65
    row, strip = high + 2, 7 * (high + 2) + 26
    bottom = top + strips * strip

    def place(column):
        return left + column % columns * step, top + column // columns * strip

    def text(x, y, size, color, words, more=""):
        return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:.1f}" fill="{color}"{more}>{words}</text>'

    parts = [f'<rect width="{width}" height="{bottom + 22:.0f}" rx="8" fill="#0d1117"/>',
             text(14, 28, 14, "#58a6ff", "Last 6 months", ' font-weight="600"'),
             text(width - 14, 28, 12, "#39d353", f"{sum(shown.values()):,} contributions",
                  ' text-anchor="end" font-weight="600"'),
             f'<path d="M14 42H{width - 14}" stroke="#30363d" stroke-width=".5"/>']
    for column in range(WEEKS):
        x, y = place(column)
        start = first + datetime.timedelta(7 * column)
        # a month is named at the column of its 1st day, and at the start of a strip if the next name is not too near
        names = [day for day in shown if day.day == 1 and sunday(day) == start]
        if names or column % columns == 0 and start.day < 16:
            parts.append(text(x, y - 7, 11, "#8b949e", f"{(names or [start])[0]:%b}"))
        if column % columns == 0:
            parts += [text(left - 5, y + n * row + high / 2 + 3.5, 10, "#8b949e", name, ' text-anchor="end"')
                      for n, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]
    for day, n in shown.items():
        x, y = place((day - first).days // 7)
        y += (day - first).days % 7 * row
        color = "#484f58" if n == 0 else "#0d1117" if levels[day] > 2 else "#e6edf3"
        parts += [f'<rect x="{x:.1f}" y="{y:.1f}" width="{box:.1f}" height="{high:.1f}" rx="3" fill="{GREENS[levels[day]]}"/>',
                  text(x + box / 2, y + high / 2 + size * .36, size, color, n,
                       ' text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-weight="700"')]
    parts.append(text(left, bottom + 4, 11, "#8b949e", "Less"))
    parts += [f'<rect x="{left + 31 + 17 * n}" y="{bottom - 7:.1f}" width="14" height="14" rx="3" fill="{green}"/>'
              for n, green in enumerate(GREENS)]
    parts.append(text(left + 121, bottom + 4, 11, "#8b949e", "More"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {bottom + 22:.0f}" width="{width}" '
            f'height="{bottom + 22:.0f}" font-family="{FONT}">' + "\n".join(parts) + "</svg>\n")


days, levels = read(sys.argv[1])
rows = figures(days)
folder = pathlib.Path(__file__).parent / "figures"
folder.mkdir(exist_ok=True)
for shape, (width, places) in SHAPES.items():
    for name, colors in COLORS.items():
        (folder / f"{shape}-{name}.svg").write_text(draw(rows, width, places, *colors))
for shape, (width, strips) in STRIPS.items():
    (folder / f"graph-{shape}.svg").write_text(graph(days, levels, width, strips))
print(rows)
