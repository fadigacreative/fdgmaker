"""Avisa o IndexNow (Bing, Yandex, Seznam, Naver) das URLs novas ou alteradas no sitemap.
Uso: python tools/indexnow.py <sitemap antigo ou vazio> <sitemap novo>"""
import json, re, sys, time, urllib.error, urllib.request

HOST = "fdgmaker.com"
KEY = "1b8882e560b9eee7e215ed61efca837c"

def urls(path):
    try:
        xml = open(path, encoding="utf-8").read()
    except OSError:
        return {}
    out = {}
    for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
        loc = re.search(r"<loc>(.*?)</loc>", block)
        lm = re.search(r"<lastmod>(.*?)</lastmod>", block)
        if loc:
            out[loc.group(1)] = lm.group(1) if lm else ""
    return out

old, new = urls(sys.argv[1]), urls(sys.argv[2])
changed = [u for u, lm in new.items() if u not in old or old[u] != lm]
print(f"{len(changed)} URLs novas ou alteradas de {len(new)}")
if not changed:
    sys.exit(0)

# espera o deploy da Cloudflare publicar o arquivo da chave (até ~6 min)
key_url = f"https://{HOST}/{KEY}.txt"
UA = {"User-Agent": "Mozilla/5.0 (compatible; fdgmaker-indexnow/1.0)"}
for i in range(12):
    try:
        r = urllib.request.urlopen(urllib.request.Request(key_url, headers=UA), timeout=15)
        txt = r.read().decode().strip()
        print("chave:", r.status, "ok" if txt == KEY else "conteúdo diferente")
        if txt == KEY:
            break
    except Exception as e:
        print("chave ainda indisponível:", e)
    time.sleep(30)
time.sleep(30)  # margem para o resto do deploy propagar

for i in range(0, len(changed), 10000):
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": key_url, "urlList": changed[i:i + 10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8", **UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print("IndexNow respondeu", r.status)
    except urllib.error.HTTPError as e:
        sys.exit(f"IndexNow recusou: {e.code} {e.read()[:300]!r}")
