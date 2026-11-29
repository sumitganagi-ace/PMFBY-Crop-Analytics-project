
from PIL import Image
import numpy as np

image_path = r"C:\Users\sumit\OneDrive\Desktop\mini project 5th\PMFBY-Crop-Analytics\AI\source_images\Healthy Rice Leaf\Healthy_rice_leaf  (27).jpg"

image = Image.open(image_path).convert("RGB")
image = image.resize((512, 512))

hsv = np.asarray(image.convert("HSV"))

hue = hsv[:, :, 0]
saturation = hsv[:, :, 1]
brightness = hsv[:, :, 2]

print("\nHEALTHY IMAGE 27 COLOUR ANALYSIS")
print("--------------------------------")

print("Total pixels:", hue.size)

for max_brightness in [60, 80, 100, 120, 140, 160, 180]:

    mask = (
        (hue >= 35) &
        (hue <= 60) &
        (saturation >= 50) &
        (brightness <= max_brightness)
    )

    print(
        "Brightness <=", max_brightness,
        "| Potential pixels:",
        int(np.count_nonzero(mask))
    )

print("\nAnalysis completed!")
