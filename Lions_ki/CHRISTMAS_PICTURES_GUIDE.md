# Adding Christmas Pictures to Your Site

## Current Status
The navigation improvements are complete and working. However, the Christmas pictures you mentioned earlier haven't been added to the static folder yet.

## How to Add Christmas Pictures

### Option 1: Using Existing Carousel System (Quick)
Replace the current carousel SVG files with real Christmas images:

1. **Find 3-4 high-quality Christmas images** (recommended):
   - Festive wreath on red door
   - Christmas ornaments/decorations
   - Fireplace with stockings
   - Christmas market or snow scene

2. **Convert/Save them as images:**
   - Format: JPG or PNG
   - Size: At least 1200x600px (landscape)
   - File size: <500KB each (for web performance)

3. **Replace in `/app/static/`:**
   - Replace `carousel-1.svg` → `carousel-1.jpg`
   - Replace `carousel-2.svg` → `carousel-2.jpg`
   - Replace `carousel-3.svg` → `carousel-3.jpg`

4. **Update `app/templates/base.html`:**
   ```javascript
   // Change from .svg to .jpg
   const carouselImages = [
       '/static/carousel-1.jpg',
       '/static/carousel-2.jpg', 
       '/static/carousel-3.jpg'
   ];
   ```

### Option 2: Hero Section Background (Recommended)
Use a Christmas image as the hero section background:

1. **Choose a high-quality Christmas image:**
   - Professional Christmas market or festive scene
   - Size: 1920x1080px minimum
   - Should have space for text overlay

2. **Save as:** `/app/static/hero-christmas.jpg`

3. **Update `app/templates/landing.html`:**
   ```css
   .hero-section-festive {
       background-image: url('/static/hero-christmas.jpg');
       background-size: cover;
       background-position: center;
       background-attachment: fixed;
   }
   ```

### Option 3: Festive Background for All Pages
Add subtle festive background to entire site:

1. **Choose a light Christmas pattern or gradient:**
   - Subtle snowflakes pattern
   - Light red/green gradient
   - Christmas tree silhouettes

2. **Apply as body background:**
   ```css
   /* In styles.css */
   body.festive {
       background-image: url('/static/festive-bg.png');
       background-attachment: fixed;
   }
   ```

3. **Add to base.html:**
   ```html
   <body class="festive">
   ```

## Free Stock Photo Sources
Great places to find Christmas pictures (many are free):

- **Unsplash** (unsplash.com) - Free, high quality
- **Pexels** (pexels.com) - Free stock photos
- **Pixabay** (pixabay.com) - Free Christmas images
- **Freepik** (freepik.com) - Free with attribution
- **Shutterstock** (shutterstock.com) - Paid, professional
- **iStock** (istockphoto.com) - Paid, professional

## Recommended Setup
For your Lions Club Christmas gift program, I recommend:

1. **Hero Section:** Beautiful Christmas market or festive gathering photo
2. **Carousel:** Rotate between:
   - Gift wrapping/presents
   - Christmas decorations
   - Holiday celebration scene
3. **Subtle Background:** Light festive pattern throughout

## Color Scheme Already Set
✅ Your site already has Christmas colors:
- Primary Red: `#c41e3a` (Christmas red)
- Primary Green: `#165b33` (Forest green)
- Gold accents: `#f59e0b`

## Implementation Checklist
- [ ] Choose 3-4 Christmas images
- [ ] Download/prepare images (size, format)
- [ ] Save to `/app/static/`
- [ ] Update JavaScript carousel paths (if using Option 1)
- [ ] Test on desktop and mobile
- [ ] Deploy to Azure

## Questions?
The navigation and styling are all ready - just drop your Christmas images in the static folder and update the file paths!

Would you like me to help you implement this once you have the images?
