import board
from adafruit_seesaw import rotaryio, seesaw

ENCODER_ADDRESS = 0x36
BUTTON_PIN = 24 # Pin on seesaw board for button input

class RotaryEncoder:
    def __init__(self):
        self.device = seesaw.Seesaw(board.I2C(), addr=ENCODER_ADDRESS)
        self.encoder = rotaryio.IncrementalEncoder(self.device)
        self.device.pin_mode(BUTTON_PIN, self.device.INPUT_PULLUP)

    @property
    def position(self):
        return self.encoder.position

    @property
    def pressed(self):
        return not self.device.digital_read(BUTTON_PIN)