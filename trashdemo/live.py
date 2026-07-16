"""
Live camera feed + SORT button, viewable in a browser on any device on the
same network. Runs on the Pi.

Run it:   python live.py
Then on your Mac, open:   http://<PI-IP>:8000
(your Pi IP is 10.103.210.108 -> http://10.103.210.108:8000)

The live video shows what the camera sees. Hit SORT to snap the current
frame, classify it, and move the servo.
"""
import io
import json
import socketserver
from http import server
from threading import Condition
from time import sleep

from picamera2 import Picamera2
from picamera2.encoders import MJPEGEncoder
from picamera2.outputs import FileOutput
from gpiozero import Servo

from classify import classify_pil

SERVO_PIN = 17
PORT = 8000

# wider pulse range = big, full SG90 swing (default range is too subtle)
servo = Servo(SERVO_PIN, min_pulse_width=0.0005, max_pulse_width=0.0025)


def move_servo(is_recycle):
    """Do one clear, full swing then go limp so it stops buzzing/jittering."""
    servo.value = 1 if is_recycle else -1  # full swing to the dump side
    sleep(0.8)                             # hold there so it's visible
    servo.mid()                            # back to center
    sleep(0.5)
    servo.detach()                         # cut the signal -> no more jitter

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
  r.className='thinking'; r.textContent='📸 SNAP! thinking...';
  fetch('/sort').then(x=>x.json()).then(d=>{
    r.className = d.is_recycle ? 'recycle' : 'trash';
    r.textContent = (d.is_recycle?'♻️ RECYCLE':'🗑️ TRASH') +
                    ' — '+d.label+' ('+Math.round(d.score*100)+'%)';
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
            self.send_header("Content-Type",
                             "multipart/x-mixed-replace; boundary=FRAME")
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
            # grab the current frame straight from the camera and classify it
            image = picam2.capture_image("main")
            label, score, is_recycle = classify_pil(image)
            print(f"SORT -> {label} ({score:.0%}) "
                  f"{'RECYCLE' if is_recycle else 'TRASH'}")
            move_servo(is_recycle)
            data = json.dumps({"label": label, "score": score,
                               "is_recycle": is_recycle}).encode()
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
    classify_pil(Image.new("RGB", (224, 224)))  # preload so first SORT is fast

    picam2 = Picamera2()
    picam2.configure(picam2.create_video_configuration(main={"size": (640, 480)}))
    picam2.start_recording(MJPEGEncoder(), FileOutput(output))
    print(f"\n  LIVE! open this on your Mac browser:  http://10.103.210.108:{PORT}\n")
    try:
        StreamingServer(("", PORT), Handler).serve_forever()
    finally:
        picam2.stop_recording()
