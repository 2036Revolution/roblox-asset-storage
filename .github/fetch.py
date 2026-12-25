"""Downloads the decals in publish.txt (and all.txt, when the repo is private) that are not here yet, then writes index.json."""
import json, os, pathlib, re, time, urllib.error, urllib.parse, urllib.request

THUMBS = os.environ.get("THUMBS", "https://thumbnails.roblox.com/v1/assets")
MORE = os.environ.get("MORE", "https://roblox-decal-converter.quincianf3x.workers.dev/v1/ids")
KINDS = {".png", ".jpg", ".webp"}
home = pathlib.Path("decals")
have = lambda: {f.stem: f for f in sorted(home.iterdir()) if f.suffix in KINDS and re.fullmatch(r"[1-9]\d{0,15}", f.stem)}

def get(url):
    for wait in (5, 20, 60, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "roblox-asset-storage"}), timeout=40) as r:
                return r.read(9_000_000)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500: raise
        except OSError:
            pass
        time.sleep(wait)
    raise OSError("Roblox did not answer")

def trusted(link):
    u = urllib.parse.urlparse(link)
    return "THUMBS" in os.environ or u.scheme == "https" and re.search(r"(^|\.)rbxcdn\.com$", u.hostname or "")

def main():
    text = pathlib.Path("publish.txt").read_text()
    if os.environ.get("PRIVATE") == "true":      # the full list has other people's decals: never on a public repo
        text += "\n" + pathlib.Path("all.txt").read_text()
        try: text += "\n" + get(MORE).decode()   # IDs sent from the Roblox tab in Godot
        except OSError as e: print("::warning::No new IDs from the converter:", e)
    ids = re.findall(r"(?m)^\s*([1-9]\d{0,15})\b", text)
    todo = [i for i in dict.fromkeys(ids) if i not in have()]
    failed = {}
    for go in range(4):                      # Roblox sometimes needs a moment to make the picture
        again = []
        for at in range(0, len(todo), 50):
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
                failed[i] = "blocked, deleted or not a decal"
                if d.get("state") != "Completed" or not trusted(d["imageUrl"]): continue
                try: b = get(d["imageUrl"])
                except OSError as e: failed[i] = str(e); continue
                if b[:4] == b"\x89PNG":
                    (home / f"{i}.png").write_bytes(b)
                    del failed[i]
        todo = again
        if not todo: break
        time.sleep(15)
    failed.update({i: "Roblox did not finish it, trying again later" for i in todo})
    index = {i: str(f) for i, f in sorted(have().items(), key=lambda x: int(x[0]))}
    pathlib.Path("index.json").write_text(json.dumps(index, indent=0) + "\n")
    print(len(index), "decals in the repo")
    for i, why in failed.items(): print(f"::warning::{i}: {why}")

if __name__ == "__main__": main()
