"""Bring the numbers of the profile page up to date:  python3 update.py axsaucedo

It draws graph/{wide,phone}-{light,dark}.svg from the public contributions page of GitHub, without the day
of the run, since it is not over. It writes the stars behind each link of README.md that has a ★.
It needs no package. GITHUB_TOKEN is used for the stars if it is there, since GitHub allows more calls with it.
"""
import datetime
import json
import os
import pathlib
import re
import sys
import urllib.request

LIGHT = dict(text="#1f2328", soft="#59636e", fill=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
             on=["#59636e", "#1f2328", "#1f2328", "#ffffff", "#ffffff"])
DARK = dict(text="#f0f6fc", soft="#9198a1", fill=["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"],
            on=["#9198a1", "#f0f6fc", "#ffffff", "#0d1117", "#0d1117"])
STEPS = [1, 10, 100, 1000]
LABELS = ["0", "1+", "10+", "100+", "1,000+"]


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


def level(n):
    return sum(n >= step for step in STEPS)


def text(x, y, words, size, color, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def box(x, y, w, h, color, r):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{color}"/>'


def date(day):
    return f"{day.day} {day:%b}"


def week_of(day):
    return day - datetime.timedelta((day.weekday() + 1) % 7)


def figures(days, c, places, y):
    weeks = {}
    for day, n in days.items():
        weeks[week_of(day)] = weeks.get(week_of(day), 0) + n
    week, best = max(weeks, key=weeks.get), max(days, key=days.get)
    rows = [(sum(days.values()), "total in a year"),
            (weeks[week], f"best week, {week.day} to {date(week + datetime.timedelta(6))}" if week.day < 25 else f"best week, from {date(week)}"),
            (days[best], f"best day, {date(best)}")]
    out = []
    for x, (n, words) in zip(places, rows):
        out += [text(x, y, f"{n:,}", 22, c["text"], weight=600), text(x, y + 17, words, 11, c["soft"])]
    return out


def legend(c, right, y):
    out, x = [], right - 5 * 48
    for i, words in enumerate(LABELS):
        out += [box(x, y - 9, 10, 10, c["fill"][i], 2), text(x + 14, y, words, 10, c["soft"])]
        x += 48
    return out


def graph(days, c, width, top, strips, high, size):
    """Every day is a box with its number, a week is a column. The year is cut into strips, the oldest first."""
    start = week_of(min(days))
    columns = -(-((max(days) - start).days // 7 + 1) // strips)
    pitch, out = width / columns, []
    for day, n in days.items():
        week, row = divmod((day - start).days, 7)
        strip, column = divmod(week, columns)
        x, y = column * pitch, top + strip * (7 * high + 26) + 16
        if day.day == 1:
            out.append(text(x, y - 5, f"{day:%b}", 11, c["soft"]))
        i, y, fit = level(n), y + row * high, size * (0.86 if n >= 1000 else 1)
        out += [box(x, y, pitch - 2, high - 2, c["fill"][i], 3),
                text(x + pitch / 2 - 1, y + high / 2 - 1 + fit * 0.36, n, fit, c["on"][i], "middle", 600)]
    return out, top + strips * (7 * high + 26) - 8


def wide(days, c):
    parts, bottom = graph(days, c, 848, 50, strips=2, high=22, size=11.5)
    return 846, bottom, figures(days, c, [0, 190, 380], 22) + legend(c, 846, 22) + parts


def phone(days, c):
    parts, bottom = graph(days, c, 360, 50, strips=4, high=21, size=10)
    return 358, bottom, figures(days, c, [0, 118, 256], 22) + parts


def stars(match):
    head = {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]} if os.environ.get("GITHUB_TOKEN") else {}
    request = urllib.request.Request("https://api.github.com/repos/" + match[2], headers=head)
    n = json.load(urllib.request.urlopen(request, timeout=60))["stargazers_count"]
    return f"{match[1]} ★ {n / 1000:.1f}k" if n >= 1000 else f"{match[1]} ★ {n}"


def main(user):
    days = read(user)
    folder = pathlib.Path(__file__).parent / "graph"
    folder.mkdir(exist_ok=True)
    for shape in (wide, phone):
        for name, colors in (("light", LIGHT), ("dark", DARK)):
            w, h, parts = shape(days, colors)
            (folder / f"{shape.__name__}-{name}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h:.0f}" width="{w}" height="{h:.0f}" '
                f'font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif">\n'
                + "\n".join(parts) + "\n</svg>\n")
    readme = pathlib.Path(__file__).parent / "README.md"
    readme.write_text(re.sub(r"(\(https://github\.com/([\w.-]+/[\w.-]+)/?\)) ★ [\d.]+k?", stars, readme.read_text()))
    print(f"{sum(days.values()):,} contributions on {len(days)} days, {min(days)} to {max(days)}")


main(sys.argv[1])
