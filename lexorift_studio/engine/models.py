from pydantic import BaseModel
from typing import List, Dict, Optional

class LocationSchema(BaseModel):
    id: str
    name: str
    type: str
    emoji: str
    x: int
    y: int
    connected_to: List[str]

class CharacterSchema(BaseModel):
    id: str
    name: str
    role: str 
    sprite: str 
    location: str
    status: str # active, incapacitated, hiding, dead
    # DEEP TRAITS (Skala 0 - 100)
    traits: Dict[str, int] 
    # goal_type: "hunt", "protect", "wander", "investigate"
    goal: Dict[str, str] 

class ScenarioSchema(BaseModel):
    scenario_name: str
    genre: str 
    max_ticks: int
    characters: List[CharacterSchema]

# Skema baru untuk menerima Prompt dari UI
class DirectorPrompt(BaseModel):
    prompt: str
    genre: str