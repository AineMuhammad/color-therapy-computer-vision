"""
Coloring Book Image Colorization using OpenCV Flood Fill
==========================================================
This script allows users to color black-and-white coloring book images
using region-based flood fill segmentation.

Authors: Ain e Muhammad, Shreya Amagowni, Vaishnavi Bachhav, Leeshma Adari
Date: November 2025
"""

"""
Use of AI: We took inspiration from AI sources to help us with deciding on the best approach to color the image and to help us with the code.
"""

import cv2
import numpy as np


def preprocess_image(image):
    """
    Preprocess the coloring book image to create clean outlines.
    
    Args:
        image: Input BGR image from cv2.imread
        
    Returns:
        tuple: (binary_image, outline_mask)
            - binary_image: Preprocessed binary image ready for flood fill
            - outline_mask: Black outlines mask for preservation
    """
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply thresholding to get binary black-and-white image
    # Using Otsu's method for automatic threshold calculation
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Invert so that lines are white and regions are black (easier for morphology)
    binary_inv = cv2.bitwise_not(binary)
    
    # Perform morphological closing to close gaps in the lines
    # This helps prevent flood fill from leaking between regions
    kernel = np.ones((3, 3), np.uint8)
    closed = cv2.morphologyEx(binary_inv, cv2.MORPH_CLOSE, kernel, iterations=2)
    
    # Optional: Dilate the outlines slightly to strengthen boundaries
    dilated = cv2.dilate(closed, kernel, iterations=1)
    
    # Invert back so regions are white and lines are black
    final_binary = cv2.bitwise_not(dilated)
    
    # Create outline mask (where lines are black=0, regions are white=255)
    # This will be used to preserve outlines after coloring
    outline_mask = final_binary.copy()
    
    return final_binary, outline_mask


def get_region_mask(binary_image, seed_point, tolerance_low=10, tolerance_high=10):
    """
    Use flood fill to extract a mask of a specific region.
    
    Args:
        binary_image: Preprocessed binary image
        seed_point: Tuple (x, y) - starting point for flood fill
        tolerance_low: Lower color/intensity tolerance for flood fill
        tolerance_high: Upper color/intensity tolerance for flood fill
        
    Returns:
        numpy.ndarray: Binary mask of the filled region (255=region, 0=outside)
        Returns None if the seed point is on a black line/outline
    """
    # Get image dimensions
    h, w = binary_image.shape[:2]
    
    # Validate that seed point is within image bounds
    x, y = seed_point
    if x < 0 or x >= w or y < 0 or y >= h:
        print(f"Error: Seed point {seed_point} is out of image bounds (width={w}, height={h})")
        return None
    
    # Check if the seed point is on a black line/outline
    # In the binary image, black pixels (lines) have value close to 0
    # White pixels (regions to color) have value close to 255
    pixel_value = binary_image[y, x]
    
    if pixel_value < 50:  # Threshold for "black" pixels
        print(f"Warning: Seed point {seed_point} is on a black line/outline (pixel value: {pixel_value})")
        print("This is not a colorable region. Please choose a point inside a white region.")
        return None
    
    # Create flood fill mask (must be (h+2, w+2) as per OpenCV requirements)
    mask = np.zeros((h + 2, w + 2), np.uint8)
    
    # Make a copy of the binary image for flood fill operation
    image_copy = binary_image.copy()
    
    # Perform flood fill to get the region
    # Using flags=cv2.FLOODFILL_MASK_ONLY to only modify the mask, not the image
    # The mask will contain the filled region
    cv2.floodFill(
        image_copy,
        mask,
        seed_point,
        newVal=255,  # Fill with white
        loDiff=(tolerance_low,),
        upDiff=(tolerance_high,),
        flags=cv2.FLOODFILL_MASK_ONLY | (255 << 8)  # Fill mask with 255
    )
    
    # Extract the actual region mask (remove the 1-pixel border)
    region_mask = mask[1:-1, 1:-1].copy()
    
    return region_mask


def apply_color_to_region(image, region_mask, color_bgr):
    """
    Apply a specific color to a masked region in the image.
    
    Args:
        image: Original BGR image to color
        region_mask: Binary mask indicating the region to color (255=color, 0=skip)
        color_bgr: Tuple (B, G, R) - color to apply in OpenCV BGR format
        
    Returns:
        numpy.ndarray: Image with the colored region
    """
    # Create a colored layer
    colored_layer = np.zeros_like(image)
    colored_layer[:] = color_bgr
    
    # Apply the color only where the mask is active
    # Use the mask to blend the colored layer with the original image
    colored_image = image.copy()
    colored_image[region_mask == 255] = colored_layer[region_mask == 255]
    
    return colored_image


def preserve_outlines(colored_image, outline_mask, line_thickness=1):
    """
    Overlay the original black outlines on top of the colored image.
    
    Args:
        colored_image: Image with colored regions
        outline_mask: Binary mask of outlines (white regions, black lines)
        line_thickness: Thickness adjustment for outlines (optional)
        
    Returns:
        numpy.ndarray: Final image with preserved outlines
    """
    # Invert the outline mask so lines are white (255) and regions are black (0)
    lines = cv2.bitwise_not(outline_mask)
    
    # Optionally thicken the lines slightly
    if line_thickness > 0:
        kernel = np.ones((line_thickness, line_thickness), np.uint8)
        lines = cv2.dilate(lines, kernel, iterations=1)
    
    # Apply black color where the lines are
    final_image = colored_image.copy()
    final_image[lines == 255] = [0, 0, 0]  # Black outlines
    
    return final_image


def color_region(image, binary_image, outline_mask, seed_point, color_bgr, 
                 tolerance_low=10, tolerance_high=10, preserve_lines=True):
    """
    Complete workflow to color a single region in the image.
    
    Args:
        image: Original BGR image
        binary_image: Preprocessed binary image
        outline_mask: Outline mask for line preservation
        seed_point: Tuple (x, y) - starting point for flood fill
        color_bgr: Tuple (B, G, R) - color to apply
        tolerance_low: Lower tolerance for flood fill
        tolerance_high: Upper tolerance for flood fill
        preserve_lines: Whether to preserve black outlines
        
    Returns:
        numpy.ndarray: Image with the region colored, or None if coloring failed
    """
    # Get the region mask using flood fill
    region_mask = get_region_mask(binary_image, seed_point, tolerance_low, tolerance_high)
    
    # Check if region mask is valid
    if region_mask is None:
        return None
    
    # Apply color to the region
    colored_image = apply_color_to_region(image, region_mask, color_bgr)
    
    # Preserve outlines if requested
    if preserve_lines:
        colored_image = preserve_outlines(colored_image, outline_mask)
    
    return colored_image


def main(seed_point, color_bgr, image_path):
    """
    Main function to colorize a single region in a coloring book image.
    
    Args:
        seed_point: Tuple (x, y) - starting point for flood fill
        color_bgr: Tuple (B, G, R) - color to apply in OpenCV BGR format
        image_path: Path to the input image file
        
    Returns:
        bool: True if coloring was successful, False otherwise
    """
    # Flood fill tolerance parameters (adjustable)
    TOLERANCE_LOW = 10
    TOLERANCE_HIGH = 10
    
    # Load the input image
    print(f"Loading image from: {image_path}")
    image = cv2.imread(image_path)
    
    if image is None:
        print(f"Error: Could not load image from {image_path}")
        print("Please ensure the image file exists and the path is correct.")
        return False
    
    print(f"Image loaded successfully. Size: {image.shape[1]}x{image.shape[0]}")
    
    # Step 1: Preprocess the image
    print("Preprocessing image...")
    binary_image, outline_mask = preprocess_image(image)
    
    # Step 2: Color the region
    print(f"\nColoring region at seed point {seed_point} with color {color_bgr}")
    colored_image = color_region(
        image,
        binary_image,
        outline_mask,
        seed_point,
        color_bgr,
        TOLERANCE_LOW,
        TOLERANCE_HIGH,
        preserve_lines=True
    )
    
    # Check if coloring was successful
    if colored_image is None:
        print("✗ Failed to color the region.")
        return False
    
    print("✓ Region colored successfully!")
    
    # Step 3: Display original and colored images side by side
    print("\nDisplaying results...")
    
    # Resize images to same height if needed for side-by-side display
    h1, w1 = image.shape[:2]
    h2, w2 = colored_image.shape[:2]
    
    # Create side-by-side comparison
    # Add labels to images
    original_labeled = image.copy()
    colored_labeled = colored_image.copy()
    
    # Add text labels
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 1
    thickness = 2
    color = (0, 255, 0)  # Green text
    
    cv2.putText(original_labeled, "Original", (10, 40), font, font_scale, color, thickness)
    cv2.putText(colored_labeled, "Colored", (10, 40), font, font_scale, color, thickness)
    
    # Concatenate images horizontally
    comparison = np.hstack([original_labeled, colored_labeled])
    
    # Create window and display
    cv2.namedWindow("Before and After Comparison", cv2.WINDOW_NORMAL)
    cv2.imshow("Before and After Comparison", comparison)
    
    print("\nPress any key to close the window...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    return True

if __name__ == "__main__":
    # Example usage
    example_image_path = "images/image_1.jpg"
    example_seed_point = (575, 551)
    example_color = (0, 128, 255)  # Orange color in BGR format
    
    success = main(example_seed_point, example_color, example_image_path)
    if success:
        print("\n✓ Image colorization completed successfully!")
    else:
        print("\n✗ Image colorization failed.")
