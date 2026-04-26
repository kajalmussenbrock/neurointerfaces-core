# neurointerfaces-core

Compute EEG bandpower from an **existing LSL EEG stream** and expose it for local use.

This repo intentionally contains **no web UI**.

## What it does

- Connects to LSL stream with `type=EEG`
- Computes relative bandpower (delta/theta/alpha/beta) in the range 0..1
- Outputs:
  - **JSONL to stdout** (default, easy to pipe to other tools)
  - **OSC/UDP** (optional; great for TouchDesigner)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

### 1) Start Muse → LSL (from your other repo / muselsl)

```bash
python -m muselsl stream
```

or use your `stream.py` from the web repo.

### 2) Compute bandpower (JSONL)

```bash
python lsl_bandpower.py
```

### 3) Compute bandpower and send OSC to TouchDesigner

TouchDesigner can receive OSC on e.g. `127.0.0.1:9000`.

```bash
python lsl_bandpower.py --osc-host 127.0.0.1 --osc-port 9000
```

It sends messages like:

- `/muse/elements/alpha_relative` value: float
- `/muse/elements/beta_relative` value: float
- `/muse/elements/theta_relative` value: float
- `/muse/elements/delta_relative` value: float

