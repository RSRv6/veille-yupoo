import os, re, json, html, sys, requests
COMMANDE = "AE197015"
SITE = "https://andiotwatches.x.yupoo.com"
TOPIC = "massy-parking-7ceb6a7293"
TEST = os.environ.get("TEST") == "true"
FICHIER = "etat/yupoo.json"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
  "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8", "Referer": SITE + "/albums"}
def notif(titre, msg, prio, lien):
 r = requests.post("https://ntfy.sh/" + TOPIC, data=msg.encode("utf-8"),
  headers={"Title": titre, "Priority": prio, "Click": lien, "Tags": "camera"}, timeout=15)
 print("notification:", r.status_code)
try:
 etat = json.load(open(FICHIER))
except Exception:
 etat = {"vus": [], "echecs": 0}
trouves = {}
pages_ok = 0
for url in [SITE + "/search/album?uid=1&sort=&q=" + COMMANDE, SITE + "/albums?page=1", SITE + "/albums?page=2"]:
 try:
  r = requests.get(url, headers=H, timeout=30)
  print(url.split("yupoo.com")[1], "HTTP", r.status_code, len(r.text), "octets")
  if r.status_code != 200 or "/albums/" not in r.text:
   continue
  pages_ok += 1
  t = r.text
  ms = list(re.finditer(r"/albums/(\d+)", t))
  for k, m in enumerate(ms):
   debut = t.rfind("<a", 0, m.start())
   fin = t.rfind("<a", 0, ms[k + 1].start()) if k + 1 < len(ms) else m.end() + 600
   if fin <= m.end():
    fin = m.end() + 600
   bloc = t[max(0, debut): fin]
   if COMMANDE.lower() in bloc.lower():
    titre = COMMANDE
    for tm in re.finditer(r"title=\"([^\"]*)\"|album__title[^>]*>([^<]*)<", bloc):
     v = html.unescape((tm.group(1) or tm.group(2) or "").strip())
     if COMMANDE.lower() in v.lower():
      titre = v
      break
    trouves[m.group(1)] = titre
 except Exception as e:
  print("erreur:", type(e).__name__)
if pages_ok == 0:
 etat["echecs"] = etat.get("echecs", 0) + 1
 print("aucune page lisible, echec n.", etat["echecs"])
 if etat["echecs"] == 3 or TEST:
  notif("Yupoo : verification impossible", "Le site Yupoo ne repond pas ou bloque la verification depuis " + str(etat["echecs"]) + " passages.", "3", SITE + "/albums")
else:
 etat["echecs"] = 0
 nouveaux = [i for i in trouves if i not in etat["vus"]]
 print("albums trouves:", len(trouves), "nouveaux:", len(nouveaux))
 for i in nouveaux:
  lien = SITE + "/albums/" + i + "?uid=1"
  notif("Photos de ta commande disponibles !", "Nouvel album : " + trouves[i] + "\nAppuie pour voir les photos.", "5", lien)
  etat["vus"].append(i)
 if TEST and not nouveaux:
  if trouves:
   msg = "Deja trouve(s) : " + ", ".join(trouves.values())
  else:
   msg = "Pas encore d'album " + COMMANDE + ". La veille tourne, tu seras prevenu."
  notif("Test veille Yupoo", msg, "3", SITE + "/albums")
os.makedirs("etat", exist_ok=True)
json.dump(etat, open(FICHIER, "w"))
