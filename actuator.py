"""Local hardware adapters. Only dedicated effects outlets are managed."""
import asyncio
import json
import logging
import os
import time
from pathlib import Path

from kasa import Discover, DeviceType

PINS = Path("/var/lib/theater/pins.json")

async def discover(cfg, parents):
    auth = {}
    if os.getenv("KASA_USERNAME"):
        auth = dict(username=os.environ["KASA_USERNAME"], password=os.environ["KASA_PASSWORD"])
    pins = json.loads(PINS.read_text()) if PINS.exists() else {}
    matched = {}
    devices = {}

    async def connect(role):
        ip = cfg["ips"][role]
        if not ip:
            raise ValueError("Missing IP for " + role)
        dev = await Discover.discover_single(ip, **auth)
        if dev is None:
            raise ConnectionError(ip)
        parents.append(dev)
        await asyncio.wait_for(dev.update(), 8)
        if dev.alias != cfg[role] or (pins and dev.mac != pins[role]["mac"]):
            raise ValueError("Unexpected device at " + ip)
        if role == "strip":
            children = {child.alias: child for child in dev.children}
            if (not dev.model.upper().startswith("HS300") or len(children) != 6
                    or set(children) != set(cfg["scents"])):
                raise ValueError("Check HS300 outlet names")
            devices.update({name: children[k] for k, name in cfg["scents"].items()})
        elif dev.device_type == DeviceType.Plug:
            devices[role] = dev
        else:
            raise ValueError("Expected plug at " + ip)
        matched[role] = dev

    if len(set(cfg["scents"].values()) | {"wind", "fog"}) != 8 or len(
            set(cfg["ips"].values())) != 3:
        raise ValueError("Expected distinct endpoints")
    results = await asyncio.gather(*(connect(k) for k in ("strip", "wind", "fog")),
                                   return_exceptions=True)
    for result in results:
        if isinstance(result, BaseException):
            await Outputs(devices).off()
            raise result
    current = {k: dict(host=d.host, mac=d.mac) for k, d in matched.items()}
    logging.info("Kasa mapping %s", current)
    tmp = PINS.with_suffix(".tmp")
    tmp.write_text(json.dumps(current))
    tmp.replace(PINS)
    return devices


class Outputs:
    def __init__(self, devices):
        self.devices = devices
        self.until = dict.fromkeys(devices, 0.)
        self.on = set()

    def pulse(self, pulses):
        now = time.monotonic()
        for key, seconds in pulses.items():
            deadline = now + seconds
            self.until[key] = max(deadline, self.until[key])

    def clear(self):
        self.until = dict.fromkeys(self.devices, 0.)

    async def switch(self, key, active):
        dev = self.devices[key]
        for attempt in range(3):
            try:
                await asyncio.wait_for(dev.turn_on() if active else dev.turn_off(), 1.5)
                return
            except Exception:
                logging.exception("Switch failure %s active=%s", key, active)
                if active or attempt == 2:
                    raise
                await asyncio.sleep(.2)

    async def off(self):
        self.clear()
        results = await asyncio.gather(*(self.switch(k, False) for k in self.devices),
                                       return_exceptions=True)
        if any(isinstance(r, BaseException) for r in results):
            raise RuntimeError("OFF not confirmed. Check physical power.")
        self.on.clear()

    async def follow(self, key):
        # A slow socket must not delay OFF on the other physical devices.
        while True:
            active = self.until[key] > time.monotonic()
            if active != (key in self.on):
                await self.switch(key, active)
                (self.on.add if active else self.on.discard)(key)
                continue
            await asyncio.sleep(.08)

    async def run(self):
        async with asyncio.TaskGroup() as group:
            for key in self.devices:
                group.create_task(self.follow(key))
