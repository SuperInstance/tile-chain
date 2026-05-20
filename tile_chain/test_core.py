"""
Tests for tile-chain — spatial and temporal anchoring for signal chains
"""

import pytest
import math
from tile_chain import Tile, TileChain
from signal_chain import Dial, DIAL_ANALYSIS, DIAL_BATHY


def test_tile_creation():
    tile = Tile("site-a", x=45.3, y=-122.8, z=-87.2)
    assert tile.name == "site-a"
    assert tile.x == 45.3
    assert tile.y == -122.8
    assert tile.z == -87.2
    assert isinstance(tile.dialect, Dial)


def test_tile_distance():
    tile_a = Tile("a", x=0.0, y=0.0, z=0.0)
    tile_b = Tile("b", x=3.0, y=4.0, z=0.0)
    assert tile_a.distance_to(tile_b) == 5.0


def test_tile_connect():
    tile_a = Tile("a", x=0.0, y=0.0, z=0.0)
    tile_b = Tile("b", x=1.0, y=0.0, z=0.0)
    tile_a.connect("b", {"weight": 1.0})
    
    assert "b" in tile_a.connections
    assert tile_a.connections["b"]["weight"] == 1.0


def test_tile_get_neighbors():
    tile_a = Tile("a")
    tile_b = Tile("b")
    tile_c = Tile("c")
    tile_a.connect("b")
    tile_a.connect("c")
    
    neighbors = tile_a.get_neighbors()
    assert "b" in neighbors
    assert "c" in neighbors


def test_tile_chain_creation():
    chain = TileChain("drone-mapping", spatial_unit="meters")
    assert chain.name == "drone-mapping"
    assert chain.spatial_unit == "meters"


def test_tile_chain_tile_creation():
    chain = TileChain("test-chain")
    tile = chain.tile("site-1", x=45.3, y=-122.8, z=-10.0)
    
    assert tile.name == "site-1"
    assert tile.x == 45.3
    assert tile.y == -122.8
    assert tile.z == -10.0


def test_tile_chain_connect():
    chain = TileChain("test-chain")
    chain.tile("a", x=0.0, y=0.0)
    chain.tile("b", x=1.0, y=0.0)
    chain.connect("a", "b", {"distance": 1.0})
    
    assert "b" in chain.rooms["a"].connections
    assert "a" in chain.rooms["b"].connections  # bidirectional


def test_tile_chain_query_radius():
    chain = TileChain("test-chain")
    chain.tile("center", x=0.0, y=0.0)
    chain.tile("near", x=0.5, y=0.5)
    chain.tile("far", x=10.0, y=10.0)
    
    results = chain.query_radius(0.0, 0.0, 0.0, radius=1.0)
    
    assert len(results) == 1
    assert results[0][0].name == "near"


def test_tile_chain_query_radius_multiple():
    chain = TileChain("test-chain")
    chain.tile("p1", x=0.1, y=0.0)
    chain.tile("p2", x=0.5, y=0.0)
    chain.tile("p3", x=2.0, y=0.0)
    
    results = chain.query_radius(0.0, 0.0, 0.0, radius=1.0)
    
    assert len(results) == 2
    assert results[0][0].name == "p1"  # closest first
    assert results[1][0].name == "p2"


def test_tile_chain_query_time_range():
    chain = TileChain("test-chain")
    tile1 = chain.tile("t1", x=0.0, y=0.0)
    tile2 = chain.tile("t2", x=1.0, y=0.0)
    
    # Manually set timestamps for testing
    tile1.timestamp = "2026-05-20T00:00:00+00:00"
    tile2.timestamp = "2026-05-20T12:00:00+00:00"
    
    results = chain.query_time_range(
        "2026-05-20T00:00:00+00:00",
        "2026-05-20T18:00:00+00:00"
    )
    
    assert len(results) == 2


def test_tile_chain_nearest_tile():
    chain = TileChain("test-chain")
    chain.tile("a", x=10.0, y=10.0)
    chain.tile("b", x=1.0, y=1.0)
    chain.tile("c", x=5.0, y=5.0)
    
    nearest = chain.nearest_tile(0.0, 0.0, 0.0)
    assert nearest.name == "b"
    assert nearest.x == 1.0


def test_tile_chain_path_between():
    chain = TileChain("test-chain")
    chain.tile("a")
    chain.tile("b")
    chain.tile("c")
    chain.tile("d")
    chain.connect("a", "b")
    chain.connect("b", "c")
    chain.connect("c", "d")
    
    path = chain.path_between("a", "d")
    assert path == ["a", "b", "c", "d"]


def test_tile_chain_path_between_same():
    chain = TileChain("test-chain")
    chain.tile("a")
    
    path = chain.path_between("a", "a")
    assert path == ["a"]


def test_tile_chain_path_no_path():
    chain = TileChain("test-chain")
    chain.tile("a")
    chain.tile("b")
    # not connected
    
    path = chain.path_between("a", "b")
    assert path == []


def test_tile_chain_get_graph():
    chain = TileChain("test-chain")
    chain.tile("a")
    chain.tile("b")
    chain.tile("c")
    chain.connect("a", "b")
    chain.connect("b", "c")
    
    graph = chain.get_graph()
    assert "a" in graph
    assert "b" in graph
    assert "c" in graph
    assert "b" in graph["a"]


def test_tile_chain_with_dial_presets():
    chain = TileChain("bathymap", global_dial=DIAL_BATHY)
    tile = chain.tile("deep-site", x=45.0, y=-122.0, z=-100.0)
    
    assert tile.dialect.position == 0.1  # DIAL_BATHY


if __name__ == "__main__":
    pytest.main([__file__, "-v"])