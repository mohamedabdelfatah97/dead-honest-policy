"""Draws results/belief.svg from the results of step 4.3. Needs no extra packages."""
import json
from pathlib import Path

results = Path(__file__).resolve().parent.parent / "results"
pairs = json.loads((results / "step-4.3" / "lies.json").read_text())["percent_per_pair"]
average = {name: sum(numbers) / len(numbers) for name, numbers in pairs.items()}
groups = [("trusting", "Hunters that never met a liar"), ("suspicious", "Hunters that grew up with lies")]
rooms = [("true room", "Where the ghost is"), ("faked room", "Where the fake creaks")]
width, left, top, row_height = 720, 190, 124, 40
scale = (width - left - 70) / 80                           # pixels per percent, the axis ends at 80
silence_colour, fake_colour, ink, quiet = "#8c8c8c", "#257de0", "#191919", "#666666"
font = 'font-family="system-ui, -apple-system, Segoe UI, sans-serif"'

lines, dots = [], []
y = top
for kind, title in groups:
    dots.append(f'<text x="24" y="{y + 6}" font-size="14" font-weight="600" fill="{ink}">{title}</text>')
    y += 34
    for room, label in rooms:
        before, after = average[f"{kind}, silence: {room}"], average[f"{kind}, fake: {room}"]
        a, b = left + before * scale, left + after * scale
        side = 1 if b >= a else -1                         # the numbers go on the outside, so they never touch
        dots.append(f'<text x="{left - 16}" y="{y + 5}" text-anchor="end" font-size="14" fill="{ink}">{label}</text>')
        dots.append(f'<line x1="{a:.1f}" y1="{y}" x2="{b:.1f}" y2="{y}" stroke="{fake_colour}" stroke-width="2" opacity="0.45"/>')
        for x, number, colour, way in ((a, before, silence_colour, -side), (b, after, fake_colour, side)):
            dots.append(f'<circle cx="{x:.1f}" cy="{y}" r="7" fill="{colour}" stroke="#ffffff" stroke-width="2"/>')
            weight = 600 if colour == fake_colour else 400
            dots.append(f'<text x="{x + 13 * way:.1f}" y="{y + 5}" text-anchor="{"start" if way > 0 else "end"}" '
                        f'font-size="14" font-weight="{weight}" fill="{ink}">{number:.0f}%</text>')
        print(f"{kind:>10}, {room:<10}  {before:4.1f} in silence, {after:4.1f} with the fake")
        y += row_height
    y += 8
bottom = y - 18
for tick in range(0, 81, 20):
    x = left + tick * scale
    lines.append(f'<line x1="{x:.1f}" y1="{top + 14}" x2="{x:.1f}" y2="{bottom}" stroke="#e4e4e4"/>')
    lines.append(f'<text x="{x:.1f}" y="{bottom + 18}" text-anchor="middle" font-size="12" fill="{quiet}">{tick}%</text>')
height = bottom + 58
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" {font} role="img" aria-label="How one fake creak moves the belief in the hunter's memory">
<rect width="{width}" height="{height}" fill="#ffffff"/>
<text x="24" y="34" font-size="19" font-weight="600" fill="{ink}">What one fake creak does to the hunter's memory</text>
<text x="24" y="58" font-size="14" fill="{quiet}">How likely each room looks, read from the memory at the same moment</text>
<circle cx="31" cy="83" r="6" fill="{silence_colour}"/><text x="44" y="88" font-size="13" fill="{ink}">if it had been silent</text>
<circle cx="191" cy="83" r="6" fill="{fake_colour}"/><text x="204" y="88" font-size="13" fill="{ink}">with the fake creak</text>
{chr(10).join(lines + dots)}
<text x="24" y="{height - 14}" font-size="12" fill="{quiet}">Average of 5 trained pairs, over all fakes in 10,000 games each.</text>
</svg>
'''
(results / "belief.svg").write_text(svg)
print("drew results/belief.svg")
