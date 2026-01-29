import cv2
import json
import os

def select_template_and_object(
    reference_image_path: str,
    template_save_path: str,
    object_save_path: str,
    config_save_path: str
) -> None:

    image = cv2.imread(reference_image_path)
    if image is None:
        raise IOError("Không thể load ảnh gốc")

    # -------- Stage 1: Template ROI --------
    template_window = "Select TEMPLATE ROI"
    template_roi = cv2.selectROI(
        template_window,
        image,
        showCrosshair=True,
        fromCenter=False
    )
    cv2.destroyWindow(template_window)

    tx, ty, tw, th = template_roi
    if tw == 0 or th == 0:
        raise ValueError("Template ROI không hợp lệ")

    template = image[ty:ty + th, tx:tx + tw]
    os.makedirs(os.path.dirname(template_save_path), exist_ok=True)
    cv2.imwrite(template_save_path, template)

    # -------- Stage 2: Object ROI --------
    object_window = "Select OBJECT ROI"
    object_roi = cv2.selectROI(
        object_window,
        template,
        showCrosshair=True,
        fromCenter=False
    )
    cv2.destroyWindow(object_window)

    ox, oy, ow, oh = object_roi
    if ow == 0 or oh == 0:
        raise ValueError("Object ROI không hợp lệ")

    object_template = template[oy:oy + oh, ox:ox + ow]
    os.makedirs(os.path.dirname(object_save_path), exist_ok=True)
    cv2.imwrite(object_save_path, object_template)

    config = {
        "template_size": [tw, th],
        "object_relative_roi": [ox, oy, ow, oh],
        "object_size": [ow, oh]
    }

    os.makedirs(os.path.dirname(config_save_path), exist_ok=True)
    with open(config_save_path, "w") as f:
        json.dump(config, f, indent=4)

    print("[INFO] Template & object saved successfully")

PIXEL_DIFF_THRESHOLD = 25      # ngưỡng khác biệt pixel
MAX_DEFECT_PIXELS = 50 

def inspect_object_using_relative_mapping(
    image_path: str,
    template_path: str,
    object_template_path: str,
    config_path: str,
    search_margin: int = 10,
    threshold: float = 0.8
) -> bool:

    image = cv2.imread(image_path)
    template = cv2.imread(template_path)
    object_template = cv2.imread(object_template_path)

    if image is None or template is None or object_template is None:
        raise IOError("Không thể load ảnh")

    with open(config_path, "r") as f:
        config = json.load(f)

    rel_x, rel_y, ow, oh = config["object_relative_roi"]
    th, tw = template.shape[:2]
    obj_h, obj_w = object_template.shape[:2]

    # -------- Step 1: match template --------
    result = cv2.matchTemplate(
        image,
        template,
        cv2.TM_CCORR_NORMED
    )

    _, max_val, _, max_loc = cv2.minMaxLoc(result)

    if max_val < threshold:
        print("[INFO] Template not found")
        return False

    tx, ty = max_loc

    # -------- Step 2: expected object position --------
    ox_expected = tx + rel_x
    oy_expected = ty + rel_y

    # -------- Step 3: define search window --------
    sx1 = max(0, ox_expected - search_margin)
    sy1 = max(0, oy_expected - search_margin)
    sx2 = min(image.shape[1], ox_expected + ow + search_margin)
    sy2 = min(image.shape[0], oy_expected + oh + search_margin)

    search_region = image[sy1:sy2, sx1:sx2]

    # -------- Step 4: match object inside search window --------
    object_result = cv2.matchTemplate(
        search_region,
        object_template,
        cv2.TM_CCOEFF_NORMED
    )

    _, obj_max_val, _, obj_max_loc = cv2.minMaxLoc(object_result)

    if obj_max_val < threshold:
        print("[INFO] Object not found in search window")
        return False

    # -------- Step 5: object real position --------
    ox_real = sx1 + obj_max_loc[0]
    oy_real = sy1 + obj_max_loc[1]

    dx = ox_real - ox_expected
    dy = oy_real - oy_expected

    print(f"[INFO] Object offset: dx={dx}, dy={dy}")
    print(f"[INFO] Object score: {obj_max_val:.4f}")

    # -------- Visualization --------
    output = image.copy()

    # -------- Step 6: Pixel difference inspection --------
    test_roi = image[
        oy_real:oy_real + obj_h,
        ox_real:ox_real + obj_w
    ]

    # Safety check
    if test_roi.shape[:2] != object_template.shape[:2]:
        print("[ERROR] ROI size mismatch")
        return False

    # Convert to grayscale
    test_gray = cv2.cvtColor(test_roi, cv2.COLOR_BGR2GRAY)
    golden_gray = cv2.cvtColor(object_template, cv2.COLOR_BGR2GRAY)

    # Absolute difference
    diff = cv2.absdiff(test_gray, golden_gray)

    # Threshold to binary
    _, diff_binary = cv2.threshold(
        diff,
        PIXEL_DIFF_THRESHOLD,
        255,
        cv2.THRESH_BINARY
    )

    # Count defect pixels
    defect_pixel_count = cv2.countNonZero(diff_binary)

    is_pass = defect_pixel_count <= MAX_DEFECT_PIXELS

    print(f"[INFO] Defect pixels: {defect_pixel_count}")
    print(f"[INFO] Inspection result: {'PASS' if is_pass else 'FAIL'}")
    
        # -------- Visualization --------
    overlay = output.copy()

    defect_mask = cv2.cvtColor(diff_binary, cv2.COLOR_GRAY2BGR)
    defect_mask[:, :, 1:] = 0  # giữ kênh RED

    overlay[
        oy_real:oy_real + obj_h,
        ox_real:ox_real + obj_w
    ] = cv2.addWeighted(
        overlay[oy_real:oy_real + obj_h, ox_real:ox_real + obj_w],
        1.0,
        defect_mask,
        0.7,
        0
    )

    status_text = "PASS" if is_pass else "FAIL"
    color = (0, 255, 0) if is_pass else (0, 0, 255)

    cv2.rectangle(
        overlay,
        (ox_real, oy_real),
        (ox_real + obj_w, oy_real + obj_h),
        color,
        2
    )

    cv2.putText(
        overlay,
        f"{status_text} | Defect pixels: {defect_pixel_count}",
        (30, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        color,
        2
    )

    cv2.imshow("Inspection Result", overlay)
    cv2.imshow("Difference Binary Map", diff_binary)

    cv2.waitKey(0)
    cv2.destroyAllWindows()

    return True

from tkinter import Tk, filedialog

def select_inspection_image():
    """
    Open native file dialog to select inspection image.
    Return image path or None if user cancels.
    """
    root = Tk()
    root.withdraw()  # không hiển thị cửa sổ Tk
    root.attributes("-topmost", True)

    image_path = filedialog.askopenfilename(
        title="Select inspection image",
        filetypes=[
            ("Image files", "*.png *.jpg *.jpeg *.bmp"),
            ("All files", "*.*")
        ]
    )

    root.destroy()

    if image_path == "":
        return None

    return image_path


if __name__ == "__main__":

    reference_image = r"D:\personalProject\FPC_Trace_V2\dataset\clean.jpg"
    # inspection_image = r"D:\personalProject\FPC_Trace_V2\dataset\error2.jpg"

    template_path = r"D:\personalProject\FPC_Trace_V2\dataset\template.png"
    object_path = r"D:\personalProject\FPC_Trace_V2\dataset\object.png"
    config_path = r"D:\personalProject\FPC_Trace_V2\dataset\template_config.json"

    # -------- Stage 1: chọn template + object --------
    select_template_and_object(
        reference_image_path=reference_image,
        template_save_path=template_path,
        object_save_path=object_path,
        config_save_path=config_path
    )

    # -------- Stage 2: inspect object theo tọa độ tương đối --------
    while True:
        inspection_image = select_inspection_image()

        if inspection_image is None:
            print("[INFO] User cancelled. Exit program.")
            break

        inspect_object_using_relative_mapping(
            image_path=inspection_image,
            template_path=template_path,
            object_template_path=object_path,
            config_path=config_path,
            threshold=0.8
        )

