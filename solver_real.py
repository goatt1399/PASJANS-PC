import time
import cv2
import numpy as np
import pyautogui
from PIL import ImageGrab

from game_state import GameState, Card
from moves import generate_all_moves
from ai_policy import (
    load_weights,
    save_weights,
    compute_features,
    choose_move,
    update_after_game,
)
from cv_utils import find_cards_on_board
from utils import find_exact_window, get_window_region, focus_window

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.03

# ======================================================
# 0. DPI / skalowanie (u Ciebie i tak wychodzi 1.0)
# ======================================================
_screen_img = ImageGrab.grab()
LOGICAL_SCREEN_W, LOGICAL_SCREEN_H = _screen_img.size
PHYS_SCREEN_W, PHYS_SCREEN_H = pyautogui.size()

SCALE_X = PHYS_SCREEN_W / LOGICAL_SCREEN_W
SCALE_Y = PHYS_SCREEN_H / LOGICAL_SCREEN_H

print(
    f"[dpi] logical={LOGICAL_SCREEN_W}x{LOGICAL_SCREEN_H}, "
    f"physical={PHYS_SCREEN_W}x{PHYS_SCREEN_H}, "
    f"scale=({SCALE_X:.3f},{SCALE_Y:.3f})"
)


def logical_to_physical(x: float, y: float):
    px = int(round(x * SCALE_X))
    py = int(round(y * SCALE_Y))
    return px, py


# ======================================================
# 1. Szablon rewersu (stock)
# ======================================================
STOCK_TEMPLATE_PATH = "assets/cardback120x.png"

_stock_template_bgr = cv2.imread(STOCK_TEMPLATE_PATH, cv2.IMREAD_COLOR)
if _stock_template_bgr is None:
    print(f"[stock] WARNING: nie udało się wczytać {STOCK_TEMPLATE_PATH}")
    _stock_template_gray = None
else:
    _stock_template_gray = cv2.cvtColor(_stock_template_bgr, cv2.COLOR_BGR2GRAY)
    print(f"[stock] Template loaded from {STOCK_TEMPLATE_PATH}")


# ======================================================
# 2. Screenshot okna gry (LOGICZNE współrzędne)
# ======================================================
def grab_game_screenshot(region):
    left, top, width, height = region
    # Koryguj ujemne współrzędne - PIL przycina bbox do zakresu ekranu
    actual_left = max(0, left)
    actual_top = max(0, top)
    actual_right = min(left + width, pyautogui.size()[0])
    actual_bottom = min(top + height, pyautogui.size()[1])
    
    img = ImageGrab.grab(bbox=(actual_left, actual_top, actual_right, actual_bottom))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


# ======================================================
# 3. Budowa GameState + layout
# ======================================================
def build_state_and_layout(matches):
    """
    Zwraca:
      - GameState
      - listę środków X kolumn tableau (w WSPÓŁRZĘDNYCH SCREENSHOTA)
      - Y fundamentów (też w WSPÓŁRZĘDNYCH SCREENSHOTA)
      - min_y_tableau (górny rząd kart w tableau)
    """
    if not matches:
        return GameState(tableau=[]), [], 0, 0

    centers_y = [m["y"] + m["h"] / 2 for m in matches]
    min_cy, max_cy = min(centers_y), max(centers_y)
    split_y = (min_cy + max_cy) / 2

    top_matches = [m for m in matches if m["y"] + m["h"] / 2 <= split_y]
    bottom_matches = [m for m in matches if m["y"] + m["h"] / 2 > split_y]

    # --- Tableau z dolnego rzędu ---
    bottom_matches = sorted(bottom_matches, key=lambda m: m["x"])
    columns = []
    tol = 80  # tolerancja łączenia w kolumny

    for m in bottom_matches:
        placed = False
        for col in columns:
            if abs(m["x"] - col[0]["x"]) < tol:
                col.append(m)
                placed = True
                break
        if not placed:
            columns.append([m])

    tableau = []
    col_centers = []
    min_y_tableau = 10**9
    card_heights = []

    for col in columns:
        col_sorted = sorted(col, key=lambda m: m["y"])
        if not col_sorted:
            continue

        cx = int(sum(m["x"] + m["w"] // 2 for m in col_sorted) / len(col_sorted))
        col_centers.append(cx)

        cards = []
        for m in col_sorted:
            name = m["name"]
            rank = name[:-1]
            suit = name[-1]
            cards.append(Card(rank, suit, m["x"], m["y"], m["w"], m["h"]))

            if m["y"] < min_y_tableau:
                min_y_tableau = m["y"]
            card_heights.append(m["h"])

        tableau.append(cards)

    if card_heights:
        avg_h = int(sum(card_heights) / len(card_heights))
    else:
        avg_h = 160

    # --- Fundamenty z górnego rzędu ---
    foundations = {"S": [], "H": [], "D": [], "C": []}
    foundation_y = 0

    if top_matches:
        top_sorted = sorted(top_matches, key=lambda m: m["x"])
        foundation_cards = top_sorted[2:] if len(top_sorted) > 2 else []
        for m in foundation_cards:
            name = m["name"]
            rank = name[:-1]
            suit = name[-1]
            card = Card(rank, suit, m["x"], m["y"], m["w"], m["h"])
            foundations[suit] = [card]
        if foundation_cards:
            foundation_y = int(
                sum(m["y"] + m["h"] // 2 for m in foundation_cards) / len(foundation_cards)
            )

    if foundation_y == 0:
        if min_y_tableau < 10**9:
            foundation_y = max(0, min_y_tableau - int(avg_h * 1.1))
        else:
            foundation_y = 80

    print(
        f"[layout] min_y_tableau={min_y_tableau}, avg_h={avg_h}, foundation_y={foundation_y}"
    )

    state = GameState(tableau=tableau, foundations=foundations)
    return state, col_centers, foundation_y, min_y_tableau


# ======================================================
# 4. Double-click / drag & drop (DPI-aware)
# ======================================================
def perform_move(move, state, region, col_centers, foundation_y, min_y_tableau):
    left, top, width, height = region  # LOGICZNE współrzędne okna
    
    # Koryguj ujemne współrzędne (okno może być częściowo poza ekranem)
    # PIL przycina screenshot do zakresu ekranu, więc współrzędne kart są względem (actual_left, actual_top)
    actual_left = max(0, left)
    actual_top = max(0, top)

    def card_center_local(card: Card):
        return card.x + card.w // 2, card.y + card.h // 2

    card = move["card"]
    cx_local, cy_local = card_center_local(card)
    cy_local += 10  # trochę niżej niż środek karty
    
    # Współrzędne karty są w przestrzeni screenshotu (który zaczyna się od (actual_left, actual_top))
    # Konwertuj do współrzędnych ekranu
    sx_logical = actual_left + cx_local
    sy_logical = actual_top + cy_local
    sx, sy = logical_to_physical(sx_logical, sy_logical)

    # aktywuj okno
    ax_logical = actual_left + 20
    ay_logical = actual_top + 20
    ax, ay = logical_to_physical(ax_logical, ay_logical)
    pyautogui.click(ax, ay, button="left")
    time.sleep(0.03)

    # --- ruch na fundament: oddajemy logice gry (double-click) ---
    if move["type"] == "to_foundation":
        pyautogui.moveTo(sx, sy, duration=0.08)
        time.sleep(0.02)
        pyautogui.doubleClick(sx, sy, button="left")
        print(
            f"[click-debug] to_foundation {card.rank}{card.suit} "
            f"local=({cx_local},{cy_local}) phys=({sx},{sy})"
        )
        return

    # --- ruchy pomiędzy kolumnami: drag & drop ---
    if move["type"] in ("tableau_to_tableau", "tableau_to_empty"):
        dst_col = move["to"][1]

        # domyślnie celujemy w środek kolumny na wysokości tableau
        if 0 <= dst_col < len(col_centers):
            tx_local = col_centers[dst_col]
        else:
            tx_local = cx_local

        # jeżeli w docelowej kolumnie coś stoi, celujemy tuż pod ostatnią kartę
        dst_cards = (
            state.tableau[dst_col] if 0 <= dst_col < len(state.tableau) else []
        )
        if dst_cards:
            bottom = dst_cards[-1]
            ty_local = bottom.y + bottom.h + 25
        else:
            ty_local = min_y_tableau + 30

        tx_logical = actual_left + tx_local
        ty_logical = actual_top + ty_local
        tx, ty = logical_to_physical(tx_logical, ty_logical)

        pyautogui.moveTo(sx, sy, duration=0.08)
        time.sleep(0.02)
        pyautogui.mouseDown(button="left")
        time.sleep(0.03)
        pyautogui.moveTo(tx, ty, duration=0.15)
        time.sleep(0.02)
        pyautogui.mouseUp(button="left")

        print(
            f"[drag-debug] {move['type']} {card.rank}{card.suit} "
            f"src_local=({cx_local},{cy_local}) dst_local=({tx_local},{ty_local}) "
            f"src_phys=({sx},{sy}) dst_phys=({tx},{ty})"
        )
        return


# ======================================================
# 5. Znalezienie stosu dobierania po szablonie
# ======================================================
def find_stock_center_local(screenshot) -> tuple[int, int] | None:
    if _stock_template_gray is None:
        return None

    if "PIL" in str(type(screenshot)):
        screenshot = np.array(screenshot)
    img_bgr = screenshot.copy()
    img_gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    th, tw = _stock_template_gray.shape[:2]
    if img_gray.shape[0] < th or img_gray.shape[1] < tw:
        return None

    res = cv2.matchTemplate(img_gray, _stock_template_gray, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(res)

    # obniżam próg do 0.25 – u Ciebie ~0.31
    if max_val < 0.25:
        print(f"[stock] match too weak: {max_val:.2f}")
        return None

    x, y = max_loc
    cx = x + tw // 2
    cy = y + th // 2
    print(f"[stock] match ok: {max_val:.2f} at ({cx},{cy}) (lewy gorny rog: {x},{y}, rozmiar szablonu: {tw}x{th})")
    return cx, cy


def click_stock(region, screenshot, col_centers, foundation_y):
    """
    Najpierw szukamy rewersu po szablonie, jak się nie uda – używamy
    prostego heurystycznego miejsca (lewy górny róg obszaru gry).
    """
    left, top, width, height = region
    
    # Koryguj ujemne współrzędne
    actual_left = max(0, left)
    actual_top = max(0, top)

    # 1) spróbuj znaleźć rewers
    stock_center = find_stock_center_local(screenshot)
    
    # Sprawdź czy znaleziona pozycja jest rozsądna (stock powinien być w lewym górnym rogu)
    # Jeśli pozycja jest za daleko w prawo (> 30% szerokości), prawdopodobnie to nie stock
    if stock_center is not None:
        sx_local, sy_local = stock_center
        screenshot_width = screenshot.shape[1]
        
        # Stock powinien być w lewej części ekranu (pierwsze 25% szerokości)
        if sx_local > screenshot_width * 0.25:
            print(f"[stock-debug] Znaleziona pozycja ({sx_local}, {sy_local}) jest za daleko w prawo - uzywam heurystyki")
            stock_center = None
        else:
            print(f"[stock-debug] Znaleziono stock w lokalnych: ({sx_local}, {sy_local})")
    
    if stock_center is None:
        # 2) fallback: użyj pozycji fundamentów jako odniesienia
        # Stock jest zwykle na tej samej wysokości co fundamenty, ale po lewej stronie
        if foundation_y > 0:
            # Stock jest na wysokości fundamentów
            sy_local = foundation_y
            # Stock jest w lewym górnym rogu - użyj stałej pozycji (około 80-120px od lewej)
            # Nie używaj col_centers, bo mogą być niepoprawne
            sx_local = 100  # Stała pozycja - stock jest zwykle około 100px od lewej krawędzi okna
            print(f"[stock-debug] Uzywam heurystyki: ({sx_local}, {sy_local}) (na wysokosci fundamentow, 100px od lewej)")
        else:
            # Ostateczny fallback: lewy górny róg
            sx_local = 100  # Stała pozycja
            sy_local = int(height * 0.10)  # 10% od góry
            print(f"[stock-debug] Uzywam ostatecznego fallback: ({sx_local}, {sy_local})")

    # Współrzędne screenshotu są względem (actual_left, actual_top) na ekranie
    # Screenshot jest przycinany przez PIL, więc zaczyna się od (actual_left, actual_top)
    # Współrzędne lokalne (sx_local, sy_local) są względem początku screenshotu
    # Więc pozycja na ekranie to: actual_left + sx_local, actual_top + sy_local
    sx_logical = actual_left + sx_local
    sy_logical = actual_top + sy_local
    sx, sy = logical_to_physical(sx_logical, sy_logical)
    
    print(
        f"[stock-debug] Region: left={left}, top={top}, actual=({actual_left},{actual_top}), size={width}x{height}"
    )
    print(
        f"[stock-debug] Wspolrzedne: local=({sx_local},{sy_local}) -> logical=({sx_logical},{sy_logical}) -> phys=({sx},{sy})"
    )
    print(
        f"[stock] Klik w stos na pozycji ekranu: ({sx},{sy})"
    )

    pyautogui.click(sx, sy)


# ======================================================
# 6. Główna pętla
# ======================================================
def play_real_game():
    win = find_exact_window("Pasjans")  # dokładny tytuł okna
    if not win:
        print("[ERROR] Nie znaleziono okna 'Pasjans'")
        return

    region = get_window_region(win)  # LOGICZNE
    focus_window(win)
    print(f"[window] Using exact match window '{win.title}', region={region}")

    weights = load_weights()
    history: list[dict] = []
    turn = 0
    stock_clicks = 0
    MAX_STOCK_CLICKS = 60

    while True:
        turn += 1
        print(f"\n===== TURA {turn} =====")

        screenshot = grab_game_screenshot(region)
        cv2.imwrite("last_frame.png", screenshot)

        matches = find_cards_on_board(
            screenshot, "assets/cards", min_score=0.30  # Obniżony próg dla lepszej detekcji (0.30 znajduje różne karty)
        )

        if not matches:
            print("[cv_utils] Nic nie rozpoznano – koniec.")
            break

        state, col_centers, foundation_y, min_y_tableau = build_state_and_layout(matches)
        moves = generate_all_moves(state)
        
        # Debug: pokaż ile kart i jakie
        if turn == 1 or turn % 10 == 0:
            card_names = [m['name'] for m in matches]
            unique_cards = set(card_names)
            print(f"[debug] Karty: {len(matches)} znalezionych, {len(unique_cards)} unikalnych")
            if len(unique_cards) <= 5:
                print(f"[debug] Unikalne: {sorted(unique_cards)}")
            print(f"[debug] Kolumny tableau: {len(state.tableau)}")
            print(f"[debug] Mozliwe ruchy: {len(moves)}")

        # brak ruchów → próbujemy dobrać kartę
        if not moves:
            if stock_clicks < MAX_STOCK_CLICKS:
                click_stock(region, screenshot, col_centers, foundation_y)
                stock_clicks += 1
                time.sleep(0.4)
                continue
            else:
                print("[ERROR] Brak ruchow i wyczerpany stos - koniec gry.")
                result = "lose"
                weights = update_after_game(history, result, weights)
                save_weights(weights)
                print("[OK] Zapisano wagi AI.")
                break

        stock_clicks = 0

        for m in moves:
            m["features"] = compute_features(state, m)

        move = choose_move(moves, weights, epsilon=0.1)
        if move is None:
            print("[ERROR] AI nie wybralo ruchu.")
            break

        print(f"[AI] Ruch: {move['type']} -> {move['card'].rank}{move['card'].suit}")

        history.append({"features": move["features"]})

        perform_move(move, state, region, col_centers, foundation_y, min_y_tableau)
        time.sleep(0.4)

    print("KONIEC GRY.")


if __name__ == "__main__":
    play_real_game()
