"""Generate the OCR gold set: fake transaction slips, their degraded copies and eval/ocr/truth.json.

Everything is invented: names are built from made-up syllables, numbers are random. The same seed always gives the same truth and the
same pixels (given the same Pillow and font). The slip layout follows the slip our upload flow reads (reference, account, date, beneficiary,
amount, transaction type, status, branch code), so the fields match what the pipeline extracts.

    .venv\\Scripts\\python.exe scripts\\eval_make_slips.py [--out eval/ocr] [--count 20] [--seed N]
"""
import argparse
import io
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261207
DEGRADATIONS = ["clean", "blur", "rotate", "lowcontrast", "noise", "jpeg"]
# Printed label of each field, in the order the slip shows them.
LABELS = {"reference": "Transaction Reference", "account": "Account", "date": "Transaction Date", "name": "Beneficiary",
          "amount": "Amount", "transaction_type": "Transaction Type", "status": "Status", "branch_code": "Branch Code"}
# How the app compares each field: the dictionary types of config/knowledge.yaml where it knows the field, text and id for the two it does not.
TYPES = {"reference": "id", "account": "id", "date": "date", "name": "text", "amount": "amount", "transaction_type": "text", "status": "text", "branch_code": "id"}
BOLD = {"reference", "amount"}
TRANSACTION_TYPES = ["NEFT Transfer", "IMPS Transfer", "UPI Payment", "RTGS Transfer", "Bill Payment", "Cheque Deposit"]
STATUSES = ["SUCCESSFUL", "SUCCESSFUL", "SUCCESSFUL", "FAILED", "PENDING"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
ONSETS = ["K", "V", "R", "M", "S", "T", "D", "N", "L", "B", "Z", "H", "P", "G", "F", "J"]
VOWELS = ["a", "e", "i", "o", "u", "ia", "ae", "ou"]
CODAS = ["n", "r", "l", "m", "s", "th", "v", "d", "k", "ndr", "lm", "rth"]
SURNAME_ENDS = ["moor", "vani", "dale", "kar", "reth", "wick", "ton", "stein", "mere", "dhan", "croft", "val"]
SIZE = (960, 640)


def syllables(rng: random.Random, count: int) -> str:
    return "".join(rng.choice(ONSETS).lower() + rng.choice(VOWELS) + (rng.choice(CODAS) if rng.random() < 0.5 else "") for _ in range(count))


def invented_name(rng: random.Random) -> str:
    """A name that is not anyone's: given name and surname from made-up syllables, in a few common shapes."""
    given = syllables(rng, rng.choice([2, 2, 3])).capitalize()
    surname = (syllables(rng, 1) + rng.choice(SURNAME_ENDS)).capitalize()
    shape = rng.random()
    if shape < 0.6:
        return f"{given} {surname}"
    if shape < 0.75:
        return f"{given[0]}. {surname}"
    if shape < 0.9:
        return f"{given} {rng.choice(ONSETS)}. {surname}"
    return f"{given} {surname}-{(syllables(rng, 1) + rng.choice(SURNAME_ENDS)).capitalize()}"


def make_truth(rng: random.Random) -> dict:
    paise = rng.choice([rng.randint(5_000, 99_900), rng.randint(100_000, 999_999), rng.randint(1_000_000, 9_999_999), rng.randint(10_000_000, 99_999_999)])
    return {
        "reference": f"NXTXN-{rng.randint(100000, 999999)}",
        "account": f"XXXX XXXX {rng.randint(1000, 9999)}",
        "date": f"{rng.randint(1, 28)} {rng.choice(MONTHS)} {rng.choice([2025, 2026])}",
        "name": invented_name(rng),
        "amount": f"INR {paise // 100:,}.{paise % 100:02d}",
        "transaction_type": rng.choice(TRANSACTION_TYPES),
        "status": rng.choice(STATUSES),
        "branch_code": f"NXBR-{rng.randint(100, 999)}",
    }


def font(size: int, bold: bool = False):
    for name in (["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["arial.ttf", "DejaVuSans.ttf"]):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def draw_slip(values: dict) -> Image.Image:
    image = Image.new("RGB", SIZE, (250, 250, 247))
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 30, SIZE[0] - 40, SIZE[1] - 30), outline=(40, 40, 40), width=3)
    draw.text((70, 55), "NEXORA BANK - TRANSACTION ADVICE", fill=(18, 45, 85), font=font(34, True))
    draw.line((70, 108, SIZE[0] - 70, 108), fill=(40, 40, 40), width=2)
    y = 128
    for key, label in LABELS.items():
        text = f"{label}: {values[key]}"
        colour = (0, 105, 60) if key == "status" and values[key] == "SUCCESSFUL" else (20, 20, 20)
        draw.text((72, y), text, fill=colour, font=font(27, key in BOLD or key == "status"))
        y += 52
    draw.text((72, SIZE[1] - 62), "Fictional demonstration slip. Invented names and numbers.", fill=(90, 90, 90), font=font(18))
    return image


def degrade(image: Image.Image, kind: str, seed: int) -> Image.Image:
    if kind == "clean":
        return image.copy()
    if kind == "blur":
        return image.filter(ImageFilter.GaussianBlur(radius=2.2))
    if kind == "rotate":
        return image.rotate(3, resample=Image.BICUBIC, expand=True, fillcolor=(255, 255, 255))
    if kind == "lowcontrast":
        return ImageEnhance.Contrast(image).enhance(0.3)
    if kind == "noise":
        noise = np.random.default_rng(seed).normal(0, 28, (image.height, image.width, 3))
        return Image.fromarray(np.clip(np.asarray(image, dtype=np.float32) + noise, 0, 255).astype(np.uint8))
    if kind == "jpeg":
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=8)
        return Image.open(io.BytesIO(buffer.getvalue())).convert("RGB")
    raise ValueError(f"unknown degradation {kind}")


def generate(out: Path, count: int = 20, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    images_dir = out / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    slips, images = {}, {}
    for number in range(1, count + 1):
        name = f"slip_{number:02d}"
        slips[name] = make_truth(rng)
        base = draw_slip(slips[name])
        for index, kind in enumerate(DEGRADATIONS):
            file = f"{name}_{kind}.png"
            degrade(base, kind, seed + number * 10 + index).save(images_dir / file)
            images[file] = {"slip": name, "degradation": kind}
    truth = {"meta": {"seed": seed, "generator": "scripts/eval_make_slips.py", "degradations": DEGRADATIONS, "fields": list(LABELS), "types": TYPES,
                      "note": "Fictional slips: every name and number is invented."}, "slips": slips, "images": images}
    (out / "truth.json").write_text(json.dumps(truth, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return truth


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(ROOT / "eval/ocr"), help="folder for images/ and truth.json")
    parser.add_argument("--count", type=int, default=20, help="number of base slips")
    parser.add_argument("--seed", type=int, default=SEED)
    options = parser.parse_args(argv)
    truth = generate(Path(options.out), options.count, options.seed)
    print(f"{len(truth['slips'])} slips, {len(truth['images'])} images, truth in {Path(options.out) / 'truth.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
