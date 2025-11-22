import time
import os
from datetime import datetime
from PIL import ImageGrab

from utils import (
    get_active_screen_region,
    find_window_by_title,
    get_window_region,
    focus_window,
)
from auto_extract_templates import extract_rectangles
from launcher import launch_shortcut


def capture_region_to(path, region):
    """Zapisuje screenshot z podanego regionu ekranu do pliku."""
    if region:
        left, top, w, h = region
        bbox = (left, top, left + w, top + h)
    else:
        bbox = None
    img = ImageGrab.grab(bbox=bbox)
    img.save(path)


def pick_game_window(title_hint: str | None = None):
    """
    Szuka okna pasjansa po fragmencie tytułu.
    Najpierw używa podanego title_hint, potem kilku domyślnych.
    """
    candidates = []
    if title_hint:
        candidates.append(title_hint)
    candidates += ["pasjans", "solitaire", "microsoft solitaire"]

    for t in candidates:
        w = find_window_by_title(t)
        if w is not None:
            return w
    return None


def main(
    count: int = 6,
    interval: float = 2.0,
    out_screens: str = "captures",
    assets_out: str = "assets",
    title_hint: str | None = None,
    shortcut_path: str | None = None,
    wait_after_launch: int = 8,
):
    os.makedirs(out_screens, exist_ok=True)
    os.makedirs(assets_out, exist_ok=True)

    # 1. Opcjonalnie uruchom grę ze skrótu
    if shortcut_path:
        print(f"[launcher] Launching game: {shortcut_path}")
        launch_shortcut(shortcut_path)
        print(f"[launcher] Waiting {wait_after_launch}s for the game to start...")
        time.sleep(wait_after_launch)

    # 2. Znajdź okno gry po tytule
    win = pick_game_window(title_hint)
    if win is None:
        print(
            "❌ Nie znalazłem okna gry.\n"
            "   Upewnij się, że pasjans jest uruchomiony i spróbuj np. z parametrem --title \"Pasjans\"."
        )
        # Awaryjnie: użyj całego ekranu (ale to znowu złapie PowerShella, więc lepiej poprawić tytuł)
        region = get_active_screen_region()
    else:
        print(f"[window] Found game window: {win.title}")
        focus_window(win)
        time.sleep(1.0)
        region = get_window_region(win)

    print(f"[window] Using region: {region}")

    saved: list[str] = []

    # 3. Pętla screenshotów + wycinania kart
    for i in range(count):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screen_path = os.path.join(out_screens, f"screenshot_{i}_{timestamp}.png")

        # upewnij się, że okno jest na wierzchu
        win = pick_game_window(title_hint) or win
        if win is not None:
            focus_window(win)
            time.sleep(0.3)
            region = get_window_region(win)

        capture_region_to(screen_path, region=region)
        print(f"[capture] Captured {screen_path}")

        try:
            new_templates = extract_rectangles(screen_path, assets_out)
            print(
                f"[extract] Extracted {len(new_templates)} templates "
                f"from {os.path.basename(screen_path)}"
            )
            saved.extend(new_templates)
        except Exception as e:
            print(f"[extract] Error while extracting from {screen_path}: {e}")

        if i < count - 1:
            time.sleep(interval)

    print(f"[done] Total templates saved: {len(saved)}")
    return saved


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=6, help="Ile screenshotów zrobić")
    parser.add_argument("--interval", type=float, default=2.0, help="Przerwa między screenshotami (s)")
    parser.add_argument("--screens", default="captures", help="Folder na screenshoty")
    parser.add_argument("--out", default="assets", help="Folder na wycięte szablony kart")
    parser.add_argument(
        "--title",
        default=None,
        help='Fragment tytułu okna gry, np. "Pasjans" albo "Solitaire"',
    )
    parser.add_argument(
        "--path",
        default=None,
        help="Ścieżka do skrótu .lnk lub EXE z grą (opcjonalnie, żeby samodzielnie uruchomić grę)",
    )
    parser.add_argument(
        "--wait",
        type=int,
        default=8,
        help="Ile sekund czekać po uruchomieniu gry",
    )

    args = parser.parse_args()

    main(
        count=args.count,
        interval=args.interval,
        out_screens=args.screens,
        assets_out=args.out,
        title_hint=args.title,
        shortcut_path=args.path,
        wait_after_launch=args.wait,
    )
