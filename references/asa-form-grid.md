# ASA Flight Planner Form Grid Reference

All measurements taken at 600dpi and converted to 300dpi pixel coordinates.
The form is the ASA Flight Planner (Flight-Plan-Form-2004.pdf), Page 1 landscape.

## PDF Dimensions

- Page 1 (landscape): 766.56 x 593.28 points (3,194 x 2,473 pixels at 300dpi)
- Page 2 (portrait): 599.52 x 766.56 points, with Rotation=270
- Scale: S = 300/72 = 4.1667 pixels per point

## Coordinate Conversion

```python
S = 300 / 72  # 4.1667

def px(pixel_x):
    """300dpi pixel x -> PDF x coordinate"""
    return pixel_x / S

def py(pixel_y):
    """300dpi pixel y -> PDF y coordinate (reportlab y=0 at bottom)"""
    return P1_H - pixel_y / S
```

## Page 1: Vertical Column Boundaries (x pixels at 300dpi)

All 21 vertical lines measured at 600dpi, divided by 2 for 300dpi:

```
x=30     | Left edge
x=190    | TC | ALT boundary
x=354    | ALT | WIND DIR boundary
x=532    | WIND DIR | WIND VEL boundary
x=708    | WIND VEL | TEMP boundary
x=878    | TEMP | TAS boundary
x=1040   | TAS | WCA boundary
x=1206   | WCA | TRUE HEADING boundary
x=1372   | TRUE HEADING | MAG HEADING boundary (THICK line)
x=1552   | MAG HEADING | DEPARTURE/CHECKPOINTS boundary (THICK line)
x=1864   | CHECKPOINTS | COMPASS HDG boundary
x=2002   | COMPASS HDG | DIST boundary
x=2136   | DIST | GS boundary
x=2264   | GS | ETE boundary
x=2394   | ETE | ETA boundary
x=2522   | ETA | FUEL boundary
x=2656   | FUEL | (next column) boundary
x=2784   | ...
x=2914   | ...
x=3068   | ...
x=3156   | Right edge
```

### Column Centers (300dpi pixels)

| Column        | Left | Right | Center | Constant    |
|---------------|------|-------|--------|-------------|
| TC            | 30   | 190   | 110    | PF_TC       |
| ALT           | 190  | 354   | 272    | PF_ALT      |
| WIND DIR      | 354  | 532   | 443    | PF_DIR      |
| WIND VEL      | 532  | 708   | 620    | PF_VEL      |
| TEMP          | 708  | 878   | 793    | PF_TEMP     |
| TAS           | 878  | 1040  | 959    | PF_TAS      |
| WCA           | 1040 | 1206  | 1123   | PF_WCA      |
| TRUE HEADING  | 1206 | 1372  | 1289   | PF_TH/PF_VAR |
| MAG HEADING   | 1372 | 1552  | 1462   | PF_MH/PF_DEV |

**TRUE HEADING sub-columns:** There is a faint sub-separator at x~1289 within the TRUE HEADING column. The sub-headers are "-E/+W" (left) and "VAR" (right). However, both TH and VAR values should be centered on the full column center (1289) for best appearance.

**MAG HEADING sub-header:** "± DEV". Both MH and DEV values centered at 1462.

### En Route Column Centers

| Column     | Left | Right | Center | Constant    |
|------------|------|-------|--------|-------------|
| Checkpoint | 1552 | 1864  | 1575*  | ER_CP_START |
| Compass Hdg| 1864 | 2002  | 1933   | ER_CH       |
| Distance   | 2002 | 2136  | 2069   | ER_DIST     |
| GS         | 2136 | 2264  | 2200   | ER_GS       |
| ETE        | 2264 | 2394  | 2329   | ER_ETE      |
| ETA        | 2394 | 2522  | 2458   | ER_ETA      |
| Fuel       | 2522 | 2656  | 2589   | ER_FUEL     |

*Checkpoint names are left-aligned at x=1575 (slightly inset from the 1552 boundary).

## Page 1: Horizontal Row Boundaries (y pixels at 300dpi)

Main row separators (top of each data row):

```
ROW_TOPS = [476, 618, 770, 913, 1065, 1211, 1361, 1505, 1655, 1800, 1881]
```

- Rows 0-7: Leg data (8 legs maximum)
- Row 8: Arrival
- Row 9: Totals
- Row 10: Bottom boundary

Each row is divided into a top sub-row (main data: TH, MH, etc.) and a bottom sub-row (VAR, DEV, remaining distance, remaining fuel).

### Row Y Calculation

```python
def row_y(row_idx, sub):
    """Return y pixel for text in a data row.
    sub=0: top sub-row    sub=1: bottom sub-row"""
    top = ROW_TOPS[row_idx]
    bot = ROW_TOPS[row_idx + 1]
    mid = (top + bot) // 2
    if sub == 0:
        return (top + mid) // 2 + 3   # center of top sub-row
    else:
        return (mid + bot) // 2 + 3   # center of bottom sub-row
```

The `+3` is a baseline offset that accounts for the font descender, ensuring visual centering.

## Header Area

Row boundaries: y=120, 185, 255, 320
Column boundaries: x=1540, 1721, 1872, 2067, 2264, 2468, 2668, 2868, 3068, 3159

| Field      | X Center | Y Center | Notes                    |
|------------|----------|----------|--------------------------|
| N-number   | 1796     | 152      | Cell 1721-1872, y 120-185|
| EST GPH    | 2968     | 287      | Cell 2868-3068, y 255-320|

## Terminal Information Area

Horizontal lines: y~1882 (header top), y~1955 (label/data boundary), y~2035 (row 1/2 boundary), y~2132 (bottom)
Vertical columns: x~30, x~360, x~596, x~987, x~1540

| Field       | X Position | Alignment    | Constant      |
|-------------|------------|--------------|---------------|
| Airport     | 55         | Left-aligned | TERM_FIELD_X  |
| Elevation   | 478        | Centered     | TERM_ELEV_X   |
| Runways     | 620        | Left-aligned | TERM_RWY_X    |
| Frequencies | 1010       | Left-aligned | TERM_FREQ_X   |

Row centers: TERM_Y1=1990 (departure), TERM_Y2=2075 (destination)

## Notes Area

- "Notes:" label text runs y~1898-1930
- Notes data starts at: NOTES_X=1575, NOTES_Y_START=1980
- Line spacing: 25 pixels between note lines
- Notes area extends to approximately y=2155 (above "Pilot Report" section)

## Page 2: FAA Flight Plan Field Positions

Page 2 uses a visual coordinate system after applying `rotate(-90) + translate(-P2_H, 0)`.

Field strip centers (visual x at 300dpi pixels):

| Field            | X Pixel | Notes                         |
|------------------|---------|-------------------------------|
| Type (VFR)       | 1688    | Place "X" at y_offset=-250    |
| Aircraft ID      | 1770    |                               |
| Aircraft Type    | 1870    |                               |
| TAS              | 1950    |                               |
| Departure Point  | 2030    |                               |
| Departure Time   | 2110    |                               |
| Altitude         | 2190    |                               |
| Route            | 2350    | Wide field, use smaller font  |
| Destination      | 2510    |                               |
| ETE Hours        | 2590    |                               |
| ETE Minutes      | 2630    |                               |
| Remarks          | 2690    |                               |
| Fuel Hours       | 2755    |                               |
| Fuel Minutes     | 2795    |                               |
| Alternate        | 2850    |                               |
| Pilot Name       | 2920    |                               |
| Number Aboard    | 3000    |                               |
| Color            | 3050    |                               |

Text start Y: 1850 pixels (visual), reading bottom-to-top.

## Page 2: Weather Briefing Positions

Weather briefing text is horizontal (no rotation needed beyond the visual coordinate setup).
Left margin: vx=30 points.

| Section   | Visual Y (points) | Notes                    |
|-----------|--------------------|--------------------------|
| TAF line 1| 60                 | First TAF airport        |
| TAF line 2| 90                 | Second TAF airport       |
| TAF line 3| 120                | Third TAF airport        |
| METAR 1   | 248                |                          |
| METAR 2   | 278                |                          |
| Winds     | 410                |                          |
| PIREPS    | 510                |                          |
