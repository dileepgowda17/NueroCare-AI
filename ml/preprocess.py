"""
Shared preprocessing. Training AND Flask inference both go through
`load_image_array`, guaranteeing identical input to the network.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from ml.config import IMG_SIZE


def load_image_array(path: str | Path, img_size: int = IMG_SIZE) -> np.ndarray:
    """Decode -> RGB -> resize -> float32 array in [0, 255] (shape H,W,3).

    Backbone-specific normalisation is a layer inside the Keras model, so it can
    never drift between training and serving.
    """
    with Image.open(path) as im:
        im = im.convert("RGB").resize((img_size, img_size), Image.BILINEAR)
        arr = np.asarray(im, dtype="float32")
    return arr


def load_batch(paths, img_size: int = IMG_SIZE) -> np.ndarray:
    return np.stack([load_image_array(p, img_size) for p in paths])
