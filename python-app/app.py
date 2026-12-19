import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)


def compute_primes(seconds):
    end = time.time() + seconds
    n, count = 2, 0
    while time.time() < end:
        if all(n % i for i in range(2, int(n ** 0.5) + 1)):
            count += 1
        n += 1
    return count


@app.route("/api/message")
def message():
    return jsonify({
        "message": "Hello from Python 2.0!",
        "application": "Kubernetes homework",
    })


@app.route("/api/info")
def info():
    return jsonify({
        "hostname": socket.gethostname(),
        "version": "2.0",
    })


@app.route("/api/compute")
def compute():
    try:
        seconds = float(request.args.get("seconds", 5))
    except ValueError:
        return jsonify({"error": "Invalid seconds"}), 400

    seconds = max(0.1, min(seconds, 15))
    start = time.time()
    result = compute_primes(seconds)

    return jsonify({
        "hostname": socket.gethostname(),
        "execution time": round(time.time() - start, 2),
        "calculation": "prime numbers",
        "result": result,
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


def send_request(url, duration):
    try:
        r = requests.get(
            f"{url}/api/compute",
            params={"seconds": duration},
            timeout=duration + 20,
            headers={"Connection": "close"},
        )
        print(f"{r.status_code} {r.text.strip()}", flush=True)
    except Exception as e:
        print(f"ERROR: {e}", flush=True)


def run_load_generator():
    url = os.environ["BACKEND_URL"].rstrip("/")
    interval = float(os.environ["REQUEST_INTERVAL"])
    duration = float(os.environ["COMPUTE_DURATION"])
    concurrency = int(os.environ["CONCURRENT_REQUESTS"])

    print(f"Started: {url} interval={interval} duration={duration} concurrency={concurrency}", flush=True)
    while True:
        with ThreadPoolExecutor(max_workers=concurrency) as ex:
            futures = [ex.submit(send_request, url, duration) for _ in range(concurrency)]
            for f in futures:
                f.result()
        time.sleep(interval)


if __name__ == "__main__":
    mode = os.environ.get("APP_MODE", "server")
    if mode == "server":
        app.run(host="0.0.0.0", port=5000, threaded=True)
    elif mode == "load-generator":
        run_load_generator()
    else:
        raise ValueError(f"Unknown APP_MODE: {mode}")
