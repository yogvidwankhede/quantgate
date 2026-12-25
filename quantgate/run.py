"""Run one experiment config: quantize a model, score every candidate with the C++ runner,
and record what was run."""
import hashlib
import json
import platform
import subprocess
from pathlib import Path

from . import items

LEVELS = ["Q8_0", "Q6_K", "Q5_K_M", "Q4_K_M", "Q4_0", "Q3_K_M", "Q2_K"]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def llama_version(binary="llama-cli"):
    done = subprocess.run([binary, "--version"], capture_output=True, text=True, check=True)
    lines = (done.stdout + done.stderr).splitlines()
    return next(line for line in lines if line.startswith("version:")).removeprefix("version:").strip()


def hardware():
    if platform.system() == "Darwin":
        return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                              capture_output=True, text=True, check=True).stdout.strip()
    return platform.machine()


DEFAULTS = {"template": "chatml-nothink", "levels": LEVELS, "per_category": 250, "seed": 2026,
            "controls": True, "source": ""}


def candidate(level):
    """A level is a quantization type, or {name, type, args} to pass llama-quantize options."""
    if isinstance(level, str):
        return level, level, []
    return level["name"], level["type"], list(level.get("args", []))


def load_config(path):
    """Read and check an experiment file. Relative paths are relative to the current directory."""
    config = json.loads(Path(path).read_text())
    unknown = set(config) - set(DEFAULTS) - {"name", "model"}
    if unknown or not {"name", "model"} <= set(config):
        raise ValueError(f"{path}: needs 'name' and 'model'; unknown keys: {sorted(unknown)}")
    config = {**DEFAULTS, **config}
    names = [candidate(level)[0] for level in config["levels"]]
    reserved = [n for n in names if n == "reference" or n.startswith("control_")]
    if len(names) != len(set(names)) or reserved or not names:
        raise ValueError(f"{path}: candidate names must be unique, non-empty and not reserved")
    return config


def run(config, out, work="work", runner="build/runner"):
    """Reference run, controls, then one quantized file at a time."""
    model = Path(config["model"])
    if not model.is_file():
        raise FileNotFoundError(f"model not found: {model} (see docs/reproduce.md)")
    out, work = Path(out), Path(work) / config["name"]
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    tsv = work / "items.tsv"
    tsv.write_text(items.to_tsv(items.generate(config["per_category"], config["seed"])))
    para = work / "items_paraphrase.tsv"
    para.write_text(items.to_tsv(items.generate(config["per_category"], config["seed"], "paraphrase")))
    dump = work / "ref.bin"

    def score(gguf, name, items_path=tsv, extra=()):
        print(f"scoring {name}", flush=True)
        with open(work / f"{name}.log", "w") as log:
            subprocess.run([str(runner), "--model", str(gguf), "--items", str(items_path),
                            "--out", str(out / f"{name}.jsonl"), "--template", config["template"], *extra],
                           check=True, stderr=log)

    score(model, "reference", extra=["--dump", str(dump)])
    if config["controls"]:
        score(model, "control_rerun", extra=["--ref", str(dump)])
        score(model, "control_cpu", extra=["--ref", str(dump), "--gpu-layers", "0"])
        score(model, "control_paraphrase", items_path=para)
    sizes = {"reference": model.stat().st_size}
    for level in config["levels"]:
        name, kind, args = candidate(level)
        gguf = work / f"{name}.gguf"
        with open(work / f"{name}.quantize.log", "w") as log:
            subprocess.run(["llama-quantize", *args, str(model), str(gguf), kind],
                           check=True, stdout=log, stderr=log)
        sizes[name] = gguf.stat().st_size
        score(gguf, name, extra=["--ref", str(dump)])
        gguf.unlink()  # keep disk use to one candidate at a time
    dump.unlink()

    meta = {
        "config": {**config, "model": model.name},
        "model_sha256": sha256(model), "items_sha256": sha256(tsv),
        "llama_cpp": llama_version(), "hardware": hardware(), "file_bytes": sizes,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
