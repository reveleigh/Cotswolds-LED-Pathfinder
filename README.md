# Cotswolds LED Pathfinder

This project showcases the power of pathfinding algorithms in a visually captivating way. Using a Raspberry Pi Pico W and an array of LEDs, it brings to life a simplified map of the Cotswolds, a picturesque region in England known for its charming villages and rolling hills.

The project dynamically demonstrates Dijkstra's algorithm, a classic method for finding the shortest path between two points in a network. Watch as the LEDs illuminate the optimal route between different towns in the Cotswolds, providing a mesmerising display of computational problem-solving.

[![Cotswolds LED Pathfinder](Dijkstras.png)](https://youtu.be/ZBqJBapf_Ss)

### Note: you only need main.py, cotwolds.py and neopixel.py to run the project. The other files are for development purposes.

**Watch the Cotswolds LED Pathfinder in action:**
[YouTube](https://youtu.be/ZBqJBapf_Ss)

**Read the full project write-up:** [Link to project write-up](https://russelleveleigh.medium.com/taking-dijkstras-shortest-path-through-the-cotswolds-ca23e88576e8?sk=58777b8d94ad9ae4f21a0f120b10fcb9)

## Features

- **Interactive Visualisation:** See Dijkstra's algorithm in action as the LEDs trace the shortest path between randomly selected towns.
- **Abstracted Map:** The Cotswolds are represented by a network of interconnected towns, each with its own set of LEDs.
- **Dynamic LED Display:** The LEDs dynamically illuminate to highlight the current town, its neighbours, and the calculated path, creating a captivating visual experience.
- **Educational Tool:** Provides a tangible and engaging way to learn about graph theory and pathfinding algorithms.

## How it Works

The project utilises a Raspberry Pi Pico W to run the core logic and control the LED display. The Cotswolds map is defined in the code as a series of interconnected towns, and Dijkstra's algorithm is employed to determine the shortest path between them. The LEDs then illuminate in a sequence to visually represent the algorithm's progress and the final solution.

## Purpose

This project is designed to be a captivating demonstration of Dijkstra's algorithm, bringing a classic computer science concept to life through an interactive and visually engaging display. It serves as both an educational tool and an artistic exploration of pathfinding and the beauty of the Cotswolds.

---

## Classroom Gateway Mode (Optional)

I originally built this project to broadcast its own standalone Wi-Fi access point, and it still works that way out of the box. To control all of my classroom LED projects together from my Next.js LED-Matrix portal via a Raspberry Pi Zero 2 W gateway, I added optional station (`STA_IF`) + static IP support:

1. Copy `secrets.example.py` to `secrets.py` (which is git-ignored).
2. Set `WIFI_MODE = "STA"`, your gateway SSID/password, and a `STATIC_IP` on the gateway subnet.
3. If `secrets.py` is missing (or `WIFI_MODE` is not `"STA"`), it falls back to the original standalone setup.
