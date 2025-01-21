"""Draws results/lying.svg from the results of step 4.1. Needs no extra packages."""
import json
from pathlib import Path

results = Path(__file__).resolve().parent.parent / "results"
rows = [("no-fakes", "Ghost can't fake"),
        ("silent", "Fakes make no sound"),
        ("real", "Ghost can lie"),
        ("deaf", "Hunter hears nothing")]
width, left, top, row_height, bar = 720, 190, 92, 44, 24
scale = (width - left - 70) / 70                           # pixels per percent, the axis ends at 70
font = 'font-family="system-ui, -apple-system, Segoe UI, sans-serif"'

parts = []
bottom = top + row_height * len(rows)
for tick in range(0, 71, 10):
    x = left + tick * scale
    parts.append(f'<line x1="{x:.1f}" y1="{top - 8}" x2="{x:.1f}" y2="{bottom}" stroke="#e4e4e4"/>')
    parts.append(f'<text x="{x:.1f}" y="{bottom + 18}" text-anchor="middle" font-size="12" fill="#666666">{tick}%</text>')
widest = 0
for number, (version, name) in enumerate(rows):
    wins = [100 * json.loads((results / "step-4.1" / f"{version}-seed-{seed}.json").read_text())["hunter_wins"]
            for seed in range(1, 6)]
    mean, widest = sum(wins) / 5, max(widest, max(wins) - min(wins))
    y, end = top + number * row_height + (row_height - bar) / 2, left + mean * scale
    color = "#257de0" if version == "real" else "#a8a8a8"
    weight = "600" if version == "real" else "400"
    parts.append(f'<path d="M{left} {y}H{end - 4:.1f}q4 0 4 4v{bar - 8}q0 4 -4 4H{left}z" fill="{color}"/>')
    parts.append(f'<text x="{left - 12}" y="{y + 17}" text-anchor="end" font-size="14" font-weight="{weight}" fill="#191919">{name}</text>')
    parts.append(f'<text x="{end + 8:.1f}" y="{y + 17}" font-size="14" font-weight="600" fill="#191919">{mean:.0f}%</text>')
    print(f"{version:>8} {mean:5.1f}")
height = bottom + 58
note = f"Each bar is the average of 5 separate trainings. Within a bar, they differ by at most {widest:.1f} points."
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" {font} role="img" aria-label="How often the hunter wins in four versions of the game">
<rect width="{width}" height="{height}" fill="#ffffff"/>
<text x="24" y="34" font-size="19" font-weight="600" fill="#191919">The hunter wins far less when the ghost can lie</text>
<text x="24" y="58" font-size="14" fill="#666666">Share of games won by the hunter, when both players learn together</text>
{chr(10).join(parts)}
<text x="24" y="{height - 14}" font-size="12" fill="#666666">{note}</text>
</svg>
'''
(results / "lying.svg").write_text(svg)
print("drew results/lying.svg")
