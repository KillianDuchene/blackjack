from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import httpx
import uuid
import random

app = FastAPI(title="Blackjack Multi-joueurs - Service Joueur")

# --- Modèles de données ---
class Player(BaseModel):
    id: str
    name: str
    hand: List[int] = []
    status: str = "waiting" # "playing", "stand", "bust"
    score: int = 0

class Table(BaseModel):
    id: str
    players: List[Player] = []
    dealer_hand: List[int] = []
    current_player_index: int = 0
    status: str = "lobby" # "lobby", "dealing", "finished"

# --- Stockage en RAM ---
tables: Dict[str, Table] = {}

# --- Configuration ---
DEALER_SERVICE_URL = "http://croupier:8000/dealer/play"

# --- Utilitaires ---
def draw_card():
    return random.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11])

def calculate_score(hand: List[int]) -> int:
    score = sum(hand)
    temp_hand = list(hand)
    while score > 21 and 11 in temp_hand:
        score -= 10
        temp_hand.remove(11)
    return score

# --- Endpoints ---

@app.post("/table/create")
def create_table():
    table_id = str(uuid.uuid4())[:8] # ID court pour faciliter les tests
    tables[table_id] = Table(id=table_id)
    return {"message": "Table créée", "table_id": table_id}

@app.post("/table/{table_id}/join")
def join_table(table_id: str, name: str):
    if table_id not in tables:
        raise HTTPException(status_code=404, detail="Table non trouvée")
    
    table = tables[table_id]
    if table.status != "lobby":
        raise HTTPException(status_code=400, detail="La partie a déjà commencé")
    
    player_id = str(uuid.uuid4())[:6]
    new_player = Player(id=player_id, name=name)
    table.players.append(new_player)
    
    return {"message": f"{name} a rejoint la table", "player_id": player_id, "table_id": table_id}

@app.post("/table/{table_id}/start")
def start_game(table_id: str):
    table = tables.get(table_id)
    if not table or not table.players:
        raise HTTPException(status_code=400, detail="Il faut au moins un joueur")

    table.status = "dealing"
    table.dealer_hand = [draw_card()] # Le croupier reçoit sa première carte
    
    for player in table.players:
        player.hand = [draw_card(), draw_card()]
        player.score = calculate_score(player.hand)
        player.status = "playing"
    
    table.current_player_index = 0
    return {"message": "Cartes distribuées !", "table": table}

@app.post("/table/{table_id}/{player_id}/hit")
def player_hit(table_id: str, player_id: str):
    table = tables.get(table_id)
    if not table or table.current_player_index >= len(table.players):
        raise HTTPException(status_code=400, detail="Action impossible")

    current_player = table.players[table.current_player_index]
    
    if current_player.id != player_id:
        raise HTTPException(status_code=403, detail="Ce n'est pas votre tour")

    # Piocher
    current_player.hand.append(draw_card())
    current_player.score = calculate_score(current_player.hand)

    if current_player.score > 21:
        current_player.status = "bust"
        table.current_player_index += 1 # Au suivant !
    
    return {"player": current_player, "table_status": table.status}

@app.post("/table/{table_id}/{player_id}/stand")
async def player_stand(table_id: str, player_id: str):
    table = tables.get(table_id)
    if not table: raise HTTPException(status_code=404)
    
    current_player = table.players[table.current_player_index]
    if current_player.id != player_id:
        raise HTTPException(status_code=403, detail="Ce n'est pas votre tour")

    current_player.status = "stand"
    table.current_player_index += 1

    # Si c'était le dernier joueur, on appelle le Croupier
    if table.current_player_index >= len(table.players):
        await resolve_dealer_turn(table)
    
    return table

async def resolve_dealer_turn(table: Table):
    """Appelle le microservice croupier pour finir la partie."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                DEALER_SERVICE_URL, 
                json={"current_hand": table.dealer_hand}
            )
            data = response.json()
            table.dealer_hand = data["hand"]
            dealer_score = data["score"]
            table.status = "finished"
            
            # Comparaison des scores pour chaque joueur
            for p in table.players:
                if p.status == "bust":
                    p.status = "Lost (Bust)"
                elif dealer_score > 21 or p.score > dealer_score:
                    p.status = "Won!"
                elif p.score < dealer_score:
                    p.status = "Lost"
                else:
                    p.status = "Push (Draw)"
        except Exception as e:
            table.status = "error_calling_dealer"

@app.get("/table/{table_id}")
def get_table_state(table_id: str):
    return tables.get(table_id, {"error": "Table introuvable"})