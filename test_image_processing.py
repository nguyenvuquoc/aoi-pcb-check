import cv2 as cv
import numpy as np

# ===============================
# Fixed image paths
# ===============================
IMAGE_PATH_1 = r"D:\personalProject\FPC_Trace\dataset\clean.jpg"
IMAGE_PATH_2 = r"D:\personalProject\FPC_Trace\dataset\error2.jpg"

PIXEL_DIFF_THRESHOLD = 25  #ngưỡng màu khác biệt 0 - 255
MAX_DEFECT_PIXELS = 50  # số pixel khác biệt tối đa

# ===============================
# Load images
# ===============================
golden = cv.imread(IMAGE_PATH_1)
test = cv.imread(IMAGE_PATH_2)

if golden is None or test is None:
    raise IOError("Không load được ảnh")

# Convert to grayscale
golden_gray = cv.cvtColor(golden, cv.COLOR_BGR2GRAY)
test_gray = cv.cvtColor(test, cv.COLOR_BGR2GRAY)

# ===============================
# Select ROI on golden image
# ===============================
roi = cv.selectROI(
    "Select ROI (Golden)",
    golden,
    fromCenter=False,
    showCrosshair=True
)
cv.destroyWindow("Select ROI (Golden)")

x, y, w, h = roi

golden_roi = golden_gray[y:y+h, x:x+w]
test_roi = test_gray[y:y+h, x:x+w]

# ===============================
# Pixel-wise difference
# ===============================
diff = cv.absdiff(test_roi, golden_roi)

# chuyển ảnh thành nhị phân dựa trên ngưỡng để đếm số pixel khác biệt
_, diff_binary = cv.threshold(
    diff,
    PIXEL_DIFF_THRESHOLD,
    255,
    cv.THRESH_BINARY
)

# Count defect pixels
defect_pixel_count = cv.countNonZero(diff_binary)  # đếm số pixel khác biệt

is_pass = defect_pixel_count <= MAX_DEFECT_PIXELS

# ===============================
# Visualization
# ===============================
# Mark defect pixels in RED
defect_mask = cv.cvtColor(diff_binary, cv.COLOR_GRAY2BGR)
defect_mask[:, :, 1:] = 0  # keep red channel only

overlay = test.copy()
overlay[y:y+h, x:x+w] = cv.addWeighted(
    overlay[y:y+h, x:x+w],
    1.0,
    defect_mask,
    0.7,
    0
)

status_text = "PASS" if is_pass else "FAIL"
color = (0, 255, 0) if is_pass else (0, 0, 255)

cv.rectangle(overlay, (x, y), (x + w, y + h), color, 2)

cv.putText(
    overlay,
    f"{status_text} | Defect pixels: {defect_pixel_count}",
    (30, 40),
    cv.FONT_HERSHEY_SIMPLEX,
    1,
    color,
    2
)

# ===============================
# Show result
# ===============================
cv.imshow("Pixel Difference Inspection", overlay)
cv.imshow("Difference Binary Map", diff_binary)
cv.waitKey(0)
cv.destroyAllWindows()
