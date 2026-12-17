"""Widget-local lighting for the measured shop surfaces."""


import numpy as np
from PIL import Image

# Measured RGB plateaus and edge falloff, serialized with each part.
LIGHTING = {
    "cream-inset": dict(base=[248, 234, 210], center=[240, 228, 203],
                        loss=[14, 19, 26], margin=20, radius=44),
    "brown-base": dict(base=[113, 69, 38], center=[106, 70, 42],
                       loss=[9, 8, 7], margin=54, radius=26),
}


def shade(spec, image):
    if not spec:
        return image
    pixels = np.array(image)
    rgb = pixels[..., :3]
    # Only touch the measured plateau. Preserve the original bevel and alpha.
    use = np.all(rgb == spec["base"], axis=2)
    y, x = np.ogrid[:image.height, :image.width]
    edge = np.minimum(np.minimum(x, image.width-1-x), np.minimum(y, image.height-1-y))
    distance = np.maximum(0, edge[use] - spec["margin"])
    weight = np.maximum(0, 1 - distance/spec["radius"]) ** 2
    rgb[use] = np.rint(spec["center"] - weight[:, None]*spec["loss"]).clip(0, 255)
    return Image.fromarray(pixels)
