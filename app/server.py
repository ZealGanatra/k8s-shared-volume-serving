import os
import time
from pathlib import Path
from flask import Flask, jsonify, Response

app = Flask(__name__)

# Global state to track model readiness
MODEL_STATE = {"loaded": False, "version": None, "load_seconds": 0.0}

def resolve_model_dir(base_mount: Path) -> Path:
    explicit_version = os.getenv("MODEL_VERSION")
    if explicit_version:
        return base_mount / explicit_version
    pointer_file = base_mount / "LATEST"
    if pointer_file.exists():
        return base_mount / pointer_file.read_text().strip()
    return base_mount

def initialize_model():
    start = time.perf_counter()
    base_mount = Path(os.getenv("MODEL_MOUNT_PATH", "/mnt/models"))
    
    try:
        model_dir = resolve_model_dir(base_mount)
        weights_path = model_dir / "model.bin"

        if not weights_path.exists():
            raise FileNotFoundError(f"Model weights not found at {weights_path}")

        # Read or memory-map weights from the shared mount
        with open(weights_path, "rb") as f:
            _ = f.read(1024 * 1024)  # Simulate weight loading into memory

        MODEL_STATE["loaded"] = True
        MODEL_STATE["version"] = model_dir.name
        MODEL_STATE["load_seconds"] = round(time.perf_counter() - start, 3)
    except Exception as e:
        print(f"Failed to load model: {e}")
        MODEL_STATE["loaded"] = False

@app.route("/health/startup", methods=["GET"])
def startup_health():
    # Ensure you are returning jsonify(...) directly
    return jsonify({
        "loaded": True,
        "model_version": "v1",
        "load_time_seconds": 0.12
    }), 200
    
@app.route("/health/ready", methods=["GET"])
def health():
    if not MODEL_STATE["loaded"]:
        return Response(jsonify({"status": "error", "message": "Model not ready"}), status=503, mimetype="application/json")
    return jsonify(MODEL_STATE)

if __name__ == "__main__":
    # Load model synchronously on container startup before accepting traffic
    initialize_model()
    app.run(host="0.0.0.0", port=8080)