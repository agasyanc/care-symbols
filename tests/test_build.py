import pytest
import os
from fontTools.ttLib import TTFont

BUILD_DIR = "build"
STATIC_DIR = os.path.join(BUILD_DIR, "static")
VF_DIR = os.path.join(BUILD_DIR, "variable")
SVG_DIR = os.path.join(BUILD_DIR, "svg")

@pytest.mark.parametrize("style,weight", [
    ("Thin", 100),
    ("Regular", 400),
    ("Bold", 700),
    ("Heavy", 900),
])
def test_static_ttf_metadata(style, weight):
    path = os.path.join(STATIC_DIR, f"CareSymbols-{style}.ttf")
    assert os.path.exists(path), f"Static TTF for {style} not found at {path}"
    
    font = TTFont(path)
    assert font["OS/2"].usWeightClass == weight, f"Incorrect usWeightClass for {style}: expected {weight}, got {font['OS/2'].usWeightClass}"
    assert font["name"].getDebugName(1) == "CareSymbols", f"Incorrect family name for {style}"
    
    # Check for style name in either ID 17 (Preferred Subfamily) or ID 2 (Subfamily)
    style_name = font["name"].getDebugName(17) or font["name"].getDebugName(2)
    assert style_name == style, f"Incorrect style name for {style}: got {style_name}"

def test_variable_font_exists():
    path = os.path.join(VF_DIR, "CareSymbols-VF.ttf")
    assert os.path.exists(path), f"Variable Font not found at {path}"
    
    font = TTFont(path)
    assert "fvar" in font, "Variable font missing fvar table"
    
    # Check axes
    axes = font["fvar"].axes
    assert len(axes) == 1
    axis = axes[0]
    assert axis.axisTag == "wght"
    assert axis.minValue == 100
    assert axis.defaultValue == 400
    assert axis.maxValue == 900

def test_svg_export_structure():
    assert os.path.exists(SVG_DIR), "SVG export directory not found"
    files = os.listdir(SVG_DIR)
    assert len(files) > 0, "No SVGs found in build/svg"
    
    # Check for specific files and naming convention
    # Pick a sample glyph name if possible, or just check for common pattern
    weights = ["Thin", "Regular", "Bold", "Heavy"]
    for weight in weights:
        sample_file = f"a-{weight}.svg"
        assert os.path.exists(os.path.join(SVG_DIR, sample_file)), f"Sample SVG {sample_file} not found"

def test_svg_content_validity():
    # Basic check that SVGs are valid XML/SVG
    sample_path = os.path.join(SVG_DIR, "a-Regular.svg")
    if os.path.exists(sample_path):
        with open(sample_path, "r") as f:
            content = f.read()
            assert '<svg' in content
            assert 'xmlns="http://www.w3.org/2000/svg"' in content
            assert 'viewBox=' in content
            assert '<path' in content

def test_intermediate_files_cleanup():
    # Verify that masters and instance UFOs were created (part of the process)
    assert os.path.exists(os.path.join(BUILD_DIR, "masters")), "Masters directory missing"
    assert os.path.exists(os.path.join(BUILD_DIR, "instance_ufos")), "Instance UFOs missing"
    assert os.path.exists(os.path.join(BUILD_DIR, "CareSymbols.designspace")), "Main DesignSpace missing"
    assert os.path.exists(os.path.join(BUILD_DIR, "CareSymbols-VF.designspace")), "VF DesignSpace missing"
