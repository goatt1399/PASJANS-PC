# moves.py
from game_state import GameState, Card

def normalize_rank(r: str) -> str:
    """Zamienia '10' na 'T', resztę zostawia."""
    return "T" if r == "10" else r

RANKS = "A23456789TJQK"
RANK_INDEX = {normalize_rank(r): i for i, r in enumerate(RANKS)}


def is_red(suit: str) -> bool:
    return suit in ("H", "D")


def is_black(suit: str) -> bool:
    return suit in ("S", "C")


def can_move_to_foundation(card: Card, state: GameState) -> bool:
    """
    Prosta wersja: na fundament wysyłamy TYLKO asy.
    Nie patrzymy na state.foundations, gra sama pilnuje legalności
    po double-clicku.
    """
    cr = normalize_rank(card.rank)
    return cr == "A"


def can_stack_on_tableau(src: Card, dst: Card) -> bool:
    sr = normalize_rank(src.rank)
    dr = normalize_rank(dst.rank)

    if is_red(src.suit) == is_red(dst.suit):
        return False

    # musi być o 1 niżej
    return RANK_INDEX[sr] + 1 == RANK_INDEX[dr]


def generate_all_moves(state: GameState):
    moves = []

    # tableau → fundament
    for col_idx, col in enumerate(state.tableau):
        if not col:
            continue
        card = col[-1]
        if can_move_to_foundation(card, state):
            moves.append(
                {
                    "type": "to_foundation",
                    "card": card,
                    "from": ("tableau", col_idx),
                }
            )

    # tableau → tableau
    for from_idx, from_col in enumerate(state.tableau):
        if not from_col:
            continue
        src_card = from_col[-1]

        for to_idx, to_col in enumerate(state.tableau):
            if to_idx == from_idx:
                continue

            if not to_col:
                if normalize_rank(src_card.rank) == "K":
                    moves.append(
                        {
                            "type": "tableau_to_empty",
                            "card": src_card,
                            "from": ("tableau", from_idx),
                            "to": ("tableau", to_idx),
                        }
                    )
                continue

            dst_card = to_col[-1]
            if can_stack_on_tableau(src_card, dst_card):
                moves.append(
                    {
                        "type": "tableau_to_tableau",
                        "card": src_card,
                        "from": ("tableau", from_idx),
                        "to": ("tableau", to_idx),
                    }
                )

    return moves
