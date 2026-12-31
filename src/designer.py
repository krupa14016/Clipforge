"""designer.py - draw a quote card image for each short, using the hook text."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "data" / "input"
COPY_DIR = ROOT / "data" / "copy"
CARD_DIR = ROOT / "data" / "cards"

WIDTH, HEIGHT = 1080, 1350          # 4:5, a good shape for Instagram and Telegram
MARGIN = 90
PALETTES = [                        # (top colour, bottom colour): dark, so white text is easy to read
    ((40, 30, 120), (200, 50, 140)),
    ((10, 60, 90), (20, 160, 150)),
    ((60, 20, 90), (30, 40, 140)),
]
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


def load_font(size):
    """First bold font we can find on this computer; Pillow's own font as the last resort."""
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def wrap_words(text, measure, max_width):
    """Break text into lines no wider than max_width. measure(s) returns the width of s."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if measure(trial) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def fit_text(text, box_width, box_height, biggest=120, smallest=48):
    """Largest font size at which the wrapped text fits inside the box."""
    for size in range(biggest, smallest - 1, -4):
        font = load_font(size)
        lines = wrap_words(text, font.getlength, box_width)
        if len(lines) * int(size * 1.25) <= box_height:
            return font, lines, size
    font = load_font(smallest)
    return font, wrap_words(text, font.getlength, box_width), smallest


def gradient(top, bottom):
    image = Image.new("RGB", (WIDTH, HEIGHT), top)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
        draw.line([(0, y), (WIDTH, y)], fill=color)
    return image


def short_credit(card, limit=48):
    """A short 'Source: ...' line for the bottom of the card."""
    name = card.get("uploader") or card.get("title") or ""
    if not name:
        return ""
    text = f"Source: {name}"
    return text if len(text) <= limit else text[:limit - 3] + "..."


def draw_card(hook, topic, out_file, credit="", handle="", palette=0):
    top, bottom = PALETTES[palette % len(PALETTES)]
    image = gradient(top, bottom)
    draw = ImageDraw.Draw(image)

    label_font = load_font(40)
    draw.text((MARGIN, MARGIN), topic.upper(), font=label_font, fill=(255, 210, 120))
    draw.rectangle([MARGIN, MARGIN + 62, MARGIN + 120, MARGIN + 68], fill=(255, 210, 120))

    box_width, box_height = WIDTH - 2 * MARGIN, 760
    font, lines, size = fit_text(hook, box_width, box_height)
    line_height = int(size * 1.25)
    y = (HEIGHT - len(lines) * line_height) // 2
    for line in lines:
        x = (WIDTH - draw.textlength(line, font=font)) / 2
        draw.text((x, y), line, font=font, fill=(255, 255, 255))
        y += line_height

    small = load_font(32)
    if credit:
        draw.text((MARGIN, HEIGHT - MARGIN - 40), credit, font=small, fill=(220, 220, 235))
    if handle:
        width = draw.textlength(handle, font=small)
        draw.text((WIDTH - MARGIN - width, HEIGHT - MARGIN - 40), handle, font=small, fill=(255, 210, 120))
    image.save(out_file)
    return out_file


def newest_copy_file():
    files = list(COPY_DIR.glob("*.json"))
    if not files:
        raise SystemExit("No copy found. Run copywriter.py first.")
    return max(files, key=lambda p: p.stat().st_mtime)


def make_cards(copy_file, handle="", force=False):
    copy_file = Path(copy_file)
    video = copy_file.stem
    posts = json.loads(copy_file.read_text(encoding="utf-8"))["posts"]
    card_file = INPUT_DIR / f"{video}.info.json"
    card = json.loads(card_file.read_text(encoding="utf-8")) if card_file.exists() else {}

    CARD_DIR.mkdir(parents=True, exist_ok=True)
    made = []
    for post in posts:
        out_file = CARD_DIR / f"{video}_top{post['rank']}.png"
        if not post.get("hook"):
            print(f"Card #{post['rank']}: no hook written, skipping")
            continue
        if out_file.exists() and not force:
            print(f"Card #{post['rank']}: already exists, skipping")
            made.append(out_file)
            continue
        draw_card(post["hook"], post["topic"], out_file, short_credit(card), handle, post["rank"] - 1)
        print(f"Card #{post['rank']}: saved {out_file.name}")
        made.append(out_file)
    return made


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Draw a quote card for each short")
    parser.add_argument("copy", nargs="?", help="copy file (default: newest)")
    parser.add_argument("--handle", default="", help="your account name, shown on the card")
    parser.add_argument("--force", action="store_true", help="redraw cards even if they exist")
    args = parser.parse_args()
    source = Path(args.copy) if args.copy else newest_copy_file()
    cards = make_cards(source, args.handle, args.force)
    print("Done:", len(cards), "cards in", CARD_DIR)