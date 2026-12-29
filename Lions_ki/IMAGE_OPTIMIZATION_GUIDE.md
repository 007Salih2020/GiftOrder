# Christmas Images - Optimization Guide

## Current Status ✓

I've created SVG placeholder Christmas images for development/testing:

```
app/static/
  ├── christmas-fireplace.svg (1.4 KB)
  ├── christmas-merry.svg (1.4 KB)
  ├── christmas-tree-lights.svg (1.4 KB)
  ├── christmas-gingerbread.svg (1.4 KB)
  ├── christmas-window-display.svg (1.4 KB)
  ├── christmas-wreath.svg (1.4 KB)
  └── christmas-decorated-tree.svg (1.4 KB)
```

## Using Real Christmas Images

When you have actual Christmas images, follow these steps:

### Step 1: Prepare Your Images
- Find or download 7 Christmas images (JPG/PNG format)
- Name them descriptively or place them in a folder

### Step 2: Install Image Processing Tools

#### Option A: Using Pillow (Python, Recommended)
```bash
# Create a virtual environment (if not already done)
python3 -m venv venv
source venv/bin/activate

# Install Pillow
pip install Pillow==11.0.0

# Run the optimization script
python scripts/optimize_christmas_images.py
```

#### Option B: Using ImageMagick (macOS)
```bash
# Install ImageMagick
brew install imagemagick

# Manual conversion example
convert input.jpg -resize 1200x800 -quality 82 -strip output.jpg
```

### Step 3: Run Image Optimization

**Using the provided Python script:**

```bash
python scripts/optimize_christmas_images.py
```

This will:
- ✓ Convert to JPG format (quality 82%)
- ✓ Resize to 1200x800px (maintaining aspect ratio)
- ✓ Optimize file size to under 300KB
- ✓ Save to `/app/static/` with correct names
- ✓ Display compression statistics

### Step 4: Update Template References

In `app/templates/base.html` or `landing.html`:

```html
<!-- Change from .svg to .jpg -->
<img src="/static/christmas-fireplace.jpg" alt="Christmas Fireplace">

<!-- Or in CSS -->
<style>
  .hero-section {
    background-image: url('/static/christmas-merry.jpg');
    background-size: cover;
    background-position: center;
  }
</style>
```

## Image Specifications

Each image should meet these requirements:

| Property | Value |
|----------|-------|
| **Format** | JPG (quality 80-85%) |
| **Dimensions** | 1200x800px (landscape) |
| **Max File Size** | 300KB |
| **Color Space** | RGB (8-bit) |
| **Optimization** | Progressive JPG |

## Performance Impact

Optimized images provide:
- **Fast Loading**: Average ~150-200KB per image
- **Responsive Design**: Works on mobile to desktop
- **SEO Friendly**: Improves page load speed
- **Bandwidth Efficient**: ~60-70% compression

## Available Image Names

```
1. christmas-fireplace.jpg        - Fireplace with stockings and tree
2. christmas-merry.jpg           - Merry Christmas greeting card
3. christmas-tree-lights.jpg     - Decorated tree with lights and presents
4. christmas-gingerbread.jpg     - Gingerbread man with hot chocolate
5. christmas-window-display.jpg  - Window with nativity scene
6. christmas-wreath.jpg          - Wreath ornament decoration
7. christmas-decorated-tree.jpg  - Decorated tree in hallway
```

## Troubleshooting

### If Pillow installation fails:
1. Use a virtual environment: `python3 -m venv venv`
2. Activate it: `source venv/bin/activate`
3. Try again: `pip install Pillow`

### If ImageMagick fails:
1. Install via Homebrew: `brew install imagemagick`
2. Test it: `convert --version`

### If file sizes are too large:
- Reduce JPG quality (75-80%)
- Compress further: `jpegoptim -m 200 *.jpg`
- Use `exiftool` to strip EXIF data

## Automation Script

To batch process images from a folder:

```bash
# Create input folder
mkdir christmas_originals

# Place images there
cp ~/Downloads/*.jpg christmas_originals/

# Process all images
python scripts/optimize_christmas_images.py
```

## Resources

- **Free Stock Photos**: Unsplash, Pexels, Pixabay
- **Compression Tools**: TinyPNG, Compress JPEG, ImageOptim
- **EXIF Tools**: `exiftool` for stripping metadata
- **Quality Tools**: `jpegoptim` for batch compression

## Next Steps

1. ✓ SVG placeholders created (ready for dev/testing)
2. □ Obtain actual Christmas images
3. □ Run optimization script with real images
4. □ Update HTML templates to use optimized JPGs
5. □ Test on desktop and mobile browsers
6. □ Deploy to production

---

For questions or issues, check the requirements.txt has Pillow installed, or use ImageMagick as an alternative.
