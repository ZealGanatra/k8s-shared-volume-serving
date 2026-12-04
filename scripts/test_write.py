import os
import time
from pathlib import Path

def simulate_artifact_sync():
    # Mount path inside the container or local test directory
    base_mount = Path(os.getenv("MODEL_MOUNT_PATH", "./mock_mount"))
    
    # Define a new versioned release directory
    version_name = f"v{int(time.time())}"
    target_dir = base_mount / version_name
    target_dir.mkdir(parents=True, exist_ok=True)
    
    model_file = target_dir / "model.bin"
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Writing new model version {version_name} to shared volume...")
    
    # Write a 50MB mock model binary
    with open(model_file, "wb") as f:
        f.write(os.urandom(50 * 1024 * 1024))
        
    # Atomically update the LATEST pointer file
    pointer_file = base_mount / "LATEST"
    pointer_file.write_text(version_name)
    
    print(f"Successfully published {version_name}. LATEST pointer updated!")

if __name__ == "__main__":
    simulate_artifact_sync()