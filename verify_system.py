import pandas as pd
import joblib
import os
from sklearn.metrics import accuracy_score, classification_report

# Paths
DATA_PATH = 'traffic_data_normal.csv'
MODEL_PATH = 'traffic_model.pkl'

def verify():
    print("=== Traffic AI System Verification ===")
    
    # 1. Check Data
    if not os.path.exists(DATA_PATH):
        print(f"[!] Data file not found: {DATA_PATH}")
        return
    
    df = pd.read_csv(DATA_PATH)
    print(f"[+] Data loaded: {len(df)} rows found.")
    print(f"[+] Simulation Time Range: {df['Sim_Time'].min():.2f}s to {df['Sim_Time'].max():.2f}s")
    print(f"[+] Labels found: {df['Traffic_Label'].unique()}")
    
    # 2. Check Model
    if not os.path.exists(MODEL_PATH):
        print(f"[!] Model file not found: {MODEL_PATH}")
        return
    
    try:
        model = joblib.load(MODEL_PATH)
        print("[+] Model loaded successfully.")
    except Exception as e:
        print(f"[!] Error loading model: {e}")
        return
    
    # 3. Verify Accuracy on whole dataset
    FEATURE_COLS = ['Hour_of_Day', 'North_PCU', 'South_PCU', 'East_PCU', 'West_PCU']
    TARGET_COL = 'Traffic_Label'
    
    X = df[FEATURE_COLS]
    y = df[TARGET_COL]
    
    y_pred = model.predict(X)
    acc = accuracy_score(y, y_pred)
    
    print(f"\n[+] Global Model Accuracy: {acc * 100:.2f}%")
    print("\n[+] Classification Report:")
    print(classification_report(y, y_pred))

if __name__ == "__main__":
    verify()
