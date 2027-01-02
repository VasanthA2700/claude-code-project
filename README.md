# claude-code-project

## Lightning Road

`lightning-road/` is a 3D motorbike racing and fighting game for iPad (touch) and keyboard.

- **Levels:** ten races from village roads to highways.
- **City Ride:** race from A to B on the real street maps of Thiruvananthapuram and Palani, with 1 to 8 rivals, traffic signals and speed breakers. Each route has its own character: shortcut (heavy traffic), open road (long, empty), fight lane, boost lane.

To run it, serve the folder over HTTP (City Ride loads its map files with `fetch`):

    cd lightning-road && python3 -m http.server 8000

**Palani & Villages** is the detailed map (about 12 x 20 km, 500 km of road): Palani, Kothaimangalam, New and Old Ayakudi, the Palani Bypass behind the hill, Korikadavu and Keeranur, with about 30,000 building outlines, satellite ground colours and about 560 named places from open map data. Korikadavu is not labelled in the open map; its position comes from village directories. Walls, shops, trees, roads and the temple tower use real photos of Palani. Which wall goes on which building, and building heights, are estimates.

**Photo credits.** The `photo-*` textures are cropped, straightened and recoloured from Wikimedia Commons photos of Palani, and stay under the same licences:

- Ranjithsiji, CC BY-SA 3.0: *Palani Base Temple1*, *Palani City View from Hill*, *Palani Horse cart*, *Palani Street*
- Rainer Halama, CC BY-SA 4.0: *Palani Temple-WUS05301*, *Palani Temple-WUS05302*
- Vinayaraj, CC BY-SA 3.0: *Stree taround Palani Temple 5*, *Street around Palani Temple*

`tools/` holds the scripts that made the `city-*.json` map files.

Map data © OpenStreetMap contributors, Microsoft and Google Open Buildings, via Overture Maps Foundation (ODbL). Heights: Terrain Tiles on AWS. Satellite image: contains modified Copernicus Sentinel data 2026. Roads and names come from the map data; buildings and landmarks are simplified.
