import time

import displayio
from adafruit_bitmap_font import bitmap_font
from adafruit_display_text import label


def show_title(
    display, buttons, sprite_sheet, sprite_palette, open_settings=None, open_scores=None
):
    screen = displayio.Group()
    center_x = display.width // 2
    animation_y = display.height // 2

    # Static banner.
    banner = displayio.OnDiskBitmap("/assets/pacman/Pacmantitle.bmp")
    screen.append(displayio.TileGrid(
        banner,
        pixel_shader=banner.pixel_shader,
        x=(display.width - banner.width) // 2,
        y=32 if open_scores is not None else 48,
    ))

    left, right = 32, display.width - 32
    top, bottom = animation_y, animation_y + 80
    if open_scores is not None:
        left, right = 24, display.width - 24
        top = animation_y - 12
        bottom = display.height - 20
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
    options = []
    option_names = ("PLAY", "SETTINGS", "SCORES")
    selected = 0
    if open_scores is not None:
        for index, name in enumerate(option_names):
            item = centered_label(font, name, center_x, top + 24 + index * 20)
            options.append(item)
            screen.append(item)
        options[0].text = "> PLAY <"
        options[0].color = 0xFFD8A0
        screen.append(centered_label(font, "UP/DOWN  A:SELECT", center_x, bottom - 19, 0x9EB2CE))
    else:
        prompt = centered_label(font, "PRESS A TO START", center_x, (top + bottom) // 2)
        screen.append(prompt)
    if open_settings is not None and not options:
        settings_hint = label.Label(font, text="B: SETTINGS", color=0xFFD8A0)
        settings_hint.anchor_point = (0.5, 0.5)
        settings_hint.anchored_position = (center_x, (top + bottom) // 2 + 18)
        screen.append(settings_hint)

    display.root_group = screen
    display.refresh()


    now = time.monotonic()
    next_move = now + 0.08
    next_blink = now + 0.50

    while True:
        button = buttons.get_button()
        if button == "A" and (not options or selected == 0):
            return
        redraw = False
        if options and button in ("UP", "DOWN"):
            options[selected].text = option_names[selected]
            options[selected].color = 0xFFFFFF
            selected = (selected + (-1 if button == "UP" else 1)) % len(options)
            options[selected].text = "> " + option_names[selected] + " <"
            options[selected].color = 0xFFD8A0
            redraw = True
        elif (button == "B" or (button == "A" and selected == 1)) and open_settings is not None:
            open_settings(font)
            display.root_group = screen
            redraw = True
        elif button == "A" and options and selected == 2:
            open_scores(font)
            display.root_group = screen
            redraw = True

        now = time.monotonic()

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

        if not options and now >= next_blink:
            next_blink = now + 0.50
            prompt.hidden = not prompt.hidden
            redraw = True

        if redraw:
            display.refresh()

        time.sleep(0.01)


def centered_label(font, text, x, y, color=0xFFFFFF):
    item = label.Label(font, text=text, color=color)
    item.anchor_point = (0.5, 0.5)
    item.anchored_position = (x, y)
    return item


def show_scores(display, buttons, font, scores, source="LOCAL"):
    screen = displayio.Group()
    left = (display.width - 248) // 2
    middle = display.width // 2
    palette = displayio.Palette(5)
    for index, color in enumerate((0x101F3A, 0x345482, 0x192C4E, 0x22395F, 0xFF872B)):
        palette[index] = color

    def block(x, y, width, height, color):
        bitmap = displayio.Bitmap(width, height, len(palette))
        bitmap.fill(color)
        screen.append(displayio.TileGrid(bitmap, pixel_shader=palette, x=x, y=y))

    block(left, 18, 248, 192, 0)
    block(left, 18, 248, 2, 4)
    screen.append(centered_label(font, "BISON HIGH SCORES", middle + 18, 37, 0xFFB362))
    bison = make_bison_badge(left + 19, 29)
    screen.append(bison)
    block(left + 12, 52, 224, 2, 1)
    screen.append(centered_label(font, "RANK", left + 40, 66, 0xA9BCD8))
    screen.append(centered_label(font, "SCORE", left + 193, 66, 0xA9BCD8))

    for rank in range(5):
        y = 77 + rank * 24
        block(left + 12, y, 224, 21, 2 + rank % 2)
        rank_color = 0xFFB362 if rank == 0 else 0xA9BCD8
        screen.append(centered_label(font, "{:02d}".format(rank + 1), left + 40, y + 10, rank_color))
        value = str(scores[rank]) if rank < len(scores) else "---"
        score = label.Label(font, text=value, color=0xFFFFFF)
        score.anchor_point = (1.0, 0.5)
        score.anchored_position = (left + 224, y + 10)
        screen.append(score)

    screen.append(centered_label(font, source + "    A/B: BACK", middle, 224, 0xA9BCD8))
    display.root_group = screen
    display.refresh()
    phase = 0
    next_step = time.monotonic() + 0.2
    bounce = (0, -1, -2, -1)
    while buttons.get_button() not in ("A", "B"):
        now = time.monotonic()
        if now >= next_step:
            phase = (phase + 1) % len(bounce)
            bison.y = 29 + bounce[phase]
            display.refresh()
            next_step = now + 0.2
        time.sleep(0.02)


def make_bison_badge(x, y):
    art = (
        "......................",
        "........#####.........",
        "......#########.......",
        "....+#############....",
        "...+###############+..",
        "..#####.############..",
        ".###################..",
        ".##################...",
        "..#################...",
        "....###.........##....",
        "....##..........##....",
        "....##..........##....",
    )
    palette = displayio.Palette(3)
    palette.make_transparent(0)
    palette[1] = 0xFF872B
    palette[2] = 0xFFF0C7
    bitmap = displayio.Bitmap(len(art[0]), len(art), len(palette))
    for row, pixels in enumerate(art):
        for column, pixel in enumerate(pixels):
            if pixel != ".":
                bitmap[column, row] = 1 if pixel == "#" else 2
    return displayio.TileGrid(bitmap, pixel_shader=palette, x=x, y=y)


def show_how_to_play(display, buttons, font, sprite_sheet, sprite_palette):
    screen = displayio.Group()
    center = display.width // 2
    guide = displayio.Group()
    screen.append(guide)
    guide.append(centered_label(font, "STEER WITH BUTTONS OR TILT", center, 51))
    guide.append(centered_label(font, "EAT ALL DOTS", center, 70))
    guide.append(centered_label(font, "POWER PELLETS TURN GHOSTS BLUE", center, 89))

    guides = (
        ("BLINKY", "Chases you directly", 0xFF7474),
        ("PINKY", "Aims ahead of you", 0xFFA4D7),
        ("INKY", "Aims with Blinky", 0x71E7F2),
        ("CLYDE", "Retreats when close", 0xFFB362),
    )
    for index, (name, detail, color) in enumerate(guides):
        y = 111 + index * 46
        icon = displayio.Group(scale=2, x=center - 113, y=y)
        sprite = displayio.TileGrid(
            sprite_sheet, pixel_shader=sprite_palette,
            width=1, height=2, tile_width=16, tile_height=8,
        )
        tiles_per_row = sprite_sheet.width // 16
        tile = (64 + index * 16) // 8 * tiles_per_row
        sprite[0, 0] = tile
        sprite[0, 1] = tile + tiles_per_row
        icon.append(sprite)
        guide.append(icon)

        for text, text_y, text_color in ((name, y + 8, color), (detail, y + 24, 0xFFFFFF)):
            item = label.Label(font, text=text, color=text_color)
            item.anchor_point = (0, 0.5)
            item.anchored_position = (center - 65, text_y)
            guide.append(item)

    footer_y = display.height - 29
    black = displayio.Palette(1)
    black[0] = 0x000000
    for y, height in ((0, 37), (footer_y, 29)):
        mask = displayio.Bitmap(display.width, height, 1)
        screen.append(displayio.TileGrid(mask, pixel_shader=black, y=y))
    screen.append(centered_label(font, "HOW TO PLAY", center, 18, 0xFFB362))
    screen.append(centered_label(font, "UP/DOWN: SCROLL   A/B: BACK", center, footer_y + 14, 0xA9BCD8))

    scroll = 0
    max_scroll = max(0, 111 + (len(guides) - 1) * 46 + 38 - footer_y)
    display.root_group = screen
    display.refresh()
    while True:
        button = buttons.get_button()
        if button in ("A", "B"):
            return
        if button in ("UP", "DOWN"):
            step = -26 if button == "UP" else 26
            scroll = max(0, min(max_scroll, scroll + step))
            guide.y = -scroll
            display.refresh()
        time.sleep(0.02)


def show_tilt_test(display, buttons, font, controller):
    screen = displayio.Group()
    center = display.width // 2
    screen.append(centered_label(font, "TILT TEST", center, 36, 0xFFB362))
    screen.append(centered_label(font, "HOLD STEADY, THEN PRESS A", center, 69))
    screen.append(centered_label(font, "TILT TO CHECK DIRECTION", center, 90))
    reading = centered_label(font, "", center, 126, 0xFFD8A0)
    status = centered_label(font, "", center, 158, 0xA9BCD8)
    screen.append(reading)
    screen.append(status)
    screen.append(centered_label(font, "A: CALIBRATE   B: BACK", center, 209))
    calibrated = False
    display.root_group = screen
    while True:
        button = buttons.get_button()
        if button == "B":
            return calibrated
        direction = "SENSOR UNAVAILABLE"
        message = ""
        if controller is not None:
            try:
                if button == "A":
                    controller.calibrate()
                    calibrated = True
                direction = controller.get_direction() or "NEUTRAL"
                message = "NEUTRAL SET" if calibrated else "PRESS A TO SET NEUTRAL"
            except OSError:
                message = "CHECK SENSOR CONNECTION"
        if reading.text != direction or status.text != message:
            reading.text = direction
            status.text = message
            display.refresh()
        time.sleep(0.04)


def show_settings(
    display, buttons, font, tilt, difficulty, difficulty_names,
    sprite_sheet, sprite_palette, open_tilt_test, encoder=None
):
    choices = displayio.Group()
    rows = []
    for index, text in enumerate((
        "SETTINGS", "", "", "TILT TEST", "HOW TO PLAY",
        "", "KNOB OR BUTTONS", "B: DONE",
    )):
        item = label.Label(font, text=text, color=0xFFFFFF)
        item.anchor_point = (0.5, 0.5)
        item.anchored_position = (display.width // 2, display.height // 2 - 83 + index * 23)
        choices.append(item)
        rows.append(item)

    selected = 0

    last_position = encoder.position if encoder is not None else 0
    last_pressed = encoder.pressed if encoder is not None else False
    descriptions = (
        "CHOOSE HOW PAC-MAN MOVES",
        "ADJUST GHOST SPEED",
        "SET NEUTRAL AND CHECK TILT",
        "CONTROLS AND GHOST GUIDE",
    )
    def read_menu_button():
        nonlocal encoder, last_position, last_pressed

        button = buttons.get_button()
        if encoder is None:
            return button

        try:
            position = encoder.position
            pressed = encoder.pressed
        except OSError:
            encoder = None
            return button

        delta = position - last_position
        new_press = pressed and not last_pressed
        last_position = position
        last_pressed = pressed

        if button is not None:
            return button
        if new_press:
            return "RIGHT" if selected in (0, 1) else "A"
        if delta:
            return "DOWN" if delta < 0 else "UP"
        return None

    display.root_group = choices
    while True:
        rows[1].text = "INPUT: " + ("TILT" if tilt else "BUTTONS")
        rows[2].text = "GHOSTS: " + difficulty_names[difficulty]
        rows[5].text = descriptions[selected]
        for index in range(4):
            rows[index + 1].color = 0xFFD8A0 if selected == index else 0xFFFFFF
        display.refresh()

        button = read_menu_button()
        while button is None:
            time.sleep(0.02)
            button = read_menu_button()
        if button == "A" and selected == 2:
            open_tilt_test(font)
            display.root_group = choices
        elif button == "A" and selected == 3:
            show_how_to_play(display, buttons, font, sprite_sheet, sprite_palette)
            display.root_group = choices
        elif button in ("A", "B"):
            return tilt, difficulty
        elif button in ("UP", "DOWN"):
            selected = (selected + (-1 if button == "UP" else 1)) % 4
        elif button in ("LEFT", "RIGHT"):
            if selected == 0:
                tilt = not tilt
            elif selected == 1:
                step = -1 if button == "LEFT" else 1
                difficulty = (difficulty + step) % len(difficulty_names)
