# cortana_logo.py - Generates Cortana-style logo
from PIL import Image, ImageDraw
import os

def create_cortana_logo():
    """Create a Cortana-style logo"""
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Main circle (Cortana blue)
    main_color = (0, 180, 216, 255)
    accent_color = (100, 210, 255, 200)
    
    # Draw gradient circles
    for i in range(5):
        radius = size//2 - i * 20
        alpha = 255 - i * 50
        color = (0, 180, 216, alpha)
        draw.ellipse(
            [size//2 - radius, size//2 - radius,
             size//2 + radius, size//2 + radius],
            outline=color, width=3
        )
    
    # Inner glowing circle
    draw.ellipse(
        [size//2 - 40, size//2 - 40,
         size//2 + 40, size//2 + 40],
        fill=main_color
    )
    
    # Save logo
    img.save('cortana_logo.png')
    print("✅ Cortana logo created: cortana_logo.png")
    return img

if __name__ == "__main__":
    create_cortana_logo()