# DIY-DMX-Controller Gehaeuse (ESP32 DevKit + RS485-TTL-Modul + einseitiges DMX-Kabel)
# Teile: Unterteil (offen nach oben drucken), Deckel (Aussenseite aufs Bett), Zugentlastungs-Klemmbalken,
#        Passprobe (Bodenstueck mit beiden Schnapp-Taschen + USB-Wandstueck + Kabelring, ~25 min).
# Lauf:  flatpak run --command=freecadcmd org.freecad.FreeCAD dmx_gehaeuse.py
#
# Koordinaten (zusammengebaut): X = Laengsachse (x=0 Innenseite USB-Wand, +X Richtung Kabel),
# Y = Breite (Mitte y=0), Z = hoch (z=0 Unterseite Boden).
# Reihenfolge innen entlang X:  USB-Wand | ESP32 | Kabelspalt | RS485-Modul | Litzenraum | Kabelsattel | Kabelwand
import FreeCAD as App, Part, Mesh, MeshPart, os, math
from FreeCAD import Vector as V

OUT = os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else os.getcwd()

# ======================= Parameter (mm) =======================
# --- Allgemein ---
WAND        = 2.0     # Wandstaerke
BODEN       = 2.0     # Bodenstaerke
ECK_R       = 4.0     # Aussen-Eckradius (innen = ECK_R - WAND)
DECKEL_T    = 2.5     # Deckelstaerke
EINSAETZE   = False   # True = Gewindeeinsaetze M3 (Einschmelzmuttern) statt Kernloch fuer selbstschneidende M3
KERNLOCH_D  = 2.6     # Kernloch fuer M3 direkt in Kunststoff (PLA 2.6, PETG eher 2.7-2.8)
EINSATZ_D   = 4.0     # Bohrung fuer M3-Einschmelzmutter (kurz, z.B. M3x5.7, Aussen-D 4.6 -> 4.0-4.2)
EINSATZ_T   = 5.8     # Tiefe der Einsatzbohrung
SCHRAUB_D   = 3.4     # Durchgangsloch M3

# --- ESP32 DevKit 30-Pin (gemessen 51.8 x 28.2 mm) ---
BOARD_L     = 51.8    # Platinenlaenge (USB-Kante bis Antennen-Kante), gemessen
BOARD_W     = 28.2    # Platinenbreite, gemessen
ESP_SPIEL   = 0.3     # Spiel je Seite -> Tasche 52.4 x 28.8
PCB_T       = 1.6     # Platinenstaerke
REIHEN_ABST = 25.4    # Abstand der Stiftleisten Mitte-Mitte (nicht gemessen; 22.86 kollidiert auch nicht, wird geprueft)
REIHEN_ALT  = 22.86   # zweite Variante, nur fuer die Kollisionspruefung
PINS_JE_SEITE = 15    # 30-Pin -> 15 je Seite; legt fest, wo an den Enden pinfreie Zonen sind (Auflagen + Schnapper)
LEISTE_B    = 2.5     # Breite Kunststoffleiste der Stiftleiste
PIN_UNTEN   = 8.5     # Pins ragen so weit unter die Platine
UNTER_PCB   = 12.0    # Freiraum Boden -> Platinenunterseite (angeloetete Litzen: 12; Dupont-Buchsen: ~20)
MODUL_H     = 3.1     # Hoehe ESP32-WROOM-Modul (Blechdeckel) ueber Platine
KOMP_H      = 3.5     # hoechstes Bauteil auf der Platine (Freiraumpruefung)
USB_H       = 3.0     # Hoehe USB-Buchse ueber Platine (micro ~2.8, USB-C ~3.2)
USB_LUFT    = 1.0     # Innenwand -> Taschenbeginn (USB-Buchsen stehen oft 0.5-1 mm ueber die Platine)
DECKEL_LUFT = 0.2     # Deckel-Sicherungsrippe endet so weit UEBER Modul/USB-Buchse (nur Reserve, kein Druck)
ESP_AUFLAGE_B = 5.0   # Breite (Y) der 4 Eck-Auflagen unter der Platine (nur in den pinfreien Endzonen)

# --- Schnapphaken (Kragarm, federt nach aussen) - gilt fuer ESP und RS485 ---
HAKEN_UEB   = 0.7     # Hakenueberstand ueber die Platinenkante (bei Nennlage), 0.6-0.8
HAKEN_ZSPIEL= 0.1     # Luft zwischen Platinenoberseite und Hakenunterseite
HAKEN_H     = 2.0     # Hakenhoehe (0.4 senkrechter Steg + Einfuehrschraege)
HAKEN_STEG  = 0.4
BODEN_REST  = 0.6     # Arm wurzelt in einer Bodenmulde (Restboden 0.6) -> laengerer Federweg
ARM_LUFT    = 0.5     # Spalt um den Arm in der Mulde / zu Nachbarteilen
ESP_ARM_T, ESP_ARM_B = 1.4, 4.0   # Armdicke (Federrichtung) / Armbreite, 2 Arme je Langseite
RS_ARM_T,  RS_ARM_B  = 1.2, 5.0   # 1 Arm je Langseite, mittig

# --- USB-Ausschnitt (Stirnwand x=0), Position relativ zur USB-Buchsenmitte ---
USB_AUS_B   = 12.0    # Breite Ausschnitt
USB_AUS_H   = 8.0     # Hoehe Ausschnitt
USB_DY      = 0.0     # Versatz in Y (Buchse ist bei DevKits mittig)
USB_DZ      = 0.0     # Versatz in Z
USB_SENK_B, USB_SENK_H, USB_SENK_T = 16.0, 11.0, 1.0   # aussen Mulde -> Wand dort nur 1 mm (dicke Stecker)

# --- Deckel-Loecher LED / EN / BOOT: (dx ab USB-Platinenkante, dy ab Platinenmitte) -> NACHMESSEN ---
LED_POS     = (9.0, 6.0)
TASTER_POS  = [(4.0, -9.5), (4.0, 9.5)]   # EN / BOOT (Reihenfolge je nach Board)
LOCH_D      = 3.0     # Loch fuer LED und Bueroklammer
HUELSE_L    = 2.5     # Fuehrungshuelse unter dem Deckel (Lichtschutz / Bueroklammer-Fuehrung), 0 = keine


# --- RS485-TTL-Modul (Platine gemessen 42.6 x 15.8; Hoehe angenommen) ---
RS_L, RS_B  = 42.6, 15.8   # Platinenumriss, gemessen (Laenge entlang X: Stiftleiste -X, Schraubklemme +X)
RS_H        = 12.0    # Hoehe Platinenunterseite -> Oberkante Klemme (ANGENOMMEN, max.)
RS_SPIEL    = 0.3     # Spiel je Seite
RS_LIFT     = 8.0     # Platinenunterseite ueber Boden (min. 2 fuer Loetspitzen; hoeher = laengerer Schnapparm)
RS_AUFLAGE  = 1.2     # Auflageleisten unter den Langkanten: so weit unter die Platine
RS_END_FREI = 7.5     # Auflageleisten enden so weit vor den Stirnkanten (Loetspitzen Klemme ~7.5 mm tief)
ANSCHLAG_T  = 1.6     # Stirn-Anschlaege (enden 0.3 unter Platinenoberkante -> ueberstehende Klemme passt)

# --- Abstaende entlang X ---
SPALT_ESP_RS = 8.0    # Kabelkanal fuer die 4 Litzen ESP -> RS485
LITZEN_RAUM  = 12.0   # zwischen RS485-Klemme und Kabelsattel (abisolierte Adern)
SATTEL_WAND  = 3.0    # Sattel -> Innenwand Kabelseite

# --- DMX-Kabel + Zugentlastung ---
KABEL_D     = 6.5     # Kabel-Aussendurchmesser (6-7 mm)
KABEL_LUFT  = 0.5     # Loch = KABEL_D + 2*KABEL_LUFT
SATTEL_H    = 7.0     # Sattelhoehe ueber Boden-Oberseite
SATTEL_B    = 10.0    # Sattel-/Balkenbreite entlang Kabel
RILLE_T     = 2.0     # Rillentiefe in Sattel und Balken (je)
RIPPE_H     = 0.7     # Querrippen in der Rille
BALKEN_T    = 5.0     # Klemmbalken-Staerke
SCHR_Y      = KABEL_D/2 + 4.5   # Schraubenabstand von Kabelmitte

# --- Deckel ---
LIPPE_T, LIPPE_H, LIPPE_SPIEL = 1.2, 2.5, 0.25   # Zentrierlippe unter dem Deckel
TEXT_GROSS, TEXT_KLEIN = "DMX", "ESPHome"
TEXT_H1, TEXT_H2, TEXT_TIEF = 12.0, 5.0, 0.6     # Schrifthoehen, Gravurtiefe (vertieft)
FONT = "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"

# --- Befestigungslaschen ---
LASCHEN     = True    # zwei Laschen an den Stirnseiten (Wand/Traverse)
LASCHE_L, LASCHE_B, LASCHE_T = 13.0, 18.0, 3.0
LASCHE_LOCH = 4.5     # Langloch-Breite (4-mm-Holzschraube)
KABELBINDER = (5.0, 2.5)   # Schlitz fuer Kabelbinder/Klett (Traverse), None = keiner


# ======================= abgeleitete Masse =======================
POCKET_L = BOARD_L + 2*ESP_SPIEL
POCKET_W = BOARD_W + 2*ESP_SPIEL
BX0 = USB_LUFT                          # Taschenbeginn (USB-Seite)
EX0 = BX0 + ESP_SPIEL                   # Platinenkante USB-Seite (Nennlage)
EX1 = EX0 + BOARD_L                     # Platinenkante Antennenseite
Z0 = BODEN                              # Boden-Oberseite
ZP = Z0 + UNTER_PCB                     # ESP-Platinenunterseite
ZPT = ZP + PCB_T                        # ESP-Platinenoberseite
ESP_X1 = BX0 + POCKET_L                 # Taschenende (Antennenseite)
END_FREI = (BOARD_L - PINS_JE_SEITE*2.54)/2   # pinfreie Zone an jedem Platinenende
ESP_ARM_DX = END_FREI - 1.0 - ESP_ARM_B/2     # Armmitte ab Platinenende (>= 1 mm Abstand zur Stiftleiste)
RS_PL, RS_PW = RS_L + 2*RS_SPIEL, RS_B + 2*RS_SPIEL
RS_X0 = ESP_X1 + ANSCHLAG_T + SPALT_ESP_RS + ANSCHLAG_T   # Taschenbeginn RS485
RS_X1 = RS_X0 + RS_PL
ZR = Z0 + RS_LIFT                       # RS485-Platinenunterseite
ZRT = ZR + PCB_T
SAT_X0 = RS_X1 + ANSCHLAG_T + LITZEN_RAUM
SAT_X1 = SAT_X0 + SATTEL_B
L_IN = SAT_X1 + SATTEL_WAND
BALKEN_L = 2*(SCHR_Y + 4.0)

BOSS_D = 8.0 if EINSAETZE else 7.0
BOSS_OFF = 3.0                          # Boss-Mitte ab Innenwand (Boss verschmilzt mit Wand)
W_IN = 2*math.ceil(POCKET_W/2 + 0.4 + BOSS_D/2 + BOSS_OFF)   # Bosse duerfen die ESP-Tasche nicht beruehren
# USB-seitige Bosse sitzen hinter den ESP-Schnapparmen (Arme brauchen Platz zum Ausfedern)
BOSS_X_USB = max(BOSS_OFF, EX0 + ESP_ARM_DX + ESP_ARM_B/2 + 1.0 + BOSS_D/2)

USB_ZC = ZPT + USB_H/2 + USB_DZ         # USB-Buchsenmitte (Hoehe)
USB_AUS_TOP = USB_ZC + USB_AUS_H/2
WALL_TOP = math.ceil(2*max(USB_AUS_TOP + 1.5, ZPT + KOMP_H + 1.0, ZR + RS_H + 1.0))/2
H_IN = WALL_TOP - Z0
RG = KABEL_D/2 + 0.25                   # Rillenradius
SAT_TOP = Z0 + SATTEL_H
KABEL_ZC = SAT_TOP - RILLE_T + KABEL_D/2 + RIPPE_H/2
BALKEN_Z0 = SAT_TOP + (KABEL_D - 2*RILLE_T)            # Balkenunterseite, wenn Kabel gerade anliegt
LOCH_UNTEN = 0.8                        # Restboden unter Sackloechern

assert END_FREI - 1.0 - ESP_ARM_B >= 0.3, "pinfreie Endzone zu kurz fuer Schnapparm"
assert ZR >= Z0 + 2.0, "RS485: zu wenig Luft fuer Loetspitzen"
assert W_IN/2 - BOSS_OFF - BOSS_D/2 >= BALKEN_L/2 + 1.0, "Bosse kollidieren mit Sattel"
assert W_IN/2 - BOSS_OFF - BOSS_D/2 >= RS_PW/2 + RS_ARM_T + HAKEN_UEB + 1.0, "Bosse kollidieren mit RS485-Schnappern"
assert KABEL_ZC + KABEL_D/2 + KABEL_LUFT + 1.5 < WALL_TOP

# ======================= Hilfsfunktionen =======================
def rbox(x0, y0, z0, lx, ly, lz, r):
    b = Part.makeBox(lx, ly, lz, V(x0, y0, z0))
    if r <= 0:
        return b
    edges = [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
    return b.makeFillet(r, edges)

def cyl(r, h, p, d=V(0, 0, 1)):
    return Part.makeCylinder(r, h, p, d)

def fuse_all(base, shapes):
    for s in shapes:
        base = base.fuse(s)
    return base

def boss_xy():
    xs = (BOSS_X_USB, L_IN - BOSS_OFF)
    ys = (-(W_IN/2 - BOSS_OFF), W_IN/2 - BOSS_OFF)
    return [(x, y) for x in xs for y in ys]


def gewinde_loch(x, y, z_top, tiefe):
    """Kernloch bzw. Einsatzbohrung von z_top nach unten."""
    if EINSAETZE:
        h = cyl(EINSATZ_D/2, EINSATZ_T + 0.01, V(x, y, z_top - EINSATZ_T))
        rest = tiefe - EINSATZ_T
        if rest > 0:
            h = h.fuse(cyl(1.5, rest, V(x, y, z_top - tiefe)))
        return h
    return cyl(KERNLOCH_D/2, tiefe + 0.01, V(x, y, z_top - tiefe))

def rille_mit_rippen(x0, zc):
    """Schneidkoerper Rille (Zylinder entlang X) minus Querrippen."""
    r = cyl(RG, SATTEL_B + 2, V(x0 - 1, 0, zc), V(1, 0, 0))
    for i in range(3):
        xi = x0 + SATTEL_B*(i + 1)/4 - 0.5
        ring = cyl(RG, 1.0, V(xi, 0, zc), V(1, 0, 0)).cut(cyl(RG - RIPPE_H, 1.0, V(xi, 0, zc), V(1, 0, 0)))
        r = r.cut(ring)
    return r

# ======================= Schnapphaken =======================
def schnapper(xc, side, P, z_hook, t, w, spiel):
    """Senkrechter Kragarm an der Taschenkante y = side*P (Innenflaeche), wurzelt bei z=BODEN_REST.
    Haken ragt (HAKEN_UEB + Spiel) nach innen, Unterseite waagrecht, oben Einfuehrschraege."""
    zh = z_hook
    e = HAKEN_UEB + spiel
    y_in, y_out = side*P, side*(P + t)
    arm = Part.makeBox(w, t, zh + HAKEN_H - BODEN_REST, V(xc - w/2, min(y_in, y_out), BODEN_REST))
    pts = [(0, zh), (e, zh), (e, zh + HAKEN_STEG), (0, zh + HAKEN_H)]
    poly = Part.makePolygon([V(xc - w/2, side*(P - u), z) for u, z in pts] + [V(xc - w/2, side*P, zh)])
    hook = Part.Face(poly).extrude(V(w, 0, 0))
    return arm.fuse(hook)

def schnapper_mulde(xc, side, P, t, w):
    """Mulde im Boden um die Armwurzel (Arm federt ab BODEN_REST statt ab Boden-Oberseite)."""
    y0 = side*(P - 0.3); y1 = side*(P + t + ARM_LUFT)
    return Part.makeBox(w + 2*ARM_LUFT, abs(y1 - y0), Z0 - BODEN_REST + 0.01,
                        V(xc - w/2 - ARM_LUFT, min(y0, y1), BODEN_REST))

ESP_P, RS_P = POCKET_W/2, RS_PW/2

def schnapp_liste():
    """(xc, side, P, z_hook, t, w, spiel) aller Schnapper."""
    L = []
    for s in (-1, 1):
        for xc in (EX0 + ESP_ARM_DX, EX1 - ESP_ARM_DX):
            L.append((xc, s, ESP_P, ZPT + HAKEN_ZSPIEL, ESP_ARM_T, ESP_ARM_B, ESP_SPIEL))
        L.append(((RS_X0 + RS_X1)/2, s, RS_P, ZRT + HAKEN_ZSPIEL, RS_ARM_T, RS_ARM_B, RS_SPIEL))
    return L

def dehnung(t, e, L):
    return 1.5*t*e/L**2 * 100   # Randfaserdehnung Kragarm in %

# ======================= Taschen (Unterteil + Passprobe) =======================
def taschen():
    """Liefert (Anbauteile, Muldenschnitte) relativ zur Boden-Oberseite Z0."""
    parts, cuts = [], []
    ay0, ay1 = BOARD_W/2 - ESP_AUFLAGE_B, BOARD_W/2 - 0.2
    for s in (-1, 1):
        ys = s*ay0 if s > 0 else -ay1
        # ESP: 4 Eck-Auflagen nur in den pinfreien Endzonen (passt fuer 25.4 und 22.86 Reihenabstand)
        lx = END_FREI - 1.0 - 0.3
        parts.append(Part.makeBox(lx, ay1 - ay0, UNTER_PCB, V(EX0 + 0.3, ys, Z0)))
        parts.append(Part.makeBox(lx, ay1 - ay0, UNTER_PCB, V(EX1 - 0.3 - lx, ys, Z0)))
        # ESP Stirn-Anschlaege an den Ecken (enden 0.3 unter Platinenoberseite)
        parts.append(Part.makeBox(BX0 + 0.01, ay1 - ay0, ZPT - 0.3 - Z0, V(-0.01, ys, Z0)))   # an USB-Wand
        parts.append(Part.makeBox(ANSCHLAG_T, ay1 - ay0, ZPT - 0.3 - Z0, V(ESP_X1, ys, Z0)))
        # RS485 Auflageleisten unter den Langkanten (unterbrochen am Schnapparm)
        y_a = s*(RS_B/2 - RS_AUFLAGE) if s > 0 else -RS_B/2
        xm = (RS_X0 + RS_X1)/2
        gap = RS_ARM_B/2 + ARM_LUFT + 0.3
        for xa, xb in ((RS_X0 + RS_END_FREI, xm - gap), (xm + gap, RS_X1 - RS_END_FREI)):
            parts.append(Part.makeBox(xb - xa, RS_AUFLAGE, RS_LIFT, V(xa, y_a, Z0)))
    # RS485 Stirn-Anschlaege (volle Breite, enden 0.3 unter Platinenoberseite)
    for xa in (RS_X0 - ANSCHLAG_T, RS_X1):
        parts.append(Part.makeBox(ANSCHLAG_T, RS_PW, ZRT - 0.3 - Z0, V(xa, -RS_PW/2, Z0)))
    for sn in schnapp_liste():
        xc, s, P, zh, t, w, sp = sn
        parts.append(schnapper(*sn))
        cuts.append(schnapper_mulde(xc, s, P, t, w))
    return parts, cuts

# ======================= Unterteil =======================
def unterteil(probe=False):
    parts, cuts = taschen()
    if probe:
        # Bodenstueck (gleiche Bodenstaerke wie das Gehaeuse, damit die Armwurzeln identisch sind) mit Fenstern
        pw = max(POCKET_W/2, RS_PW/2) + ESP_ARM_T + 2.5
        plate = rbox(-WAND, -pw, 0, RS_X1 + ANSCHLAG_T + 2 + WAND, 2*pw, Z0, 2.0)
        win_y = BOARD_W/2 - ESP_AUFLAGE_B - 1.0
        plate = plate.cut(rbox(EX0 + END_FREI, -win_y, -1, BOARD_L - 2*END_FREI, 2*win_y, Z0 + 2, 1.5))
        plate = plate.cut(rbox(RS_X0 + 3, -(RS_B/2 - RS_AUFLAGE - 1.0), -1, RS_PL - 6, RS_B - 2*RS_AUFLAGE - 2.0, Z0 + 2, 1.5))
        plate = plate.cut(rbox(ESP_X1 + ANSCHLAG_T + 1.5, -pw + 2.5, -1, SPALT_ESP_RS - 3, 2*pw - 5, Z0 + 2, 1.0))
        for c in cuts:
            plate = plate.cut(c)
        uw = Part.makeBox(WAND, USB_SENK_B + 8, WALL_TOP - Z0, V(-WAND, -(USB_SENK_B + 8)/2, Z0))
        uw = uw.cut(usb_cut())
        body = fuse_all(plate, parts + [uw])
        # Kabelring (Lochmass der Kabelwand) neben die Platte legen
        rr0 = KABEL_D/2 + KABEL_LUFT
        ry = pw + 2 + rr0 + 2.5
        rr = cyl(rr0 + 2.5, 3.0, V(30, ry, 0)).cut(cyl(rr0, 5, V(30, ry, -1)))
        return body.fuse(rr).removeSplitter()

    # Schale
    r_in = max(ECK_R - WAND, 0.5)
    box = rbox(-WAND, -W_IN/2 - WAND, 0, L_IN + 2*WAND, W_IN + 2*WAND, WALL_TOP, ECK_R)
    box = box.cut(rbox(0, -W_IN/2, Z0, L_IN, W_IN, WALL_TOP, r_in))
    for x, y in boss_xy():
        box = box.fuse(cyl(BOSS_D/2, H_IN, V(x, y, Z0)))
    for c in cuts:
        box = box.cut(c)
    # Kabelsattel
    sat = Part.makeBox(SATTEL_B, BALKEN_L, SATTEL_H, V(SAT_X0, -BALKEN_L/2, Z0))
    sat = sat.cut(rille_mit_rippen(SAT_X0, SAT_TOP - RILLE_T + RG))
    parts.append(sat)
    # Laschen
    if LASCHEN:
        for side in (-1, 1):
            xw = -WAND if side < 0 else L_IN + WAND
            x0 = xw - LASCHE_L - 2 if side < 0 else xw - 2
            la = rbox(x0, -LASCHE_B/2, 0, LASCHE_L + 2, LASCHE_B, LASCHE_T, 3.0)
            xc = xw + side*(LASCHE_L/2 + 0.5)
            sl = Part.makeBox(4.0, LASCHE_LOCH, LASCHE_T + 2, V(xc - 2, -LASCHE_LOCH/2, -1))
            sl = sl.fuse(cyl(LASCHE_LOCH/2, LASCHE_T + 2, V(xc - 2, 0, -1))).fuse(cyl(LASCHE_LOCH/2, LASCHE_T + 2, V(xc + 2, 0, -1)))
            la = la.cut(sl)
            if KABELBINDER:
                kb_w, kb_t = KABELBINDER
                for sy2 in (-1, 1):
                    la = la.cut(Part.makeBox(kb_t, kb_w, LASCHE_T + 2, V(xc - kb_t/2, sy2*(LASCHE_LOCH/2 + 1.2) + (0 if sy2 > 0 else -kb_w), -1)))
            box = box.fuse(la)
    box = fuse_all(box, parts)
    # Ausschnitte: USB, Kabel, Bohrungen
    box = box.cut(usb_cut())
    rk = KABEL_D/2 + KABEL_LUFT
    box = box.cut(cyl(rk, WAND + 2, V(L_IN - 1, 0, KABEL_ZC), V(1, 0, 0)))
    for xx, d in ((L_IN + WAND - 0.6, 1), (L_IN + 0.6, -1)):   # Kanten brechen
        box = box.cut(Part.makeCone(rk, rk + 0.7, 0.7, V(xx, 0, KABEL_ZC), V(d, 0, 0)))
    for x, y in boss_xy():
        box = box.cut(gewinde_loch(x, y, WALL_TOP, 10.0))
    for s in (-1, 1):
        box = box.cut(gewinde_loch(SAT_X0 + SATTEL_B/2, s*SCHR_Y, SAT_TOP, SAT_TOP - LOCH_UNTEN))
    return box.removeSplitter()

def usb_cut():
    c = Part.makeBox(WAND + 2, USB_AUS_B, USB_AUS_H, V(-WAND - 1, USB_DY - USB_AUS_B/2, USB_ZC - USB_AUS_H/2))
    c = c.fuse(Part.makeBox(USB_SENK_T + 1, USB_SENK_B, USB_SENK_H, V(-WAND - 1, USB_DY - USB_SENK_B/2, USB_ZC - USB_SENK_H/2)))
    return c

# ======================= Deckel (zusammengebaute Lage) =======================
def text_shape(txt, h):
    ws = Part.makeWireString(txt, FONT, h, 0)
    faces = []
    for ch in ws:
        if ch:
            faces.append(Part.makeFace(ch, "Part::FaceMakerBullseye"))
    comp = Part.makeCompound(faces)
    return comp

def deckel():
    zt = WALL_TOP + DECKEL_T
    d = rbox(-WAND, -W_IN/2 - WAND, WALL_TOP, L_IN + 2*WAND, W_IN + 2*WAND, DECKEL_T, ECK_R)
    # Zentrierlippe
    r_in = max(ECK_R - WAND, 0.5)
    s = LIPPE_SPIEL
    lip = rbox(s, -W_IN/2 + s, WALL_TOP - LIPPE_H, L_IN - 2*s, W_IN - 2*s, LIPPE_H + 0.01, max(r_in - s, 0.3))
    lip = lip.cut(rbox(s + LIPPE_T, -W_IN/2 + s + LIPPE_T, WALL_TOP - LIPPE_H - 1, L_IN - 2*(s + LIPPE_T), W_IN - 2*(s + LIPPE_T), LIPPE_H + 2, 0.3))
    for x, y in boss_xy():
        lip = lip.cut(cyl(BOSS_D/2 + 0.6, LIPPE_H + 2, V(x, y, WALL_TOP - LIPPE_H - 1)))
    lip = lip.cut(Part.makeBox(4, USB_AUS_B + 4, LIPPE_H + 2, V(-1, USB_DY - USB_AUS_B/2 - 2, WALL_TOP - LIPPE_H - 1)))
    d = d.fuse(lip)
    # Sicherungsrippe ueber dem ESP32-Modul und Pad ueber der USB-Buchse: enden DECKEL_LUFT darueber,
    # halten also nichts fest (das machen die Schnapper), verhindern nur Herausspringen. RS485: keine Rippe.
    xm = EX1 - 10.0
    z_m = ZPT + MODUL_H + DECKEL_LUFT
    d = d.fuse(Part.makeBox(2.0, 16.0, WALL_TOP - z_m + 0.01, V(xm - 1, -8, z_m)))
    z_u = ZPT + USB_H + DECKEL_LUFT
    d = d.fuse(Part.makeBox(3.5, 4.0, WALL_TOP - z_u + 0.01, V(EX0 + 0.2, USB_DY - 2, z_u)))
    # LED- und Taster-Loecher mit Fuehrungshuelsen
    for (dx, dy) in [LED_POS] + list(TASTER_POS):
        x, y = EX0 + dx, dy
        if HUELSE_L > 0:
            d = d.fuse(cyl(LOCH_D/2 + 1.0, HUELSE_L + 0.01, V(x, y, WALL_TOP - HUELSE_L)))
        d = d.cut(cyl(LOCH_D/2, DECKEL_T + HUELSE_L + 2, V(x, y, WALL_TOP - HUELSE_L - 1)))
        d = d.cut(Part.makeCone(LOCH_D/2, LOCH_D/2 + 0.6, 0.6, V(x, y, zt - 0.6)))
    # Schraubloecher mit Senkung (90 Grad, M3 Senkkopf D6)
    for x, y in boss_xy():
        d = d.cut(cyl(SCHRAUB_D/2, DECKEL_T + 2, V(x, y, WALL_TOP - 1)))
        d = d.cut(Part.makeCone(SCHRAUB_D/2, 3.2, 3.2 - SCHRAUB_D/2, V(x, y, zt - (3.2 - SCHRAUB_D/2) + 0.001)))
    # Beschriftung vertieft (Mitte ueber RS485-Bereich)
    tx = (RS_X0 + RS_X1)/2
    for txt, h, yoff in ((TEXT_GROSS, TEXT_H1, 3.0), (TEXT_KLEIN, TEXT_H2, -9.0)):
        t = text_shape(txt, h)
        bb = t.BoundBox
        t.translate(V(tx - (bb.XMin + bb.XMax)/2, yoff - (bb.YMin + bb.YMax)/2, zt - TEXT_TIEF))
        d = d.cut(t.extrude(V(0, 0, TEXT_TIEF + 1)))
    return d.removeSplitter()

# ======================= Klemmbalken (zusammengebaute Lage) =======================
def balken():
    b = Part.makeBox(SATTEL_B, BALKEN_L, BALKEN_T, V(SAT_X0, -BALKEN_L/2, BALKEN_Z0))
    zc = BALKEN_Z0 + RILLE_T - RG
    b = b.cut(rille_mit_rippen(SAT_X0, zc))
    for s in (-1, 1):
        b = b.cut(cyl(SCHRAUB_D/2, BALKEN_T + 2, V(SAT_X0 + SATTEL_B/2, s*SCHR_Y, BALKEN_Z0 - 1)))
    return b.removeSplitter()

# ======================= Geister (nur Pruefung/Vorschau) =======================
def geist_esp(reihen=REIHEN_ABST):
    x0 = EX0
    g = Part.makeBox(BOARD_L, BOARD_W, PCB_T, V(x0, -BOARD_W/2, ZP))
    n = PINS_JE_SEITE
    lx0 = x0 + BOARD_L/2 - (n*2.54)/2
    for s in (-1, 1):
        g = g.fuse(Part.makeBox(n*2.54, LEISTE_B, 2.5, V(lx0, s*reihen/2 - LEISTE_B/2, ZP - 2.5)))
        g = g.fuse(Part.makeBox(n*2.54, 1.8, 1.2, V(lx0, s*reihen/2 - 0.9, ZPT)))          # Loetstellen oben
        for i in range(n):
            g = g.fuse(Part.makeBox(0.64, 0.64, PIN_UNTEN, V(lx0 + 2.54*i + 0.95, s*reihen/2 - 0.32, ZP - PIN_UNTEN)))
    g = g.fuse(Part.makeBox(18.0, 25.5, MODUL_H, V(x0 + BOARD_L - 18.0, -12.75, ZPT)))
    g = g.fuse(Part.makeBox(1.0, 18.0, 0.8, V(x0 + BOARD_L, -9.0, ZPT)))      # Antenne 1 mm ueberstehend
    g = g.fuse(Part.makeBox(5.5, 8.0, USB_H, V(x0 - 0.6, USB_DY - 4, ZPT)))   # USB-Buchse, 0.6 ueberstehend
    for dx, dy in TASTER_POS:
        g = g.fuse(Part.makeBox(3.5, 4.5, 1.8, V(x0 + dx - 1.75, dy - 2.25, ZPT)))
    return g

def geist_rs485():
    x0 = RS_X0 + RS_SPIEL
    g = Part.makeBox(RS_L, RS_B, PCB_T, V(x0, -RS_B/2, ZR))
    g = g.fuse(Part.makeBox(8.0, 15.24, RS_H - PCB_T, V(x0 + RS_L - 7.5, -7.62, ZRT)))   # Klemme, 0.5 ueberstehend
    g = g.fuse(Part.makeBox(2.5, 10.2, 8.5, V(x0 + 1.0, -5.1, ZRT)))                     # 4-pol. Stiftleiste
    g = g.fuse(Part.makeBox(20.0, 10.0, 1.8, V(x0 + 12, -5.0, ZRT)))                     # SMD-Bauteile
    g = g.fuse(Part.makeBox(5.0, 15.0, 2.0, V(x0 + RS_L - 6.0, -7.5, ZR - 2.0)))        # Loetspitzen Klemme
    g = g.fuse(Part.makeBox(2.5, 10.2, 2.0, V(x0 + 1.0, -5.1, ZR - 2.0)))               # Loetspitzen Stiftleiste
    return g

def geist_kabel():
    return cyl(KABEL_D/2, 30, V(SAT_X0 - 5, 0, KABEL_ZC), V(1, 0, 0))
# ======================= Bauen, pruefen, exportieren =======================
base = unterteil()
lid = deckel()
bar = balken()
probe = unterteil(probe=True)
g_esp, g_esp2, g_rs, g_kab = geist_esp(), geist_esp(REIHEN_ALT), geist_rs485(), geist_kabel()

def print_lage(shape, flip):
    s = shape.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    bb = s.BoundBox
    s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s

exports = [("dmx_gehaeuse_unterteil", print_lage(base, False)),
           ("dmx_gehaeuse_deckel", print_lage(lid, True)),
           ("dmx_gehaeuse_zugentlastung", print_lage(bar, True)),
           ("dmx_gehaeuse_passprobe", probe)]

doc = App.newDocument("dmx_gehaeuse")
for n, s in [("Unterteil", base), ("Deckel", lid), ("Klemmbalken", bar), ("Geist_ESP32", g_esp),
             ("Geist_RS485", g_rs), ("Geist_Kabel", g_kab)]:
    doc.addObject("Part::Feature", n).Shape = s
doc.recompute()
fc = os.path.join(OUT, "dmx_gehaeuse.FCStd")
if os.path.exists(fc):
    os.remove(fc)          # sonst legt FreeCAD .FCBak-Dateien an
doc.saveAs(fc)

for n, s in exports:
    if n != "dmx_gehaeuse_passprobe":
        s.exportStep(os.path.join(OUT, n + ".step"))
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.2)
    m.write(os.path.join(OUT, n + ".stl"))

print("=== Gueltigkeit ===")
for n, s in exports:
    bb = s.BoundBox
    print("%-28s valid=%s solids=%d  %.1f x %.1f x %.1f mm  V=%.1f cm3" % (n, s.isValid(), len(s.Solids), bb.XLength, bb.YLength, bb.ZLength, s.Volume/1000))
bb = base.BoundBox
print("Aussen (ohne Laschen): %.1f x %.1f x %.1f mm (mit Deckel)" % (L_IN + 2*WAND, W_IN + 2*WAND, WALL_TOP + DECKEL_T))
print("Aussen mit Laschen: %.1f x %.1f mm; Innen %.1f x %.1f x %.1f mm" % (bb.XLength, bb.YLength, L_IN, W_IN, H_IN))
print("=== Ausrichtung ===")
print("ESP-Tasche x %.2f..%.2f  y +-%.2f | Platine x %.2f..%.2f, unten z=%.2f oben z=%.2f" % (BX0, ESP_X1, POCKET_W/2, EX0, EX1, ZP, ZPT))
print("USB-Buchse Mitte y=%.2f z=%.2f | Ausschnitt Mitte y=%.2f z=%.2f (z %.2f..%.2f), Wandoberkante z=%.2f" % (0, ZPT + USB_H/2, USB_DY, USB_ZC, USB_ZC - USB_AUS_H/2, USB_AUS_TOP, WALL_TOP))
print("RS485-Tasche x %.2f..%.2f y +-%.2f, Platine unten z=%.2f oben z=%.2f, Oberkante Klemme z=%.2f" % (RS_X0, RS_X1, RS_PW/2, ZR, ZRT, ZR + RS_H))
print("Sattel x %.2f..%.2f | Kabelloch Mitte y=0 z=%.2f D=%.1f, Wand x=%.1f" % (SAT_X0, SAT_X1, KABEL_ZC, KABEL_D + 2*KABEL_LUFT, L_IN))
print("Sattel oben z=%.2f, Balken-Unterseite (Kabel anliegend) z=%.2f -> Klemmweg bis %.1f mm" % (SAT_TOP, BALKEN_Z0, BALKEN_Z0 - SAT_TOP))
for L in (10, 12, 16):
    lo = L - BALKEN_T - (BALKEN_Z0 - SAT_TOP); hi = L - BALKEN_T - 0.5
    print("  Klemmschraube M3x%d: Eingriff %.1f..%.1f mm (Lochtiefe %.1f)" % (L, lo, hi, SAT_TOP - LOCH_UNTEN))
print("Deckelschraube Senkkopf M3x10: %.1f mm im Boss (Lochtiefe 10)" % (10 - DECKEL_T))
print("Boss-Mitten:", ["(%.1f, %.1f)" % p for p in boss_xy()])
print("=== Schnapper ===")
print("ESP pinfreie Endzone %.2f mm, Arm-Mitten x=%.2f / %.2f (Stiftleiste ab x=%.2f bis %.2f)" % (END_FREI, EX0 + ESP_ARM_DX, EX1 - ESP_ARM_DX, EX0 + END_FREI, EX1 - END_FREI))
for name, zh, t, w, sp in (("ESP", ZPT + HAKEN_ZSPIEL, ESP_ARM_T, ESP_ARM_B, ESP_SPIEL), ("RS485", ZRT + HAKEN_ZSPIEL, RS_ARM_T, RS_ARM_B, RS_SPIEL)):
    Lf = zh - BODEN_REST; e = HAKEN_UEB + sp
    print("%-5s Arm %.1f x %.1f mm, freie Laenge %.1f mm, Federweg %.1f mm -> Dehnung %.2f %% (PLA ok < ~2 %%), Haken-UK z=%.2f" % (name, t, w, Lf, e, dehnung(t, e, Lf), zh))
print("=== Kollisionen (cm3, Soll 0) ===")
print("ESP(25.4) vs Unterteil %.4f | ESP(22.86) vs Unterteil %.4f | ESP vs Deckel %.4f" % (g_esp.common(base).Volume/1000, g_esp2.common(base).Volume/1000, g_esp.common(lid).Volume/1000))
print("RS485 vs Unterteil %.4f | RS485 vs Deckel %.4f" % (g_rs.common(base).Volume/1000, g_rs.common(lid).Volume/1000))
print("Deckel vs Unterteil %.4f | Balken vs Unterteil %.4f | Kabel vs Unterteil %.4f (Rippen im Sattel)" % (lid.common(base).Volume/1000, bar.common(base).Volume/1000, g_kab.common(base).Volume/1000))
print("Pins unten z=%.2f (Boden-Oberseite %.2f, Luft %.2f) | RS485 Luft unter Platine %.2f" % (ZP - PIN_UNTEN, Z0, ZP - PIN_UNTEN - Z0, ZR - Z0))
# Einschnapp-Kontrolle: Platine um Hakenueberstand+Spiel seitlich - Haken muss Platine ueberdecken
pr = Part.makeBox(BOARD_L, BOARD_W, PCB_T, V(EX0, -BOARD_W/2, ZPT + HAKEN_ZSPIEL + 0.01))
print("Haken-Ueberdeckung ESP (Platine 0.01 hoeher gedacht): %.1f mm3 (soll > 0)" % pr.common(base).Volume)

# ======================= Vorschau (matplotlib im FreeCAD-Python) =======================
VORSCHAU = True
if VORSCHAU:
  try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import numpy as np

    def tris(shape, dz=0.0, ml=4.0):
        m = MeshPart.meshFromShape(Shape=shape, MaxLength=ml)   # kleine Dreiecke -> brauchbare Tiefensortierung
        pts = np.array([[p.x, p.y, p.z + dz] for p in m.Points])
        f = np.array([list(t) for t in m.Topology[1]])
        return pts[f]

    light = np.array([0.35, -0.55, 0.75]); light /= np.linalg.norm(light)
    def szene(ax, items, el, az, lim):
        T, C = [], []
        for tr, col, a in items:
            n = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0])
            n /= (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
            sh = 0.35 + 0.65*np.abs(n @ light)
            c = np.array(matplotlib.colors.to_rgb(col))
            T.append(tr); C.append(np.c_[np.clip(sh[:, None]*c, 0, 1), np.full(len(tr), a)])
        ax.add_collection3d(Poly3DCollection(np.concatenate(T), facecolors=np.concatenate(C), edgecolors="none"))
        (x0, x1), (y0, y1), (z0, z1) = lim
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
        ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0)); ax.view_init(elev=el, azim=az); ax.set_axis_off()

    t_base, t_lid = tris(base), tris(lid, 40)
    t_esp, t_rs, t_kab, t_bar = tris(g_esp, ml=2.0), tris(g_rs), tris(g_kab), tris(bar, 14)
    cx = (L_IN)/2
    lim3 = ((cx - 90, cx + 90), (-60, 60), (-5, 75))
    fig = plt.figure(figsize=(16, 10), dpi=110)
    ax = fig.add_subplot(2, 2, 1, projection="3d", proj_type="ortho")
    ax.set_title("Explosion: Deckel +40, Klemmbalken +14 (gruen ESP32, orange RS485 - Hoehe angenommen)")
    szene(ax, [(t_base, "#4a78b5", 1), (t_esp, "#2e9e4f", 1), (t_rs, "#d08b2a", 1), (t_kab, "#222222", 1),
               (t_bar, "#b54a4a", 1), (t_lid, "#9aa9c2", 1)], 30, -60, lim3)
    ax = fig.add_subplot(2, 2, 2, projection="3d", proj_type="ortho")
    ax.set_title("Unterteil von oben, mit Platinen + Kabel")
    szene(ax, [(t_base, "#4a78b5", 1), (t_esp, "#2e9e4f", 1), (t_rs, "#d08b2a", 1), (t_kab, "#222222", 1)],
          90, -90, ((-20, L_IN + 20), (-40, 40), (-5, 30)))
    ax = fig.add_subplot(2, 2, 3, projection="3d", proj_type="ortho")
    ax.set_title("Unterteil leer (USB-Seite vorne links)")
    szene(ax, [(t_base, "#4a78b5", 1)], 40, -125, lim3)
    ax = fig.add_subplot(2, 2, 4, projection="3d", proj_type="ortho")
    ax.set_title("Passprobe: beide Schnapp-Taschen + USB-Wandstueck + Kabelring")
    t_pr = tris(probe, ml=2.0)
    szene(ax, [(t_pr, "#c9a227", 1)], 35, -120, ((-10, 120), (-45, 45), (-5, 40)))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "vorschau.png"))
    print("vorschau.png geschrieben")
  except Exception as e:
    print("Keine Vorschau:", e)
