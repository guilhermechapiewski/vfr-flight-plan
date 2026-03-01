# VFR Flight Plan Generator

A Claude skill that generates filled VFR flight plans on the ASA Flight Planner form. Given a route, aircraft details, and weather data, it computes wind correction angles, headings, groundspeed, ETE, and fuel — then places everything into the correct cells of the pre-printed ASA form as a PDF.

![Sample flight plan output](assets/sample-output.png)

## What It Does

You describe a flight (departure, destination, aircraft, checkpoints) and this skill:

1. Fetches current winds aloft, METARs, and TAFs from aviationweather.gov
2. Computes the full wind triangle for each leg (WCA, TH, MH, CH, GS)
3. Calculates ETE and fuel burn for every leg
4. Generates a filled PDF on the ASA Flight Planner form — both the navigation log (page 1) and the FAA flight plan form (page 2)

It also handles airspace considerations (Class B/C avoidance for student pilots), checkpoint spacing (~15 NM intervals), and VFR cruising altitude selection.

## Installation

### As a Claude Skill

A pre-built `.skill` file is included in the [`release/`](release/) directory:

1. Download [`release/vfr-flight-plan.skill`](release/vfr-flight-plan.skill)
2. Open Claude Desktop
3. Drag the `.skill` file into a conversation, or install it via the skills manager

### From Source

If you want to modify the skill and rebuild it:

```bash
git clone https://github.com/guilhermechapiewski/vfr-flight-plan.git
cd vfr-flight-plan
# edit SKILL.md, scripts, etc.
make release
```

This creates `release/vfr-flight-plan.skill`, which you can then drag into Claude Desktop.

## Usage

In a Claude conversation with the skill installed, say something like:

> Create a VFR flight plan from KRHV to KSTS. Aircraft is N2316T, a Cessna 172, TAS 108 kts, burns 10 GPH. I'm a student pilot. Pick checkpoints for me.

The skill will ask for any missing details, fetch weather, compute everything, and produce a filled PDF.

### What You'll Need to Provide

- **Aircraft**: N-number, type, TAS, fuel burn (GPH), fuel on board, color
- **Route**: Departure and destination airports (ICAO codes). You can specify checkpoints or let the skill pick them at ~15 NM intervals using charted VFR waypoints.
- **Pilot info**: Certificate level matters — student pilots cannot enter Class B airspace, which affects route selection.

### Key Features

- **Automatic checkpoint spacing**: Places checkpoints every ~15 NM using FAA-charted airports and VFR reporting points (VP codes)
- **Airspace awareness**: Routes around Class B and C airspace for student pilots
- **Live weather**: Pulls current winds aloft, METARs, and TAFs from aviationweather.gov
- **Complete wind triangle**: Computes WCA, TH, MH, CH, GS for every leg
- **Two-page output**: Navigation log (page 1) and FAA flight plan form (page 2)

## Repository Structure

```
vfr-flight-plan/
├── README.md                           # This file
├── LICENSE                             # MIT License
├── Makefile                            # Run "make release" to build .skill file
├── SKILL.md                            # Claude skill definition (the brain)
├── assets/
│   └── Flight-Plan-Form-2004.pdf       # Blank ASA Flight Planner form
├── scripts/
│   └── build_overlay_template.py       # PDF overlay generation template
├── references/
│   └── asa-form-grid.md                # Precise grid coordinates for the ASA form
├── evals/
│   └── evals.json                      # Test cases for skill evaluation
└── release/
    └── vfr-flight-plan.skill           # Pre-built skill file (ready to install)
```

### File Descriptions

- **`SKILL.md`** — The skill definition. Contains all the instructions Claude follows: how to gather inputs, compute flight planning math, handle airspace, and generate the PDF. This is the main file you'd edit to change the skill's behavior.

- **`scripts/build_overlay_template.py`** — A complete Python template for generating the PDF overlay. Uses reportlab to create a transparent PDF with text at precise coordinates, then merges it onto the blank ASA form with pypdf. All grid positions were measured at 600dpi and calibrated to match the form cells exactly.

- **`references/asa-form-grid.md`** — Documents every column boundary, row boundary, and cell center of the ASA form in 300dpi pixels. Essential reference if you need to adjust text positioning.

- **`assets/Flight-Plan-Form-2004.pdf`** — The blank ASA Flight Planner form used as the base layer.

- **`evals/evals.json`** — Test prompts and expected outputs for validating the skill.

## About the ASA Form

The current version generates output on the ASA Flight Planner PDF form (Flight-Plan-Form-2004.pdf). This is included for convenience during development.

**A future version will export to a Google Spreadsheet instead**, which will be more flexible and easier to modify. If you prefer to use the ASA form output, please use your own copy of the form — you can purchase one from [ASA (Aviation Supplies & Academics)](https://www.asa2fly.com/).

## How It Works (Technical)

The PDF generation uses an overlay technique:

1. **reportlab** creates a transparent PDF with text placed at exact pixel coordinates
2. **pypdf** merges this overlay onto the blank ASA form
3. Coordinates are measured in 300dpi pixels and converted to PDF points via `scale = 300/72`

The coordinate system is carefully calibrated — see `references/asa-form-grid.md` for the full grid mapping. The font is Caladea Bold, a free metric-compatible alternative to Cambria.

## Dependencies

The skill runs inside Claude's environment, which has these pre-installed. If running standalone:

```bash
pip install reportlab pypdf pypdfium2
```

Font requirement: Caladea Bold (`fonts-crosextra-caladea` on Debian/Ubuntu).

## Contributing

Contributions welcome! Some ideas:

- Add support for more form types (Jeppesen, ForeFlight)
- Google Spreadsheet export
- IFR flight plan support
- More airspace-aware routing for different regions
- Integration with additional weather data sources

## Disclaimer

**This tool is for educational and study purposes only.** I built it as a learning project while studying for my private pilot certificate and am sharing it as open source for others who may find it useful. It is provided as-is, with no guarantees that the calculations are accurate.

**Do not rely on this tool for actual flight planning without independently verifying every calculation.** All headings, wind corrections, groundspeed, ETE, and fuel figures must be double-checked by the pilot using approved methods before any flight. The pilot in command is solely responsible for the accuracy and completeness of their flight plan.

This is not a substitute for proper flight planning training, a certified flight instructor's guidance, or FAA-approved tools. Use at your own risk.

## License

MIT — see [LICENSE](LICENSE).
