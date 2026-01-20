import glyphsLib
import os
import shutil
from fontTools.designspaceLib import DesignSpaceDocument

def export_svgs(ufo, output_dir, postfix=""):
    from fontTools.pens.svgPathPen import SVGPathPen
    import os

    os.makedirs(output_dir, exist_ok=True)
    
    # We want to flip the coordinates as UFO is Y-up and SVG is Y-down
    # We also want to normalize to the font's units (usually 1000 upm)
    upm = ufo.info.unitsPerEm or 1000
    # Transform to flip Y and move into positive space
    # SVG ViewBox will handle the rest
    # Typical font: descender is ~ -200, ascender ~ 800
    # But for a simple icons font, it might be 0 to 1000
    
    for glyph in ufo:
        # Check for contours or components
        if len(glyph) == 0 and len(glyph.components) == 0:
            continue
            
        filename = f"{glyph.name}-{postfix}.svg" if postfix else f"{glyph.name}.svg"
        svg_path = os.path.join(output_dir, filename)
        
        # Calculate bounds
        bounds = glyph.bounds # (xMin, yMin, xMax, yMax) in defcon
        if not bounds:
            continue
            
        xMin, yMin, xMax, yMax = bounds
        width = xMax - xMin
        height = yMax - yMin
        
        # Pen to draw into SVG string
        # We use a transform to flip Y around the midpoint or just use the bounds
        pen = SVGPathPen(ufo)
        glyph.draw(pen)
        path_data = pen.getCommands()
        
        # Create a simple SVG wrapper
        # We need to flip it because SVG is Y-down.
        # Simplest way: transform="scale(1, -1)" and adjust translate or viewBox
        # Or just use the bounds to create a viewBox that covers the glyph
        
        # Let's use a standard 1000x1000 viewBox for consistency if possible,
        # or fit to bounds. Fitting to bounds is better for icons.
        
        svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{xMin} {yMin} {width} {height}">
  <g transform="scale(1, -1) translate(0, -{yMax + yMin})">
    <path d="{path_data}" />
  </g>
</svg>"""
        
        # Actually, simpler flip:
        # If we want origin at bottom left in font, but top left in SVG:
        # SVG y = max_y - (font y - min_y) = max_y + min_y - font y
        
        # Let's use a more robust way:
        # Flip across the middle of the glyph
        
        svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{xMin} {-yMax} {width} {height}">
  <path d="{path_data}" transform="scale(1, -1)" />
</svg>"""

        with open(svg_path, "w") as f:
            f.write(svg_content)

def main():
    glyphs_filepath = "src/care-symbols.glyphs"
    output_dir = "build"
    
    # Clean build directory to avoid stale files
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)

    print(f"Building master UFOs from {glyphs_filepath}...")
    masters_dir = os.path.join(output_dir, "masters")
    os.makedirs(masters_dir, exist_ok=True)
    
    # build masters
    build_output = glyphsLib.build_masters(glyphs_filepath, master_dir=masters_dir)
    designspace_path = build_output.designspace_path
    
    print(f"Generated DesignSpace: {designspace_path}")
    
    # Post-process DesignSpace
    ds = DesignSpaceDocument.fromfile(designspace_path)
    
    # 1. Fix Axis Range, Name and Default
    for axis in ds.axes:
        if axis.tag == "wght":
            axis.name = "Weight"
            axis.minimum = 100
            axis.default = 400.0
            axis.maximum = 900
            
    # Force DesignSpace format to 4.1 for ufoProcessor
    ds.format = "4.1"

    # 2. Fix Source Names (Force absolute paths for EVERYTHING)
    for source in ds.sources:
        source.familyName = "CareSymbols"
        if source.styleName and "Regular" in source.styleName: source.styleName = "Regular"
        if source.styleName and "Bold" in source.styleName: source.styleName = "Bold"
        source.name = f"CareSymbols {source.styleName}"
        # Force absolute path for sources
        source.path = os.path.abspath(os.path.join(masters_dir, source.filename))
        
        # Synchronize location keys with axis name
        new_loc = {}
        for axis_name, value in source.location.items():
            new_loc["Weight"] = float(value)
        source.location = new_loc
            
    # 3. Fix Instance Names and Filenames (Absolute paths)
    instances_ufo_dir = os.path.abspath(os.path.join(output_dir, "instance_ufos"))
    os.makedirs(instances_ufo_dir, exist_ok=True)

    print(f"Found {len(ds.instances)} instances to patch.")
    for i, instance in enumerate(ds.instances):
        # Synchronize location keys
        new_loc = {}
        for axis_name, value in instance.location.items():
            new_loc["Weight"] = float(value)
        instance.location = new_loc
        
        # Determine style
        style = instance.styleName
        if style == "Black" or (instance.name and "Black" in instance.name):
            style = "Heavy"
        elif instance.name:
            if "Thin" in instance.name: style = "Thin"
            elif "Regular" in instance.name: style = "Regular"
            elif "Bold" in instance.name: style = "Bold"
        
        instance.styleName = style
        instance.name = f"CareSymbols {style}"
        instance.postScriptFontName = f"CareSymbols-{style}"
        instance.styleMapFamilyName = "CareSymbols"
        instance.familyName = "CareSymbols"
        
        # Force absolute path for instance filename
        ufo_filename = f"CareSymbols-{style}.ufo"
        instance.filename = os.path.join(instances_ufo_dir, ufo_filename)
        # Some tools might use .path
        instance.path = instance.filename
        print(f"  [{i}] Patched: {instance.name} -> {instance.filename}")
        
    # Save modified DesignSpace
    dst_path = os.path.abspath(os.path.join(output_dir, "CareSymbols.designspace"))
    # We must be careful here: some versions of write make paths relative by default
    ds.write(dst_path)
    print(f"Saved modified DesignSpace: {dst_path}")

    import sys
    import subprocess
    from ufoProcessor import build as ufo_build

    def run_cmd(cmd):
        print(f"Running: {' '.join(cmd)}")
        subprocess.run(cmd, check=True)

    # 1. Generate Interpolated UFOs using ufoProcessor
    print("Generating Interpolated UFOs with ufoProcessor...")
    try:
        # ufoProcessor.build re-reads the file from dst_path
        ufo_build(dst_path, outputUFOFormatVersion=3)
    except Exception as e:
        print(f"ufoProcessor failed: {e}")
        sys.exit(1)
    
    # Reload from disk for final verification of what's there
    ds_final = DesignSpaceDocument.fromfile(dst_path)
    
    # 2. Build Static TTFs from the generated UFOs
    print("Compiling UFOs to TTFs and OTFs...")
    static_dir = os.path.join(output_dir, "static")
    os.makedirs(static_dir, exist_ok=True)
    
    for instance in ds_final.instances:
        # Ensure we have the absolute path
        ufo_path = instance.path if hasattr(instance, 'path') and instance.path else instance.filename
        if not os.path.isabs(ufo_path):
            ufo_path = os.path.abspath(os.path.join(os.path.dirname(dst_path), ufo_path))
            
        if not os.path.exists(ufo_path):
            print(f"Error: {ufo_path} not found!")
            continue
            
        print(f"Compiling {ufo_path}...")
        
        # Patch UFO fontinfo for correct metadata in final TTF
        import defcon
        ufo = defcon.Font(ufo_path)
        weight_map = {"Thin": 100, "Regular": 400, "Bold": 700, "Heavy": 900}
        style = instance.styleName
        
        ufo.info.styleName = style
        ufo.info.openTypeNameSubfamilyName = style
        ufo.info.openTypeNamePreferredSubfamilyName = style
        ufo.info.openTypeOS2WeightClass = weight_map.get(style, 400)
        
        # Ensure it's not marked as Italic if it's not
        ufo.info.italicAngle = 0
        
        print(f"  [{style}] usWeightClass={ufo.info.openTypeOS2WeightClass}, styleName={ufo.info.styleName}")
        ufo.save()

        run_cmd([
            sys.executable, "-m", "fontmake",
            "-u", ufo_path,
            "-o", "ttf",
            "--output-path", os.path.join(static_dir, f"CareSymbols-{instance.styleName}.ttf")
        ])

        run_cmd([
            sys.executable, "-m", "fontmake",
            "-u", ufo_path,
            "-o", "otf",
            "--output-path", os.path.join(static_dir, f"CareSymbols-{instance.styleName}.otf")
        ])

        # 2.1 Export SVGs for this instance
        svg_dir = os.path.join(output_dir, "svg")
        print(f"Exporting SVGs to {svg_dir}...")
        export_svgs(ufo, svg_dir, postfix=instance.styleName)

    # 3. Build Variable Font using Instance UFOs as sources
    print("Building Variable Fonts from Instance UFOs...")
    from fontTools.designspaceLib import AxisDescriptor, SourceDescriptor
    vf_ds = DesignSpaceDocument()
    vf_ds.format = "4.1"
    
    # Add Axis
    axis = AxisDescriptor()
    axis.tag = "wght"
    axis.name = "Weight"
    axis.minimum = 100
    axis.maximum = 900
    axis.default = 400.0
    vf_ds.addAxis(axis)
    
    # Add Sources (Instance UFOs)
    for instance in ds.instances:
        ufo_path = os.path.join(output_dir, instance.filename)
        if not os.path.exists(ufo_path):
            print(f"Warning: {ufo_path} not found, skipping as source for VF.")
            continue
            
        src = SourceDescriptor()
        src.path = ufo_path
        src.name = instance.name
        src.location = instance.location
        src.familyName = "CareSymbols"
        src.styleName = instance.styleName
        
        # Ensure we have a default font (Regular 400)
        if instance.location.get("Weight") == 400.0:
            src.copyLib = True
            src.copyGroups = True
            src.copyFeatures = True
            src.copyInfo = True
            
        vf_ds.addSource(src)

    vf_ds_path = os.path.abspath(os.path.join(output_dir, "CareSymbols-VF.designspace"))
    vf_ds.write(vf_ds_path)
    
    ttf_vf_output_path = os.path.join(output_dir, "variable", "CareSymbols-VF.ttf")
    os.makedirs(os.path.dirname(ttf_vf_output_path), exist_ok=True)
    run_cmd([
        sys.executable, "-m", "fontmake",
        "-m", vf_ds_path,
        "-o", "variable",
        "--output-path", ttf_vf_output_path
    ])
    
    otf_vf_output_path = os.path.join(output_dir, "variable", "CareSymbols-VF.otf")
    os.makedirs(os.path.dirname(otf_vf_output_path), exist_ok=True)
    run_cmd([
        sys.executable, "-m", "fontmake",
        "-m", vf_ds_path,
        "-o", "variable",
        "--output-path", otf_vf_output_path
    ])
    
    print("Build complete.")

if __name__ == "__main__":
    main()
