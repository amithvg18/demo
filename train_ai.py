import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import joblib
import os

# Path to the CSV data file
DATA_PATH = os.path.join(os.path.dirname(__file__), 'traffic_data_normal.csv')

# Load the dataset
print('Loading data from', DATA_PATH)
if not os.path.exists(DATA_PATH):
    raise FileNotFoundError(f'Data file not found: {DATA_PATH}')

data = pd.read_csv(DATA_PATH)

# Define feature columns and target column
FEATURE_COLS = ['Hour_of_Day', 'North_PCU', 'South_PCU', 'East_PCU', 'West_PCU']
TARGET_COL = 'Traffic_Label'

# Ensure required columns exist
missing_cols = set(FEATURE_COLS + [TARGET_COL]) - set(data.columns)
if missing_cols:
    raise ValueError(f'Missing columns in CSV: {missing_cols}')

X = data[FEATURE_COLS]
y = data[TARGET_COL]

# Split into train and test sets (80/20 split)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y)

# Initialize RandomForestClassifier
clf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)

# Train the model
print('Training RandomForestClassifier...')
clf.fit(X_train, y_train)

# Predict on test set and compute accuracy
y_pred = clf.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f'Model accuracy on test set: {accuracy * 100:.2f}%')

# Save the trained model
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'traffic_model.pkl')
joblib.dump(clf, MODEL_PATH)
print('Trained model saved to', MODEL_PATH)
