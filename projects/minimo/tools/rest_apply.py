"""Schritt 3 von route_rest: Bahnen und Vias aus rest_route.py ins Board schreiben (KiCads Python).
   python3 rest_apply.py in.kicad_pcb out/rest.json out.kicad_pcb"""
import json, os, sys
import pcbnew

mm = 1e6
b = pcbnew.LoadBoard(sys.argv[1])
r = json.load(open(sys.argv[2]))
LOCK = os.environ.get("REST_LOCK") == "1"  # Vorab-Routing: für Freerouting fest
LAY = [b.GetLayerID(n) for n in r.get("layers", ["F.Cu", "B.Cu"])]
nets = b.GetNetInfo().NetsByName()
# Rip-up: von rest_route.py weggeräumte Bahnen (UUIDs) zuerst entfernen
rip = set(r.get("rip", []))
for t in list(b.GetTracks()):
    if t.m_Uuid.AsString() in rip:
        b.Remove(t)
def pt(x, y):
    return pcbnew.VECTOR2I(int(round(x * mm)), int(round(y * mm)))
for net, l, x1, y1, x2, y2, w in r["segs"]:
    if (x1, y1) == (x2, y2):
        continue
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pt(x1, y1)); t.SetEnd(pt(x2, y2)); t.SetWidth(int(w * mm))
    t.SetLayer(LAY[l]); t.SetNet(nets[net]); t.SetLocked(LOCK); b.Add(t)
for net, x, y in r["vias"]:
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pt(x, y)); v.SetWidth(int(float(os.environ.get("REST_VIA_D", "0.6")) * mm)); v.SetDrill(int(0.3 * mm))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(nets[net]); v.SetLocked(LOCK); b.Add(v)
b.Save(sys.argv[3])
print(len(r["segs"]), "Bahnen,", len(r["vias"]), "Vias hinzugefügt,", len(rip), "Bahnen weggeräumt")
