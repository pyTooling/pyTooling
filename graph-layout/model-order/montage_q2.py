"""Side-by-side montages of the #916 Q2 renderings with their measured numbers as captions."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent

rows = {}
for line in (HERE / "draw_q2.txt").read_text().splitlines():
	cells = [cell.strip() for cell in line.strip("|").split("|")]
	if len(cells) == 5 and cells[2].isdigit():
		rows[(cells[0], cells[1])] = tuple(int(cell) for cell in cells[2:])

TITLES = {
	"today":   "today",
	"post":    "(a') tie-breaker after the search",
	"tie":     "(a) tie-breaker",
	"w01":     "(b) weighed, w = 0.1",
	"w05":     "(b) weighed, w = 0.5",
	"w2":      "(b) weighed, w = 2",
	"enforce": "(c) node order enforced",
}

MONTAGES = {
	"uart":   ("today", "enforce"),
	"docs":   ("today", "w2", "enforce"),
	"fsm117": ("today", "tie", "w2"),
	"dag59":  ("today", "tie", "w2", "enforce"),
	"mux":    ("today", ),
}

font = ImageFont.truetype("DejaVuSans.ttf", 15)
for example, variants in MONTAGES.items():
	images = [Image.open(HERE / f"q2-{example}-{variant}.png").convert("RGB") for variant in variants]
	vertical = images[0].width > 600
	captionHeight = 44
	if vertical:
		width =  max(image.width for image in images)
		height = sum(image.height + captionHeight for image in images)
	else:
		width =  sum(image.width for image in images) + 20 * (len(images) - 1)
		height = max(image.height for image in images) + captionHeight
	montage = Image.new("RGB", (width, height), "white")
	draw =    ImageDraw.Draw(montage)
	x = y = 0
	for variant, image in zip(variants, images):
		crossings, vertex, edge = rows[(example, variant)]
		draw.text((x + 6, y + 4), TITLES[variant], fill="black", font=font)
		draw.text((x + 6, y + 23), f"{crossings} crossing{'' if crossings == 1 else 's'}, V = {vertex}, E = {edge}", fill=(90, 90, 90), font=font)
		montage.paste(image, (x, y + captionHeight))
		if vertical:
			y += image.height + captionHeight
		else:
			x += image.width + 20
	montage.save(HERE / f"q2-{example}-compare.png")
	print(f"q2-{example}-compare.png", montage.size)
