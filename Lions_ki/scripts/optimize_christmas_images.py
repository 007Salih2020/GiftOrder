#!/usr/bin/env python3
"""
Script to optimize and convert Christmas images for web use.
Requires: Pillow (PIL)

Usage:
    python scripts/optimize_christmas_images.py
"""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def create_placeholder_christmas_image(scene_name, filename):
    """Create placeholder Christmas images for testing."""
    output_path = Path(__file__).parent.parent / "app" / "static" / filename
    
    # Define colors
    colors = {
        "fireplace": {"bg": "#8B4513", "accent": "#DC143C"},
        "merry": {"bg": "#165B33", "accent": "#FFD700"},
        "tree-lights": {"bg": "#1a1a1a", "accent": "#00FF00"},
        "gingerbread": {"bg": "#D2691E", "accent": "#FFFFFF"},
        "window-display": {"bg": "#191970", "accent": "#FFD700"},
        "wreath": {"bg": "#165B33", "accent": "#DC143C"},
        "decorated-tree": {"bg": "#2F4F4F", "accent": "#FFD700"}
    }
    
    scene_key = scene_name.split("-")[1] if "-" in scene_name else "fireplace"
    color_scheme = colors.get(scene_key, {"bg": "#165B33", "accent": "#DC143C"})
    
    # Create image
    img = Image.new('RGB', (1200, 800), color=color_scheme["bg"])
    draw = ImageDraw.Draw(img)
    
    # Add a simple festive pattern
    for i in range(0, 1200, 100):
        for j in range(0, 800, 100):
            draw.rectangle(
                [i, j, i + 50, j + 50],
                fill=color_scheme["accent"],
                outline=color_scheme["accent"]
            )
    
    # Add text
    text = f"Christmas - {scene_name}"
    try:
        draw.text((600, 400), text, fill="white", anchor="mm")
    except:
        pass
    
    # Convert to RGB if needed and save as optimized JPG
    if img.mode in ('RGBA', 'LA', 'P'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
        img = background
    
    img.save(output_path, 'JPEG', quality=82, optimize=True)
    file_size = os.path.getsize(output_path) / 1024  # KB
    
    print(f"✓ Created: {filename}")
    print(f"  Size: {file_size:.1f} KB")
    print(f"  Path: {output_path}")
    return output_path

def optimize_real_image(input_path, output_filename, target_width=1200, target_height=800, quality=82):
    """Optimize a real Christmas image for web use."""
    try:
        img = Image.open(input_path)
        original_size = os.path.getsize(input_path) / 1024
        
        # Convert RGBA to RGB if needed
        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'RGBA':
                background.paste(img, mask=img.split()[3])
            else:
                background.paste(img)
            img = background
        
        # Resize maintaining aspect ratio
        img.thumbnail((target_width, target_height), Image.Resampling.LANCZOS)
        
        # Pad to exact dimensions if needed
        if img.size != (target_width, target_height):
            new_img = Image.new('RGB', (target_width, target_height), (255, 255, 255))
            offset = ((target_width - img.size[0]) // 2, (target_height - img.size[1]) // 2)
            new_img.paste(img, offset)
            img = new_img
        
        output_path = Path(__file__).parent.parent / "app" / "static" / output_filename
        img.save(output_path, 'JPEG', quality=quality, optimize=True)
        
        optimized_size = os.path.getsize(output_path) / 1024
        compression = ((original_size - optimized_size) / original_size * 100) if original_size > 0 else 0
        
        print(f"✓ Optimized: {output_filename}")
        print(f"  Original: {original_size:.1f} KB → Optimized: {optimized_size:.1f} KB ({compression:.1f}% reduction)")
        print(f"  Dimensions: {img.size}")
        print(f"  Path: {output_path}")
        
        return output_path
    except Exception as e:
        print(f"✗ Error processing {input_path}: {e}")
        return None

def main():
    """Main function to process Christmas images."""
    
    # Ensure static directory exists
    static_dir = Path(__file__).parent.parent / "app" / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("Christmas Image Optimization Tool")
    print("=" * 60)
    
    # Define target images
    images_to_create = [
        ("fireplace", "christmas-fireplace.jpg"),
        ("merry", "christmas-merry.jpg"),
        ("tree-lights", "christmas-tree-lights.jpg"),
        ("gingerbread", "christmas-gingerbread.jpg"),
        ("window-display", "christmas-window-display.jpg"),
        ("wreath", "christmas-wreath.jpg"),
        ("decorated-tree", "christmas-decorated-tree.jpg")
    ]
    
    print("\nCreating placeholder Christmas images...\n")
    
    for scene_name, filename in images_to_create:
        create_placeholder_christmas_image(scene_name, filename)
    
    print("\n" + "=" * 60)
    print("All images created successfully!")
    print("=" * 60)
    print("\nTo use real Christmas images instead:")
    print("1. Place your images in a folder")
    print("2. Update this script's paths or call optimize_real_image() directly")
    print("\nExample:")
    print("  optimize_real_image('/path/to/image.jpg', 'christmas-fireplace.jpg')")

if __name__ == "__main__":
    main()
