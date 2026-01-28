import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
import os

# File Paths
AI_CSV = 'traffic_data_normal.csv'
FIXED_CSV = 'traffic_data_fixed.csv'

def generate_throughput():
    print("=== Generating Traffic Throughput Analysis ===")
    
    if not os.path.exists(AI_CSV) or not os.path.exists(FIXED_CSV):
        print("Error: Required data files missing. Run generate_benchmark_data.py first.")
        return

    # 1. Load Data
    column_names = ['Time', 'Hour', 'North', 'South', 'East', 'West', 'Label']
    df_ai = pd.read_csv(AI_CSV, names=column_names, header=0)
    df_fixed = pd.read_csv(FIXED_CSV, names=column_names)

    # 2. Simulate Traffic Arrivals
    # Constant rate of 20 vehicles per minute
    # Sim_Time is in seconds, so we need the interval between records
    # Assuming standard interval is 15 seconds from previous sim logic
    arrival_rate_per_sec = 20 / 60.0 # 0.33 vehicles per second
    
    # Calculate intervals
    dt_ai = df_ai['Time'].diff().fillna(15.0) # Fallback to 15s if diff is NaN
    
    # Calculate cumulative arrivals
    df_ai['Arrivals'] = dt_ai * arrival_rate_per_sec
    df_ai['Cumulative_Arrivals'] = df_ai['Arrivals'].cumsum()
    
    # Mirror arrivals for fixed (assuming same arrival stream for benchmark)
    df_fixed['Cumulative_Arrivals'] = df_ai['Cumulative_Arrivals']

    # 3. Calculate Throughput
    # Throughput = Cumulative Arrivals - Current Queue
    # Current Queue = Total PCU / 1.4 (estimated vehicle count)
    lane_cols = ['North', 'South', 'East', 'West']
    df_ai['Queue'] = df_ai[lane_cols].sum(axis=1) / 1.4
    df_fixed['Queue'] = df_fixed[lane_cols].sum(axis=1) / 1.4
    
    df_ai['Throughput'] = df_ai['Cumulative_Arrivals'] - df_ai['Queue']
    df_fixed['Throughput'] = df_fixed['Cumulative_Arrivals'] - df_fixed['Queue']

    # 4. Calculate Net Gain
    df_ai['Extra_Cars'] = df_ai['Throughput'] - df_fixed['Throughput']

    # 5. Plotting (2 Subplots)
    sns.set_style("whitegrid")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 12), sharex=True)
    
    time_x = df_ai['Hour']

    # Top Graph: Cumulative Vehicles Processed
    ax1.plot(time_x, df_ai['Throughput'], color='green', label='AI System (Optimized)', linewidth=3)
    ax1.plot(time_x, df_fixed['Throughput'], color='red', label='Fixed Timer (Congested)', linewidth=2, linestyle='--')
    ax1.fill_between(time_x, df_fixed['Throughput'], df_ai['Throughput'], color='orange', alpha=0.3, label='Lost Throughput (Congestion)')
    
    ax1.set_title("Cumulative Vehicles Processed (Throughput)", fontsize=16, fontweight='bold')
    ax1.set_ylabel("Total Vehicles Cleared", fontsize=12)
    ax1.legend(loc='upper left')

    # Bottom Graph: Net Gain in Throughput
    ax2.plot(time_x, df_ai['Extra_Cars'], color='blue', linewidth=2.5)
    ax2.fill_between(time_x, 0, df_ai['Extra_Cars'], color='blue', alpha=0.1)
    
    ax2.set_title("Net Gain in Throughput (Extra Cars Passed)", fontsize=16, fontweight='bold')
    ax2.set_xlabel("Hour of Day", fontsize=12)
    ax2.set_ylabel("Additional Vehicles vs. Fixed Timer", fontsize=12)
    
    # Styling
    plt.xlim(0, 24)
    plt.xticks(range(0, 25, 2))
    
    plt.tight_layout(pad=3.0)
    plt.savefig('thesis_throughput_analysis.png', dpi=300)
    
    print("[SUCCESS] Path: thesis_throughput_analysis.png saved professionally.")

if __name__ == "__main__":
    generate_throughput()
