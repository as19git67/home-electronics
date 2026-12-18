"""Tauscht Footprints auf einer fertig gerouteten Platine (Position, Netze, Felder bleiben).
Aufruf: swap_footprint.py platine.kicad_pcb REF=Bibliothek:Footprint [REF=...]
Danach DRC und ggf. tools/rest_route (nur wenn der neue Footprint Verbindungen oeffnet)."""
import sys, os
import pcbnew

KICAD_FP = os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib", "kicad", "esp-hardware.pretty")


def load(spec):
    lib, name = spec.split(":")
    path = LIB if lib == "esp-hardware" else os.path.join(KICAD_FP, lib + ".pretty")
    return pcbnew.FootprintLoad(path, name)


def main(pcb, *swaps):
    b = pcbnew.LoadBoard(pcb)
    for sw in swaps:
        ref, spec = sw.split("=", 1)
        old = next(f for f in b.GetFootprints() if f.GetReference() == ref)
        new = load(spec)
        new.SetPosition(old.GetPosition())
        new.SetOrientation(old.GetOrientation())
        if old.IsFlipped():
            new.Flip(old.GetPosition(), False)
        new.SetReference(old.GetReference())
        new.SetValue(old.GetValue())
        new.SetPath(old.GetPath())
        new.SetFPID(pcbnew.LIB_ID(*spec.split(":")))
        for fld in old.GetFields():
            n = fld.GetName()
            if n in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
                continue
            new.SetField(n, fld.GetText())
            new.GetField(n).SetVisible(False)
        nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
        for p in new.Pads():
            if p.GetNumber() in nets:
                p.SetNet(nets[p.GetNumber()])
        new.Reference().SetVisible(old.Reference().IsVisible())
        b.Add(new)
        b.Remove(old)
        print("getauscht:", ref, spec)
    b.Save(pcb)


main(*sys.argv[1:])
