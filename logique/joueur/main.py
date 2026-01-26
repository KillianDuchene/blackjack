from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict
import random
import uuid

app = FastAPI(title="Blackjack API - Player & RAM Storage")

# --- Stockage en RAM (Dictionnaire global) ---
games: Dict[str, dict] = {}

# --- Logique des cartes ---
def get_random_card():
    return random.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11])

def calculate_score(hand: List[int]) -> int:
    score = sum(hand)
    while score > 21 and 11 in hand:
        hand.remove(11)
        hand.append(1)
        score = sum(hand)
    return score

# --- Endpoints Joueur ---

@app.post("/game/start")
def start_game():
    """Initialise une partie et pioche 2 cartes pour le joueur."""
    game_id = str(uuid.uuid4())
    initial_hand = [get_random_card(), get_random_card()]
    
    games[game_id] = {
        "player_hand": initial_hand,
        "is_over": False
    }
    
    return {
        "game_id": game_id,
        "hand": initial_hand,
        "score": calculate_score(initial_hand),
        "message": "Partie démarrée ! Utilisez /game/hit pour piocher."
    }

@app.post("/game/hit/{game_id}")
def player_hit(game_id: str):
    """Le joueur pioche une nouvelle carte."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Partie non trouvée.")
    
    game = games[game_id]
    
    if game["is_over"]:
        return {"message": "La partie est déjà terminée.", "hand": game["player_hand"]}

    # Piocher une carte
    new_card = get_random_card()
    game["player_hand"].append(new_card)
    score = calculate_score(game["player_hand"])

    if score > 21:
        game["is_over"] = True
        return {"hand": game["player_hand"], "score": score, "status": "Bust! Vous avez dépassé 21."}

    return {"hand": game["player_hand"], "score": score, "status": "Voulez-vous encore piocher ?"}

@app.get("/game/status/{game_id}")
def get_status(game_id: str):
    """Consulter l'état actuel de la main en RAM."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Partie introuvable.")
    return games[game_id]