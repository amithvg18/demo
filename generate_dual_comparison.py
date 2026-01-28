import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os

# File Paths
AI_CSV = 'traffic_data_normal.csv'
FIXED_CSV = 'traffic_data_fixed.csv'

def generate_dual_comparison():
    print("=== Generating Dual Metric Efficiency Analysis ===")
    
    if not os.path.exists(AI_CSV) or not os.path.exists(FIXED_CSV):
        print("Error: Required data files missing. Run generate_benchmark_data.py first.")
        return

    # 1. Load Data
    # Column Order: Sim_Time, Hour_of_Day, North_PCU, South_PCU, East_PCU, West_PCU, Traffic_Label
    column_names = ['Time', 'Hour', 'North', 'South', 'East', 'West', 'Label']
    
    df_ai = pd.read_csv(AI_CSV, names=column_names, header=0)
    df_fixed = pd.read_csv(FIXED_CSV, names=column_names)

    # 2. Calculate Metrics
    lane_cols = ['North', 'South', 'East', 'West']
    
    # Metric A: Total Congestion (PCU Sum)
    df_ai['Congestion'] = df_ai[lane_cols].sum(axis=1)
    df_fixed['Congestion'] = df_fixed[lane_cols].sum(axis=1)
    
    # Metric B: Estimated Queue Length (Vehicle Count)
    # Factor 1.4 derived from mixed traffic PCU average (Car=1.0, Bus=2.5, Bike=0.5, etc.)
    df_ai['Queue'] = df_ai['Congestion'] / 1.4
    df_fixed['Queue'] = df_fixed['Congestion'] / 1.4

    # 3. Apply Moving Average (window=50)
    window_size = 50
    for df in [df_ai, df_fixed]:
        df['Congestion_S'] = df['Congestion'].rolling(window=window_size).mean()
        df['Queue_S'] = df['Queue'].rolling(window=window_size).mean()

    # Drop NaN values resulting from rolling mean
    df_ai = df_ai.dropna()
    df_fixed = df_fixed.dropna()

    # 4. Generate Visualization (2 Subplots)
    sns.set_style("whitegrid")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 8))
    
    time_x = df_ai['Hour']

    # Subplot 1: Total Congestion
    ax1.plot(time_x, df_fixed['Congestion_S'], color='red', label='Fixed Timer', linewidth=2, alpha=0.8)
    ax1.plot(time_x, df_ai['Congestion_S'], color='green', label='AI System', linewidth=2)
    ax1.fill_between(time_x, df_ai['Congestion_S'], df_fixed['Congestion_S'], color='green', alpha=0.15, label='Efficiency Gain')
    ax1.set_title("Network Congestion Analysis (PCU)", fontsize=14, fontweight='bold')
    ax1.set_xlabel("Hour of Day", fontsize=12)
    ax1.set_ylabel("Total PCU in Intersection", fontsize=12)
    ax1.legend()
    ax1.set_xlim(0, 24)
    ax1.set_xticks(range(0, 25, 2))

    # Subplot 2: Estimated Queue Length
    ax2.plot(time_x, df_fixed['Queue_S'], color='red', label='Fixed Timer', linewidth=2, alpha=0.8)
    ax2.plot(time_x, df_ai['Queue_S'], color='green', label='AI System', linewidth=2)
    ax2.fill_between(time_x, df_ai['Queue_S'], df_fixed['Queue_S'], color='green', alpha=0.15, label='Reduced Waiting')
    ax2.set_title("Estimated Queue Length (Vehicle Count)", fontsize=14, fontweight='bold')
    ax2.set_xlabel("Hour of Day", fontsize=12)
    ax2.set_ylabel("Avg. Number of Waiting Vehicles", fontsize=12)
    ax2.legend()
    ax2.set_xlim(0, 24)
    ax2.set_xticks(range(0, 25, 2))

    # 5. Global Styling & Save
    plt.suptitle("Traffic Efficiency Analysis: Proposed AI System vs. Standard Fixed Timer", fontsize=18, fontweight='bold', y=1.02)
    plt.tight_layout(pad=3.0)
    plt.savefig('thesis_dual_comparison.png', dpi=300, bbox_inches='tight')
    
    print("[SUCCESS] Path: thesis_dual_comparison.png saved professionally.")

if __name__ == "__main__":
    generate_dual_comparison()
