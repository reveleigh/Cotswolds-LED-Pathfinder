try:
    import asyncio
except ImportError:
    import uasyncio as asyncio
from cotswolds import towns
import utime
import random
from neopixel import Neopixel

MAX_RGB_SUM = 28000  # ~1200 mA total budget
MAX_BRIGHTNESS = 200
USER_BRIGHTNESS = 20  # 10% default on boot


def set_brightness(val):
    global USER_BRIGHTNESS
    USER_BRIGHTNESS = max(10, min(MAX_BRIGHTNESS, int(val)))
    strip.show()


def get_brightness():
    return USER_BRIGHTNESS


_orig_show = Neopixel.show
def _safe_show(self):
    pixels = self.pixels
    total_rgb = 0
    for pv in pixels:
        total_rgb += (pv & 0xFF) + ((pv >> 8) & 0xFF) + ((pv >> 16) & 0xFF) + ((pv >> 24) & 0xFF)

    scale_256 = (USER_BRIGHTNESS * 256) // MAX_BRIGHTNESS
    if total_rgb > 0 and ((total_rgb * scale_256) >> 8) > MAX_RGB_SUM:
        scale_256 = (MAX_RGB_SUM * 256) // total_rgb

    if scale_256 >= 255:
        _orig_show(self)
        return

    scaled = [
        (((pv & 0xFF) * scale_256) >> 8)
        | (((((pv >> 8) & 0xFF) * scale_256) >> 8) << 8)
        | (((((pv >> 16) & 0xFF) * scale_256) >> 8) << 16)
        | (((((pv >> 24) & 0xFF) * scale_256) >> 8) << 24)
        for pv in pixels
    ]
    cut = 0 if self.W_in_mode else 8
    sm_put = self.sm.put
    for pv in scaled:
        sm_put(pv, cut)
    utime.sleep(self.delay)
Neopixel.show = _safe_show

numpix = 145
strip = Neopixel(numpix, 0, 22, "GRB")
strip.brightness(200)
SPEED = 1.0

THEME_PRESETS = {
    "red": ((255, 0, 0), (10, 0, 0)),
    "gold": ((255, 165, 0), (12, 7, 0)),
    "amber": ((255, 95, 0), (12, 4, 0)),
    "magenta": ((180, 0, 255), (8, 0, 12)),
    "emerald": ((0, 180, 50), (0, 5, 1)),
    "cyan": ((0, 140, 255), (0, 4, 15)),
    "teal": ((0, 220, 180), (0, 8, 6)),
    "indigo": ((80, 60, 255), (3, 2, 14)),
    "lime": ((120, 255, 0), (4, 10, 0)),
    "coral": ((255, 40, 100), (12, 1, 4)),
}
DIJKSTRA_THEMES = ["amber", "gold", "red", "magenta", "emerald"]
ASTAR_THEMES = ["cyan", "teal", "indigo", "lime", "coral"]
DIJKSTRA_THEME = "amber"
ASTAR_THEME = "cyan"


def set_theme(algo, preset):
    global DIJKSTRA_THEME, ASTAR_THEME
    if preset not in THEME_PRESETS:
        return False
    if algo == "astar":
        ASTAR_THEME = preset
    else:
        DIJKSTRA_THEME = preset
    return True


def set_speed(val):
    global SPEED
    SPEED = max(0.25, min(8.0, float(val)))


def get_speed():
    return SPEED


def clear_strip():
    for i in range(numpix):
        strip[i] = (0, 0, 0)
    strip.show()


def _wheel(pos):
    pos = pos & 255
    if pos < 85:
        return (255 - pos * 3, pos * 3, 0)
    if pos < 170:
        pos -= 85
        return (0, 255 - pos * 3, pos * 3)
    pos -= 170
    return (pos * 3, 0, 255 - pos * 3)


async def animate_path_rainbow(path_towns, stop_callback, duration_ms=2800):
    for i in range(numpix):
        strip[i] = (0, 0, 0)
    elapsed = 0
    phase = 0
    n_towns = max(1, len(path_towns))
    while elapsed < duration_ms:
        if stop_callback():
            return
        for idx, town in enumerate(path_towns):
            hue = (phase + (idx * 256) // n_towns) & 255
            rgb = _wheel(hue)
            for led in town.leds:
                strip[led] = rgb
        strip.show()
        await asyncio.sleep_ms(35)
        elapsed += 35
        phase = (phase + 10) & 255

    for town in path_towns:
        for led in town.leds:
            strip[led] = (255, 255, 255)
    strip.show()


async def _sleep_interruptible(seconds, stop_callback, use_speed=True):
    effective = (seconds / SPEED) if use_speed else seconds
    steps = max(1, int(effective / 0.05))
    for _ in range(steps):
        if stop_callback():
            return True
        await asyncio.sleep_ms(50)
    return stop_callback()


async def fade(fade_type, town, stop_callback, start_town=None, end_town=None, visited_rgb=(255, 0, 0), base_rgb=(10, 0, 0)):
    if town != start_town and town != end_town and start_town is not None:
        if fade_type == "in":
            start_r, start_g, start_b = visited_rgb if town.visited else base_rgb
            end_r, end_g, end_b = 255, 255, 255
        elif fade_type == "out":
            start_r, start_g, start_b = 255, 255, 255
            end_r, end_g, end_b = visited_rgb if town.visited else base_rgb
        elif fade_type == "neighbour_in" and not town.visited:
            start_r, start_g, start_b = base_rgb
            end_r, end_g, end_b = visited_rgb
        elif fade_type == "neighbour_out" and not town.visited:
            start_r, start_g, start_b = visited_rgb
            end_r, end_g, end_b = base_rgb
        else:
            return
    elif fade_type == "terminal":
        start_r, start_g, start_b = base_rgb
        end_r, end_g, end_b = 255, 255, 255
    else:
        return

    spd = SPEED
    steps = 50 if spd < 1.0 else max(6, int(50 / spd))
    delay_ms = max(15, int(20 / spd)) if spd < 1.0 else (20 if spd <= 4.0 else 15)
    for i in range(steps + 1):
        if stop_callback():
            return
        r = int(start_r + (end_r - start_r) * (i / steps))
        g = int(start_g + (end_g - start_g) * (i / steps))
        b = int(start_b + (end_b - start_b) * (i / steps))
        for led in town.leds:
            strip[led] = (r, g, b)
        strip.show()
        await asyncio.sleep_ms(delay_ms)


def pick_towns(towns_list):
    town1 = random.choice(towns_list)
    town2 = random.choice(towns_list)
    while town2 == town1:
        town2 = random.choice(towns_list)
    return town1, town2


def get_distance(town1, town2):
    return ((town1.x - town2.x) ** 2 + (town1.y - town2.y) ** 2) ** 0.5


def get_smallest_f(towns_list):
    smallest_val = 999999
    smallest_town = None
    for town in towns_list:
        if not town.visited and town.f < smallest_val:
            smallest_val = town.f
            smallest_town = town
    return smallest_town


async def pathfind(towns_list, stop_callback, use_astar=False, theme_override=None, once=False):
    while not stop_callback():
        theme_name = theme_override or (ASTAR_THEME if use_astar else DIJKSTRA_THEME)
        visited_rgb, base_rgb = THEME_PRESETS.get(theme_name, ((0, 140, 255), (0, 4, 15)))
        for town in towns_list:
            town.visited = False
            town.distance = 999999
            town.f = 999999
            town.previous = None

        for i in range(numpix):
            strip[i] = base_rgb
        strip.show()

        start_town, end_town = pick_towns(towns_list)
        start_town.distance = 0
        start_town.f = get_distance(start_town, end_town) if use_astar else 0

        if await _sleep_interruptible(1, stop_callback):
            return
        await fade("terminal", start_town, stop_callback, visited_rgb=visited_rgb, base_rgb=base_rgb)
        if stop_callback():
            return
        await fade("terminal", end_town, stop_callback, visited_rgb=visited_rgb, base_rgb=base_rgb)
        if await _sleep_interruptible(1, stop_callback):
            return

        current_town = start_town
        while current_town is not None and not stop_callback():
            current_path = []
            stepping_town = current_town
            current_path.append(stepping_town)
            while stepping_town.previous:
                current_path.append(stepping_town.previous)
                stepping_town = stepping_town.previous
            current_path.reverse()

            for town in current_path:
                if stop_callback():
                    return
                await fade("in", town, stop_callback, start_town, end_town, visited_rgb, base_rgb)
            current_path.reverse()

            if current_town == end_town:
                route = list(reversed(current_path))
                await animate_path_rainbow(route, stop_callback, duration_ms=2800)
                if await _sleep_interruptible(2, stop_callback, use_speed=False):
                    return
                break

            for neighbour in current_town.neighbours:
                if stop_callback():
                    return
                if not neighbour.visited:
                    await fade("neighbour_in", neighbour, stop_callback, start_town, end_town, visited_rgb, base_rgb)

            for neighbour in current_town.neighbours:
                if not neighbour.visited:
                    new_g = current_town.distance + get_distance(current_town, neighbour)
                    if neighbour.distance > new_g:
                        neighbour.distance = new_g
                        neighbour.f = new_g + (get_distance(neighbour, end_town) if use_astar else 0)
                        neighbour.set_previous(current_town)

            current_town.visited = True

            for neighbour in current_town.neighbours:
                if stop_callback():
                    return
                if not neighbour.visited:
                    await fade("neighbour_out", neighbour, stop_callback, start_town, end_town, visited_rgb, base_rgb)

            for town in current_path:
                if stop_callback():
                    return
                await fade("out", town, stop_callback, start_town, end_town, visited_rgb, base_rgb)
            if await _sleep_interruptible(1, stop_callback):
                return

            current_town = get_smallest_f(towns_list)

        if once:
            return


async def dijkstras(towns_list, stop_callback):
    await pathfind(towns_list, stop_callback, use_astar=False)


async def astar(towns_list, stop_callback):
    await pathfind(towns_list, stop_callback, use_astar=True)


async def auto_cycle(towns_list, stop_callback):
    while not stop_callback():
        for d_theme in DIJKSTRA_THEMES:
            for a_theme in ASTAR_THEMES:
                if stop_callback():
                    return
                await pathfind(towns_list, stop_callback, use_astar=False, theme_override=d_theme, once=True)
                if stop_callback():
                    return
                await pathfind(towns_list, stop_callback, use_astar=True, theme_override=a_theme, once=True)
