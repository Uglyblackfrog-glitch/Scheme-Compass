"""Start the two local services and open the viva demo."""

import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import webbrowser
from contextlib import ExitStack
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
RUNTIME_URL = "https://github.com/ggml-org/llama.cpp/releases/download/b8927/llama-b8927-bin-win-cpu-x64.zip"
RUNTIME_HASH = "51246bb388f0a8b38b467bd041837299b308a5070f17a961777a9296af8e246f"
MODEL_URL = (
    "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/"
    "872f8a96064a1242ac3a3359cad77c3042548405/qwen2.5-0.5b-instruct-q4_k_m.gguf"
)
MODEL_HASH = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"


def download(url, destination, digest):
    partial = destination.with_suffix(destination.suffix + ".part")
    subprocess.run(["curl.exe", "-fL", "--retry", "2", "--connect-timeout", "15",
                    "--max-time", "900", "--output", str(partial), url], check=True)
    with partial.open("rb") as content:
        if hashlib.file_digest(content, "sha256").hexdigest() != digest:
            raise RuntimeError(f"Checksum mismatch for {destination.name}")
    partial.replace(destination)


def generator_files(runtime):
    folder = runtime / "generator"
    prior = ROOT.parent.parent / "work" / "scheme-runtime"
    if (prior / "llama" / "llama-server.exe").is_file() and (prior / "qwen.gguf").is_file():
        folder = prior
    folder.mkdir(exist_ok=True)
    executable = folder / "llama" / "llama-server.exe"
    if not executable.is_file():
        print("Downloading llama.cpp for Windows x64...", flush=True)
        archive = folder / "llama.zip"
        download(RUNTIME_URL, archive, RUNTIME_HASH)
        with ZipFile(archive) as files:
            files.extractall(executable.parent)
    model = folder / "qwen.gguf"
    if not model.is_file():
        print("Downloading the Qwen model (491 MB, one time)...", flush=True)
        download(MODEL_URL, model, MODEL_HASH)
    return executable, model


def read_local_json(url):
    try:
        with urlopen(url, timeout=1) as response:
            return json.load(response)
    except (URLError, TimeoutError, ValueError):
        return {}


def start_service(stack, args, cwd, env, runtime, name, health_url, expected, timeout):
    log = runtime / f"{name}.log"
    with log.open("wb") as output:
        process = subprocess.Popen(args, cwd=cwd, env=env, stdout=output,
                                   stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    stack.callback(stop_service, process)
    until = time.monotonic() + timeout
    while process.poll() is None and time.monotonic() < until:
        if read_local_json(health_url).get("status") == expected:
            return process
        time.sleep(0.35)
    tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:]
    raise RuntimeError(f"{name} did not start. Log: {log}\n" + "\n".join(tail))


def stop_service(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def check_port(port):
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as error:
            raise RuntimeError(f"Local port {port} is already in use. Close the other app and retry.") from error


def run(runtime, port, model_port, no_browser):
    if port == model_port:
        raise RuntimeError("Use different ports for the app and model.")
    app_url = f"http://127.0.0.1:{port}"
    model_url = f"http://127.0.0.1:{model_port}"
    ui = app_url + "/"
    health = read_local_json(app_url + "/api/health")
    if health.get("app") == "scheme-compass-maharashtra":
        print(f"Scheme Compass is already running at {ui}", flush=True)
        if not no_browser:
            webbrowser.open(ui)
        return
    check_port(port)
    check_port(model_port)
    executable, model = generator_files(runtime)
    environment = {
        **os.environ, "SCHEME_COMPASS_RUNTIME": str(runtime), "SCHEME_COMPASS_GENERATOR": model_url,
        "HF_HUB_DISABLE_SYMLINKS_WARNING": "1", "PYTHONDONTWRITEBYTECODE": "1",
    }
    with ExitStack() as services:
        print("Starting the local Qwen model...", flush=True)
        inference = start_service(services, [
            str(executable), "--model", str(model), "--alias", "scheme-compass",
            "--host", "127.0.0.1", "--port", str(model_port), "--ctx-size", "3072",
            "--parallel", "1", "--threads", "6", "--n-gpu-layers", "0", "--no-slots",
        ], executable.parent, environment, runtime, "mh-model", model_url + "/health", "ok", 45)
        print("Starting FastAPI. The first run downloads the embedding model and builds the index.", flush=True)
        api = start_service(services, [
            sys.executable, "-m", "uvicorn", "backend.main:app",
            "--host", "127.0.0.1", "--port", str(port),
        ], ROOT, environment, runtime, "mh-api", app_url + "/api/health", "ready", 300)
        print(f"Scheme Compass is ready at {ui}", flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        if not no_browser:
            webbrowser.open(ui)
        while api.poll() is None and inference.poll() is None:
            time.sleep(0.5)
        raise RuntimeError(f"A local service stopped. See {runtime / 'mh-api.log'} and {runtime / 'mh-model.log'}.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--port", type=int, default=8020)
    parser.add_argument("--model-port", type=int, default=8767)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        run(args.runtime.resolve(), args.port, args.model_port, args.no_browser)
    except KeyboardInterrupt:
        print("\nScheme Compass stopped.")
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

