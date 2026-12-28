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


def figures(days, c, places, y, short=False):
    last, best = list(days)[-1], max(days, key=days.get)
    week = sum(list(days.values())[-7:])
    rows = [(f"{sum(days.values()):,}", f"contributions in the year to {last.day} {last:%b}"), (f"{week:,}", "in the last 7 days"),
            (f"{days[best]:,}", f"on the best day, {best.day} {best:%b}")]
    if short:
        rows = [(number, words) for (number, _), words in zip(rows, ["in the last year", "in the last 7 days", f"on {best.day} {best:%b}, the best"])]
    out = []
    for x, (number, words) in zip(places, rows):
        out += [text(x, y, number, 22, c["text"], weight=600), text(x, y + 17, words, 11, c["soft"])]
    return out


def legend(c, right, y):
    out, x = [], right - 5 * 48
    for i, words in enumerate(LABELS):
        out += [box(x, y - 9, 10, 10, c["fill"][i], 2), text(x + 14, y, words, 10, c["soft"])]
        x += 48
    return out


def numbered(day, n, c, x, y, w, h, size):
    i = level(n)
    return [box(x, y, w, h, c["fill"][i], 4), text(x + w / 2, y + h / 2 + size / 3, f"{n:,}", size, c["on"][i], "middle", 600)]


def wide(days, c):
    out = figures(days, c, [0, 230, 430], 22) + legend(c, 846, 22)
    first = min(days)
    start = first - datetime.timedelta((first.weekday() + 1) % 7)
    pitch, top, months = 846 / 53.2, 56, {}
    for day, n in days.items():
        week, row = divmod((day - start).days, 7)
        out.append(box(week * pitch, top + row * pitch, pitch - 3, pitch - 3, c["fill"][level(n)], 2))
        months.setdefault((day.year, day.month), [week, 0, day])[1] += n
    y = top + 7 * pitch + 12
    for key, (week, total, day) in months.items():
        if day.day == 1:
            out += [text(week * pitch, y, f"{day:%b}", 11, c["soft"]), text(week * pitch, y + 15, f"{total:,}", 12, c["text"], weight=600)]
    y += 34
    for i, (day, n) in enumerate(list(days.items())[-14:]):
        x = i * 846 / 14
        out += numbered(day, n, c, x, y, 846 / 14 - 4, 30, 13)
        out.append(text(x + 28, y + 44, f"{day:%a} {day.day}", 10, c["soft"], "middle"))
    return 846, y + 50, out


def phone(days, c):
    out = figures(days, c, [0, 128, 250], 22, short=True)
    last = list(days)[-1]
    start = last - datetime.timedelta((last.weekday() + 1) % 7 + 28)
    w, y = 358 / 7, 66
    for i, name in enumerate("Sun Mon Tue Wed Thu Fri Sat".split()):
        out.append(text(i * w + w / 2 - 2, y, name, 11, c["soft"], "middle"))
    for day, n in days.items():
        if day >= start:
            week, row = divmod((day - start).days, 7)
            out += numbered(day, n, c, row * w, y + 8 + week * 38, w - 4, 34, 13)
    y += 8 + 5 * 38 + 14
    out.append(text(0, y, f"contributions a day, {start.day} {start:%b} to {last.day} {last:%b}", 11, c["soft"]))
    return 358, y + 6, out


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
