# DMX-Abschlusswiderstand-Kapsel: zwei Halbschalen (Klappschale, Teilung entlang der Kabelachse),
# schraubenlos mit 4 Schnapphaken + 4 Zentrierstiften, Kabelklemmung durch Rippen im Hals + Kabelbinder-Nut.
# Beide Haelften sind gleich (bis auf die Schrift): eine um die Kabelachse gedreht passt auf die andere
# (Stift +Y trifft Loch -Y, Haken +Y trifft Rastfenster -Y).
# Lauf:  flatpak run --command=freecadcmd org.freecad.FreeCAD dmx_abschluss.py
#
# Koordinaten (Druckhaltung einer Haelfte): X = Kabelachse (Kabel kommt von -X), Y = Breite (Mitte 0),
# Z = hoch, z=0 = Aussenflaeche (aufs Bett), z=H = Teilungsebene (Kabelachse liegt auf z=H).
import FreeCAD as App, Part, Mesh, MeshPart, os, math
from FreeCAD import Vector as V

OUT = os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else os.getcwd()

# ======================= Parameter (mm) =======================
# --- Innenraum ---
INNEN_L     = 40.0    # Innenlaenge (Adern ~25 mm + Widerstand mit Schrumpfschlauch)
INNEN_D     = 14.0    # Innenbreite/-hoehe (quadratisch, je Haelfte INNEN_D/2 tief)
WAND        = 2.6     # Seitenwand (Rastfenster gehen durch -> Wand darf duenn sein)
BODEN       = 2.0     # Aussenboden je Haelfte
STIRN_T     = 3.5     # Stirnwaende (tragen die Zentrierstifte)
ECK_R       = 4.0     # Rundung der senkrechten Kanten (Draufsicht)
FASE        = 0.8     # Fase an der Bettkante (statt Rundung -> stuetzfrei)

# --- Kabel / Zugentlastung ---
KABEL_D     = 6.5     # Kabel-Aussendurchmesser (6-7 mm)
KANAL_LUFT  = 0.2     # Kanal zwischen den Rippen: KABEL_D/2 + KANAL_LUFT
RIPPE_KLEMM = 0.45    # Rippen-Innenradius = KABEL_D/2 - RIPPE_KLEMM (drueckt in den Mantel)
RIPPEN_N    = 4       # Anzahl Klemmrippen im Hals
RIPPE_B     = 1.0     # Rippenbreite (entlang Kabel)
HALS_L      = 14.0    # Laenge Kabelhals
HALS_B      = 13.0    # Halsbreite
HALS_SPALT  = 0.3     # Hals-Teilflaeche liegt je Haelfte so viel tiefer -> Kabelbinder kann nachspannen
KB_NUT_B    = 3.0     # Nut fuer Kabelbinder 2.5 mm (bis 2.8)
KB_NUT_T    = 0.8     # Nuttiefe

# --- Schnapphaken (je Haelfte 2 Arme an +Y, 2 Rastfenster an -Y) ---
HAKEN_X     = (10.0, 30.0)   # Armmitten ab Innenraum-Beginn
ARM_B       = 5.0     # Armbreite (X)
ARM_T       = 1.4     # Armdicke (Federrichtung Y)
ARM_HOCH    = 7.0     # Arm ragt so weit ueber die Teilungsebene in die andere Haelfte
ARM_WURZEL  = 4.0     # Arm wurzelt so tief unter der eigenen Teilungsebene (freie Laenge = beide)
HAKEN_UEB   = 0.7     # Ueberdeckung Haken/Rastkante (= Federweg). Strammer: 0.8-0.9, lockerer: 0.5
HAKEN_H     = 2.0     # Hakenhoehe
HAKEN_RAMPE = 1.4     # davon Einfuehrschraege an der Spitze
HAKEN_ZSPIEL= 0.1     # Luft Hakenrastflaeche -> Rastkante (0 = spielfrei, negativ = Vorspannung)
SPIEL       = 0.25    # Spiel Arm in der Tasche (seitlich / Tiefe)

# --- Zentrierstifte ---
STIFT_D     = 2.4
STIFT_H     = 2.2
STIFT_SPIEL = 0.3     # Loch = STIFT_D + STIFT_SPIEL (stramm: 0.15)
STIFT_Y     = 6.0     # Stifte bei +Y, Loecher bei -Y

# --- Schrift (vertieft auf der Aussenflaeche) ---
TEXT_A, TEXT_B = "120Ω", "TERM"
TEXT_H, TEXT_TIEF = 6.0, 0.5
FONT = "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"

# ======================= abgeleitete Masse =======================
H = BODEN + INNEN_D/2                   # Haelftenhoehe, Kabelachse auf z=H
WO = INNEN_D + 2*WAND                   # Aussenbreite
X0 = -STIRN_T                           # Koerperbeginn (Kabelseite)
X1 = INNEN_L + STIRN_T                  # Koerperende
XH = X0 - HALS_L                        # Halsbeginn
R_KANAL = KABEL_D/2 + KANAL_LUFT
R_RIPPE = KABEL_D/2 - RIPPE_KLEMM
E_HAKEN = HAKEN_UEB + SPIEL             # Hakenvorsprung ueber die Arm-Innenflaeche
assert ARM_HOCH + 0.3 < H - 0.5, "Arm zu lang fuer die Gegenhaelfte"
assert HALS_B/2 - R_KANAL >= 2.0

def cyl(r, h, p, d=V(0, 0, 1)):
    return Part.makeCylinder(r, h, p, d)

def text_shape(txt, h):
    faces = [Part.makeFace(ch, "Part::FaceMakerBullseye") for ch in Part.makeWireString(txt, FONT, h, 0) if ch]
    return Part.makeCompound(faces)

# ======================= Haelfte =======================
def haelfte(text):
    # Koerper: Kasten mit gerundeten senkrechten Kanten + Fase unten
    k = Part.makeBox(X1 - X0, WO, H, V(X0, -WO/2, 0))
    k = k.makeFillet(ECK_R, [e for e in k.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6])
    try:
        k = k.makeChamfer(FASE, [e for e in k.Edges if e.BoundBox.ZMax < 1e-6])
    except Exception as ex:
        print("Fase uebersprungen:", ex)
    # Hals (bis aufs Bett -> stuetzfrei), Teilflaeche HALS_SPALT tiefer
    hals = Part.makeBox(X0 - XH + 1.0, HALS_B, H - HALS_SPALT, V(XH, -HALS_B/2, 0))
    hals = hals.makeFillet(1.5, [e for e in hals.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6 and e.BoundBox.XMin < XH + 0.1])
    k = k.fuse(hals)
    # Kabelbinder-Nut rund um den Hals (Mitte)
    xn = XH + HALS_L/2 - KB_NUT_B/2
    nut = Part.makeBox(KB_NUT_B, HALS_B + 2, H + 1, V(xn, -HALS_B/2 - 1, -1))
    nut = nut.cut(Part.makeBox(KB_NUT_B, HALS_B - 2*KB_NUT_T, H + 2, V(xn, -HALS_B/2 + KB_NUT_T, KB_NUT_T)))
    k = k.cut(nut)
    # Innenraum
    k = k.cut(Part.makeBox(INNEN_L, INNEN_D, INNEN_D/2 + 1, V(0, -INNEN_D/2, BODEN)))
    # Kabelkanal mit Klemmrippen + Einlauftrichter
    kanal = cyl(R_KANAL, -XH + 2, V(XH - 1, 0, H), V(1, 0, 0))          # durch Hals + Stirnwand
    for i in range(RIPPEN_N):
        xi = XH + 2.0 + i*(HALS_L - 4.0 - RIPPE_B)/max(RIPPEN_N - 1, 1)
        ring = cyl(R_KANAL, RIPPE_B, V(xi, 0, H), V(1, 0, 0)).cut(cyl(R_RIPPE, RIPPE_B, V(xi, 0, H), V(1, 0, 0)))
        kanal = kanal.cut(ring)
    kanal = kanal.fuse(Part.makeCone(R_KANAL + 1.0, R_KANAL, 1.0, V(XH - 0.001, 0, H), V(1, 0, 0)))
    k = k.cut(kanal)
    # Zentrierstifte (+Y) / Loecher (-Y) in beiden Stirnwaenden
    for xs in (X0/2, INNEN_L + STIRN_T/2):
        k = k.fuse(cyl(STIFT_D/2, STIFT_H, V(xs, STIFT_Y, H)))
        k = k.fuse(Part.makeCone(STIFT_D/2, STIFT_D/2 - 0.4, 0.4, V(xs, STIFT_Y, H + STIFT_H)))  # Fase am Stift
        k = k.cut(cyl((STIFT_D + STIFT_SPIEL)/2, STIFT_H + 0.6 + 0.01, V(xs, -STIFT_Y, H - STIFT_H - 0.6)))
    # Schnapper: Arm an +Y (wurzelt ARM_WURZEL unter der Teilungsebene), Rastfenster an -Y
    yo = WO/2
    for xr in HAKEN_X:
        xa = xr - ARM_B/2
        # Freischnitt um die Armwurzel in der eigenen Wand
        k = k.cut(Part.makeBox(ARM_B + 2*SPIEL, ARM_T + SPIEL + 1, ARM_WURZEL + 1,
                               V(xa - SPIEL, yo - ARM_T - SPIEL, H - ARM_WURZEL)))
        arm = Part.makeBox(ARM_B, ARM_T, ARM_WURZEL + ARM_HOCH, V(xa, yo - ARM_T, H - ARM_WURZEL))
        zt = H + ARM_HOCH
        yi = yo - ARM_T
        prof = [(yi, zt), (yi - E_HAKEN, zt - HAKEN_RAMPE), (yi - E_HAKEN, zt - HAKEN_H), (yi, zt - HAKEN_H)]
        hk = Part.Face(Part.makePolygon([V(xa, y, z) for y, z in prof] + [V(xa, prof[0][0], prof[0][1])])).extrude(V(ARM_B, 0, 0))
        k = k.fuse(arm.fuse(hk))
        # Gegenseite (-Y): Tasche fuer den Arm der anderen Haelfte + durchgehendes Rastfenster
        zb = H - ARM_HOCH - 0.3
        k = k.cut(Part.makeBox(ARM_B + 2*SPIEL, ARM_T + SPIEL + 1, H - zb + 1, V(xa - SPIEL, -yo - 1, zb)))
        zf = H - ARM_HOCH + HAKEN_H + HAKEN_ZSPIEL          # Rastkante (Unterseite der Wand-Bruecke)
        k = k.cut(Part.makeBox(ARM_B + 2*SPIEL, WAND + 1.5, zf - zb, V(xa - SPIEL, -yo - 1, zb)))
    # Schrift auf der Aussenflaeche, gespiegelt (von aussen lesbar)
    t = text_shape(text, TEXT_H)
    t = t.mirror(V(0, 0, 0), V(1, 0, 0))
    bb = t.BoundBox
    t.translate(V(INNEN_L/2 - (bb.XMin + bb.XMax)/2, -(bb.YMin + bb.YMax)/2, -0.01))
    k = k.cut(t.extrude(V(0, 0, TEXT_TIEF + 0.01)))
    return k.removeSplitter()

def gegenlage(s):
    """Haelfte in Einbaulage auf die andere drehen (180 Grad um die Kabelachse)."""
    c = s.copy()
    c.rotate(V(0, 0, H), V(1, 0, 0), 180)
    return c

# ======================= Platzhalter =======================
def geist():
    g = cyl(KABEL_D/2, 0.0 - (XH - 15.0), V(XH - 15.0, 0, H), V(1, 0, 0))     # Mantel bis Innenraum-Beginn
    for y in (-1.5, 1.5):
        g = g.fuse(cyl(0.9, 26.0, V(0, y, H), V(1, 0, 0)))                     # 2 Adern ~25 mm
    g = g.fuse(cyl(2.5, 15.0, V(INNEN_L - 16.0, 0, H), V(1, 0, 0)))            # Widerstand + Schrumpfschlauch D5
    return g

a = haelfte(TEXT_A)
b = haelfte(TEXT_B)
b_ein = gegenlage(b)
g = geist()

b2 = b.copy(); b2.translate(V(0, WO + 8.0, 0))
beide = Part.makeCompound([a, b2])

doc = App.newDocument("dmx_abschluss")
for n, s in [("Haelfte_A", a), ("Haelfte_B_eingebaut", b_ein), ("Geist_Kabel", g)]:
    doc.addObject("Part::Feature", n).Shape = s
doc.recompute()
fc = os.path.join(OUT, "dmx_abschluss.FCStd")
if os.path.exists(fc):
    os.remove(fc)
doc.saveAs(fc)

exports = [("dmx_abschluss_haelfte_a", a), ("dmx_abschluss_haelfte_b", b), ("dmx_abschluss_beide", beide)]
for n, s in exports:
    if n != "dmx_abschluss_beide":
        s.exportStep(os.path.join(OUT, n + ".step"))
    MeshPart.meshFromShape(Shape=s, LinearDeflection=0.03, AngularDeflection=0.2).write(os.path.join(OUT, n + ".stl"))

print("=== Gueltigkeit ===")
for n, s in exports:
    bb = s.BoundBox
    print("%-26s valid=%s solids=%d  %.1f x %.1f x %.1f mm  V=%.2f cm3" % (n, s.isValid(), len(s.Solids), bb.XLength, bb.YLength, bb.ZLength, s.Volume/1000))
gb = a.fuse(b_ein).BoundBox
print("Zusammengebaut: %.1f x %.1f x %.1f mm (Koerper %.1f lang, Hals %.1f x %.1f)" % (gb.XLength, gb.YLength, gb.ZLength, X1 - X0, HALS_B, 2*H - 2*HALS_SPALT))
print("Innenraum %.1f x %.1f x %.1f mm" % (INNEN_L, INNEN_D, INNEN_D))
Lf = ARM_WURZEL + ARM_HOCH - HAKEN_H/2
print("Schnapper: Arm %.1f x %.1f, freie Laenge ~%.1f, Federweg %.2f -> Dehnung %.2f %%" % (ARM_T, ARM_B, Lf, HAKEN_UEB, 1.5*ARM_T*HAKEN_UEB/Lf**2*100))
print("Kanal R %.2f, Rippen R %.2f (Klemmung %.2f mm radial je Rippe), Hals-Spalt gesamt %.1f mm" % (R_KANAL, R_RIPPE, RIPPE_KLEMM, 2*HALS_SPALT))
print("=== Kollisionen (mm3) ===")
print("A vs B(eingebaut): %.3f (Soll 0)" % a.common(b_ein).Volume)
kg = g.common(a).Volume + g.common(b_ein).Volume
rip = sum(cyl(KABEL_D/2, HALS_L + 1, V(XH - 0.5, 0, H), V(1, 0, 0)).common(s).Volume for s in (a, b_ein))
print("Kabel/Widerstand vs Schale: %.2f, davon Klemmrippen im Hals: %.2f (Rest Soll 0)" % (kg, rip))
# Rastung: B um ZSPIEL+0.2 abheben -> Haken muessen an der Rastkante anstehen (Ueberdeckung > 0)
probe = b_ein.copy(); probe.translate(V(0, 0, HAKEN_ZSPIEL + 0.2))
print("Rastkontrolle (B um ZSPIEL+0.2 abgehoben -> Haken greifen): Ueberdeckung %.2f mm3 (soll > 0)" % a.common(probe).Volume)

# ======================= Vorschau =======================
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import numpy as np

    def tris(shape, dz=0.0, ml=1.5):
        m = MeshPart.meshFromShape(Shape=shape, MaxLength=ml)
        pts = np.array([[p.x, p.y, p.z + dz] for p in m.Points])
        return pts[np.array([list(t) for t in m.Topology[1]])]

    light = np.array([0.35, -0.55, 0.75]); light /= np.linalg.norm(light)
    def szene(ax, items, el, az, lim):
        T, C = [], []
        for tr, col in items:
            n = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0])
            n /= (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
            sh = 0.35 + 0.65*np.abs(n @ light)
            T.append(tr); C.append(np.clip(sh[:, None]*np.array(matplotlib.colors.to_rgb(col)), 0, 1))
        ax.add_collection3d(Poly3DCollection(np.concatenate(T), facecolors=np.concatenate(C), edgecolors="none"))
        (x0, x1), (y0, y1), (z0, z1) = lim
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
        ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0)); ax.view_init(elev=el, azim=az); ax.set_axis_off()

    fig = plt.figure(figsize=(16, 9), dpi=110)
    lim = ((XH - 20, X1 + 5), (-25, 25), (-5, 40))
    ax = fig.add_subplot(1, 3, 1, projection="3d", proj_type="ortho")
    ax.set_title("Haelfte A offen mit Kabel + Widerstand")
    szene(ax, [(tris(a), "#4a78b5"), (tris(g), "#d08b2a")], 45, -60, lim)
    ax = fig.add_subplot(1, 3, 2, projection="3d", proj_type="ortho")
    ax.set_title("Explosion (B +15 mm)")
    szene(ax, [(tris(a), "#4a78b5"), (tris(g), "#d08b2a"), (tris(b_ein, 15), "#9aa9c2")], 20, -60, lim)
    ax = fig.add_subplot(1, 3, 3, projection="3d", proj_type="ortho")
    ax.set_title("Geschlossen")
    szene(ax, [(tris(a), "#4a78b5"), (tris(b_ein), "#9aa9c2")], 20, -60, lim)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "vorschau.png"))
    print("vorschau.png geschrieben")
except Exception as e:
    print("Keine Vorschau:", e)
