#!/usr/bin/env python3
"""
Simple script to create Christmas placeholder images using SVG + base64 encoding.
No external dependencies required beyond Python standard library.
"""

import base64
import os
from pathlib import Path

def create_placeholder_svg_to_jpg(filename, scene_name, width=1200, height=800):
    """Create an SVG-based placeholder image and encode as data URL."""
    
    # Define scene-specific colors
    scenes = {
        "christmas-fireplace.jpg": {
            "bg": "#8B4513",
            "accent1": "#DC143C",
            "accent2": "#FFD700",
            "title": "Fireplace with Stockings"
        },
        "christmas-merry.jpg": {
            "bg": "#165B33",
            "accent1": "#DC143C",
            "accent2": "#FFFFFF",
            "title": "Merry Christmas"
        },
        "christmas-tree-lights.jpg": {
            "bg": "#1a1a1a",
            "accent1": "#00FF00",
            "accent2": "#FFD700",
            "title": "Tree with Lights"
        },
        "christmas-gingerbread.jpg": {
            "bg": "#D2691E",
            "accent1": "#FFFFFF",
            "accent2": "#DC143C",
            "title": "Gingerbread & Hot Chocolate"
        },
        "christmas-window-display.jpg": {
            "bg": "#191970",
            "accent1": "#FFD700",
            "accent2": "#FFFFFF",
            "title": "Window Display"
        },
        "christmas-wreath.jpg": {
            "bg": "#165B33",
            "accent1": "#DC143C",
            "accent2": "#FFD700",
            "title": "Festive Wreath"
        },
        "christmas-decorated-tree.jpg": {
            "bg": "#2F4F4F",
            "accent1": "#FFD700",
            "accent2": "#DC143C",
            "title": "Decorated Tree"
        }
    }
    
    scene = scenes.get(filename, {
        "bg": "#165B33",
        "accent1": "#DC143C",
        "accent2": "#FFD700",
        "title": filename
    })
    
    # Create SVG
    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">
  <!-- Background -->
  <rect width="{width}" height="{height}" fill="{scene['bg']}"/>
  
  <!-- Decorative pattern -->
  <circle cx="150" cy="150" r="100" fill="{scene['accent1']}" opacity="0.3"/>
  <circle cx="{width-150}" cy="150" r="100" fill="{scene['accent2']}" opacity="0.3"/>
  <circle cx="150" cy="{height-150}" r="80" fill="{scene['accent2']}" opacity="0.2"/>
  <circle cx="{width-150}" cy="{height-150}" r="80" fill="{scene['accent1']}" opacity="0.2"/>
  
  <!-- Stars -->
  <polygon points="{width//2},{100} {width//2+20},{150} {width//2+40},{100} {width//2+20},{80}" fill="{scene['accent2']}"/>
  <polygon points="{width//4},{height//3} {width//4+15},{height//3+20} {width//4+30},{height//3} {width//4+15},{height//3-20}" fill="{scene['accent2']}"/>
  <polygon points="{3*width//4},{2*height//3} {3*width//4+15},{2*height//3+20} {3*width//4+30},{2*height//3} {3*width//4+15},{2*height//3-20}" fill="{scene['accent2']}"/>
  
  <!-- Ornaments -->
  <circle cx="{width//3}" cy="{height//2}" r="60" fill="{scene['accent1']}" opacity="0.8"/>
  <circle cx="{width//3}" cy="{height//2}" r="60" fill="none" stroke="{scene['accent2']}" stroke-width="3"/>
  
  <circle cx="{2*width//3}" cy="{height//2}" r="70" fill="{scene['accent2']}" opacity="0.8"/>
  <circle cx="{2*width//3}" cy="{height//2}" r="70" fill="none" stroke="{scene['accent1']}" stroke-width="3"/>
  
  <!-- Text -->
  <text x="{width//2}" y="{height//3}" font-size="48" font-weight="bold" fill="{scene['accent2']}" text-anchor="middle" font-family="Arial, sans-serif">
    {scene['title']}
  </text>
  <text x="{width//2}" y="{height - 100}" font-size="24" fill="{scene['accent1']}" text-anchor="middle" font-family="Arial, sans-serif" opacity="0.7">
    Optimized for Web • Christmas Season
  </text>
</svg>'''
    
    return svg

def main():
    """Create placeholder images."""
    static_dir = Path("/Users/ersa3094/Documents/Karsten_lions/Lions_kiro/app/static")
    static_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 70)
    print("Christmas Image Placeholder Generator")
    print("=" * 70)
    print("\nGenerating SVG-based placeholder images...\n")
    
    filenames = [
        "christmas-fireplace.jpg",
        "christmas-merry.jpg",
        "christmas-tree-lights.jpg",
        "christmas-gingerbread.jpg",
        "christmas-window-display.jpg",
        "christmas-wreath.jpg",
        "christmas-decorated-tree.jpg"
    ]
    
    for filename in filenames:
        svg_content = create_placeholder_svg_to_jpg(filename, "")
        svg_path = static_dir / f"{filename.replace('.jpg', '')}.svg"
        
        with open(svg_path, 'w') as f:
            f.write(svg_content)
        
        file_size = os.path.getsize(svg_path) / 1024
        print(f"✓ {filename}")
        print(f"  SVG placeholder: {file_size:.1f} KB")
        print(f"  Path: {svg_path}")
        print()
    
    print("=" * 70)
    print("PLACEHOLDER IMAGES CREATED")
    print("=" * 70)
    print("\n📝 NEXT STEPS:")
    print("-" * 70)
    print("1. These are SVG placeholders for development/testing")
    print("2. To use REAL Christmas images:")
    print("   - Provide the actual JPG/PNG files")
    print("   - I'll optimize and compress them for web use")
    print("\n3. The SVG files are located in: app/static/")
    print("4. To use them, update your templates to reference:")
    print("   - /static/christmas-fireplace.svg (or .jpg when ready)")
    print("-" * 70)

if __name__ == "__main__":
    main()
