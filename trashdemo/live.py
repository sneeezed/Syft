import os
# CRITICAL: Force gpiozero to use pigpio for glitch-free hardware PWM
os.environ['GPIOZERO_PIN_FACTORY'] = 'pigpio'

import io
import json
import socketserver
from http import server
from threading import Condition
from time import sleep
from picamera2 import Picamera2
from picamera2.encoders import MJPEGEncoder
from picamera2.outputs import FileOutput
from gpiozero import AngularServo
from classify import classify_pil

SERVO_PIN = 17
PORT = 8000
HOME_ANGLE = 0
RECYCLE_ANGLE = 35
TRASH_ANGLE = -35

# Optimized pulse widths for standard SG90 ranges to prevent grinding at extreme limits
servo = AngularServo(
    SERVO_PIN, 
    min_angle=-45, 
    max_angle=45, 
    min_pulse_width=0.0005, 
    max_pulse_width=0.0025,
)

def move_servo(is_recycle):
    """Move to a gentle angle, then return to center."""
    servo.angle = RECYCLE_ANGLE if is_recycle else TRASH_ANGLE
    sleep(0.8)
    servo.angle = HOME_ANGLE

# --- the web page ---
PAGE = """<!doctype html>
<html><head><title>Trash vs Recycle</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:sans-serif;text-align:center;background:#111;color:#eee;margin:0;padding:16px}
img{max-width:100%;border-radius:12px;border:3px solid #333}
button{font-size:28px;padding:18px 60px;margin:16px;border:0;border-radius:12px;
background:#2e7d32;color:#fff;cursor:pointer}
button:active{background:#1b5e20}
#result{font-size:34px;font-weight:bold;min-height:50px;margin-top:8px}
.recycle{color:#4caf50}.trash{color:#ff5252}.thinking{color:#ffb300}
</style></head>
<body>
<h1>Trash vs Recycle</h1>
<img src="/stream.mjpg">
<div><button onclick="sort()">SORT</button></div>
<div id="result">Hold an object in view, then hit SORT</div>
<script>
function sort(){
var r=document.getElementById('result');
r.className='thinking';
r.textContent='📸 SNAP! thinking...';
fetch('/sort').then(x=>x.json()).then(d=>{
r.className = d.is_recycle ? 'recycle' : 'trash';
r.textContent = (d.is_recycle?'♻️ RECYCLE':'🗑️ TRASH') + ' — '+d.label+' ('+Math.round(d.score*100)+'%)';
}).catch(e=>{r.className='trash';r.textContent='error: '+e;});
}
</script>
</body></html>"""

class StreamingOutput(io.BufferedIOBase):
    def __init__(self):
        self.frame = None
        self.condition = Condition()

    def write(self, buf):
        with self.condition:
            self.frame = buf
            self.condition.notify_all()

output = StreamingOutput()

class Handler(server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", len(body))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/stream.mjpg":
            self.send_response(200)
            self.send_header("Age", 0)
            self.send_header("Cache-Control", "no-cache, private")
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=FRAME")
            self.end_headers()
            try:
                while True:
                    with output.condition:
                        output.condition.wait()
                        frame = output.frame
                    self.wfile.write(b"--FRAME\r\n")
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Content-Length", len(frame))
                    self.end_headers()
                    self.wfile.write(frame)
                    self.wfile.write(b"\r\n")
            except Exception:
                pass  # browser disconnected
        elif self.path == "/sort":
            image = picam2.capture_image("main")
            label, score, is_recycle = classify_pil(image)
            print(f"SORT -> {label} ({score:.0%}) {'RECYCLE' if is_recycle else 'TRASH'}")
            move_servo(is_recycle)
            data = json.dumps({"label": label, "score": score, "is_recycle": is_recycle}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", len(data))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass  # quiet

class StreamingServer(socketserver.ThreadingMixIn, server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True

if __name__ == "__main__":
    print("Warming up model (takes a few seconds)...")
    from PIL import Image
    classify_pil(Image.new("RGB", (224, 224)))

    picam2 = Picamera2()
    picam2.configure(picam2.create_video_configuration(main={"size": (640, 480)}))
    picam2.start_recording(MJPEGEncoder(), FileOutput(output))
    print(f"\n LIVE! open this on your Mac browser: http://10.103.210.108:{PORT}\n")
    try:
        StreamingServer(("", PORT), Handler).serve_forever()
    finally:
        picam2.stop_recording()
