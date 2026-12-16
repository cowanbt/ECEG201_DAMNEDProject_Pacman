import time
from hardware.rotary_encoder import RotaryEncoder

encoder = RotaryEncoder()
last_position = encoder.position
last_pressed = encoder.pressed

print("Turn the knob or press it. Ctrl+C to stop.")

while True:
    position = encoder.position
    pressed = encoder.pressed

    if position != last_position:
        print("Position:", position, "Delta:", position - last_position)
        last_position = position

    if pressed != last_pressed:
        print("Button:", "pressed" if pressed else "released")
        last_pressed = pressed

    time.sleep(0.02)