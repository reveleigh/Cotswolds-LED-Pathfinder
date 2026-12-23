import sys
try:
    import asyncio
except ImportError:
    import uasyncio as asyncio
    sys.modules["asyncio"] = asyncio
import gc
import machine
import mm_wlan
from microdot import Microdot
from cotswolds import towns
from dijkstras_threading_webserver import dijkstras, astar, auto_cycle, clear_strip, set_speed, get_speed, set_brightness, get_brightness, set_theme

try:
    import secrets
except ImportError:
    secrets = None

ssid = getattr(secrets, "WIFI_SSID", "Wifi name") if secrets else "Wifi name"
password = getattr(secrets, "WIFI_PASS", "password") if secrets else "password"

try:
    mm_wlan.connect_to_network(ssid, password)
    if secrets and getattr(secrets, "STATIC_IP", None):
        mm_wlan.wlan.ifconfig((
            secrets.STATIC_IP,
            getattr(secrets, "SUBNET_MASK", "255.255.255.0"),
            getattr(secrets, "GATEWAY_IP", "192.168.50.1"),
            getattr(secrets, "GATEWAY_IP", "192.168.50.1"),
        ))
        print("Static IP configured:", mm_wlan.wlan.ifconfig())
    print("Connected to Wi-Fi!")
except Exception as e:
    print("Error connecting to Wi-Fi:", e)

MODE = 3  # 0=off, 1=dijkstra, 2=astar, 3=auto_cycle
_mode_gen = 0


def set_mode(m):
    global MODE, _mode_gen
    MODE = m
    _mode_gen += 1


async def led_worker():
    clear_strip()
    while True:
        gen = _mode_gen
        if MODE == 1:
            await dijkstras(towns, lambda g=gen: _mode_gen != g or MODE != 1)
        elif MODE == 2:
            await astar(towns, lambda g=gen: _mode_gen != g or MODE != 2)
        elif MODE == 3:
            await auto_cycle(towns, lambda g=gen: _mode_gen != g or MODE != 3)
        else:
            clear_strip()
            while _mode_gen == gen:
                await asyncio.sleep_ms(100)


app = Microdot()


@app.route("/")
async def index(request):
    return "Hello, from Cotswolds LED Pathfinder"


@app.route("/dijkstra")
async def route_dijkstra(request):
    if "speed" in request.args:
        try:
            set_speed(float(request.args["speed"]))
        except ValueError:
            pass
    set_mode(1)
    return {"ok": True, "mode": "dijkstra", "speed": get_speed()}


@app.route("/astar")
async def route_astar(request):
    if "speed" in request.args:
        try:
            set_speed(float(request.args["speed"]))
        except ValueError:
            pass
    set_mode(2)
    return {"ok": True, "mode": "astar", "speed": get_speed()}


@app.route("/auto")
async def route_auto(request):
    set_mode(3)
    return {"ok": True, "mode": "auto", "speed": get_speed()}


@app.route("/speed")
async def route_speed(request):
    raw = request.args.get("value", "1.0")
    try:
        set_speed(float(raw))
    except ValueError:
        return {"ok": False, "error": "Invalid speed"}, 400
    return {"ok": True, "speed": get_speed()}


@app.route("/brightness")
async def route_brightness(request):
    raw = request.args.get("value", "200")
    try:
        set_brightness(int(float(raw)))
    except ValueError:
        return {"ok": False, "error": "Invalid brightness"}, 400
    return {"ok": True, "brightness": get_brightness()}


@app.route("/theme")
async def route_theme(request):
    algo = request.args.get("algo", "dijkstra")
    preset = request.args.get("preset", "gold")
    if not set_theme(algo, preset):
        return {"ok": False, "error": "Unknown preset"}, 400
    if (algo == "dijkstra" and MODE == 1) or (algo == "astar" and MODE == 2):
        set_mode(MODE)
    return {"ok": True, "algo": algo, "preset": preset}


@app.route("/off")
async def route_off(request):
    set_mode(0)
    clear_strip()
    return {"ok": True, "mode": "off"}


@app.route("/memory")
async def route_memory(request):
    return {"ok": True, "mem_free": gc.mem_free()}


@app.route("/ota", methods=["POST"])
async def ota_update(request):
    expected = getattr(secrets, "WEBREPL_PASS", None) if secrets else None
    provided = request.headers.get("X-OTA-Key")
    if not expected or provided != expected:
        return {"ok": False, "error": "Unauthorized"}, 401

    filename = request.args.get("file", "main.py").lstrip("/")
    if not filename or "/" in filename or ".." in filename:
        return {"ok": False, "error": "Invalid filename"}, 400

    with open(filename, "wb") as f:
        f.write(request.body)

    if request.args.get("reset") == "1":
        async def _delayed_reset():
            await asyncio.sleep_ms(400)
            machine.reset()
        asyncio.create_task(_delayed_reset())

    return {"ok": True, "file": filename, "bytes": len(request.body)}


async def main():
    asyncio.create_task(led_worker())
    await app.start_server(host="0.0.0.0", port=80)


asyncio.run(main())
