"""
Machine Learning Lead Scoring
Trains a model on historical lead data to predict conversion probability.
Uses logistic regression from scikit-learn (optional dependency).

Usage:
    python scripts/ml_lead_scoring.py --client "AcmeCorp" --train
    python scripts/ml_lead_scoring.py --client "AcmeCorp" --predict --input data/scored.csv --output data/ml_scored.csv
    python scripts/ml_lead_scoring.py --client "AcmeCorp" --eval
"""

import os
import csv
import json
import argparse
import pickle
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "data", "models")

FEATURE_FIELDS = [
    "title_score", "company_size_score", "has_email", "has_phone",
    "industry_match", "location_score", "growth_signal",
]


def extract_features(row: dict) -> dict:
    """Extract numeric features from a lead row for ML processing."""
    title = (row.get("title") or "").lower()
    company_size = (row.get("company_size") or "").lower()
    industry = (row.get("industry") or "").lower()
    location = (row.get("location") or "").lower()
    email = row.get("email") or ""
    phone = row.get("phone") or ""
    funding = (row.get("company_funding") or "").lower()

    features = {
        "title_score": 1 if any(t in title for t in ["ceo","founder","vp","director","chief","head of"]) else 0,
        "company_size_score": 1 if any(s in company_size for s in ["11-50","51-200","201-500"]) else 0,
        "has_email": 1 if email and "@" in email else 0,
        "has_phone": 1 if phone and len(phone) > 6 else 0,
        "industry_match": 1 if any(ind in industry for ind in ["software","technology","internet","marketing","saas"]) else 0,
        "location_score": 1 if any(loc in location for loc in ["united states","united kingdom","canada","australia"]) else 0,
        "growth_signal": 1 if any(kw in funding for kw in ["series","venture","funding","growth"]) else 0,
    }
    return features


def load_training_data(client: str) -> tuple:
    """Load leads with known outcomes for training."""
    safe = client.lower().replace(" ", "_").replace("'", "")
    leads_file = os.path.join(DATA_DIR, f"{safe}_leads.csv")
    outreach_file = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")

    if not os.path.exists(leads_file):
        print(f"[!] No leads file for {client}")
        return [], []

    with open(leads_file, "r", encoding="utf-8") as f:
        leads = list(csv.DictReader(f))

    # Load outreach outcomes
    replied_emails = set()
    meeting_emails = set()
    if os.path.exists(outreach_file):
        with open(outreach_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                email = row.get("email", "").strip().lower()
                action = row.get("action", "")
                if action == "replied":
                    replied_emails.add(email)
                elif action == "meeting_booked":
                    meeting_emails.add(email)

    X = []
    y = []
    for lead in leads:
        features = extract_features(lead)
        email = lead.get("email", "").strip().lower()
        # Target: replied or booked meeting = 1
        target = 1 if email in replied_emails or email in meeting_emails else 0
        X.append([features[f] for f in FEATURE_FIELDS])
        y.append(target)

    return X, y


def train_model(client: str):
    """Train a logistic regression model on historical data."""
    try:
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
    except ImportError:
        print("[!] scikit-learn not installed. Install with: pip install scikit-learn")
        return

    X, y = load_training_data(client)
    if not X or len(set(y)) < 2:
        print(f"[!] Not enough training data for {client}. Need both positives and negatives.")
        return

    os.makedirs(MODELS_DIR, exist_ok=True)

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)

    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred, zero_division=0),
        "recall": recall_score(y_test, y_pred, zero_division=0),
        "f1": f1_score(y_test, y_pred, zero_division=0),
        "training_samples": len(X),
        "feature_importance": dict(zip(FEATURE_FIELDS, model.coef_[0].tolist())),
    }

    model_path = os.path.join(MODELS_DIR, f"{client.lower().replace(' ','_')}_model.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(model, f)

    metrics_path = os.path.join(MODELS_DIR, f"{client.lower().replace(' ','_')}_metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"[v] Model trained for {client}")
    print(f"    Accuracy:  {metrics['accuracy']:.3f}")
    print(f"    Precision: {metrics['precision']:.3f}")
    print(f"    Recall:    {metrics['recall']:.3f}")
    print(f"    F1 Score:  {metrics['f1']:.3f}")
    print(f"    Samples:   {metrics['training_samples']}")
    print(f"\n    Feature importance:")
    for feat, imp in sorted(metrics["feature_importance"].items(), key=lambda x: abs(x[1]), reverse=True):
        print(f"      {feat}: {imp:.4f}")
    print(f"\n    Model saved: {model_path}")


def predict(client: str, input_file: str, output_file: str = None):
    """Score leads using the trained model."""
    try:
        import numpy as np
    except ImportError:
        print("[!] numpy not installed. Install with: pip install numpy")
        return

    model_path = os.path.join(MODELS_DIR, f"{client.lower().replace(' ','_')}_model.pkl")
    if not os.path.exists(model_path):
        print(f"[!] No trained model for {client}. Train first with --train")
        return

    with open(model_path, "rb") as f:
        model = pickle.load(f)

    with open(input_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not output_file:
        output_file = input_file.replace(".csv", "_ml_scored.csv")

    predictions = []
    for row in rows:
        features = extract_features(row)
        feature_vector = [[features[f] for f in FEATURE_FIELDS]]
        prob = model.predict_proba(feature_vector)[0][1]
        pred_class = model.predict(feature_vector)[0]
        predictions.append({
            "ml_score": round(prob * 100, 1),
            "ml_prediction": "likely_to_convert" if pred_class == 1 else "unlikely",
        })

    fieldnames = list(rows[0].keys()) + ["ml_score", "ml_prediction"]
    for i, row in enumerate(rows):
        row["ml_score"] = predictions[i]["ml_score"]
        row["ml_prediction"] = predictions[i]["ml_prediction"]

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    likely = sum(1 for p in predictions if p["ml_prediction"] == "likely_to_convert")
    print(f"[v] ML scored {len(rows)} leads -> {output_file}")
    print(f"    Likely to convert: {likely} ({round(likely/len(rows)*100,1)}%)")
    print(f"    Avg confidence: {round(sum(p['ml_score'] for p in predictions)/len(predictions),1)}%")


def evaluate(client: str):
    """Show model evaluation metrics."""
    metrics_path = os.path.join(MODELS_DIR, f"{client.lower().replace(' ','_')}_metrics.json")
    if not os.path.exists(metrics_path):
        print(f"[!] No metrics found for {client}. Train first with --train")
        return

    with open(metrics_path, "r") as f:
        metrics = json.load(f)

    print(f"\n{'='*40}")
    print(f"  ML Model Evaluation — {client}")
    print(f"{'='*40}")
    print(f"  Accuracy:  {metrics['accuracy']:.3f}")
    print(f"  Precision: {metrics['precision']:.3f}")
    print(f"  Recall:    {metrics['recall']:.3f}")
    print(f"  F1 Score:  {metrics['f1']:.3f}")
    print(f"  Samples:   {metrics['training_samples']}")
    print(f"\n  Feature Importance:")
    for feat, imp in sorted(metrics["feature_importance"].items(), key=lambda x: abs(x[1]), reverse=True):
        print(f"    {feat}: {imp:.4f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ML Lead Scoring")
    parser.add_argument("--client", required=True, help="Client name")
    parser.add_argument("--train", action="store_true", help="Train model on historical data")
    parser.add_argument("--predict", action="store_true", help="Score leads using trained model")
    parser.add_argument("--input", help="Input CSV for prediction")
    parser.add_argument("--output", help="Output CSV for prediction")
    parser.add_argument("--eval", action="store_true", help="Evaluate model performance")
    args = parser.parse_args()

    if args.train:
        train_model(args.client)
    elif args.predict:
        if not args.input:
            print("[!] Provide --input file for prediction")
            exit(1)
        predict(args.client, args.input, args.output)
    elif args.eval:
        evaluate(args.client)
    else:
        parser.print_help()
