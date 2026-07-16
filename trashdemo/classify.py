"""
Shared AI logic. No hardware here so it runs on your laptop OR the Pi.
Test it today: put a photo of trash/a bottle next to this file and run:
    pip install torch transformers pillow
    python classify.py test.jpg
"""
import os
from transformers import pipeline
from PIL import Image

# which of the 6 classes count as recycling; anything else -> trash
RECYCLE = {"cardboard", "glass", "metal", "paper", "plastic"}

# if the model isn't at least this confident, call it TRASH.
# (correct guesses come back ~95%+, bad guesses come back low -> this catches them)
CONFIDENCE = 0.60

# load the model from the local ./model folder that ships next to this file,
# so NO internet is needed. (Falls back to downloading by name if missing.)
_HERE = os.path.dirname(os.path.abspath(__file__))
_LOCAL = os.path.join(_HERE, "model")
MODEL = _LOCAL if os.path.isdir(_LOCAL) else "yangy50/garbage-classification"

# load once, reuse. First run downloads ~350MB (needs internet).
_clf = None
def _get_clf():
    global _clf
    if _clf is None:
        print("Loading model (first run downloads it)...")
        _clf = pipeline("image-classification", model=MODEL)
    return _clf


def classify_pil(image):
    """Classify a PIL image directly. Returns (label, score, is_recycle)."""
    result = _get_clf()(image)[0]  # top prediction
    label = result["label"].lower()
    score = result["score"]
    # only recycle if it's a recyclable class AND the model is confident
    is_recycle = (label in RECYCLE) and (score >= CONFIDENCE)
    return label, score, is_recycle


def classify(image_path):
    """Returns (label, score, is_recycle)."""
    return classify_pil(Image.open(image_path))


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "test.jpg"
    label, score, is_recycle = classify(path)
    bucket = "RECYCLE" if is_recycle else "TRASH"
    print(f"Saw: {label} ({score:.0%})  ->  {bucket}")
