# CareSymbols Font

Variable Cloth Care Symbols Font

![CareSymbols Font Presentation](presentation.png)

![CareSymbols Font Animation](presentation.gif)

The source files are located in the `src/` directory. Source file is `care-symbols.glyphs` — it is a Glyphs file with 2 weights: Regular and Heavy. Other weights are extrapolated from these two.

## Project Structure

```text
├── build/                      # Build artifacts (generated)
│   ├── static/                 # Static TTF files for each weight
│   ├── variable/               # Variable Font (VF) files
│   ├── svg/                    # Consolidated SVG icons with postfixes
│   ├── instance_ufos/          # Intermediate interpolated UFOs
│   ├── masters/                # Source UFO masters extracted from .glyphs
│   └── CareSymbols.designspace # Patched DesignSpace document
├── src/                        # Source files
│   └── care-symbols.glyphs     # Original Glyphs source file
├── tests/                      # Test suite
│   └── test_build.py           # Comprehensive build verification tests
├── build.py                    # Main build orchestration script
├── requirements.txt            # Python dependencies
└── VERSION                     # Project version
```

## Build Output Details

- **Static Fonts**: Located in `build/static/`, these are standard TTF files for Thin, Regular, Bold, and Heavy weights.
- **Variable Font**: Located in `build/variable/`, a single TTF that supports a Weight axis from 100 to 900.
- **SVG Icons**: Located in `build/svg/`, every glyph from all 4 weights is exported as a separate SVG file with a weight postfix (e.g., `a-Thin.svg`).

## Installation

1. Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Building

To build the static instances and variable font:

```bash
python build.py
```

The output files will be placed in the `build/` directory.

## Testing

To run the test suite:

```bash
pytest
```
