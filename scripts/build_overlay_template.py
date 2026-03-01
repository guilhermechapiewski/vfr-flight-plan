"""Build overlay PDF for VFR Flight Plan on ASA Flight Planner form.
   Template script — customize the FLIGHT DATA section for each flight plan.
   Caladea Bold font, precisely calibrated positions for the ASA form.

   USAGE: Copy this template, update the flight data sections marked with
   >>>CUSTOMIZE<<< comments, then run: python build_overlay.py"""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import black
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter
import io, json

# Register fonts
pdfmetrics.registerFont(TTFont('Caladea-Bold',
    '/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf'))
pdfmetrics.registerFont(TTFont('Caladea-BoldItalic',
    '/usr/share/fonts/truetype/crosextra/Caladea-BoldItalic.ttf'))
pdfmetrics.registerFont(TTFont('Caladea',
    '/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf'))

# PDF dimensions (points)
P1_W, P1_H = 766.56, 593.28
P2_W, P2_H = 599.52, 766.56

# 300dpi measurement scale
S = 300 / 72  # 4.1667 pixels per point

def px(pixel_x):
    """300dpi pixel x → PDF x coordinate"""
    return pixel_x / S

def py(pixel_y):
    """300dpi pixel y → PDF y coordinate (reportlab y=0 at bottom)"""
    return P1_H - pixel_y / S


# ============================================================
# PAGE 1 GRID POSITIONS (all in 300dpi pixels)
# ============================================================

# Preflight column centers (measured at 600dpi, converted to 300dpi)
# Column boundaries: 30, 190, 354, 532, 708, 878, 1040
PF_TC   = 110   # center of 30-190
PF_ALT  = 272   # center of 190-354
PF_DIR  = 443   # center of 354-532
PF_VEL  = 620   # center of 532-708
PF_TEMP = 793   # center of 708-878
PF_TAS  = 959   # center of 878-1040

# WCA/TH/MH - CORRECTED column structure (from enhanced header image):
# WCA:          1040-1206 (center 1123)
# TRUE HEADING: 1206-1372 — sub-headers "-E/+W" (left) and "VAR" (right)
#   Sub-separator at ~1289 splits TH into left/right halves
#   TH value under "-E/+W": center of 1206-1289 ≈ 1248
#   VAR value under "VAR": center of 1289-1372 ≈ 1330
# MAG HEADING:  1372-1552 (center 1462) — sub-header "± DEV"
PF_WCA  = 1123  # center of 1040-1206
PF_TH   = 1289  # center of full TRUE HEADING column (1206-1372)
PF_VAR  = 1289  # center of full TRUE HEADING column (1206-1372)
PF_MH   = 1462  # center of MAG HEADING (1372-1552)
PF_DEV  = 1462  # center of MAG HEADING (under ± DEV)

# En Route columns (measured at 600dpi)
# Boundaries: 1552, 1864, 2002, 2136, 2264, 2394, 2522, 2656, 2784, 2914, 3068
ER_CP_START = 1575   # left-align checkpoint name (after 1552 boundary)
ER_CH   = 1933       # center of 1864-2002
ER_DIST = 2069       # center of 2002-2136
ER_GS   = 2200       # center of 2136-2264
ER_ETE  = 2329       # center of 2264-2394
ER_ETA  = 2458       # center of 2394-2522
ER_FUEL = 2589       # center of 2522-2656

# Row boundaries (y pixels at 300dpi, measured at 600dpi)
# Main row separators: 476, 618, 770, 913, 1065, 1211, 1361, 1505, 1655
# Sub-row dividers are at approximately the midpoint of each row
ROW_TOPS = [476, 618, 770, 913, 1065, 1211, 1361, 1505, 1655, 1800, 1881]

def row_y(row_idx, sub):
    """Return y pixel for text placement in a data row.
    sub=0: top sub-row (main data)
    sub=1: bottom sub-row (VAR/DEV)
    Text is vertically centered in each sub-row, with baseline offset."""
    top = ROW_TOPS[row_idx]
    bot = ROW_TOPS[row_idx + 1]
    mid = (top + bot) // 2  # sub-row divider (approx midpoint)
    # Center text in each sub-row with small baseline offset (+3px)
    if sub == 0:
        return (top + mid) // 2 + 3   # center of top sub-row
    else:
        return (mid + bot) // 2 + 3   # center of bottom sub-row

# Header cells (measured at 300dpi)
# Row boundaries: y=120, 185, 255, 320
# Col boundaries: x=1540, 1721, 1872, 2067, 2264, 2468, 2668, 2868, 3068, 3159
# N-number cell: x=1721-1872, y=120-185
HDR_N_X = (1721 + 1872) // 2   # 1796
HDR_N_Y = (120 + 185) // 2     # 152
# EST GPH value: cell at x=2868-3068, y=255-320 (Row 3, after EST GPH label)
HDR_GPH_X = (2868 + 3068) // 2  # 2968
HDR_GPH_Y = (255 + 320) // 2    # 287

# Terminal info area
# Measured horizontal lines: y≈1882 (header top), y≈1955 (label/data boundary),
#   y≈2035 (row 1/2 boundary), y≈2132 (row 2/3 boundary)
# Measured vertical columns: x≈30 (left), x≈360, x≈596, x≈987, x≈1540 (right/notes)
TERM_Y1 = 1990    # Center of data row 1 (1955-2035)
TERM_Y2 = 2075    # Center of data row 2 (2035-2132)
# Column positions matching actual grid lines
TERM_FIELD_X = 55       # Left-aligned in 30-360 (Field)
TERM_ELEV_X  = 478      # Centered in 360-596 (Elevation)
TERM_RWY_X   = 620      # Left-aligned in 596-987 (Runways)
TERM_FREQ_X  = 1010     # Left-aligned in 987-1540 (Radio Frequencies)

# Notes area: "Notes:" label text runs y≈1898-1930, box top at y≈1874
# Notes data starts well BELOW the label text, above "Pilot Report" at y≈2155
NOTES_X = 1575
NOTES_Y_START = 1980


# ============================================================
# FONT SETTINGS
# ============================================================
FONT_MAIN = 'Caladea-Bold'        # Main data font
FONT_SMALL = 'Caladea-Bold'       # Smaller items
FONT_XSMALL = 'Caladea'           # Extra small
SIZE_MAIN = 9                      # Slightly larger than before
SIZE_SMALL = 7.5
SIZE_XSMALL = 6.5
SIZE_HEADER = 9.5


# ============================================================
# >>>CUSTOMIZE<<< FLIGHT DATA
# ============================================================
# Replace this with the computed leg data for your flight plan.
# Each leg needs: tc, alt, wd, wv, temp, tas, wca, th, mh, var, dev,
#                 cp, ch, leg, rem, gs, ete, fu, fr
# See SKILL.md "Leg Data Structure" for field descriptions.
legs = [
    # Example leg (replace with actual data):
    # {"tc": 145, "alt": "Climb", "wd": 250, "wv": 9, "temp": "STD",
    #  "tas": 74, "wca": "+7", "th": 152, "mh": 139, "var": -13, "dev": 0,
    #  "cp": "KRHV", "ch": 139, "leg": 13.2, "rem": 79.6, "gs": 76,
    #  "ete": "10:25", "fu": 1.7, "fr": 51.3},
]

# >>>CUSTOMIZE<<< Aircraft info
N_NUMBER = "N2316T"
EST_GPH = "10"

# >>>CUSTOMIZE<<< Destination airport (for arrival row)
DESTINATION = "KKIC"

# >>>CUSTOMIZE<<< Terminal information: (airport, elevation, runways, frequencies)
TERM_DATA = [
    ("KRHV", "135'", "31R/13L  3,100x75", "ATIS 125.2 / TWR 119.8 / GND 121.65"),
    ("KKIC", "374'", "11/29  3,490x60", "CTAF 122.9 / Oakland Ctr 128.7"),
]

# >>>CUSTOMIZE<<< Notes
NOTES = [
    "Descent @ 500-600 ft/min, 70-80 KIAS",
    "KKIC TPA: 1,374 MSL / Rwy 29: Right traffic",
    "KRHV TPA: 1,135 MSL / Rwy 31R: Right traffic",
    "Night XC: airport beacons & city lights",
    "Winds: SFO 6hr FD fcst w/ geographic interp.",
]

# >>>CUSTOMIZE<<< Page 2 - FAA Flight Plan fields
FAA_FIELDS = {
    "aircraft_id": "N2316T",
    "aircraft_type": "C172/G",
    "tas": "108",
    "departure": "KRHV",
    "dep_time": "0300Z",
    "altitude": "5,500",
    "route": "KRHV  E16  GILROY  SAN JUAN B  KSNS  SOLEDAD  GREENFIELD  KKIC",
    "destination": "KKIC  King City, CA",
    "ete_hours": "0",
    "ete_min": "51",
    "remarks": "Night XC",
    "fuel_hours": "5",
    "fuel_min": "18",
    "alternate": "KSNS",
    "no_aboard": "2",
    "color": "White/Blue",
}

# >>>CUSTOMIZE<<< Page 2 - Weather briefing airport labels
WEATHER_TAF = ["KRHV", "KKIC", "KSNS"]
WEATHER_METAR = ["KRHV", "KKIC"]
WEATHER_WINDS = ["KRHV"]
WEATHER_PIREPS = ["KKIC"]


# ============================================================
# PAGE 1 BUILDER
# ============================================================
def build_page1(c):
    c.setFillColor(black)

    # --- HEADER: N-number ---
    c.setFont(FONT_MAIN, SIZE_HEADER)
    c.drawCentredString(px(HDR_N_X), py(HDR_N_Y), N_NUMBER)

    # --- HEADER: EST GPH ---
    c.setFont(FONT_MAIN, SIZE_HEADER)
    c.drawCentredString(px(HDR_GPH_X), py(HDR_GPH_Y), EST_GPH)

    # --- PREFLIGHT LEFT GRID ---
    for i, L in enumerate(legs):
        yt = row_y(i, 0)  # top sub-row
        yb = row_y(i, 1)  # bottom sub-row

        c.setFont(FONT_MAIN, SIZE_MAIN)
        c.drawCentredString(px(PF_TC),  py(yt), str(L['tc']))

        # Altitude (might be text)
        alt = str(L['alt'])
        if len(alt) > 4:
            c.setFont(FONT_SMALL, SIZE_SMALL)
        c.drawCentredString(px(PF_ALT), py(yt), alt)
        c.setFont(FONT_MAIN, SIZE_MAIN)

        c.drawCentredString(px(PF_DIR),  py(yt), str(L['wd']))
        c.drawCentredString(px(PF_VEL),  py(yt), str(L['wv']))
        c.drawCentredString(px(PF_TEMP), py(yt), str(L['temp']))
        c.drawCentredString(px(PF_TAS),  py(yt), str(L['tas']))
        c.drawCentredString(px(PF_WCA),  py(yt), str(L['wca']))
        # TH in TRUE HEADING column (left half, under -E/+W)
        c.drawCentredString(px(PF_TH),   py(yt), str(L['th']))
        # MH in MAG HEADING column (separate column to the right)
        c.drawCentredString(px(PF_MH),   py(yt), str(L['mh']))

        # Bottom sub-row: VAR under "VAR" in TRUE HEADING, DEV under "± DEV" in MAG HEADING
        c.setFont(FONT_SMALL, SIZE_SMALL)
        c.drawCentredString(px(PF_VAR), py(yb), str(L['var']))
        c.drawCentredString(px(PF_DEV), py(yb), str(L['dev']))

    # --- EN ROUTE CHECKPOINTS ---
    for i, L in enumerate(legs):
        yt = row_y(i, 0)
        yb = row_y(i, 1)

        # Checkpoint name
        cp = L['cp']
        if len(cp) > 10:
            c.setFont(FONT_XSMALL, SIZE_XSMALL)
        elif len(cp) > 6:
            c.setFont(FONT_SMALL, SIZE_SMALL)
        else:
            c.setFont(FONT_MAIN, SIZE_MAIN)
        c.drawString(px(ER_CP_START), py(yt), cp)

        # Compass heading
        c.setFont(FONT_MAIN, SIZE_MAIN)
        c.drawCentredString(px(ER_CH), py(yt), str(L['ch']))

        # Dist: leg (top) / rem (bottom)
        c.setFont(FONT_SMALL, SIZE_SMALL)
        c.drawCentredString(px(ER_DIST), py(yt), str(L['leg']))
        c.drawCentredString(px(ER_DIST), py(yb), str(L['rem']))

        # GS
        c.setFont(FONT_MAIN, SIZE_MAIN)
        c.drawCentredString(px(ER_GS), py(yt), str(L['gs']))

        # ETE
        c.setFont(FONT_SMALL, SIZE_SMALL)
        c.drawCentredString(px(ER_ETE), py(yt), L['ete'])

        # Fuel: used (top) / remaining (bottom)
        c.drawCentredString(px(ER_FUEL), py(yt), str(L['fu']))
        c.drawCentredString(px(ER_FUEL), py(yb), str(L['fr']))

    # --- ARRIVAL ROW ---
    arr_idx = len(legs)
    if arr_idx < len(ROW_TOPS) - 1:
        yt = row_y(arr_idx, 0)
        c.setFont(FONT_MAIN, SIZE_MAIN)
        c.drawString(px(ER_CP_START), py(yt), DESTINATION)

    # --- TOTALS ---
    # Totals row is at the bottom of the en route section
    # ARRIVAL label is at row 9 (y=1800-1882), TOTALS is to the right of ARRIVAL
    total_y = (ROW_TOPS[-2] + ROW_TOPS[-1]) // 2  # center of last row

    total_dist = sum(L['leg'] for L in legs)
    total_fuel = sum(L['fu'] for L in legs)
    total_secs = sum(int(L['ete'].split(':')[0]) * 60 + int(L['ete'].split(':')[1]) for L in legs)
    t_min, t_sec = divmod(total_secs, 60)

    c.setFont(FONT_SMALL, SIZE_SMALL)
    c.drawCentredString(px(ER_DIST), py(total_y), f"{total_dist:.1f}")
    c.drawCentredString(px(ER_ETE), py(total_y), f"{t_min}:{t_sec:02d}")
    c.drawCentredString(px(ER_FUEL), py(total_y), f"{total_fuel:.1f}")

    # --- TERMINAL INFORMATION ---
    for j, (fld, elev, rwy, freq) in enumerate(TERM_DATA):
        ty = TERM_Y1 if j == 0 else TERM_Y2
        c.setFont(FONT_MAIN, SIZE_MAIN)
        c.drawString(px(TERM_FIELD_X), py(ty), fld)
        c.drawCentredString(px(TERM_ELEV_X), py(ty), elev)
        c.setFont(FONT_SMALL, SIZE_SMALL)
        c.drawString(px(TERM_RWY_X), py(ty), rwy)
        c.setFont(FONT_XSMALL, SIZE_XSMALL)
        c.drawString(px(TERM_FREQ_X), py(ty), freq)

    # --- NOTES ---
    c.setFont(FONT_SMALL, SIZE_SMALL)
    for k, note in enumerate(NOTES):
        c.drawString(px(NOTES_X), py(NOTES_Y_START + k * 25), note)


# ============================================================
# PAGE 2 BUILDER
# ============================================================
def build_page2(c):
    """Page 2: Weather Briefing (left, horizontal text) + FAA Flight Plan (right, vertical text)

    The PDF page has Rotation=270 (90° CCW display).
    Weather Briefing text reads horizontally.
    FAA Flight Plan text reads bottom-to-top (matching field labels).

    We work entirely in a visual coordinate system by applying rotate(-90)+translate.
    For horizontal text (weather): drawString directly.
    For vertical text (FAA form): apply additional rotate(90) at each text position.
    """
    c.setFillColor(black)

    # Set up visual coordinate system
    c.saveState()
    c.rotate(-90)
    c.translate(-P2_H, 0)

    # Visual coordinates: vx goes right (0 to P2_H=766.56), vy goes down
    def vx(x): return x
    def vy(y): return P2_W - y

    # ---- WEATHER BRIEFING (horizontal text, left side) ----
    c.setFont(FONT_MAIN, 8)

    # TAF section airports
    taf_y_positions = [60, 90, 120, 150]
    for i, apt in enumerate(WEATHER_TAF[:4]):
        c.drawString(vx(30), vy(taf_y_positions[i]), apt)

    # METAR section
    metar_y_positions = [248, 278, 308]
    for i, apt in enumerate(WEATHER_METAR[:3]):
        c.drawString(vx(30), vy(metar_y_positions[i]), apt)

    # Winds aloft
    winds_y_positions = [410, 440]
    for i, apt in enumerate(WEATHER_WINDS[:2]):
        c.drawString(vx(30), vy(winds_y_positions[i]), apt)

    # PIREPS/NOTAMS
    pireps_y_positions = [510, 540]
    for i, apt in enumerate(WEATHER_PIREPS[:2]):
        c.drawString(vx(30), vy(pireps_y_positions[i]), apt)

    # ---- FAA FLIGHT PLAN FORM (vertical text, right side) ----
    # Text needs to read bottom-to-top, matching field label orientation.
    # We apply rotate(90) at each text position so text goes upward.

    # Field strip centers (visual x at 300dpi pixels):
    # Convert to visual points: divide by S (4.1667)
    FIELDS = {
        'type_vfr':      1688,
        'aircraft_id':   1770,
        'aircraft_type': 1870,
        'tas':           1950,
        'departure':     2030,
        'dep_time':      2110,
        'altitude':      2190,
        'route':         2350,
        'destination':   2510,
        'ete_hours':     2590,
        'ete_min':       2630,
        'remarks':       2690,
        'fuel_hours':    2755,
        'fuel_min':      2795,
        'alternate':     2850,
        'pilot_name':    2920,
        'no_aboard':     3000,
        'color':         3050,
    }

    # Data text starts at visual y ≈ 1900 pixels (from top) and goes upward
    # In visual points: y_start = 1900/S ≈ 456 points from top
    TEXT_Y_START = 1850   # visual y pixel where text starts (near bottom of field)

    def faa_field(field_name, text, y_offset=0, font_size=8, font=None):
        """Place text reading bottom-to-top in FAA form field.
        field_name: key in FIELDS dict
        text: the string to write
        y_offset: shift text start UP from default (negative=down)
        """
        field_vx = FIELDS[field_name] / S  # visual x in points
        text_vy = (TEXT_Y_START + y_offset) / S  # visual y in points (from top)

        c.saveState()
        # Move to the text position in visual coords
        c.translate(vx(field_vx), vy(text_vy))
        # Rotate 90° CCW so text reads bottom-to-top
        c.rotate(90)
        # After rotation: drawString x-axis goes UP, y-axis goes LEFT
        # Small negative y offset to center text in the field strip
        c.setFont(font or FONT_MAIN, font_size)
        c.drawString(0, 3, text)
        c.restoreState()

    # Field 1: TYPE = VFR (place X in checkbox)
    faa_field('type_vfr', "X", y_offset=-250, font_size=10)

    # Fields 2-16: Use FAA_FIELDS dict
    faa_field('aircraft_id', FAA_FIELDS['aircraft_id'], font_size=9)
    faa_field('aircraft_type', FAA_FIELDS['aircraft_type'], font_size=9)
    faa_field('tas', FAA_FIELDS['tas'], font_size=9)
    faa_field('departure', FAA_FIELDS['departure'], font_size=9)
    faa_field('dep_time', FAA_FIELDS['dep_time'], font_size=9)
    faa_field('altitude', FAA_FIELDS['altitude'], font_size=9)
    # Route field is wide — use smaller font for long routes
    route_size = 5.5 if len(FAA_FIELDS['route']) > 40 else 7
    faa_field('route', FAA_FIELDS['route'], font_size=route_size, font=FONT_SMALL)
    faa_field('destination', FAA_FIELDS['destination'], font_size=7)
    faa_field('ete_hours', FAA_FIELDS['ete_hours'], font_size=9)
    faa_field('ete_min', FAA_FIELDS['ete_min'], font_size=9)
    faa_field('remarks', FAA_FIELDS['remarks'], font_size=8)
    faa_field('fuel_hours', FAA_FIELDS['fuel_hours'], font_size=9)
    faa_field('fuel_min', FAA_FIELDS['fuel_min'], font_size=9)
    faa_field('alternate', FAA_FIELDS['alternate'], font_size=9)
    faa_field('no_aboard', FAA_FIELDS['no_aboard'], font_size=9)
    faa_field('color', FAA_FIELDS['color'], font_size=7)

    c.restoreState()  # Restore from the initial visual coordinate rotation


# ============================================================
# MAIN
# ============================================================
def main():
    packet = io.BytesIO()
    c = canvas.Canvas(packet)

    # Page 1 (landscape)
    c.setPageSize((P1_W, P1_H))
    build_page1(c)
    c.showPage()

    # Page 2 (portrait with rotation=270)
    c.setPageSize((P2_W, P2_H))
    build_page2(c)
    c.showPage()

    c.save()
    packet.seek(0)

    overlay = PdfReader(packet)
    # >>>CUSTOMIZE<<< Path to the blank ASA Flight Planner form
    original = PdfReader("Flight-Plan-Form-2004.pdf")
    writer = PdfWriter()

    for i in range(len(original.pages)):
        page = original.pages[i]
        if i < len(overlay.pages):
            page.merge_page(overlay.pages[i])
        writer.add_page(page)

    # >>>CUSTOMIZE<<< Output path
    out = "Flight-Plan.pdf"
    with open(out, "wb") as f:
        writer.write(f)
    print(f"Saved: {out}")

    # Render verification images
    import os, pypdfium2 as pdfium
    verify_dir = os.path.join(os.path.dirname(out), "verify")
    os.makedirs(verify_dir, exist_ok=True)

    pdf = pdfium.PdfDocument(out)
    for i in range(len(pdf)):
        img = pdf[i].render(scale=300/72).to_pil()
        path = os.path.join(verify_dir, f"page{i+1}.png")
        img.save(path)
        print(f"Verify: {path} ({img.size})")

    # Key area crops for quick visual verification
    img1 = pdfium.PdfDocument(out)[0].render(scale=300/72).to_pil()
    img1.crop((0, 400, 1450, 1750)).save(os.path.join(verify_dir, "preflight.png"))
    img1.crop((1350, 400, 3194, 1750)).save(os.path.join(verify_dir, "enroute.png"))
    img1.crop((1300, 60, 3194, 350)).save(os.path.join(verify_dir, "header.png"))
    img1.crop((0, 1830, 3194, 2400)).save(os.path.join(verify_dir, "terminal.png"))

    img2 = pdfium.PdfDocument(out)[1].render(scale=300/72).to_pil()
    img2.crop((1400, 0, 3194, 2499)).save(os.path.join(verify_dir, "p2_faa.png"))
    img2.crop((0, 0, 1400, 1200)).save(os.path.join(verify_dir, "p2_weather.png"))

main()
