"""Remove the background of an image: python scripts/remove_bg.py <file or https url> <out.png>

Needs: pip install "rembg[cpu]". The model (isnet-general-use, Apache 2.0) downloads on first use.
"""
import io
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps
from rembg import new_session, remove


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, target = sys.argv[1], Path(sys.argv[2])
    if source.startswith("https://"):
        request = urllib.request.Request(source, headers={"User-Agent": "docuvideo"})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read(25 * 1024 * 1024)
    else:
        data = Path(source).read_bytes()
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    cut = remove(image, session=new_session("isnet-general-use"))
    target.parent.mkdir(parents=True, exist_ok=True)
    cut.save(target)
    alpha = cut.getchannel("A").histogram()
    total = cut.width * cut.height
    print(f"done {target} {cut.width}x{cut.height} removed={sum(alpha[:16]) / total:.0%} kept={sum(alpha[240:]) / total:.0%}")


if __name__ == "__main__":
    main()
