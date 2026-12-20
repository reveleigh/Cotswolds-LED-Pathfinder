from microdot import Microdot, Response
import mm_wlan
import gc
import _thread
import time
from machine import Pin
from dijkstras_threading_webserver import dijkstras, clear_strip
from cotswolds import towns

def astar():
  while True:
    if stop_threads:
      break
    # Placeholder text for now
    print("A* running")
    time.sleep(1)

def off():
  #Turn off all LEDs
  print("Turning off all LEDs")
  clear_strip()

# Threading variables
stop_threads = False  # Global flag to signal threads to stop
threads = []  # List to keep track of running threads

# Call back to get status of stop_threads
def stop_callback():
    return stop_threads


try:
  import secrets
except ImportError:
  secrets = None

# Wi-Fi credentials (falls back to placeholder when secrets.py is absent)
ssid = getattr(secrets, 'WIFI_SSID', 'Wifi name') if secrets else 'Wifi name'
password = getattr(secrets, 'WIFI_PASS', 'password') if secrets else 'password'

app = Microdot()

# Connect to Wi-Fi with logging
try:
  mm_wlan.connect_to_network(ssid, password)
  if secrets and getattr(secrets, 'STATIC_IP', None):
    mm_wlan.wlan.ifconfig((
      secrets.STATIC_IP,
      getattr(secrets, 'SUBNET_MASK', '255.255.255.0'),
      getattr(secrets, 'GATEWAY_IP', '192.168.50.1'),
      getattr(secrets, 'GATEWAY_IP', '192.168.50.1'),
    ))
    print("Static IP configured:", mm_wlan.wlan.ifconfig())
  print("Connected to Wi-Fi!")  # Log success
except Exception as e:
  print(f"Error connecting to Wi-Fi: {e}")  # Log error

@app.route('/')
def index(request):
    return 'Hello, from Pico'

@app.route('/dijkstra')
def route_a(request):
  global stop_threads, threads
  stop_threads = True 
  if threads:
    time.sleep(0.3)
    threads.clear()
  stop_threads = False 
  threads.append(_thread.start_new_thread(dijkstras, (towns, stop_callback)))
  return "Dijkstra started", 200

@app.route('/astar')
def route_b(request):
  global stop_threads, threads
  stop_threads = True
  if threads:
    time.sleep(0.3)
    threads.clear()
  stop_threads = False
  threads.append(_thread.start_new_thread(astar, ()))
  return "A* Algorithm running", 200

@app.route('/off')
def route_c(request):
  global stop_threads, threads
  stop_threads = True
  if threads:
    time.sleep(0.3)
    threads.clear()
  off()
  return "All LEDs off", 200

@app.route('/memory')
def memory(request):
    response = '<h1>Free Memory={} bytes</hi>'.format(gc.mem_free())
    return response, {'Content-Type': 'text/html'}

app.run(port=80)