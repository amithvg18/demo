import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os

# File Paths
AI_CSV = 'traffic_data_normal.csv'
FIXED_CSV = 'traffic_data_fixed.csv'

def generate_comparison():
    print("=== Generating AI vs Fixed Timer Efficiency Comparison ===")
    
    if not os.path.exists(AI_CSV) or not os.path.exists(FIXED_CSV):
        print("Error: Required data files missing.")
        return

    # Load AI Data
    # Columns for AI: Sim_Time, Hour_of_Day, North_PCU, South_PCU, East_PCU, West_PCU, Traffic_Label
    df_ai = pd.read_csv(AI_CSV)
    
    # Load Fixed Data (No headers)
    df_fixed = pd.read_csv(FIXED_CSV, names=df_ai.columns)

    # Calculate Total Congestion
    pcu_cols = ['North_PCU', 'South_PCU', 'East_PCU', 'West_PCU']
    df_ai['Total_PCU'] = df_ai[pcu_cols].sum(axis=1)
    df_fixed['Total_PCU'] = df_fixed[pcu_cols].sum(axis=1)

    # Apply Moving Average (window=50)
    window_size = 50
    df_ai['Smoothed_PCU'] = df_ai['Total_PCU'].rolling(window=window_size).mean()
    df_fixed['Smoothed_PCU'] = df_fixed['Total_PCU'].rolling(window=window_size).mean()

    # Drop NaN values from rolling mean
    df_ai = df_ai.dropna()
    df_fixed = df_fixed.dropna()

    # Plotting
    sns.set_style("whitegrid")
    plt.figure(figsize=(12, 7))

    # X-axis: Time (normalized to hours or sequence)
    time_series = df_ai['Hour_of_Day']

    # Plot Lines
    plt.plot(time_series, df_fixed['Smoothed_PCU'], color='red', label='Standard Fixed Timer (High Congestion)', linewidth=2)
    plt.plot(time_series, df_ai['Smoothed_PCU'], color='green', label='Proposed AI System (Optimized Flow)', linewidth=2)

    # Fill the gap (Efficiency Gain)
    plt.fill_between(time_series, df_ai['Smoothed_PCU'], df_fixed['Smoothed_PCU'], 
                     color='green', alpha=0.2, label='Efficiency Gain / Saved Travel Time')

    # Styling
    plt.title('Performance Comparison: AI System vs. Standard Fixed Timer', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('Time of Day (24-Hour Cycle)', fontsize=12)
    plt.ylabel('Total Network Congestion (PCU Sum)', fontsize=12)
    plt.legend(loc='upper right', frameon=True, shadow=True)
    
    # Format X-axis to show proper hours
    plt.xticks(range(0, 25, 2))
    plt.xlim(0, 24)

    plt.tight_layout()
    plt.savefig('thesis_efficiency_comparison.png', dpi=300)
    print("Saved: thesis_efficiency_comparison.png")

if __name__ == "__main__":
    generate_comparison()
