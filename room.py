import time
from pathlib import Path

import broadlink

CODES = Path("/etc/theater")
KEYS = ("stars_on", "stars_meteor", "stars_off", "strip_on", "strip_off")


def remote(host):
    dev = broadlink.hello(host)
    dev.auth()
    return dev


def learn(host, key):
    dev = remote(host)
    if key.startswith("stars"):
        dev.sweep_frequency()
        input("Hold the RF button until detected, release it and press Enter. ")
        if not dev.check_frequency():
            dev.cancel_sweep_frequency()
            raise RuntimeError("RF frequency not detected")
        dev.find_rf_packet()
    else:
        dev.enter_learning()
    input("Press the remote button briefly, then Enter. ")
    data = dev.check_data()
    if not data:
        raise RuntimeError("No code received")
    (CODES / key).write_bytes(data)


def lights(host, active):
    dev = remote(host)
    for key in KEYS:
        if key == "stars_meteor" and active and (CODES / key).exists():
            dev.send_data((CODES / key).read_bytes())
            time.sleep(.25)
        if key.endswith("_on" if active else "_off") and (CODES / key).exists():
            dev.send_data((CODES / key).read_bytes())
            time.sleep(.25)
