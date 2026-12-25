"""Downloads the decals and sounds of the game (on a public repo: publish.txt and approved makers) that are not here yet, then writes index.json."""
import json, os, pathlib, re, shutil, subprocess, tempfile, time, urllib.error, urllib.parse, urllib.request

THUMBS = os.environ.get("THUMBS", "https://thumbnails.roblox.com/v1/assets")
CONVERTER = os.environ.get("CONVERTER", "https://roblox-decal-converter.quincianf3x.workers.dev")
DETAILS = os.environ.get("DETAILS", "https://economy.roblox.com/v2/assets")
PAUSE = float(os.environ.get("PAUSE", ".5"))
CHECK_KIND = "THUMBS" not in os.environ
KINDS = {".png", ".jpg", ".webp", ".ogg", ".mp3", ".wav"}
home, noise = pathlib.Path("decals"), pathlib.Path("sounds")
REFUSED = pathlib.Path("refused.json")        # Roblox said no. Delete a line there to try it again
have = lambda: {f.stem: f for f in sorted([*home.iterdir(), *noise.iterdir()]) if f.suffix in KINDS and re.fullmatch(r"[1-9]\d{0,15}", f.stem)}

STOP = time.time() + 40 * 60                  # save what is there after 40 minutes, the next run goes on

def get(url, most=9_000_000, tries=(5, 20, 60, 0)):
    for wait in tries:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "roblox-asset-storage"}), timeout=40) as r:
                return r.read(most)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500: raise
        except OSError:
            pass
        time.sleep(wait)
    raise OSError("Roblox did not answer")

def trusted(link):
    u = urllib.parse.urlparse(link)
    return "THUMBS" in os.environ or u.scheme == "https" and re.search(r"(^|\.)rbxcdn\.com$", u.hostname or "")

def kind(b):
    if b[:4] == b"OggS": return "ogg"
    if b[:4] == b"RIFF": return "wav"
    if b[:3] == b"ID3" or b[:1] == b"\xff" and b[1] >= 0xe0: return "mp3"

def smaller(b):
    """Makes an mp3 at a quality you can't tell from the original (VBR V2). If the original is already smaller, that one stays:
    converting it again would only make it bigger and worse."""
    try:
        if not shutil.which("ffmpeg"): subprocess.run("sudo apt-get update -qq && sudo apt-get install -qq -y ffmpeg", shell=True, check=True, stdout=subprocess.DEVNULL)
        with tempfile.TemporaryDirectory() as t:
            a, o = pathlib.Path(t, f"a.{kind(b)}"), pathlib.Path(t, "o.mp3")
            a.write_bytes(b)
            subprocess.run(["ffmpeg", "-v", "error", "-i", a, "-map", "0:a:0", "-map_metadata", "-1", "-c:a", "libmp3lame", "-q:a", "2", o], check=True, timeout=120)
            new = o.read_bytes()
            return new if kind(new) == "mp3" and len(new) < len(b) else b
    except (OSError, subprocess.SubprocessError) as e:
        print("::warning::Kept a sound as it is:", e)
        return b

NAMES = noise / "names.txt"                   # id, tab, name of every sound

def names(ids):
    """Looks up the names that are not in names.txt yet. Saves what it has if Roblox stops answering."""
    known = dict(l.split("\t", 1) for l in NAMES.read_text(encoding="utf-8").splitlines() if "\t" in l) if NAMES.exists() else {}
    until, errors = time.time() + 10 * 60, 0
    for i in ids:
        if i in known: continue
        if time.time() > until or errors >= 5: break
        try:
            name = " ".join((json.loads(get(f"{DETAILS}/{i}/details", tries=(20, 60, 0))).get("Name") or "").split())
            if name: known[i] = name
            errors = 0
        except urllib.error.HTTPError as e:
            if e.code not in (400, 404): errors += 1
            print(f"::warning::Name of {i}: error {e.code}")
        except (OSError, ValueError) as e: errors += 1; print(f"::warning::Name of {i}: {e}")
        time.sleep(PAUSE)
    NAMES.write_text("".join(f"{i}\t{known[i]}\n" for i in ids if i in known), encoding="utf-8")
    print(sum(i in known for i in ids), "of", len(ids), "sound names known")

CREATORS = pathlib.Path("creators.json")       # id -> maker. Kept in the Actions cache, not in the repo

def listed(name): return re.findall(r"(?m)^\s*([1-9]\d{0,15})\b", pathlib.Path(name).read_text())

def ours(ids):
    """The IDs whose maker is on the approved list, which is kept in the converter. Looks up a part each run and remembers it."""
    who = json.loads(CREATORS.read_text()) if CREATORS.exists() else {}
    until, errors = time.time() + 20 * 60, 0
    for i in ids:
        if i in who: continue
        if time.time() > until or errors >= 5: break
        try:
            c = json.loads(get(f"{DETAILS}/{i}/details", tries=(20, 60, 0))).get("Creator") or {}
            t = c.get("CreatorTargetId")
            who[i] = ("g" if c.get("CreatorType") == "Group" else "u") + str(t) if t else "?"
            errors = 0
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): who[i] = "?"
            else: errors += 1; print(f"::warning::Creator of {i}: error {e.code}")
        except (OSError, ValueError) as e: errors += 1; print(f"::warning::Creator of {i}: {e}")
        time.sleep(PAUSE)
    CREATORS.write_text(json.dumps(who, indent=0) + "\n")
    print(sum(i in who for i in ids), "of", len(ids), "creators known")
    ask = urllib.request.Request(CONVERTER + "/v1/allowed", json.dumps({i: who[i] for i in ids if i in who}).encode(), {"User-Agent": "roblox-asset-storage", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(ask, timeout=40) as r: return set(json.load(r))
    except (OSError, ValueError) as e:
        print("::warning::Could not ask the converter, so nothing new this time:", e)
        return set()

def sounds(ids, refused, failed):
    """Roblox only gives sounds to a key. The converter has it, and only gives out the IDs in sounds.txt."""
    for i in ids:
        if i in refused or i in have(): continue
        if time.time() > STOP: failed["sounds"] = "out of time, the next run goes on"; return
        try: b = get(f"{CONVERTER}/v1/sound/{i}", 26_000_000)
        except urllib.error.HTTPError as e:
            why = e.read(200).decode(errors="replace")
            if e.code == 410: refused[i] = why
            else:
                failed["sounds"] = why        # the same for all of them, so stop
                return
            continue
        except OSError as e: failed[i] = str(e); continue
        if kind(b): b = smaller(b)
        if kind(b): (noise / f"{i}.{kind(b)}").write_bytes(b)
        else: refused[i] = "not a sound"
        time.sleep(PAUSE)

def main():
    decals, noises = listed("all.txt"), listed("sounds.txt")
    try: decals += re.findall(r"[1-9]\d{0,15}", get(CONVERTER + "/v1/ids").decode())      # sent from the Roblox tab in Godot
    except OSError as e: print("::warning::No new IDs from the converter:", e)
    ids = listed("publish.txt") + decals
    refused = json.loads(REFUSED.read_text()) if REFUSED.exists() else {}
    todo = [i for i in dict.fromkeys(ids) if i not in have() and i not in refused]
    failed = {}
    for go in range(4):                      # Roblox sometimes needs a moment to make the picture
        again = []
        for at in range(0, len(todo), 50):
            if time.time() > STOP: break
            some = todo[at:at + 50]
            try:
                data = json.loads(get(f"{THUMBS}?assetIds={','.join(some)}&size=420x420&format=Png"))["data"]
            except (OSError, ValueError, KeyError) as e:
                failed.update({i: str(e) for i in some})
                continue
            seen = {str(d["targetId"]): d for d in data}
            for i in some:
                d = seen.get(i, {})
                if d.get("state") == "Pending": again.append(i); continue
                if d.get("state") != "Completed" and d: refused[i] = "blocked, deleted or not a decal"; continue
                failed[i] = "no answer for this one"
                if not d or not trusted(d["imageUrl"]): continue
                if CHECK_KIND and not re.search(r"/(Image|Decal)/", d["imageUrl"]):      # a sound or mesh only has an icon here
                    refused[i] = "not a picture"; del failed[i]; continue
                try: b = get(d["imageUrl"])
                except OSError as e: failed[i] = str(e); continue
                if b[:4] == b"\x89PNG":
                    (home / f"{i}.png").write_bytes(b)
                    del failed[i]
        todo = again
        if not todo or time.time() > STOP: break
        time.sleep(15)
    failed.update({i: "Roblox did not finish it, trying again later" for i in todo})
    sounds(noises, refused, failed)
    names(noises)
    REFUSED.write_text(json.dumps(refused, indent=0) + "\n")
    index = {i: str(f) for i, f in sorted(have().items(), key=lambda x: int(x[0]))}
    pathlib.Path("index.json").write_text(json.dumps(index, indent=0) + "\n")
    print(len(index), "files in the repo,", len(refused), "refused by Roblox")
    for i, why in failed.items(): print(f"::warning::{i}: {why}")

if __name__ == "__main__": main()
