from fastapi import FastAPI
from pydantic import BaseModel
import random

app = FastAPI(title="Microservice Croupier")

class DealerRequest(BaseModel):
    current_hand: list[int]

def calculate_score(hand: list[int]) -> int:
    # On travaille sur une copie pour ne pas corrompre la liste originale
    temp_hand = list(hand)
    score = sum(temp_hand)
    while score > 21 and 11 in temp_hand:
        score -= 10
        temp_hand.remove(11)
        temp_hand.append(1)
    return score

@app.post("/dealer/play")
async def dealer_play(req: DealerRequest):
    # On récupère la main envoyée
    hand = list(req.current_hand)
    
    # Règle du croupier : il pioche tant qu'il est en dessous de 17
    while calculate_score(hand) < 17:
        new_card = random.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11])
        hand.append(new_card)
    
    final_score = calculate_score(hand)
    return {
        "hand": hand, 
        "score": final_score,
        "status": "BUST" if final_score > 21 else "STAND"
    }