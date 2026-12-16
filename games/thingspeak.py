"""Optional ThingSpeak score upload and public leaderboard retrieval."""
import os

_session = None


def _connect():
    global _session
    import adafruit_requests
    import socketpool
    import ssl
    import wifi

    if not wifi.radio.connected:
        ssid = os.getenv("CIRCUITPY_WIFI_SSID")
        password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
        if not ssid or password is None:
            return None
        wifi.radio.connect(ssid, password, timeout=5)
    if _session is None:
        _session = adafruit_requests.Session(
            socketpool.SocketPool(wifi.radio), ssl.create_default_context()
        )
    return _session


def publish_round(score):
    key = os.getenv("THINGSPEAK_WRITE_KEY")
    if not key:
        return
    try:
        session = _connect()
        if session is None:
            print("ThingSpeak: configure Wi-Fi in settings.toml")
            return
        headers = {
            "THINGSPEAKAPIKEY": key,
            "Content-Type": "application/x-www-form-urlencoded",
        }
        with session.post(
            "https://api.thingspeak.com/update",
            data="field1={}".format(score),
            headers=headers,
            timeout=5,
        ) as response:
            if response.status_code == 200 and int(response.text.strip()) > 0:
                print("ThingSpeak: score uploaded")
            else:
                print("ThingSpeak: upload rejected", response.status_code)
    except (OSError, RuntimeError, ValueError, ImportError):
        print("ThingSpeak: upload unavailable")


def fetch_scores():
    channel = os.getenv("THINGSPEAK_CHANNEL_ID")
    if not channel or not str(channel).isdigit():
        return None
    try:
        session = _connect()
        if session is None:
            return None
        url = "https://api.thingspeak.com/channels/{}/fields/1.json?results=50".format(channel)
        with session.get(url, timeout=5) as response:
            if response.status_code != 200:
                return None
            entries = response.json().get("feeds", [])
        scores = []
        for entry in entries:
            try:
                scores.append(int(entry["field1"]))
            except (KeyError, TypeError, ValueError):
                continue
        scores.sort(reverse=True)
        return scores[:5]
    except (OSError, RuntimeError, ValueError, ImportError):
        print("ThingSpeak: using local scores")
        return None
