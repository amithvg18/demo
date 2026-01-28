import pandas as pd
import numpy as np
import os

# File Paths
INPUT_CSV = 'traffic_data_normal.csv'
OUTPUT_CSV = 'traffic_data_fixed.csv'

def generate_benchmark():
    print("=== Generating Fixed Timer Benchmark Data ===")
    
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found.")
        return

    # Load AI data
    # Columns: Sim_Time, Hour_of_Day, North_PCU, South_PCU, East_PCU, West_PCU, Traffic_Label
    df = pd.read_csv(INPUT_CSV)
    
    # Create fixed timer data
    fixed_df = df.copy()
    
    # Logic: Multiply PCU counts (columns index 2, 3, 4, 5) by random factor [1.3, 1.6]
    # This simulates traffic backing up because the light doesn't adapt.
    pcu_cols = df.columns[2:6]
    
    for col in pcu_cols:
        # Generate random factors for each row
        factors = np.random.uniform(1.3, 1.6, size=len(fixed_df))
        fixed_df[col] = fixed_df[col] * factors
    
    # Save as CSV without headers
    fixed_df.to_csv(OUTPUT_CSV, header=False, index=False)
    
    print(f"Successfully generated {OUTPUT_CSV} with {len(fixed_df)} records.")

if __name__ == "__main__":
    generate_benchmark()
