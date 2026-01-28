import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import joblib
import os
from sklearn.metrics import confusion_matrix, ConfusionMatrixDisplay

# File Paths
DATA_PATH = 'traffic_data_normal.csv'
MODEL_PATH = 'traffic_model.pkl'

def generate_plots():
    print("=== Generating Thesis Visualization Plots ===")
    
    # 1. Setup & Loading
    sns.set_style("whitegrid")
    
    if not os.path.exists(MODEL_PATH):
        print(f"Error: {MODEL_PATH} not found.")
        return
    if not os.path.exists(DATA_PATH):
        print(f"Error: {DATA_PATH} not found.")
        return

    model = joblib.load(MODEL_PATH)
    
    # Load data and assign requested column names
    # Column Order in CSV: Sim_Time, Hour_of_Day, North_PCU, South_PCU, East_PCU, West_PCU, Traffic_Label
    column_names = ['Time_Abs', 'Hour_of_Day', 'North_PCU', 'South_PCU', 'East_PCU', 'West_PCU', 'Traffic_Label']
    df = pd.read_csv(DATA_PATH, names=column_names, header=0)
    
    print(f"Loaded {len(df)} records for plotting.")

    # 2. Generate Graph #1: Feature Importance
    print("Generating Feature Importance Plot...")
    features = ['Hour_of_Day', 'North_PCU', 'South_PCU', 'East_PCU', 'West_PCU']
    importances = model.feature_importances_
    
    imp_df = pd.DataFrame({'Feature': features, 'Importance': importances})
    imp_df = imp_df.sort_values(by='Importance', ascending=False)

    plt.figure(figsize=(10, 6))
    sns.barplot(x='Importance', y='Feature', data=imp_df, palette='viridis')
    plt.title('AI Decision Logic: Feature Importance Analysis', fontsize=15, fontweight='bold')
    plt.xlabel('Relative Importance Weight', fontsize=12)
    plt.ylabel('Input Feature', fontsize=12)
    plt.tight_layout()
    plt.savefig('thesis_feature_importance.png', dpi=300)
    print("Saved: thesis_feature_importance.png")

    # 3. Generate Graph #2: Confusion Matrix
    print("Generating Confusion Matrix Plot...")
    X = df[features]
    y_true = df['Traffic_Label']
    y_pred = model.predict(X)

    labels = sorted(df['Traffic_Label'].unique())
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    
    # Increased figure size for readability
    fig, ax = plt.subplots(figsize=(14, 12))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=labels)
    
    # Plot with vertical labels
    disp.plot(cmap='Blues', ax=ax, xticks_rotation=90)
    
    # Further refine label styling
    plt.xticks(rotation=90, ha='center', fontsize=10)
    plt.yticks(fontsize=10)
    
    plt.title('Model Accuracy Proof: Confusion Matrix Heatmap', fontsize=16, fontweight='bold', pad=30)
    plt.xlabel('Predicted Label', fontsize=12, fontweight='bold')
    plt.ylabel('True Label', fontsize=12, fontweight='bold')
    
    # Professional layout with padding
    plt.tight_layout(pad=5.0)
    plt.savefig('thesis_confusion_matrix.png', dpi=300)
    print("Saved: thesis_confusion_matrix.png (Refined Layout)")

    print("\n[SUCCESS] All thesis plots have been generated professionally.")

if __name__ == "__main__":
    generate_plots()
