class WorldMap:
    def __init__(self):
        self.graph = {}
        self.locations = {}

    def load_map(self, map_data: dict):
        self.graph = {}
        self.locations = map_data
        # Membangun Adjacency Graph untuk navigasi karakter
        for loc_id, loc_info in map_data.items():
            self.graph[loc_id] = loc_info.get("connected_to", [])

    def get_connected(self, current_location: str) -> list:
        return self.graph.get(current_location, [])