
"""Three machine learning components of CodeSense AI.

1. Unsupervised Learning: K-Means Clustering
2. Reinforcement Learning: Tabular Q-Learning
3. Student performance simulation
"""

import random
import numpy as np
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


# ============================================================
# CONFIGURATION
# ============================================================

ACTIONS = [
    "explanation",
    "example",
    "easier exercise",
    "harder exercise",
    "revision"
]

FEATURES = [
    "theory",
    "practical",
    "attempts",
    "hints",
    "independent",
    "time"
]

REQUIRED_COLUMNS = [
    "student",
    "kind",
    "success",
    "hints",
    "seconds"
]


# ============================================================
# 1. UNSUPERVISED LEARNING: K-MEANS CLUSTERING
# ============================================================

def student_features(log):
    """
    Convert student attempt logs into numerical features.
    Each row represents one student.
    """

    if log is None or log.empty:
        return pd.DataFrame(columns=FEATURES)

    missing = set(REQUIRED_COLUMNS) - set(log.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    data = log.copy()

    # Convert numerical columns safely.
    for column in ["success", "hints", "seconds"]:
        data[column] = pd.to_numeric(
            data[column], errors="coerce"
        )

    data["success"] = data["success"].fillna(0).clip(0, 1)
    data["hints"] = data["hints"].fillna(0).clip(lower=0)
    data["seconds"] = data["seconds"].fillna(0).clip(lower=0)

    rows = {}

    for student_id, attempts in data.groupby("student"):

        # Theory performance.
        quizzes = attempts[attempts["kind"] == "quiz"]
        theory = quizzes["success"].mean()

        # Practical coding performance.
        coding = attempts[attempts["kind"] == "code"]
        practical = coding["success"].mean()

        # Total attempts.
        total_attempts = len(attempts)

        # Average hints used.
        average_hints = attempts["hints"].mean()

        # Independent successful attempts.
        independent = (
            (attempts["success"] == 1)
            & (attempts["hints"] == 0)
        ).mean()

        # Average completion time.
        average_time = attempts["seconds"].mean()

        rows[student_id] = [
            theory,
            practical,
            total_attempts,
            average_hints,
            independent,
            average_time
        ]

    features = pd.DataFrame.from_dict(
        rows,
        orient="index",
        columns=FEATURES
    )

    return features.replace(
        [np.inf, -np.inf], np.nan
    ).fillna(0)


def cluster(table, max_clusters=5):
    """
    Find the best K-Means clustering using silhouette score.

    Returns:
        (best_score, best_labels) or None.
    """

    if table is None or table.empty:
        return None

    if len(table) < 3:
        return None

    if not isinstance(max_clusters, int) or max_clusters < 2:
        raise ValueError("max_clusters must be at least 2.")

    # Clean invalid values.
    clean_table = table.replace(
        [np.inf, -np.inf], np.nan
    ).fillna(0)

    # Normalize features.
    scaler = StandardScaler()
    X = scaler.fit_transform(clean_table)

    best_result = None

    upper_k = min(max_clusters, len(clean_table) - 1)

    for k in range(2, upper_k + 1):

        model = KMeans(
            n_clusters=k,
            n_init=10,
            random_state=42
        )

        labels = model.fit_predict(X)

        unique_labels = len(set(labels))

        # Silhouette requires at least 2 clusters
        # and fewer clusters than samples.
        if unique_labels < 2 or unique_labels >= len(X):
            continue

        score = silhouette_score(X, labels)

        if best_result is None or score > best_result[0]:
            best_result = (score, labels)

    return best_result


# ============================================================
# 2. REINFORCEMENT LEARNING: Q-LEARNING
# ============================================================

def state(topic, mastery, last_ok, tries):
    """
    Convert student learning information into a Q-learning state.
    """

    mastery = float(np.clip(mastery, 0, 1))
    mastery_level = min(int(mastery * 3), 2)

    return (
        f"{topic}|"
        f"{mastery_level}|"
        f"{int(bool(last_ok))}|"
        f"{int(tries > 3)}"
    )


def reward(success, hints_used):
    """
    Reward independent success more than assisted success.
    """

    if not success:
        return -0.2

    return 0.5 if hints_used else 1.0


def q_update(
    q,
    current_state,
    action,
    reward_value,
    next_state,
    alpha=0.1,
    gamma=0.9,
    terminal=False
):
    """
    Update Q-table using the Bellman equation.
    """

    if not 0 <= action < len(ACTIONS):
        raise ValueError("Invalid action index.")

    if not 0 < alpha <= 1:
        raise ValueError("alpha must be between 0 and 1.")

    if not 0 <= gamma <= 1:
        raise ValueError("gamma must be between 0 and 1.")

    # Initialize current state.
    current_values = q.setdefault(
        current_state,
        [0.0] * len(ACTIONS)
    )

    # Initialize next state.
    next_values = q.setdefault(
        next_state,
        [0.0] * len(ACTIONS)
    )

    # No future reward after terminal state.
    future_reward = 0.0 if terminal else max(next_values)

    # Q-learning update.
    old_value = current_values[action]

    current_values[action] = old_value + alpha * (
        reward_value
        + gamma * future_reward
        - old_value
    )


def choose(q, current_state, epsilon=0.0, rng=None):
    """
    Select an action using epsilon-greedy strategy.
    """

    if not 0 <= epsilon <= 1:
        raise ValueError("epsilon must be between 0 and 1.")

    if rng is None:
        rng = random

    # Exploration: choose a random action.
    if rng.random() < epsilon or current_state not in q:
        return rng.randrange(len(ACTIONS))

    # Exploitation: choose the best known action.
    return int(np.argmax(q[current_state]))


# ============================================================
# 3. STUDENT SIMULATION
# ============================================================

def simulate(
    policy,
    q,
    episodes,
    topics,
    learn=False,
    seed=42,
    speed=(0.02, 0.12),
    max_steps=20
):
    """
    Simulate virtual students learning through an adaptive tutor.

    Policies:
        fixed: Same activity sequence.
        rule: Rule-based decisions.
        q: Q-learning decisions.
    """

    if policy not in {"fixed", "rule", "q"}:
        raise ValueError(
            "Policy must be 'fixed', 'rule', or 'q'."
        )

    if not isinstance(episodes, int) or episodes <= 0:
        raise ValueError("episodes must be a positive integer.")

    if not topics:
        raise ValueError("At least one topic is required.")

    if max_steps <= 0:
        raise ValueError("max_steps must be positive.")

    if speed[0] <= 0 or speed[1] < speed[0]:
        raise ValueError("Invalid learning speed range.")

    # Local random generator keeps simulations reproducible.
    rng = random.Random(seed)

    total_reward = 0.0
    completed_students = 0
    independent_successes = 0
    practice_steps = 0

    for _ in range(episodes):

        topic = rng.choice(topics)

        mastery = rng.uniform(0, 0.6)
        learning_gain = rng.uniform(*speed)

        last_success = False
        tries = 0

        for step in range(max_steps):

            current_state = state(
                topic,
                mastery,
                last_success,
                tries
            )

            # ----------------------------------------
            # Select action according to policy.
            # ----------------------------------------

            if policy == "fixed":

                action = step % len(ACTIONS)

            elif policy == "rule":

                if mastery < 0.33:
                    action = 2
                elif last_success:
                    action = 3
                else:
                    action = 1

            else:

                epsilon = 0.2 if learn else 0.0

                action = choose(
                    q,
                    current_state,
                    epsilon,
                    rng
                )

            # ----------------------------------------
            # Determine activity effectiveness.
            # ----------------------------------------

            fits_level = [
                mastery < 0.3,
                mastery < 0.5,
                mastery < 0.6,
                mastery > 0.5,
                mastery > 0.6
            ][action]

            # Exercise and revision are practice activities.
            is_practice = action >= 2

            difficulty = {
                2: 0.15,
                3: -0.2,
                4: -0.1
            }.get(action, 0)

            # ----------------------------------------
            # Simulate student performance.
            # ----------------------------------------

            success = False
            used_hint = False

            if is_practice:

                probability = np.clip(
                    mastery + 0.2 + difficulty,
                    0.05,
                    0.95
                )

                success = rng.random() < probability

                used_hint = (
                    success and rng.random() > mastery
                )

                practice_steps += 1

                if success and not used_hint:
                    independent_successes += 1

            # ----------------------------------------
            # Update student mastery.
            # ----------------------------------------

            improvement = (
                learning_gain
                if fits_level
                else learning_gain * 0.3
            )

            mastery = min(
                1.0,
                mastery + improvement
            )

            tries = 0 if success else tries + 1

            current_reward = reward(
                success,
                used_hint
            ) if is_practice else 0.0

            total_reward += current_reward

            # ----------------------------------------
            # Q-learning update.
            # ----------------------------------------

            next_state = state(
                topic,
                mastery,
                success,
                tries
            )

            completed = mastery >= 0.9

            if policy == "q" and learn:

                q_update(
                    q,
                    current_state,
                    action,
                    current_reward,
                    next_state,
                    terminal=completed
                )

            # Stop when mastery target is achieved.
            if completed:

                completed_students += 1
                break

            last_success = success

    # ----------------------------------------
    # Return evaluation metrics.
    # ----------------------------------------

    return {
        "avg_reward": round(total_reward / episodes, 3),

        "completion_rate": round(
            completed_students / episodes, 3
        ),

        "independent_success": round(
            independent_successes / max(practice_steps, 1),
            3
        )
    }
