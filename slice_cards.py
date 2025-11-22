from PIL import Image
import os

# wejściowy sprite sheet
INPUT_FILE = r"karty\cards_0_120.png"

# gdzie zapisać pojedyncze karty
OUTPUT_DIR = r"assets\cards"

# układ kart w sprite sheecie
suits = ["S", "D", "H", "C"]  # spades, diamonds, hearts, clubs (wiersze od góry)
ranks = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]  # kolumny od lewej

def main():
    img = Image.open(INPUT_FILE)
    w, h = img.size

    cols = 13
    rows = 4

    card_w = w // cols
    card_h = h // rows

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for row, suit in enumerate(suits):
        for col, rank in enumerate(ranks):
            x1 = col * card_w
            y1 = row * card_h
            x2 = x1 + card_w
            y2 = y1 + card_h

            card = img.crop((x1, y1, x2, y2))
            filename = f"{rank}{suit}.png"
            output_path = os.path.join(OUTPUT_DIR, filename)

            card.save(output_path)

    print("✔️ Wszystkie karty zostały zapisane do folderu:", OUTPUT_DIR)

if __name__ == "__main__":
    main()
