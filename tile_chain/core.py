"""
tile-chain — Spatial and temporal anchoring for signal chains

Each tile is a room with coordinates and connections.
Tiles can be queried by location, time, and topology.

Usage:
    from tile_chain import TileChain, Tile
    
    chain = TileChain("drone-salvage")
    tile = chain.tile("site-a", x=45.3, y=-122.8, z=-87.2)
    tile.add_snap({"object": "anchor"}, confidence=1.0)
    
    nearby = chain.query_radius(x=45.35, y=-122.85, radius=0.1)
"""

import math
from datetime import datetime, timezone
from typing import Optional
from signal_chain import Dial, Snap, Inference, Room, DIAL_ANALYSIS, DIAL_BATHY


class Tile(Room):
    """
    A Tile is a Room with spatial and temporal coordinates.
    
    Extends Room with:
    - x, y, z: spatial coordinates (can be lat/lon/depth or abstract)
    - timestamp: when this tile was created/updated
    - connections: dict of connected tile names → connection metadata
    
    Attributes:
        x, y, z: float coordinates
        timestamp: str ISO timestamp
        connections: dict[str, dict] neighbor tiles
    """
    
    def __init__(
        self, 
        name: str, 
        x: float = 0.0, 
        y: float = 0.0, 
        z: float = 0.0,
        dialect: Dial = None,
        timestamp: str = None,
    ):
        super().__init__(name=name, dialect=dialect)
        self.x = x
        self.y = y
        self.z = z
        self.timestamp = timestamp or datetime.now(timezone.utc).isoformat()
        self.connections = {}  # tile_name -> metadata
    
    def distance_to(self, other: 'Tile') -> float:
        """Euclidean distance to another tile."""
        return math.sqrt(
            (self.x - other.x) ** 2 + 
            (self.y - other.y) ** 2 + 
            (self.z - other.z) ** 2
        )
    
    def connect(self, other_tile_name: str, metadata: dict = None):
        """Record a connection to another tile."""
        self.connections[other_tile_name] = metadata or {}
    
    def get_neighbors(self) -> list:
        """Get names of connected tiles."""
        return list(self.connections.keys())
    
    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update({
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "timestamp": self.timestamp,
            "connections": list(self.connections.keys()),
        })
        return base


class TileChain(SignalChain):
    """
    A SignalChain where every room is a Tile with spatial coordinates.
    
    Extends SignalChain with:
    - tile() method that creates Tiles instead of Rooms
    - query_radius(): find tiles within radius of a point
    - query_time_range(): find tiles by timestamp
    - connect(): create tile-to-tile connections
    
    Attributes:
        spatial_unit: str describing units (e.g., "meters", "km", "degrees")
    """
    
    def __init__(self, name: str, global_dial: Dial = None, spatial_unit: str = "degrees"):
        super().__init__(name=name, global_dial=global_dial)
        self.spatial_unit = spatial_unit
    
    def tile(self, name: str, x: float = 0.0, y: float = 0.0, z: float = 0.0, dial: Dial = None) -> Tile:
        """Get or create a tile with coordinates."""
        if name not in self.rooms:
            d = dial or self.global_dial
            self.rooms[name] = Tile(name=name, x=x, y=y, z=z, dialect=d)
        return self.rooms[name]
    
    def connect(self, tile_a_name: str, tile_b_name: str, metadata: dict = None):
        """Connect two tiles bidirectionally."""
        if tile_a_name in self.rooms and tile_b_name in self.rooms:
            self.rooms[tile_a_name].connect(tile_b_name, metadata)
            self.rooms[tile_b_name].connect(tile_a_name, metadata)
    
    def query_radius(self, x: float, y: float, z: float, radius: float, dial: Dial = None) -> list:
        """
        Find all tiles within radius of a point.
        
        Args:
            x, y, z: center point coordinates
            radius: search radius
            dial: optional dial for querying
        
        Returns:
            list of (tile, distance) tuples sorted by distance
        """
        center = Tile(name="__center__", x=x, y=y, z=z)
        results = []
        
        for name, tile in self.rooms.items():
            if name == "__center__":
                continue
            dist = center.distance_to(tile)
            if dist <= radius:
                results.append((tile, dist))
        
        results.sort(key=lambda x: x[1])
        return results
    
    def query_time_range(self, start: str, end: str, dial: Dial = None) -> list:
        """
        Find tiles created within a time range.
        
        Args:
            start: ISO timestamp start
            end: ISO timestamp end
            dial: optional dial for querying
        
        Returns:
            list of tiles within time range
        """
        start_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
        end_dt = datetime.fromisoformat(end.replace('Z', '+00:00'))
        
        results = []
        for name, tile in self.rooms.items():
            tile_dt = datetime.fromisoformat(tile.timestamp.replace('Z', '+00:00'))
            if start_dt <= tile_dt <= end_dt:
                results.append(tile)
        
        return results
    
    def get_graph(self) -> dict:
        """
        Get the tile connection graph.
        
        Returns:
            dict of tile_name -> [connected_tile_names]
        """
        graph = {}
        for name, tile in self.rooms.items():
            graph[name] = tile.get_neighbors()
        return graph
    
    def nearest_tile(self, x: float, y: float, z: float) -> Optional[Tile]:
        """Find the nearest tile to a point."""
        center = Tile(name="__center__", x=x, y=y, z=z)
        nearest = None
        min_dist = float('inf')
        
        for name, tile in self.rooms.items():
            if name == "__center__":
                continue
            dist = center.distance_to(tile)
            if dist < min_dist:
                min_dist = dist
                nearest = tile
        
        return nearest
    
    def path_between(self, start_name: str, end_name: str) -> list:
        """
        Find path between two tiles using BFS.
        
        Returns:
            list of tile names from start to end, or empty if no path
        """
        if start_name not in self.rooms or end_name not in self.rooms:
            return []
        
        if start_name == end_name:
            return [start_name]
        
        visited = set()
        queue = [[start_name]]
        
        while queue:
            path = queue.pop(0)
            current = path[-1]
            
            if current in visited:
                continue
            visited.add(current)
            
            tile = self.rooms[current]
            for neighbor in tile.get_neighbors():
                if neighbor == end_name:
                    return path + [neighbor]
                
                if neighbor not in visited:
                    queue.append(path + [neighbor])
        
        return []  # No path found


__all__ = ["Tile", "TileChain"]