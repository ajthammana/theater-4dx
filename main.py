import argparse
import asyncio
import logging
import signal

import numpy as np
import sounddevice as sd
import yaml
from aioharmony.harmonyapi import HarmonyAPI

from actuator import Outputs, discover
from audio_engine import Detector
from room import CODES, KEYS, learn, lights


async def serve(cfg):
    if type(cfg["live"]) is not bool or type(cfg["lighting"]) is not bool or not 0 < cfg["silence_rms"] < 1:
        raise ValueError("Check live, lighting and silence_rms")
    detector = Detector(cfg)
    parents = []
    outputs = Outputs({})
    lost = asyncio.Event()
    hub = HarmonyAPI(ip_address=cfg["harmony"], protocol="WEBSOCKETS")
    hub.callbacks = hub.callbacks._replace(disconnect=lambda *args: lost.set())
    active = False
    lamp_task = None
    try:
        if cfg["live"]:
            outputs = Outputs(await discover(cfg, parents))
            await outputs.off()
        if not await asyncio.wait_for(hub.connect(), 20):
            raise ConnectionError("Harmony connection failed")
        if hub.get_activity_id(cfg["activity"]) is None:
            raise ValueError("Check Harmony activity name")
        logging.info("Live=%s, current activity=%s", cfg["live"], hub.current_activity)
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(outputs.run())
            while not lost.is_set():
                requested = hub.current_activity[1] == cfg["activity"]
                if active != requested:
                    active = requested
                    logging.info("Movie active=%s", active)
                    if active:
                        listener = tasks.create_task(detector.listen(cfg, outputs))
                    else:
                        listener.cancel()
                        outputs.clear()
                    if cfg["live"] and cfg["lighting"]:
                        if lamp_task:
                            await lamp_task
                        lamp_task = tasks.create_task(asyncio.to_thread(lights, cfg["broadlink"], active))
                await asyncio.sleep(.25)
            raise ConnectionError("Harmony disconnected")
    finally:
        try:
            await outputs.off()
        finally:
            if active and cfg["live"] and cfg["lighting"]:
                try:
                    await asyncio.to_thread(lights, cfg["broadlink"], False)
                except Exception:
                    logging.exception("Lighting shutdown failed")
            await asyncio.gather(hub.close(), *(d.disconnect() for d in parents),
                                 return_exceptions=True)


async def main(cfg):
    task = asyncio.create_task(serve(cfg))
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, lambda: None if task.cancelling() else task.cancel())
    try:
        await task
    except asyncio.CancelledError:
        pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--learn", choices=KEYS)
    modes.add_argument("--inputs", action="store_true")
    modes.add_argument("--levels", action="store_true")
    args = parser.parse_args()
    if args.inputs:
        print(sd.query_devices())
    else:
        config = yaml.safe_load((CODES / "config.yaml").read_text())
        if args.levels:
            with sd.InputStream(device=config["input"], channels=config["channels"],
                                samplerate=16000, dtype="float32") as stream:
                for _ in range(5):
                    data, overflow = stream.read(16000)
                    mono = data.mean(axis=1)
                    rms = np.sqrt(np.mean(mono * mono))
                    peak = np.abs(data).max()
                    print(f"RMS {rms:.5f}  Peak {peak:.4f}  "
                          f"Gate {'open' if rms >= config['silence_rms'] else 'closed'}  "
                          f"Near clip {peak >= .999}  Overflow {overflow}", flush=True)
        elif args.learn:
            learn(config["broadlink"], args.learn)
        else:
            asyncio.run(main(config))
