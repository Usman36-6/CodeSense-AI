
"""Train CodeSense AI models.

Run:
    python train.py
"""

import json
import os
import warnings

import joblib
import matplotlib.pyplot as plt
import pandas as pd

from huggingface_hub import snapshot_download
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    ConfusionMatrixDisplay
)
from sklearn.pipeline import make_pipeline

import ml
from content import LESSONS


# ============================================================
# CONFIGURATION
# ============================================================

MODEL_DIR = "models"
DATA_DIR = "data/pymeta"

MAX_TRAIN_SAMPLES = 12000
TOP_CLASSES = 5

os.makedirs(MODEL_DIR, exist_ok=True)


# ============================================================
# LOAD DATASET
# ============================================================

def load(folder, name):
    """Load and clean a dataset split."""

    file_path = os.path.join(folder, f"{name}.csv")

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    data = pd.read_csv(file_path)

    required_columns = [
        "studentAnswer",
        "all_errortype2",
        "questionId"
    ]

    missing = set(required_columns) - set(data.columns)

    if missing:
        raise ValueError(
            f"Missing columns in {name}.csv: {sorted(missing)}"
        )

    data = data[required_columns].copy()

    data.columns = ["code", "label", "group"]

    data = data.dropna(
        subset=["code", "label", "group"]
    )

    # Normalize text.
    data["code"] = data["code"].astype(str).str.strip()
    data["label"] = data["label"].astype(str).str.strip()

    data = data[
        (data["code"] != "")
        & (data["label"] != "")
    ]

    # Remove non-error categories.
    data = data[
        ~data["label"].isin(["No error", "LogicError"])
    ]

    return data.drop_duplicates(
        subset=["code", "group"]
    ).reset_index(drop=True)


# ============================================================
# SUPERVISED LEARNING: ERROR CLASSIFICATION
# ============================================================

def supervised():

    print("\nDownloading PyMETA dataset...")

    folder = snapshot_download(
        "CircleCat/pymeta",
        repo_type="dataset",
        local_dir=DATA_DIR
    )

    train, val, test = [
        load(folder, name)
        for name in ["train", "dev", "test"]
    ]

    print("\nDataset sizes:")
    print("Training:", len(train))
    print("Validation:", len(val))
    print("Testing:", len(test))

    if train.empty or val.empty or test.empty:
        raise ValueError(
            "Training, validation or test dataset is empty."
        )

    # Select the most frequent error classes.
    classes = (
        train["label"]
        .value_counts()
        .head(TOP_CLASSES)
        .index.tolist()
    )

    if len(classes) < 2:
        raise ValueError(
            "At least two error classes are required."
        )

    train = train[train["label"].isin(classes)]
    val = val[val["label"].isin(classes)]
    test = test[test["label"].isin(classes)]

    if train.empty or val.empty or test.empty:
        raise ValueError(
            "Not enough samples for selected error classes."
        )

    # Limit training size.
    train = train.sample(
        n=min(len(train), MAX_TRAIN_SAMPLES),
        random_state=42
    )

    print("\nSelected error classes:")
    print(classes)

    print("\nTraining class distribution:")
    print(train["label"].value_counts())

    # Check for question overlap between splits.
    train_groups = set(train["group"])
    test_groups = set(test["group"])

    overlap = train_groups.intersection(test_groups)

    print("\nShared question IDs:", len(overlap))

    if overlap:
        warnings.warn(
            "Some question IDs occur in both training and test data. "
            "Check dataset split leakage before trusting test results."
        )

    # --------------------------------------------------------
    # MODEL SELECTION
    # --------------------------------------------------------

    best_model = None
    best_score = -1
    best_params = None

    # Try different regularization and class-weight settings.
    for c_value in [0.1, 0.3, 1, 3, 10]:

        for weight in [None, "balanced"]:

            print(
                f"\nTraining: C={c_value}, "
                f"class_weight={weight}"
            )

            model = make_pipeline(

                TfidfVectorizer(
                    token_pattern=r"\w+|[^\w\s]",
                    ngram_range=(1, 2),
                    max_features=30000,
                    sublinear_tf=True
                ),

                LogisticRegression(
                    C=c_value,
                    max_iter=3000,
                    class_weight=weight,
                    random_state=42
                )
            )

            model.fit(
                train["code"],
                train["label"]
            )

            predictions = model.predict(val["code"])

            score = f1_score(
                val["label"],
                predictions,
                labels=classes,
                average="macro",
                zero_division=0
            )

            print("Validation Macro F1:", round(score, 4))

            if score > best_score:

                best_score = score
                best_model = model

                best_params = {
                    "C": c_value,
                    "class_weight": weight
                }

    if best_model is None:
        raise RuntimeError("Model training failed.")

    print("\nBest model parameters:")
    print(best_params)

    # --------------------------------------------------------
    # BASELINE MODEL
    # --------------------------------------------------------

    baseline = DummyClassifier(
        strategy="most_frequent"
    )

    baseline.fit(
        train["code"],
        train["label"]
    )

    # --------------------------------------------------------
    # FINAL TEST EVALUATION
    # --------------------------------------------------------

    report = {}

    for name, model in [
        ("logistic_regression", best_model),
        ("majority_baseline", baseline)
    ]:

        predictions = model.predict(test["code"])

        accuracy = accuracy_score(
            test["label"],
            predictions
        )

        macro_f1 = f1_score(
            test["label"],
            predictions,
            labels=classes,
            average="macro",
            zero_division=0
        )

        report[name] = {
            "accuracy": round(float(accuracy), 4),
            "macro_f1": round(float(macro_f1), 4)
        }

        print(f"\n{name.upper()} RESULTS")
        print("Accuracy:", round(accuracy, 4))
        print("Macro F1:", round(macro_f1, 4))

        if name == "logistic_regression":

            print("\nClassification Report:")

            print(
                classification_report(
                    test["label"],
                    predictions,
                    labels=classes,
                    zero_division=0
                )
            )

    # --------------------------------------------------------
    # CONFUSION MATRIX
    # --------------------------------------------------------

    predictions = best_model.predict(test["code"])

    fig, ax = plt.subplots(figsize=(10, 7))

    ConfusionMatrixDisplay.from_predictions(
        test["label"],
        predictions,
        labels=classes,
        display_labels=classes,
        xticks_rotation=45,
        cmap="viridis",
        ax=ax
    )

    plt.title("CodeSense AI - Error Classification")

    plt.tight_layout()

    plt.savefig(
        os.path.join(MODEL_DIR, "confusion.png"),
        dpi=150
    )

    plt.close(fig)

    # Save trained model.
    joblib.dump(
        best_model,
        os.path.join(MODEL_DIR, "classifier.joblib")
    )

    report["selected_parameters"] = best_params
    report["validation_macro_f1"] = round(
        float(best_score), 4
    )
    report["classes"] = classes

    return report


# ============================================================
# REINFORCEMENT LEARNING: ADAPTIVE TUTOR
# ============================================================

def reinforcement():

    print("\nTraining Q-learning tutor...")

    q = {}
    topics = list(LESSONS)

    if not topics:
        raise ValueError("No lessons available for simulation.")

    # Train Q-learning policy.
    training_results = ml.simulate(
        policy="q",
        q=q,
        episodes=30000,
        topics=topics,
        learn=True,
        seed=42
    )

    # Save learned Q-table.
    with open(
        os.path.join(MODEL_DIR, "q.json"),
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(q, file, indent=2)

    print("\nQ-learning training results:")
    print(training_results)

    # Evaluate all policies with the same test settings.
    evaluation = {}

    for policy in ["fixed", "rule", "q"]:

        evaluation[policy] = ml.simulate(
            policy=policy,
            q=q,
            episodes=2000,
            topics=topics,
            learn=False,
            seed=99,
            speed=(0.01, 0.15)
        )

    return {
        "training": training_results,
        "evaluation": evaluation
    }


# ============================================================
# MAIN EXECUTION
# ============================================================

if __name__ == "__main__":

    print("=" * 50)
    print("       CODESENSE AI MODEL TRAINING")
    print("=" * 50)

    result = {
        "reinforcement_simulated": reinforcement()
    }

    result["supervised"] = supervised()

    report_path = os.path.join(
        MODEL_DIR,
        "report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=2
        )

    print("\n" + "=" * 50)
    print("TRAINING COMPLETED")
    print("=" * 50)

    print(json.dumps(result, indent=2))

    print("\nSaved files:")
    print("- models/classifier.joblib")
    print("- models/q.json")
    print("- models/confusion.png")
    print("- models/report.json")
