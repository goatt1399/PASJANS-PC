"""
Test uruchomienia bota - sprawdza czy bot faktycznie gra.
Uruchamia grę, czeka na start, a następnie uruchamia solver_real.py
"""
import time
import os
import sys
from launcher import launch_shortcut
from utils import find_exact_window, focus_window, get_window_region

def prepare_game():
    """Przygotowuje grę do testu"""
    print("=" * 60)
    print("PRZYGOTOWANIE GRY DO TESTU BOTA")
    print("=" * 60)
    print()
    
    game_path = r"C:\Users\spupi\Desktop\Pasjans.lnk"
    
    if not os.path.exists(game_path):
        print(f"[ERROR] Nie znaleziono skrotu gry: {game_path}")
        return False
    
    print("[1/3] Uruchamianie gry...")
    try:
        launch_shortcut(game_path)
        print(f"      Czekam 12 sekund na start gry...")
        time.sleep(12)
        print(f"[OK] Gra uruchomiona")
    except Exception as e:
        print(f"[ERROR] Blad uruchamiania gry: {e}")
        return False
    
    print(f"\n[2/3] Wyszukiwanie okna gry...")
    try:
        win = find_exact_window("Pasjans")
        if not win:
            # Spróbuj też innych wariantów
            from utils import find_window_by_title
            for title in ('Pasjans', 'pasjans', 'solitaire'):
                win = find_window_by_title(title)
                if win:
                    break
        
        if not win:
            print(f"[ERROR] Nie znaleziono okna gry")
            return False
        
        print(f"      Znaleziono okno: {win.title}")
        focus_window(win)
        time.sleep(1.0)
        region = get_window_region(win)
        print(f"      Region okna: {region}")
        print(f"[OK] Okno gry gotowe")
    except Exception as e:
        print(f"[ERROR] Blad wyszukiwania okna: {e}")
        return False
    
    print(f"\n[3/3] Instrukcje:")
    print(f"      - Upewnij sie, ze gra jest wczytana")
    print(f"      - Rozpocznij nowa gre (jesli potrzeba)")
    print(f"      - Bot rozpocznie gre za 5 sekund...")
    print()
    
    for i in range(5, 0, -1):
        print(f"      Start za {i} sekund...", end='\r')
        time.sleep(1)
    print()
    
    return True

def main():
    print("\n" + "=" * 60)
    print("TEST URUCHOMIENIA BOTA")
    print("=" * 60)
    print()
    
    if not prepare_game():
        print("\n[ERROR] Nie udalo sie przygotowac gry")
        return 1
    
    print("\n" + "=" * 60)
    print("URUCHAMIANIE BOTA")
    print("=" * 60)
    print()
    print("[INFO] Bot rozpoczyna gre...")
    print("[INFO] Bot bedzie:")
    print("  - Robil screenshoty stanu gry")
    print("  - Rozpoznawal karty")
    print("  - Wykonywal ruchy")
    print("  - Klikal w stock (stos) gdy brak ruchow")
    print()
    print("[INFO] Aby zatrzymac bota, nacisnij Ctrl+C")
    print()
    
    try:
        # Importuj i uruchom solver_real
        from solver_real import play_real_game
        play_real_game()
    except KeyboardInterrupt:
        print("\n\n[INFO] Bot zatrzymany przez uzytkownika")
        return 0
    except Exception as e:
        print(f"\n[ERROR] Blad podczas dzialania bota: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 60)
    print("TEST ZAKONCZONY")
    print("=" * 60)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

