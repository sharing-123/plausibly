"""Draw the small figures in the README from docs/evidence.json, once for each GitHub theme."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
evidence = json.loads((ROOT / "docs/evidence.json").read_text(encoding="utf8"))
SANS, SERIF = (
    "Figtree,Segoe UI,Helvetica,Arial,sans-serif",
    "Bodoni Moda,Didot,Palatino Linotype,Palatino,Cambria,serif",
)
THEMES = {
    "dark": {"card": "#1a1222", "edge": "#3d2c47", "text": "#f4ecdf", "muted": "#b3a8b4", "brass": "#dcb06a", "red": "#ff5f78", "main": "#e6dac8"},
    "light": {"card": "#fbf6ee", "edge": "#dccfbd", "text": "#24172c", "muted": "#6d5f70", "brass": "#8f6320", "red": "#b3123a", "main": "#4a3557"},
}  # fmt: skip


def save(name, theme, height, label, body, style=""):
    still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-label="{label}">'
        f"<style>{style}{still}</style>{body}</svg>\n"
    )
    (ROOT / "assets" / f"{name}-{theme}.svg").write_text(svg, encoding="utf8", newline="\n")


def text(x, y, words, size, fill, family=SANS, anchor="start"):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{words}</text>'


def stats(theme, c):
    people, planted = evidence["people"]["total"], evidence["planted"]
    cards = [
        (str(evidence["registry"]["quantities"]), "quantities on file", c["brass"]),
        (f"{people['impossible']} of {people['values']:,}", "genuine values called impossible", c["text"]),
        (f"{planted['named'] / planted['planted']:.0%}", "planted unit errors named", c["brass"]),
        (f"{evidence['seconds_per_million']:.1f} s", "to check a million values", c["text"]),
    ]
    widths, x, body = [220, 420, 270, 260], 0, ""
    for (value, label, color), width in zip(cards, widths, strict=True):
        mid = x + width / 2
        body += f'<rect x="{x + 1}" y="1" width="{width - 2}" height="158" rx="14" fill="{c["card"]}" stroke="{c["edge"]}"/>'
        body += text(mid, 84, value, 48, color, SERIF, "middle") + text(
            mid, 122, label, 18, c["muted"], anchor="middle"
        )
        x += width + 10
    save("stats", theme, 160, ", ".join(f"{v} {label}" for v, label, _ in cards), body)


def caught(theme, c):
    each = sorted(evidence["planted"]["each"], key=lambda s: -s["named"])
    left, step, base, tall = 64, 15.2, 292, 210
    body = f'<rect x="1" y="1" width="1198" height="388" rx="14" fill="{c["card"]}" stroke="{c["edge"]}"/>'
    body += text(64, 44, "Share of planted errors that were given the right unit, one bar for each kind", 20, c["text"])
    for share in (0, 0.5, 1):
        y = base - share * tall
        body += f'<path d="M{left} {y}H{left + step * len(each)}" stroke="{c["edge"]}"/>' + text(
            52, y + 5, f"{share:.0%}", 14, c["muted"], anchor="end"
        )
    for i, s in enumerate(each):
        share = s["named"] / s["planted"]
        color = c["main"] if share >= 0.95 else c["brass"] if share >= 0.1 else c["red"]
        height = max(4, share * tall)
        body += f'<rect x="{left + i * step + 2:.1f}" y="{base - height:.1f}" width="{step - 4:.1f}" height="{height:.1f}" rx="2" fill="{color}"/>'
    good = sum(s["named"] / s["planted"] >= 0.95 for s in each)
    bad = sum(s["named"] / s["planted"] < 0.1 for s in each)
    body += text(left, 326, f"{good} kinds such as mmol/L among mg/dL, metres among centimetres", 17, c["muted"])
    body += text(
        left + step * len(each),
        352,
        f"{bad} kinds such as pounds among kilograms, knots among metres per second",
        17,
        c["red"],
        anchor="end",
    )
    save(
        "caught",
        theme,
        390,
        f"{good} of {len(each)} kinds are named at least 95 percent of the time and {bad} are nearly always missed",
        body,
    )


for name, colors in THEMES.items():
    stats(name, colors)
    caught(name, colors)
