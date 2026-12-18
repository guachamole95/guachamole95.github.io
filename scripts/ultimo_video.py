"""Aggiorna ultimo.json con l'ultimo video lungo del canale (gli Shorts li salta).
Lo lancia GitHub ogni ora (vedi .github/workflows/sito.yml)."""
import json, os, sys, urllib.request
import xml.etree.ElementTree as ET

CANALE = "UCtvXWmWcUXRk8HtHgXzWULA"  # Guach a Mole
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
UA = {"User-Agent": "Mozilla/5.0 (guach-link-in-bio)"}


def scarica(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()


def ultimo_video(xml_bytes):
    root = ET.fromstring(xml_bytes)
    for e in root.findall("a:entry", NS):
        link = e.find("a:link", NS).get("href", "")
        if "/shorts/" in link:
            continue
        return {
            "id": e.find("yt:videoId", NS).text,
            "title": e.find("a:title", NS).text,
            "published": e.find("a:published", NS).text[:10],
        }
    return None


def segna(cambiato):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"cambiato={'true' if cambiato else 'false'}\n")


def main():
    v = ultimo_video(scarica(f"https://www.youtube.com/feeds/videos.xml?channel_id={CANALE}"))
    if not v:
        print("nessun video lungo nel feed"); segna(False); return
    vecchio = {}
    if os.path.exists("ultimo.json"):
        with open("ultimo.json", encoding="utf-8") as f:
            vecchio = json.load(f)
    if vecchio.get("id") == v["id"]:
        print("nessun video nuovo:", v["id"]); segna(False); return
    img = None
    for q in ("maxresdefault", "hqdefault"):
        try:
            img = scarica(f"https://i.ytimg.com/vi/{v['id']}/{q}.jpg")
            if len(img) > 5000:
                break
        except Exception:
            img = None
    if img:
        os.makedirs("img", exist_ok=True)
        with open("img/ultimo.jpg", "wb") as f:
            f.write(img)
        v["thumb"] = "img/ultimo.jpg?v=" + v["id"]
    else:
        v["thumb"] = vecchio.get("thumb", "")
    with open("ultimo.json", "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False, indent=1)
    print("nuovo video:", v["id"], v["title"]); segna(True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # se YouTube non risponde, il sito resta com'era
        print("errore:", e, file=sys.stderr); segna(False)
