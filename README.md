# claude-code-project

## Lightning Road

`lightning-road/` is a 3D motorbike racing and fighting game for iPad (touch) and keyboard.

- **Levels:** ten races from village roads to highways.
- **City Ride:** race from A to B on the real street maps of Thiruvananthapuram and Palani, with 1 to 8 rivals, traffic signals and speed breakers. Each route has its own character: shortcut (heavy traffic), open road (long, empty), fight lane, boost lane.

To run it, serve the folder over HTTP (City Ride loads its map files with `fetch`):

    cd lightning-road && python3 -m http.server 8000

`tools/` holds the scripts that made the `city-*.json` map files.

Map data © OpenStreetMap contributors, Microsoft and Google Open Buildings, via Overture Maps Foundation (ODbL). Heights: Terrain Tiles on AWS. Roads and names come from the map data; buildings and landmarks are simplified.
