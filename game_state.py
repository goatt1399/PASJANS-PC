import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional

@dataclass
class Card:
    rank: str
    suit: str
    x: int
    y: int
    w: int
    h: int

    def is_red(self):
        return self.suit in ("H", "D")

    def is_black(self):
        return self.suit in ("S", "C")

@dataclass
class GameState:
    tableau: List[List[Card]] = field(default_factory=list)
    foundations: Dict[str, List[Card]] = field(default_factory=lambda: {"S":[], "H":[], "D":[], "C":[]})
    waste: List[Card] = field(default_factory=list)
    stock: List[Card] = field(default_factory=list)

    def copy(self):
        import copy
        return copy.deepcopy(self)

    def top_foundation(self, suit: str) -> Optional[Card]:
        pile = self.foundations.get(suit, [])
        return pile[-1] if pile else None
