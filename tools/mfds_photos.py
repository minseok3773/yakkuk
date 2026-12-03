"""Build the website's pill photo index from a saved MFDS identification snapshot."""
import argparse
import json
import re
from pathlib import Path


SERVICE = "1471000/MdcinGrnIdntfcInfoService03/getMdcinGrnIdntfcInfoList03"
IMAGE_URL = re.compile(r"https://nedrug\.mfds\.go\.kr/pbp/cmn/itemImageDownload/([A-Za-z0-9_-]+)")
OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "mfds-pill-photos.json"


def build(source, output):
    data = json.loads(source.read_text(encoding="utf-8"))
    if data["source"] != SERVICE or not data["items"] or len(data["items"]) != data["count"]:
        raise ValueError("Expected a complete MFDS pill identification snapshot")
    products = {}
    for item in data["items"]:
        code, name, url = item["q"], item["n"].strip(), item["img"]
        image = IMAGE_URL.fullmatch(url) if url else None
        if not re.fullmatch(r"[0-9]{9}", code) or not name or (url and not image) or code in products:
            raise ValueError(f"Invalid or duplicate MFDS product {code!r}")
        # Keep products without photographs as well, so they can block ambiguous names.
        products[code] = [name, code, image[1] if image else None]
    rows = [json.dumps(products[k], ensure_ascii=False, separators=(",", ":")) for k in sorted(products)]
    output.parent.mkdir(parents=True, exist_ok=True)
    text = '{"asOf":' + json.dumps(data["generated"]) + ',"items":[\n' + ",\n".join(rows) + "\n]}\n"
    output.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.snapshot, args.output)
