import os
import subprocess
import sys

# Constants
CSV_FILE = 'traffic_data_normal.csv'
SIMULATION_SCRIPT = 'traffic_simulation_normal.py'
TRAINING_SCRIPT = 'train_ai.py'

def run_golden_cycle():
    print("=== Traffic AI Golden Cycle Management ===")
    
    # 1. Clean Start
    if os.path.exists(CSV_FILE):
        print(f"[*] Cleaning old data: Deleting {CSV_FILE}...")
        try:
            os.remove(CSV_FILE)
            print("[+] Old data removed successfully.")
        except Exception as e:
            print(f"[!] Error deleting {CSV_FILE}: {e}")
            sys.exit(1)
    else:
        print("[*] No existing data file found. Starting fresh.")

    # 2. Launch Simulation
    print(f"\n[*] Launching Simulation: {SIMULATION_SCRIPT}")
    print("[*] Please perform your manual simulation. Close the window when finished.")
    try:
        # Use sys.executable to ensure we use the same python environment
        subprocess.run([sys.executable, SIMULATION_SCRIPT], check=True)
        print("\n[+] Simulation closed.")
    except subprocess.CalledProcessError as e:
        print(f"[!] Simulation exited with an error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n[!] Simulation interrupted by user.")
        sys.exit(0)

    # 3. Auto-Train
    if not os.path.exists(CSV_FILE):
        print(f"[!] Warning: {CSV_FILE} was not generated. Skipping training.")
        sys.exit(1)

    print(f"\n[*] Auto-Training AI Model: {TRAINING_SCRIPT}")
    try:
        subprocess.run([sys.executable, TRAINING_SCRIPT], check=True)
        print("\n" + "="*40)
        print("[SUCCESS] New traffic_model.pkl is ready!")
        print("="*40)
    except subprocess.CalledProcessError as e:
        print(f"[!] Training failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_golden_cycle()
