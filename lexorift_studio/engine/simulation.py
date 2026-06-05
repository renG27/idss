import random
from engine.world import WorldMap
from engine.logger import EventLogger
from engine.models import ScenarioSchema, CharacterSchema

class SimulationEngine:
    def __init__(self, scenario: ScenarioSchema, world_map: WorldMap):
        self.scenario = scenario
        self.world = world_map
        self.logger = EventLogger()
        self.characters = scenario.characters
        self.tick = 0

    def run(self):
        for self.tick in range(1, self.scenario.max_ticks + 1):
            self.process_tick()
        return self.logger.get_logs()

    def process_tick(self):
        location_map = {}
        for char in self.characters:
            if char.status in ["active", "hiding"]:
                loc = char.location
                if loc not in location_map:
                    location_map[loc] = []
                location_map[loc].append(char)

        for char in self.characters:
            if char.status not in ["active", "hiding"]:
                continue

            others_here = [c for c in location_map.get(char.location, []) if c.id != char.id]
            target_name = char.goal.get("target")
            
            target_char = next((c for c in others_here if c.name == target_name), None)
            
            if target_char:
                self.execute_interaction(char, target_char)
            else:
                self.execute_move(char)

    def execute_move(self, char: CharacterSchema):
        connected = self.world.get_connected(char.location)
        if not connected: return
        
        # Karakter cerdas lebih terarah, karakter biasa lebih sering muter-muter
        intel = char.traits.get("intelligence", 50)
        move_chance = 0.5 + (intel / 200) 

        if random.random() < move_chance:
            old_loc = char.location
            new_loc = random.choice(connected)
            char.location = new_loc
            self.logger.log(self.tick, "move", char.name, new_loc, {"from": old_loc})

    def execute_interaction(self, actor: CharacterSchema, target: CharacterSchema):
        action_type = actor.goal.get("action_type", "neutral")
        
        # DYNAMIC TRAIT CALCULATION
        actor_aggro = actor.traits.get("aggression", 50)
        target_stealth = target.traits.get("stealth", 50)
        target_charisma = target.traits.get("charisma", 50)
        actor_intel = actor.traits.get("intelligence", 50)

        # 1. Check Stealth (Apakah target ketahuan?)
        if target_stealth > actor_intel and random.random() < 0.7:
            # Target berhasil sembunyi
            return 

        # 2. Check Charisma (Apakah target bisa meredakan situasi?)
        if action_type == "negative" and target_charisma > actor_aggro and random.random() < 0.5:
            self.logger.log(self.tick, "encounter", actor.name, actor.location, {
                "target": target.name,
                "action_type": "de-escalate",
                "dialogue": f"{target.name} uses charm to calm {actor.name} down."
            })
            return

        # 3. Eksekusi Konflik
        success = random.random() < (actor_aggro / 100)
        
        if action_type == "negative" and success:
            target.status = "incapacitated"
            self.logger.log(self.tick, "encounter", actor.name, actor.location, {
                "target": target.name,
                "action_type": action_type,
                "success": True,
                "dialogue": f"[{actor.name} strikes {target.name}!]"
            })
        else:
            self.logger.log(self.tick, "encounter", actor.name, actor.location, {
                "target": target.name,
                "action_type": "neutral",
                "dialogue": f"[{actor.name} and {target.name} cross paths but nothing major happens.]"
            })