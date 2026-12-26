> ⚠️ **VIBE-CODED PROJECT — NOT RECOMMENDED FOR USE**
>
> This repository was created with AI-assisted/vibe coding. Its code may contain bugs, security vulnerabilities, incomplete implementations, or untested functionality. It has not necessarily undergone independent security or quality review. Use at your own risk. **Not recommended for production or critical projects.**

---

# roblox-asset-storage

Decals and sounds for our Godot countryball roleplay game.

- **While this repo is private:** every decal in `all.txt` and every sound in `sounds.txt` is downloaded automatically, plus new IDs sent from Godot. It checks every 2 hours.
- **While it is public:** only files by approved makers are downloaded automatically, plus the decals in `publish.txt`.

## Add a decal by ID
1. Open `publish.txt` and press the pencil.
2. Add the Roblox decal ID on its own line.
3. Press **Commit changes**. GitHub downloads it into `decals/` in a minute or two.

## Add your own full-size picture
Upload it to `decals/`, named with its ID, like `123456.png`. Yours is never replaced.

Links look like this: `https://raw.githubusercontent.com/2036Revolution/roblox-asset-storage/main/decals/123456.png`

## Sounds
Each sound is `sounds/<ID>.ogg` or `.mp3`, just as Roblox has it. Only `.wav` is turned into `.ogg`, because it is huge. `sounds/names.txt` says which ID has which name: ID, tab, name.

## Credits
- Icons of the building tools: [Building Tools by F3X](https://github.com/F3XTeam/RBX-Building-Tools), made by GigsD4X and the F3X team.
