"""
Debug - sprawdza dlaczego bot nie znajduje ruchów.
"""
import cv2
from PIL import ImageGrab
from utils import find_exact_window, get_window_region, focus_window
from cv_utils import find_cards_on_board, draw_matches
from solver_real import build_state_and_layout, grab_game_screenshot
from moves import generate_all_moves
from ai_policy import load_weights, choose_move, compute_features
import time

def debug_moves():
    print("=" * 60)
    print("DEBUG: DLACZEGO BRAK RUCHOW?")
    print("=" * 60)
    print()
    
    # Znajdź okno
    win = find_exact_window("Pasjans")
    if not win:
        print("[ERROR] Nie znaleziono okna")
        return
    
    region = get_window_region(win)
    focus_window(win)
    time.sleep(0.5)
    
    print(f"[INFO] Region okna: {region}")
    
    # Zrób screenshot
    screenshot = grab_game_screenshot(region)
    cv2.imwrite("debug_current_state.png", screenshot)
    print(f"[OK] Screenshot zapisany: debug_current_state.png")
    
    # Wykryj karty
    print(f"\n[INFO] Wykrywanie kart...")
    matches = find_cards_on_board(screenshot, "assets/cards", min_score=0.40)
    print(f"[OK] Znaleziono {len(matches)} kart")
    
    if not matches:
        print("[ERROR] Nie znaleziono kart!")
        return
    
    # Pokaż znalezione karty
    print(f"\n[INFO] Znalezione karty:")
    for i, m in enumerate(matches[:10]):
        print(f"  {i+1}. {m['name']} - ({m['x']}, {m['y']}), rozmiar: {m['w']}x{m['h']}")
    
    # Zbuduj stan
    print(f"\n[INFO] Budowanie stanu gry...")
    state, col_centers, foundation_y, min_y_tableau = build_state_and_layout(matches)
    
    print(f"[OK] Stan zbudowany:")
    print(f"  - Kolumny tableau: {len(state.tableau)}")
    print(f"  - Srodki kolumn X: {col_centers}")
    print(f"  - Foundation Y: {foundation_y}")
    print(f"  - Min Y tableau: {min_y_tableau}")
    
    print(f"\n[INFO] Szczegoly kolumn tableau:")
    for i, col in enumerate(state.tableau):
        print(f"  Kolumna {i} ({col_centers[i] if i < len(col_centers) else '?'}): {len(col)} kart")
        if col:
            for j, card in enumerate(col):
                print(f"    {j+1}. {card.rank}{card.suit} - ({card.x}, {card.y})")
    
    # Generuj ruchy
    print(f"\n[INFO] Generowanie mozliwych ruchow...")
    moves = generate_all_moves(state)
    print(f"[OK] Wygenerowano {len(moves)} ruchow")
    
    if not moves:
        print(f"\n[PROBLEM] Brak mozliwych ruchow!")
        print(f"\n[ANALIZA] Mozliwe przyczyny:")
        
        # Sprawdź czy są asy
        aces = []
        for col in state.tableau:
            for card in col:
                if card.rank == "A":
                    aces.append(card)
        
        print(f"  - Asy w tableau: {len(aces)}")
        if aces:
            print(f"    Asy: {[f'{c.rank}{c.suit}' for c in aces]}")
        else:
            print(f"    [INFO] Brak asow w tableau - to moze byc normalne")
        
        # Sprawdź czy są możliwe ruchy tableau_to_tableau
        possible_tableau_moves = 0
        for from_idx, from_col in enumerate(state.tableau):
            if not from_col:
                continue
            src_card = from_col[-1]
            for to_idx, to_col in enumerate(state.tableau):
                if to_idx == from_idx:
                    continue
                if not to_col:
                    if src_card.rank == "K":
                        possible_tableau_moves += 1
                        print(f"    [MOZLIWY] K{src_card.suit} -> pusta kolumna {to_idx}")
                else:
                    dst_card = to_col[-1]
                    # Sprawdź czy można przenieść
                    from moves import can_stack_on_tableau
                    if can_stack_on_tableau(src_card, dst_card):
                        possible_tableau_moves += 1
                        print(f"    [MOZLIWY] {src_card.rank}{src_card.suit} -> {dst_card.rank}{dst_card.suit} (kol {to_idx})")
        
        print(f"  - Mozliwe ruchy tableau_to_tableau (manualne sprawdzenie): {possible_tableau_moves}")
        
        # Sprawdź logikę can_stack_on_tableau
        print(f"\n[INFO] Test logiki can_stack_on_tableau:")
        from moves import can_stack_on_tableau, is_red, is_black
        test_cards = []
        for col in state.tableau:
            if col:
                test_cards.append(col[-1])
        
        if len(test_cards) >= 2:
            c1, c2 = test_cards[0], test_cards[1]
            print(f"  Test: {c1.rank}{c1.suit} -> {c2.rank}{c2.suit}")
            print(f"    c1 kolor: {'czerwony' if is_red(c1.suit) else 'czarny'}")
            print(f"    c2 kolor: {'czerwony' if is_red(c2.suit) else 'czarny'}")
            print(f"    Kolory rozne: {is_red(c1.suit) != is_red(c2.suit)}")
            can_move = can_stack_on_tableau(c1, c2)
            print(f"    can_stack_on_tableau: {can_move}")
    else:
        print(f"\n[OK] Znaleziono {len(moves)} mozliwych ruchow:")
        for i, move in enumerate(moves[:5]):
            card = move["card"]
            print(f"  {i+1}. {move['type']} - {card.rank}{card.suit}")
            if move['type'] in ('tableau_to_tableau', 'tableau_to_empty'):
                print(f"      Z kolumny {move['from'][1]} do kolumny {move['to'][1]}")
    
    # Zapisz obraz z zaznaczonymi kartami
    debug_img = screenshot.copy()
    draw_matches(debug_img, matches, out_path="debug_moves_cards.png")
    print(f"\n[OK] Obraz z kartami zapisany: debug_moves_cards.png")

if __name__ == "__main__":
    debug_moves()

