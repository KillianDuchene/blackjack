from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import random

app = FastAPI(title="API Croupier Blackjack")

# --- Modèles de données ---
class Hand(BaseModel):
    cards: List[int]  # On utilise des entiers pour simplifier (2-11)

class GameResponse(BaseModel):
    dealer_hand: List[int]
    score: int
    status: str

# --- Logique métier ---
def calculate_score(hand: List[int]) -> int:
    score = sum(hand)
    # Gestion des As : si le score dépasse 21 et qu'il y a un 11 (As), on le transforme en 1
    while score > 21 and 11 in hand:
        hand.remove(11)
        hand.append(1)
        score = sum(hand)
    return score

def get_random_card():
    # 11 représente l'As par défaut
    cards = [2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11]
    return random.choice(cards)

# --- Endpoints ---

@app.get("/")
def home():
    return {"message": "Bienvenue à la table de Blackjack. Prêt à perdre vos jetons ?"}

@app.post("/dealer/play", response_model=GameResponse)
def dealer_turn(current_hand: Hand):
    """
    Simule le tour du croupier. 
    Règle : Le croupier tire des cartes jusqu'à atteindre au moins 17.
    """
    hand = current_hand.cards
    score = calculate_score(hand)

    while score < 17:
        hand.append(get_random_card())
        score = calculate_score(hand)

    status = "Bust" if score > 21 else "Stand"
    
    return {
        "dealer_hand": hand,
        "score": score,
        "status": status
    }