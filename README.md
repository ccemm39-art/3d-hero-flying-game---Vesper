# 3d-hero-flying-game---Vesper

Vesper is a 3D superhero game for the browser, built with three.js and WebGL 2. You fly through a city at golden hour, walk its streets, talk to 500 residents and fight five villains.

## Run it

Serve the `game` folder with any static web server and open it in a browser with WebGL 2:

```bash
python3 -m http.server 8000 --directory game
```

Then open http://localhost:8000. The controls are listed in the menu.

## Folders

- `game/`: the game itself, with all assets. It needs no build step.
- `tools/`: scripts that made the assets (`*.py`, `*.mjs`) and scripted play-through tests (`*.js`, run with Playwright, for example `node n1.js` for water and rooftops). The asset scripts need downloaded source files in `VESPER_WORK` that are not in this repository.
- `dev/`: small viewers used while making the characters.

Credits and licences for voices, music, models and fonts are in the game menu under Credits.
