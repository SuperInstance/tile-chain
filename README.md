# tile-chain

**Spatial and temporal anchoring for signal chains** — each tile is a room with coordinates and connections.

## Concept

TileChain extends [signal-chain-core](../signal-chain-core) with spatial awareness. Each tile has x/y/z coordinates and can be connected to other tiles to form spatial graphs.

Tiles can be queried by:
- **Location**: find tiles within radius of a point
- **Time**: find tiles created within a time range
- **Topology**: find paths between tiles

## Usage

```python
from tile_chain import TileChain, Tile

# Create a spatial chain
chain = TileChain("drone-salvage", spatial_unit="meters")

# Add tiles with coordinates
tile_a = chain.tile("site-a", x=45.3, y=-122.8, z=-87.2)
tile_b = chain.tile("site-b", x=45.35, y=-122.85, z=-90.0)

# Connect tiles (bidirectional)
chain.connect("site-a", "site-b", metadata={"distance": 0.07})

# Add snaps (hard facts) and inferences
tile_a.add_snap({"object": "anchor"}, confidence=1.0)
tile_a.add_inference({"suspected": "wreckage"}, confidence=0.7)

# Query by radius
nearby = chain.query_radius(x=45.3, y=-122.85, z=-87.0, radius=0.1)
# Returns tiles sorted by distance

# Find nearest tile
nearest = chain.nearest_tile(x=45.33, y=-122.83, z=-88.0)

# Path finding
path = chain.path_between("site-a", "site-c")

# Query at inference dial
results = tile_a.query(dial=0.5)
```

## Tile vs Room

```python
# Room is abstract
room = chain.room("any-room")  # no coordinates

# Tile has spatial coordinates
tile = chain.tile("any-tile", x=0.0, y=0.0, z=0.0)
tile.distance_to(other_tile)   # Euclidean distance
tile.connect("other-tile")     # topology
```

## Graph Operations

```python
# Get adjacency list
graph = chain.get_graph()

# Find path (BFS)
path = chain.path_between("start", "end")

# Query by time
recent = chain.query_time_range(
    start="2026-05-01T00:00:00Z",
    end="2026-05-20T23:59:59Z"
)
```

## Dial Presets

TileChain inherits from SignalChain, so you can use:

```python
from signal_chain import DIAL_BATHY, DIAL_ANALYSIS

chain = TileChain("mapping", global_dial=DIAL_BATHY)
```

## See Also

- [signal-chain-core](../signal-chain-core) — core dial primitives
- [bathydata-map](../bathydata-map) — underwater mapping with TileChain

## License

MIT