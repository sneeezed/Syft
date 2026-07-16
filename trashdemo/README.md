# Trash vs Recycling Demo

AI decides if an object is **recycling** or **trash**, then a servo on a Raspberry Pi
moves to sort it. Model runs fully offline on the Pi.

## Files
- `classify.py` — the AI. Loads the model from `./model/` (no internet needed).
- `demo.py` — runs on the Pi: Pi Camera + servo.
- `model/` — the 327MB trained model, ships with the code so nothing downloads.

## The model
[`yangy50/garbage-classification`](https://huggingface.co/yangy50/garbage-classification)
— a Vision Transformer trained on the **TrashNet** dataset. 6 classes:
cardboard, glass, metal, paper, plastic, trash. cardboard/glass/metal/paper/plastic
count as RECYCLE; everything else is TRASH.

## The confidence threshold (important)
At the top of `classify.py`:
```
CONFIDENCE = 0.60
```
Correct guesses come back ~95% confident; bad guesses come back low. So if the model
is under 60% sure, we call it TRASH. This is your live tuning knob:
- Trash items sneaking through as recycle? Raise it (0.70, 0.75).
- Real recyclables wrongly called trash? Lower it (0.50).

---

## HOW TO MAKE PHOTOS THE MODEL ACTUALLY GETS RIGHT

This model was trained on **clean studio photos** (a lightbox setup). It does great on
photos that look like its training data and gets confused by anything else. Match this:

- **WHITE background.** The training photos are on white posterboard — NOT gray.
  Our gray-background test photos hurt accuracy. Use a white sheet of paper / poster /
  wall behind the object.
- **ONE object per photo.** No clutter, no hands in frame, nothing else on the table.
- **Object centered and CLOSE** — it should fill most of the frame.
- **Even, bright lighting.** No harsh shadows. Indoor room light or a lamp is fine.
- **Consistent angle**, object flat/upright and clearly recognizable.

See the real training images here (scroll the dataset viewer):
https://huggingface.co/datasets/garythung/trashnet

## Demo-day tips
- **Pre-test every prop tonight.** Run each real demo object through `classify.py` and
  keep the ones that classify correctly. This is standard practice, not cheating —
  you're matching your props to what the model handles well.
- Hold objects close to the camera, one at a time, over a white background.
- Do the `pip install` on the Pi BEFORE the demo so nothing downloads live.

## Running it
On your laptop (testing):
```
python3 classify.py "photo.jpg"
```

On the Pi (real demo):
```
sudo apt update && sudo apt install -y python3-picamera2
python3 -m venv --system-site-packages ~/trashdemo-env
source ~/trashdemo-env/bin/activate
pip install torch transformers pillow gpiozero
python demo.py
```
After the one-time `pip install`, the Pi runs 100% offline.

## Servo wiring
| Servo wire | Connect to |
|---|---|
| Signal (orange/yellow) | Pi GPIO17 |
| Power (red) | External 5V (battery/power bank) — NOT the Pi's 5V |
| Ground (brown/black) | External power GND **and** Pi GND together |

The external ground and Pi ground MUST be connected together, or the servo just twitches.
Servo turning the wrong way? Swap `.max()` and `.min()` in `demo.py`.
