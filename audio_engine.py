import asyncio
import logging
import time
from pathlib import Path

import numpy as np
import sounddevice as sd
from ai_edge_litert.interpreter import Interpreter

from classifier import Classifier

ROOT = Path(__file__).resolve().parent / "models"
HOP = 7680


class Detector:
    def __init__(self, cfg):
        self.net = Interpreter(model_path=str(ROOT / "yamnet.tflite"), num_threads=2)
        self.net.allocate_tensors()
        self.src, = self.net.get_input_details()
        self.dst, = self.net.get_output_details()
        self.size = int(np.prod(self.src["shape"]))
        if (self.size != 15600 or np.prod(self.dst["shape"]) != 521 or
                any(t["dtype"] != np.float32 for t in (self.src, self.dst))):
            raise ValueError("Use Google classification-tflite v1")
        self.classifier = Classifier(cfg, ROOT / "yamnet_class_map.csv")
        self.lock = asyncio.Lock()

    def predict(self, frame):
        self.net.set_tensor(self.src["index"], frame.reshape(self.src["shape"]))
        self.net.invoke()
        return self.net.get_tensor(self.dst["index"]).ravel()

    async def listen(self, cfg, outputs):
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue(maxsize=2)
        self.classifier.reset()
        audio = np.empty(0, np.float32)

        def enqueue(samples, gap, captured):
            if queue.full():
                queue.get_nowait()
                gap = True
            queue.put_nowait((samples, gap, captured))

        def callback(data, frames, timing, status):
            loop.call_soon_threadsafe(enqueue, data.copy(), bool(status), time.monotonic())

        if not cfg["input"]:
            raise ValueError("Select the USB line input")
        with sd.InputStream(device=cfg["input"], channels=cfg.get('channels', 1), samplerate=16000,
                            dtype="float32", blocksize=HOP, callback=callback):
            while True:
                chunk, gap, captured = await asyncio.wait_for(queue.get(), 4)
                if gap:
                    logging.warning("Capture gap, resetting detection")
                    audio = audio[:0]
                    self.classifier.reset()
                if np.abs(chunk).max() >= .999:
                    logging.warning("Near clipping at line input")
                audio = np.concatenate((audio, chunk.mean(axis=1)))[-self.size:]
                if len(audio) < self.size:
                    continue
                rms = float(np.sqrt(np.mean(audio * audio)))
                if rms < cfg["silence_rms"]:
                    self.classifier.reset()
                    continue
                async with self.lock:
                    job = asyncio.create_task(asyncio.to_thread(self.predict, audio))
                    try:
                        scores = await asyncio.shield(job)
                    except asyncio.CancelledError:
                        await job
                        raise
                now = time.monotonic()
                if now - captured > 1:
                    self.classifier.reset()
                    continue
                for event, label, score, pulses in self.classifier.events(scores, now):
                    logging.info("[DETECTED] %s (%.2f) %s -> %s %s", label, score,
                                 event, "Firing" if cfg["live"] else "Preview", pulses)
                    if cfg["live"]:
                        outputs.pulse(pulses)
