import json
import os
import random

WEIGHTS_FILE = "ai_weights.json"

DEFAULT_WEIGHTS = {
    "bias": 0.2,
    "to_foundation": 1.5,
    "src_height_norm": -0.2,
    "creates_empty_col": 1.0,
    "to_empty_col": 0.4
}


# ------------------------------------------------------------
# ŁADOWANIE / ZAPIS WAG
# ------------------------------------------------------------
def load_weights():
    if os.path.exists(WEIGHTS_FILE):
        with open(WEIGHTS_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_WEIGHTS.copy()


def save_weights(weights):
    with open(WEIGHTS_FILE, "w") as f:
        json.dump(weights, f, indent=2)


# ------------------------------------------------------------
# CECHY RUCHU (FEATURES)
# ------------------------------------------------------------
def compute_features(state, move):
    """
    Tworzy cechy opisujące ruch – używane przez AI do oceny.
    Format move:
        {
            "type": "...",
            "card": Card(),
            "from": ("tableau", col_idx),
            "to": ("tableau", col_idx)
        }
    """
    features = {}

    # Zawsze dodaj bias, stała wartość
    features["bias"] = 1.0

    # Czy ruch idzie na fundament?
    features["to_foundation"] = 1.0 if move["type"] == "to_foundation" else 0.0

    # ---- ŹRÓDŁO RUCHU ----
    src_type = move["from"][0]
    src_col = move["from"][1] if len(move["from"]) > 1 else 0

    src_height = 0
    if src_type == "tableau" and 0 <= src_col < len(state.tableau):
        src_height = len(state.tableau[src_col])

    # normalizacja 0–1
    features["src_height_norm"] = src_height / 13.0

    # Czy w wyniku ruchu źródło stanie się puste?
    features["creates_empty_col"] = 1.0 if (src_height == 1 and src_type == "tableau") else 0.0

    # ---- MIEJSCE DOCELOWE ----
    to_empty = 0.0
    if "to" in move:
        to_type = move["to"][0]
        to_col = move["to"][1] if len(move["to"]) > 1 else None

        if (
            to_type == "tableau"
            and to_col is not None
            and 0 <= to_col < len(state.tableau)
            and len(state.tableau[to_col]) == 0
        ):
            to_empty = 1.0

    features["to_empty_col"] = to_empty

    return features


# ------------------------------------------------------------
# OCENA RUCHU
# ------------------------------------------------------------
def score(features, weights):
    return sum(features.get(k, 0) * weights.get(k, 0) for k in features)


# ------------------------------------------------------------
# WYBÓR RUCHU (EPSILON-GREEDY)
# ------------------------------------------------------------
def choose_move(moves, weights, epsilon=0.1):
    if not moves:
        return None

    # eksploracja (losowy ruch)
    if random.random() < epsilon:
        return random.choice(moves)

    # eksploatacja (najlepszy ruch)
    best = None
    best_score = -999999

    for m in moves:
        s = score(m["features"], weights)
        if s > best_score:
            best_score = s
            best = m

    return best


# ------------------------------------------------------------
# PROSTE UCZENIE PO GRZE
# ------------------------------------------------------------
def update_after_game(history, result, weights, lr=0.05):
    """
    result = "win" lub "loss"
    history = lista {features}
    """
    target = 1.0 if result == "win" else 0.0

    for step in history:
        predicted = score(step["features"], weights)
        error = target - predicted

        # aktualizacja wag
        for k, v in step["features"].items():
            weights[k] += lr * error * v

    return weights
