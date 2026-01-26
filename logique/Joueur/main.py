from fastapi import FastAPI, HTTPException
import httpx
import uuid
import random

app = FastAPI()
games = {} # Stockage en RAM

# URL du service croupier (nom du service dans docker-compose)
DEALER_SERVICE_URL = "http://croupier:8000/dealer/play"

def get_card():
    return random.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11])

def get_score(hand):
    score = sum(hand)
    while score > 21 and 11 in hand:
        score -= 10
    return score

@app.post("/game/start")
def start():
    game_id = str(uuid.uuid4())
    games[game_id] = {
        "player_hand": [get_card(), get_card()],
        "dealer_hand": [get_card()], # Le croupier montre une carte
        "status": "playing"
    }
    return {"game_id": game_id, "state": games[game_id]}

@app.post("/game/{game_id}/hit")
def hit(game_id: str):
    if game_id not in games or games[game_id]["status"] != "playing":
        raise HTTPException(status_code=400, detail="Partie invalide")
    
    games[game_id]["player_hand"].append(get_card())
    if get_score(games[game_id]["player_hand"]) > 21:
        games[game_id]["status"] = "BUST - Dealer wins"
    
    return games[game_id]

@app.post("/game/{game_id}/stand")
async def stand(game_id: str):
    if game_id not in games or games[game_id]["status"] != "playing":
        raise HTTPException(status_code=400, detail="Partie invalide")

    # On appelle le service Croupier pour qu'il finisse sa main
    async with httpx.AsyncClient() as client:
        response = await client.post(
            DEALER_SERVICE_URL, 
            json={"current_hand": games[game_id]["dealer_hand"]}
        )
    
    dealer_result = response.json()
    games[game_id]["dealer_hand"] = dealer_result["hand"]
    
    p_score = get_score(games[game_id]["player_hand"])
    d_score = dealer_result["score"]

    # Logique de victoire
    if d_score > 21 or p_score > d_score:
        games[game_id]["status"] = "Player WINS!"
    elif d_score > p_score:
        games[game_id]["status"] = "Dealer WINS!"
    else:
        games[game_id]["status"] = "DRAW (Push)"

    return games[game_id]