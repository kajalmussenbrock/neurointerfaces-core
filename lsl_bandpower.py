import argparse
import json
import time

import numpy as np
from pylsl import StreamInlet, resolve_byprop

try:
    from pythonosc.udp_client import SimpleUDPClient
except Exception:  # optional dependency unless OSC enabled
    SimpleUDPClient = None  # type: ignore


FS = 256
WINDOW_SECONDS = 1.0
WINDOW_SAMPLES = int(FS * WINDOW_SECONDS)
HOP_SAMPLES = max(1, FS // 4)  # ~4 Hz updates


def band_power(freqs: np.ndarray, power: np.ndarray, low: float, high: float) -> float:
    idx = (freqs >= low) & (freqs <= high)
    if not np.any(idx):
        return 0.0
    return float(np.mean(power[idx]))


def relative_bandpowers(x: np.ndarray, fs: int) -> dict[str, float]:
    x = x.astype(np.float64) - float(np.mean(x))
    fft_vals = np.fft.rfft(x)
    fft_freq = np.fft.rfftfreq(len(x), d=1.0 / fs)
    power = (np.abs(fft_vals) ** 2).astype(np.float64)

    delta = band_power(fft_freq, power, 1, 4)
    theta = band_power(fft_freq, power, 4, 8)
    alpha = band_power(fft_freq, power, 8, 12)
    beta = band_power(fft_freq, power, 12, 30)

    total = delta + theta + alpha + beta
    if total <= 0:
        return {"delta": 0.0, "theta": 0.0, "alpha": 0.0, "beta": 0.0}
    return {"delta": delta / total, "theta": theta / total, "alpha": alpha / total, "beta": beta / total}


def main() -> None:
    p = argparse.ArgumentParser(description="LSL EEG → relative bandpower (JSONL and optional OSC).")
    p.add_argument("--osc-host", type=str, default=None)
    p.add_argument("--osc-port", type=int, default=9000)
    p.add_argument("--osc-prefix", type=str, default="/muse/elements")
    args = p.parse_args()

    osc = None
    if args.osc_host:
        if SimpleUDPClient is None:
            raise RuntimeError("python-osc not installed. Run: pip install python-osc")
        osc = SimpleUDPClient(args.osc_host, args.osc_port)

    print("🔍 Waiting for LSL EEG stream (type=EEG)...")
    inlet: StreamInlet | None = None
    while inlet is None:
        streams = resolve_byprop("type", "EEG")
        if not streams:
            time.sleep(0.5)
            continue
        inlet = StreamInlet(streams[0])
        print("✅ Connected to LSL.")

    buffer: list[float] = []

    while True:
        # grab some samples
        for _ in range(64):
            sample, _ = inlet.pull_sample(timeout=0.0)
            if sample:
                buffer.append(float(np.mean(sample)))

        if len(buffer) >= WINDOW_SAMPLES:
            x = np.array(buffer[:WINDOW_SAMPLES], dtype=np.float64)
            buffer = buffer[HOP_SAMPLES:]
            rel = relative_bandpowers(x, FS)
            now = int(time.time() * 1000)

            payload = {"timestamp": now, **rel}
            print(json.dumps(payload), flush=True)

            if osc is not None:
                osc.send_message(f"{args.osc_prefix}/alpha_relative", rel["alpha"])
                osc.send_message(f"{args.osc_prefix}/beta_relative", rel["beta"])
                osc.send_message(f"{args.osc_prefix}/theta_relative", rel["theta"])
                osc.send_message(f"{args.osc_prefix}/delta_relative", rel["delta"])

        time.sleep(0.02)


if __name__ == "__main__":
    main()

