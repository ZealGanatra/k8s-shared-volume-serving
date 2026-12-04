import os
from pathlib import Path

def generate_dummy_artifacts():
    output_dir = Path("./mock_mount/v1")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    model_file = output_dir / "model.bin"
    print(f"Generating 100MB dummy model binary at {model_file}...")
    
    # Write a 100MB dummy binary file for testing
    with open(model_file, "wb") as f:
        f.write(os.urandom(100 * 1024 * 1024))
        
    # Write LATEST pointer
    Path("./mock_mount/LATEST").write_text("v1")
    print("Mock model generated successfully!")

if __name__ == "__main__":
    generate_dummy_artifacts()