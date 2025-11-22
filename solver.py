import time
import pyautogui
from cv_utils import find_cards_on_board
from game_state import GameState, Card
from moves import generate_all_moves
from ai_policy import load_weights, save_weights, choose_move, compute_features, update_after_game

def build_state_from_matches(matches):
    matches = sorted(matches, key=lambda m: m['x'])
    columns = []
    tol = 60
    for m in matches:
        placed = False
        for col in columns:
            if abs(m['x'] - col[0]['x']) < tol:
                col.append(m)
                placed=True
                break
        if not placed:
            columns.append([m])

    tableau=[]
    for col in columns:
        col_sorted = sorted(col, key=lambda m: m['y'])
        cards=[]
        for m in col_sorted:
            name=m['name']
            rank=name[:-1]
            suit=name[-1]
            cards.append(Card(rank,suit,m['x'],m['y'],m['w'],m['h']))
        tableau.append(cards)

    return GameState(tableau=tableau)

def drag_card(card: Card, target: Card | tuple):
    if isinstance(target, Card):
        tx, ty = target.x + target.w//2, target.y + target.h//2
    else:
        tx, ty = target
    sx, sy = card.x + card.w//2, card.y + card.h//2
    pyautogui.moveTo(sx, sy, duration=0.15)
    pyautogui.dragTo(tx, ty, duration=0.2, button='left')

def play_game():
    weights = load_weights()
    history=[]

    while True:
        matches = find_cards_on_board("screenshot_test.png", templates_folder="assets/cards")
        state = build_state_from_matches(matches)
        moves = generate_all_moves(state)

        if not moves:
            print("Brak ruchów – koniec gry.")
            result="lose"
            weights = update_after_game(history, result, weights)
            save_weights(weights)
            return

        for m in moves:
            m["features"] = compute_features(state, m)

        move = choose_move(moves, weights)
        if move is None:
            print("AI nie wybrało ruchu.")
            return

        history.append({
            "features": move["features"]
        })

        print(f"AI ruch: {move['type']} -> {move.get('card').rank}{move.get('card').suit}")

        time.sleep(0.3)
