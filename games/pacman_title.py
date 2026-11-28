import time

import displayio
from adafruit_bitmap_font import bitmap_font
from adafruit_display_text import label


def show_title(display, buttons, sprite_sheet, sprite_palette):
    screen = displayio.Group()
    center_x = display.width // 2
    animation_y = display.height // 2

    # Static banner.
    banner = displayio.OnDiskBitmap("/assets/pacman/Pacmantitle.bmp")
    screen.append(displayio.TileGrid(
        banner,
        pixel_shader=banner.pixel_shader,
        x=(display.width - banner.width) // 2,
        y=48,
    ))

    left, right = 32, display.width - 32
    top, bottom = animation_y, animation_y + 80
    width = right - left
    height = bottom - top
    lap_length = 2 * (width + height)

    # Each leg stores its start, direction, and length.
    path = (
        (left, top, 1, 0, width),       # Right
        (right, top, 0, 1, height),     # Down
        (right, bottom, -1, 0, width),  # Left
        (left, bottom, 0, -1, height),  # Up
    )

    # Sprite sheet coordinates in path order: right, down, left, up.
    pacman_rows = (0, 48, 16, 32)
    ghost_columns = (0, 96, 32, 64)
    mouth_frames = (0, 1, 2, 1)
    tiles_per_row = sprite_sheet.width // 16

    def make_sprite():
        sprite = displayio.TileGrid(
            sprite_sheet,
            pixel_shader=sprite_palette,
            width=1,
            height=2,
            tile_width=16,
            tile_height=8,
        )
        screen.append(sprite)
        return sprite

    def point_on_path(distance):
        distance %= lap_length
        for direction, (x, y, dx, dy, length) in enumerate(path):
            if distance < length:
                break
            distance -= length

        return x + dx * distance, y + dy * distance, direction

    def place_sprite(sprite, distance, tick, is_ghost=False, returning=False, flashing=False):
        x, y, direction = point_on_path(distance)
        if returning:
            _, _, reverse_leg = point_on_path(distance - 1)
            direction = (reverse_leg + 2) % 4
        sprite.x = x - 8
        sprite.y = y - 8

        if is_ghost and returning:
            base_x = 160 if flashing and (tick // 3) % 2 == 0 else 128
            frame_x = base_x + ((tick // 3) % 2) * 16
            frame_y = 64
        elif is_ghost:
            frame_x = ghost_columns[direction] + ((tick // 3) % 2) * 16
            frame_y = 64  # Blinky's row.
        else:
            mouth = mouth_frames[(tick // 2) % len(mouth_frames)]
            frame_x = mouth * 16
            frame_y = 0 if mouth == 2 else pacman_rows[direction]

        tile = (frame_y // 8) * tiles_per_row + frame_x // 16
        sprite[0, 0] = tile
        sprite[0, 1] = tile + tiles_per_row

    pellet_palette = displayio.Palette(1)
    pellet_palette[0] = 0xFFD8A0
    small_dot = displayio.Bitmap(3, 3, 1)
    power_dot = displayio.Bitmap(7, 7, 1)
    power_distance = (lap_length * 3 // 4) // 16 * 16
    pellets = []
    for pellet_distance in range(16, lap_length, 16):
        bitmap = power_dot if pellet_distance == power_distance else small_dot
        x, y, _ = point_on_path(pellet_distance)
        pellet = displayio.TileGrid(
            bitmap,
            pixel_shader=pellet_palette,
            x=x - bitmap.width // 2,
            y=y - bitmap.height // 2,
        )
        screen.append(pellet)
        pellets.append((pellet_distance, pellet))

    ghost = make_sprite()
    pacman = make_sprite()
    distance = 0
    returning = False
    tick = 0
    ghost_gap = 40
    place_sprite(pacman, distance, tick)
    place_sprite(ghost, distance - ghost_gap, tick, is_ghost=True)

    font = bitmap_font.load_font("/assets/fonts/press_start_2p.bdf")
    prompt = label.Label(font, text="PRESS A TO START", color=0xFFFFFF)
    prompt.anchor_point = (0.5, 0.5)
    prompt.anchored_position = (center_x, (top + bottom) // 2)
    screen.append(prompt)

    display.root_group = screen
    display.refresh()


    now = time.monotonic()
    next_move = now + 0.08
    next_blink = now + 0.50

    while True:
        if buttons.get_button() == "A":
            return

        now = time.monotonic()
        redraw = False

        if now >= next_move:
            next_move = now + 0.08
            tick += 1

            if returning:
                distance = max(0, distance - 4)
                if distance == 0:
                    returning = False
                    for _, pellet in pellets:
                        pellet.hidden = False
            else:
                distance = min(power_distance, distance + 4)
                for pellet_distance, pellet in pellets:
                    pellet.hidden = pellet_distance <= distance
                if distance == power_distance:
                    returning = True

            place_sprite(pacman, distance, tick, returning=returning)
            place_sprite(
                ghost, distance - ghost_gap, tick,
                is_ghost=True, returning=returning,
                flashing=returning and distance <= 56,
            )
            redraw = True

        if now >= next_blink:
            next_blink = now + 0.50
            prompt.hidden = not prompt.hidden
            redraw = True

        if redraw:
            display.refresh()

        time.sleep(0.01)
