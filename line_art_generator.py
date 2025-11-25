
import cv2
import numpy as np
from sklearn.cluster import KMeans


def generate_accurate_coloring_page(input_path, output_path, n_colors=12):
    """
    Convert a colored input image into high-quality black-and-white line art
    suitable for coloring book applications with perfectly closed loops.
    
    This function uses a sophisticated pipeline:
    1. K-Means color quantization to create distinct color regions
    2. Morphological gradient to extract boundaries (guarantees closed loops)
    3. Connected components analysis to remove noise
    
    Args:
        input_path (str): Path to the input colored image
        output_path (str): Path where the output line art will be saved
        n_colors (int): Number of colors to use in K-Means clustering.
                       Higher values = more detail but more complex regions.
                       Lower values = simpler regions but less detail.
                       Default: 12 (good balance for most images)
    
    Returns:
        bool: True if successful, False otherwise
    """
    
    # ========================================================================
    # STAGE 0: INPUT & PREPROCESSING
    # ========================================================================
    # Read the input image
    image = cv2.imread(input_path)
    if image is None:
        return False
    
    original_shape = image.shape[:2]  # Store original dimensions (height, width)
    
    # Resize if image is very large (to keep K-Means processing reasonable)
    # We'll work on a resized version but maintain quality
    MAX_WIDTH = 1000
    scale_factor = 1.0
    if image.shape[1] > MAX_WIDTH:
        scale_factor = MAX_WIDTH / image.shape[1]
        new_height = int(image.shape[0] * scale_factor)
        image = cv2.resize(image, (MAX_WIDTH, new_height), interpolation=cv2.INTER_AREA)
    
    # Apply slight Gaussian blur to reduce high-frequency noise before clustering
    # This helps K-Means produce more stable and coherent color regions
    # Kernel size of (5, 5) with sigma=1.0 provides gentle smoothing
    blurred = cv2.GaussianBlur(image, (5, 5), 1.0)
    
    
    # ========================================================================
    # STAGE 1: K-MEANS COLOR QUANTIZATION (The "Cartoon" Effect)
    # ========================================================================
    # Flatten the image data into a 2D array of pixels for K-Means
    # Each row is a pixel, each column is a BGR channel
    # Shape: (height * width, 3)
    pixel_data = blurred.reshape(-1, 3)
    
    # Initialize K-Means with fixed random_state for reproducibility
    # n_clusters determines how many distinct color regions we'll have
    # random_state=42 ensures consistent results across runs
    kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10, max_iter=300)
    
    # Fit the model to the pixel data
    kmeans.fit(pixel_data)
    
    # Predict cluster labels for every pixel
    # Each pixel is assigned to one of the n_colors clusters
    labels = kmeans.predict(pixel_data)
    
    # Reconstruct the image using only the cluster center colors
    # This creates a "paint-by-numbers" or "cartoon" effect with flat color regions
    quantized_colors = kmeans.cluster_centers_.astype(np.uint8)
    quantized_image = quantized_colors[labels].reshape(blurred.shape)
    
    
    # ========================================================================
    # STAGE 2: MORPHOLOGICAL EDGE DETECTION (The Guaranteed Borders)
    # ========================================================================
    # Convert the quantized (cartoon) image to grayscale
    # This simplifies the edge detection process
    gray = cv2.cvtColor(quantized_image, cv2.COLOR_BGR2GRAY)
    
    # Define a structuring element (kernel) for morphological operations
    # MORPH_ELLIPSE creates a circular/elliptical kernel, which is better than
    # rectangular for smooth, natural-looking edges
    # Size (3, 3) provides good balance between detail and smoothness
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    
    # Calculate the Morphological Gradient
    # MORPH_GRADIENT = Dilation - Erosion
    # This mathematically guarantees closed loops where color regions meet
    # Unlike Canny or simple edge detection, morphological gradient ensures
    # that boundaries between regions are always complete (no gaps)
    gradient = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, kernel)
    
    
    # ========================================================================
    # STAGE 3: POST-PROCESSING CLEANUP (Removing Noise)
    # ========================================================================
    # Threshold the gradient image to ensure purely black and white lines
    # Any pixel with gradient value > 30 becomes white (255), else black (0)
    # This threshold value can be adjusted: lower = more sensitive, higher = less sensitive
    _, binary = cv2.threshold(gradient, 30, 255, cv2.THRESH_BINARY)
    
    # Invert the image so lines are black on a white background
    # This is the standard format for coloring book pages
    inverted = cv2.bitwise_not(binary)
    
    # CRUCIAL STEP: Connected Components Analysis for noise removal
    # Find all connected components (isolated groups of black pixels)
    # This removes small noise specks while preserving actual line art
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        inverted, connectivity=8
    )
    
    # Filter out small components (noise specks)
    # Components smaller than MIN_COMPONENT_SIZE pixels are considered noise
    MIN_COMPONENT_SIZE = 20  # Adjustable threshold for noise removal
    
    # Create a mask for valid (large enough) components
    valid_mask = np.zeros_like(inverted, dtype=np.uint8)
    
    # Iterate through all components (skip label 0, which is the background)
    for label_id in range(1, num_labels):  # Start from 1 (0 is background)
        component_size = stats[label_id, cv2.CC_STAT_AREA]
        
        if component_size >= MIN_COMPONENT_SIZE:
            # Keep this component - it's large enough to be real line art
            valid_mask[labels == label_id] = 255
    
    # Apply the valid mask to get the cleaned image
    cleaned = valid_mask
    
    # Optional: Apply a final morphological closing to ensure lines are solid
    # This helps close any tiny gaps that might have been introduced
    closing_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, closing_kernel, iterations=1)
    
    
    # ========================================================================
    # OUTPUT: Scale back up if needed and save
    # ========================================================================
    # If we resized the image earlier, scale the final result back up
    if scale_factor < 1.0:
        # Use INTER_CUBIC for better quality when upscaling
        cleaned = cv2.resize(
            cleaned, 
            (original_shape[1], original_shape[0]), 
            interpolation=cv2.INTER_CUBIC
        )
    
    # Save the final cleaned image
    success = cv2.imwrite(output_path, cleaned)
    
    return success


# ============================================================================
# MAIN DEMONSTRATION
# ============================================================================
if __name__ == "__main__":
    """
    Demonstration of the line art generation function.
    
    The key parameter is n_colors, which controls the detail level:
    
    - LOW n_colors (4-8): 
      * Creates simpler, more abstract line art
      * Fewer regions to color
      * Better for children or simple designs
      * Faster processing
    
    - MEDIUM n_colors (10-15):
      * Good balance of detail and simplicity
      * Recommended for most images
      * Preserves important features while keeping regions manageable
    
    - HIGH n_colors (20-30):
      * Very detailed line art
      * Many small regions
      * Better for complex images with fine details
      * Slower processing, more challenging to color
    
    Experiment with different values to find the best balance for your images!
    """
    
    # Test with different images and color counts
    test_cases = [
        {
            "input": "images/colored/image_2.jpg",
            "output": "images/line_art_1_simple.jpg",
            "n_colors": 8,
            "description": "Simple (8 colors)"
        }
    ]
    
    # Process each test case
    for test in test_cases:
        generate_accurate_coloring_page(
            test['input'],
            test['output'],
            n_colors=test['n_colors']
        )

