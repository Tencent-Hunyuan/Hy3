"""Inspect GIF frame count."""
from PIL import Image

path = "demos/cli-demo.gif"
im = Image.open(path)
n = getattr(im, "n_frames", 1)
print(f"frames: {n}, size: {im.size}, mode: {im.mode}")
hashes = []
for i in range(n):
    im.seek(i)
    h = hash(im.tobytes())
    hashes.append(h)
    print(f"  frame {i}: hash={h}")
print(f"unique frames: {len(set(hashes))}")
