# How to Run the Demo (Team Guide)

This is the "just make it work" guide. The AI decides if an object is **recycling**
or **trash**, shows a live camera feed in your browser, and moves a servo to sort it.

Pi IP address: **10.103.210.108** shit might be different in the dorm tho dont forget

---

## Quick start (the live demo)

**1. Connect to the Pi** from your laptop's terminal:
```
ssh pi@10.103.210.108
```
(enter the Pi's password when asked)

**2. Turn on the environment and go to the folder:**
```
source ~/trashdemo-env/bin/activate
cd ~/trashdemo
```

**3. Start the live demo:**
```
python live.py
```
Wait a few seconds — it warms up the AI, then prints:
```
LIVE! open this on your Mac browser:  http://10.103.210.108:8000
```

**4. Open that link in a browser** (laptop or phone, must be on the same WiFi):
```
http://10.103.210.108:8000
```

You'll see the **live camera feed** and a big green **SORT** button.

**5. Use it:** hold an object in front of the camera → click **SORT**.
- It snaps a photo, the AI decides, and the servo swings.
- Screen shows **♻️ RECYCLE** or **🗑️ TRASH** with the confidence %.

**6. To stop it:** in the Pi terminal, press `Ctrl + C`.

---

## Tips for good results
The AI was trained on clean studio photos, so it works best when you:
- Use a **plain white background** behind the object.
- Show **one object at a time**, close to the camera, filling the frame.
- Have **good, even lighting** (no big shadows).
- Keep the **camera steady** (prop/tape it in place).

Test your objects before the real demo and keep the ones it gets right.

---

## If something breaks

**"command not found: python"** on your Mac → use `python3` instead.

**"can't open file 'live.py'"** → you're in the wrong folder. Run `cd ~/trashdemo` first.

**Browser page won't load** → make sure your laptop/phone is on the **same WiFi** as
the Pi, and that `live.py` is still running in the terminal (didn't crash).

**Servo jitters / buzzes constantly** → already handled: it goes limp between sorts.
If it still buzzes during the swing, run these on the Pi once, then restart `live.py`:
```
sudo apt install -y pigpio
sudo pigpiod
```

**Servo swings the WRONG way** (recycle and trash reversed) → open `live.py`, find
`move_servo`, and swap the `1` and `-1` in this line:
```
servo.value = 1 if is_recycle else -1
```

**AI keeps calling real trash "recycle"** (or vice versa) → open `classify.py` and
change `CONFIDENCE = 0.60`:
- trash slipping through as recycle? raise it (0.70, 0.75)
- real recyclables called trash? lower it (0.50)

**Pi randomly reboots when the servo moves** → the servo is pulling too much power
from the Pi. It needs a separate 5V power source (battery pack) with its ground wired
to a Pi ground pin. Ask the person who set up the wiring.

---

## Servo wiring reference (if it gets unplugged)
| Servo wire | Pi pin |
|---|---|
| Signal (orange/yellow) | Pin 11 (GPIO17) |
| Ground (brown/black)   | Pin 6 |
| Power (red)            | Pin 2 (5V) |

Pin 1 is the corner nearest the USB-C power / HDMI end of the board.
**Always power the Pi off before touching the pins.**

---

## What each file does (for reference)
- `live.py` — the live web demo (the one you run). Camera feed + SORT button.
- `demo.py` — a simpler version: press Enter in the terminal to sort (no web page).
- `classify.py` — the AI brain. Both files use it.
- `model/` — the trained AI model (~330MB). Runs offline, no internet needed.
