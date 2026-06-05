import json
import os
import random
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from engine.models import ScenarioSchema
from engine.world import WorldMap
from engine.simulation import SimulationEngine
from engine.models import ScenarioSchema, DirectorPrompt

app = FastAPI(title="Lexorift Studio API")

# Pastikan semua folder utama ada agar tidak error saat start atau save
os.makedirs("static", exist_ok=True)
os.makedirs("data/inputs", exist_ok=True)
os.makedirs("data/outputs", exist_ok=True)

# Mount folder static agar HTML/JS bisa diakses via browser
app.mount("/studio", StaticFiles(directory="static", html=True), name="static")

# Variabel global sementara untuk menyimpan peta yang di-generate
CURRENT_MAP = {}

@app.get("/api/map/generate")
def generate_procedural_map():
    global CURRENT_MAP
    grid_positions = [(150, 150), (400, 150), (650, 150), (150, 300), (400, 300), (650, 300)]
    random.shuffle(grid_positions)

    # Base templates yang universal
    templates = [
        {"id": "loc_1", "type": "park", "name": "Central Park", "emoji": "🌳"},
        {"id": "loc_2", "type": "building", "name": "Headquarters", "emoji": "🏢"},
        {"id": "loc_3", "type": "building", "name": "Safehouse", "emoji": "🏠"},
        {"id": "street_1", "type": "road", "name": "Main Blvd", "emoji": "🛣️"},
        {"id": "street_2", "type": "road", "name": "Alleyway", "emoji": "🛣️"}
    ]

    city_map = {}
    for i, tmpl in enumerate(templates):
        loc_id = tmpl.pop("id")
        tmpl["x"] = grid_positions[i][0]
        tmpl["y"] = grid_positions[i][1]
        tmpl["connected_to"] = []
        city_map[loc_id] = tmpl

    # Logic sambungan sederhana (Routing Jalan)
    streets = [k for k, v in city_map.items() if v["type"] == "road"]
    buildings = [k for k, v in city_map.items() if v["type"] != "road"]

    # Menghubungkan sesama jalan
    if len(streets) >= 2:
        city_map[streets[0]]["connected_to"].append(streets[1])
        city_map[streets[1]]["connected_to"].append(streets[0])

    # Menghubungkan bangunan ke jalan secara acak
    for b in buildings:
        if streets:
            s = random.choice(streets)
            city_map[b]["connected_to"].append(s)
            city_map[s]["connected_to"].append(b)

    CURRENT_MAP = city_map
    
    # Simpan Peta ke Hard Drive (Backup Data)
    with open("data/inputs/city_map.json", "w") as f:
        json.dump(CURRENT_MAP, f, indent=2)

    return JSONResponse(content=CURRENT_MAP)

@app.post("/api/story/parse")
def parse_story(prompt_data: DirectorPrompt):
    """
    MVP Smart Parser. Di masa depan, fungsi ini akan menembak LLM API.
    Saat ini, ia menggunakan logika deteksi kata kunci untuk menciptakan karakter dinamis.
    """
    text = prompt_data.prompt.lower()
    genre = prompt_data.genre
    
    # Deteksi lokasi yang tersedia dari peta saat ini
    available_locs = list(CURRENT_MAP.keys()) if CURRENT_MAP else ["loc_1", "loc_2"]
    
    generated_characters = []
    
    # Aturan Casting Sederhana berdasarkan Keyword
    if "pembunuh" in text or "ninja" in text or "assassin" in text:
        generated_characters.append({
            "id": "char_1", "name": "The Assassin", "role": "hunter", "sprite": "🥷",
            "location": random.choice(available_locs), "status": "active",
            "traits": {"aggression": 95, "stealth": 90, "intelligence": 70, "charisma": 10},
            "goal": {"target": "The Target", "action_type": "negative"}
        })
        
    if "polisi" in text or "detektif" in text:
        generated_characters.append({
            "id": "char_2", "name": "The Detective", "role": "investigator", "sprite": "🕵️‍♂️",
            "location": random.choice(available_locs), "status": "active",
            "traits": {"aggression": 60, "stealth": 40, "intelligence": 95, "charisma": 50},
            "goal": {"target": "The Assassin", "action_type": "negative"}
        })
        
    if "target" in text or "korban" in text or "warga" in text:
        generated_characters.append({
            "id": "char_3", "name": "The Target", "role": "civilian", "sprite": "👨‍💼",
            "location": random.choice(available_locs), "status": "active",
            "traits": {"aggression": 10, "stealth": 20, "intelligence": 50, "charisma": 80},
            "goal": {"target": "escape", "action_type": "neutral"}
        })

    # Fallback jika prompt kosong atau tidak ada keyword cocok
    if not generated_characters:
        generated_characters = [
            {
                "id": "char_1", "name": "Player 1", "role": "aggressor", "sprite": "😈",
                "location": random.choice(available_locs), "status": "active",
                "traits": {"aggression": 80, "stealth": 50, "intelligence": 50, "charisma": 50},
                "goal": {"target": "Player 2", "action_type": "negative"}
            },
            {
                "id": "char_2", "name": "Player 2", "role": "target", "sprite": "😲",
                "location": random.choice(available_locs), "status": "active",
                "traits": {"aggression": 20, "stealth": 50, "intelligence": 50, "charisma": 50},
                "goal": {"target": "none", "action_type": "neutral"}
            }
        ]

    scenario = {
        "scenario_name": "Studio Production - Dynamic",
        "genre": genre,
        "max_ticks": 20,
        "characters": generated_characters
    }
    
    return JSONResponse(content={"status": "success", "scenario": scenario})

@app.get("/api/map/current")
def get_current_map():
    global CURRENT_MAP
    # Jika memori kosong tapi file ada, load dari file
    if not CURRENT_MAP and os.path.exists("data/inputs/city_map.json"):
        with open("data/inputs/city_map.json", "r") as f:
            CURRENT_MAP = json.load(f)
            
    return JSONResponse(content=CURRENT_MAP)


@app.post("/api/simulation/run")
def run_simulation(scenario: ScenarioSchema):
    global CURRENT_MAP
    
    # Jika server baru menyala dan CURRENT_MAP kosong, coba load dari file lokal
    if not CURRENT_MAP and os.path.exists("data/inputs/city_map.json"):
        with open("data/inputs/city_map.json", "r") as f:
            CURRENT_MAP = json.load(f)

    if not CURRENT_MAP:
        return JSONResponse(status_code=400, content={"error": "Generate map first!"})

    # Simpan Skenario Input dari UI ke Hard Drive
    with open("data/inputs/scenario.json", "w") as f:
        json.dump(scenario.model_dump(), f, indent=2)

    # 1. Load Peta ke World Engine
    world = WorldMap()
    world.load_map(CURRENT_MAP)

    # 2. Masukkan Skenario & Peta ke Simulation Engine
    engine = SimulationEngine(scenario=scenario, world_map=world)
    
    # 3. ACTION! (Jalankan simulasi via Python logic)
    logs = engine.run()
    
    # Simpan Log Output (Final Story) ke Hard Drive agar bisa dibaca UI
    engine.logger.save_to_file("data/outputs/final_story_log.json")
    
    return JSONResponse(content={"status": "success", "logs": logs})