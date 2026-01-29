from Create_image_queue import image_queue_part_1, image_queue_part_2
import cv2
import numpy as np
from PIL import Image, ImageFilter
from typing import List, Optional
import threading
import time
import json

class FrameData:
    image_1 = None
    image_2 = None

class ImageHandler:
    def __init__(self):
        self._image_queue_part_1 = image_queue_part_1
        self._image_queue_part_2 = image_queue_part_2

    def dequeue_part_1(self) -> Optional[np.ndarray]:
        return self._read_next_image(self._image_queue_part_1)

    def dequeue_part_2(self) -> Optional[np.ndarray]:
        return self._read_next_image(self._image_queue_part_2)

    def _read_next_image(self, queue) -> Optional[np.ndarray]:
        image_path = queue.dequeue()
        if not image_path:
            return None

        try:
            image = self.safe_open_image(image_path)
            return image
        except (PermissionError, OSError):
            return None

    def safe_open_image(self, path, retry=10, delay=0.1):
        for _ in range(retry):
            try:
                return Image.open(path)
            except PermissionError:
                time.sleep(delay)
        raise PermissionError(f"File still locked: {path}")

    def resize_letterbox(self,
        image: Image.Image,
        target_w: int = 480,
        target_h: int = 270,
        bg_color=(255, 255, 255)
    ) -> Image.Image:

        src_w, src_h = image.size

        scale = min(target_w / src_w, target_h / src_h)

        new_w = int(src_w * scale)
        new_h = int(src_h * scale)

        resized = image.resize((new_w, new_h), Image.LANCZOS)

        canvas = Image.new("RGB", (target_w, target_h), bg_color)

        offset_x = (target_w - new_w) // 2
        offset_y = (target_h - new_h) // 2

        canvas.paste(resized, (offset_x, offset_y))

        canvas = canvas.filter(ImageFilter.UnsharpMask(
            radius=1.0,
            percent=120,
            threshold=3
        ))
        return canvas
    
print("Starting image display...")

class DisplayThread(threading.Thread):
    def __init__(self, image_handler):
        super().__init__(daemon=True)
        self._image_handler = image_handler
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()

    def first_derivative(self, img: np.ndarray) -> np.ndarray:
        laplacian = cv2.Laplacian(img, cv2.CV_64F)
        # Convert to uint8
        laplacian_abs = cv2.convertScaleAbs(laplacian)
        blur = cv2.GaussianBlur(laplacian_abs, (5, 5), 1.4)
 
        # Apply Canny Edge Detector
        edges = cv2.Canny(blur, threshold1=100, threshold2=200)
        image = cv2.resize(edges, (1280, 720))
        return image
    
    def run(self):
        while not self._stop_event.is_set():
            frame_1 = self._image_handler.dequeue_part_1()
            frame_2 = self._image_handler.dequeue_part_2()

            if frame_1 is not None:
                frame_1 = self._image_handler.resize_letterbox(frame_1, 1920, 1080)
                frame_1_np = np.array(frame_1)
                frame_1_result_resize = crop_and_display_rois_from_config(image=frame_1_np, 
                                                                            config_path=r"D:\personalProject\FPC_Trace_V2\roi\roi_config.json",
                )
                frame_1_result_resize = Image.fromarray(frame_1_result_resize)
                FrameData.image_1 = self._image_handler.resize_letterbox(frame_1_result_resize, 640, 360)

            
            if frame_2 is not None:
                frame_2 = self._image_handler.resize_letterbox(frame_2, 1920, 1080)
                frame_2_np = np.array(frame_2)
                frame_2_result_resize = crop_and_display_rois_from_config(image=frame_2_np, 
                                                                            config_path=r"D:\personalProject\FPC_Trace_V2\roi\roi_config.json",
                )
                frame_1_result_resize = Image.fromarray(frame_2_result_resize)
                FrameData.image_2 = self._image_handler.resize_letterbox(frame_2_result_resize, 640, 360)

            time.sleep(0.005)  # tránh ăn CPU 100%

        # cv2.destroyAllWindows()

def crop_and_display_rois_from_config(
    image: np.ndarray,
    config_path: str
) -> None:

    # ---------- Load config ----------
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # ---------- Process detect_roi ----------
    detect_roi = config.get("detect_roi")
    if detect_roi is None:
        raise KeyError("detect_roi not found in config")

    dx1 = int(detect_roi["x_min"])
    dy1 = int(detect_roi["y_min"])
    dx2 = int(detect_roi["x_max"])
    dy2 = int(detect_roi["y_max"])

    detect_roi_image = image[dy1:dy2, dx1:dx2].copy()

    if detect_roi_image.size == 0:
        raise ValueError("detect_roi crop failed")

    # ---------- Process object_roi ----------
    object_roi = config.get("object_roi")
    if object_roi is None:
        raise KeyError("object_roi not found in config")

    ox1 = int(object_roi["x_min"])
    oy1 = int(object_roi["y_min"])
    ox2 = int(object_roi["x_max"])
    oy2 = int(object_roi["y_max"])

    object_roi_image = image[oy1:oy2, ox1:ox2].copy()

    if object_roi_image.size == 0:
        raise ValueError("object_roi crop failed")

    found, bbox, score, image_matching = find_object_in_detect_roi(
    detect_roi_image=detect_roi_image,
    object_template=object_roi_image,
    threshold=0.8,
    debug=True
    )

    if found:
        print(f"[INFO] Object found at {bbox}, score={score:.4f}")
    else:
        print(f"[INFO] Object NOT found, score={score:.4f}")
    return image_matching

def find_object_in_detect_roi(
    detect_roi_image: np.ndarray,
    object_template: np.ndarray,
    threshold: float = 0.8,
    debug: bool = False
) -> tuple[bool, tuple[int, int, int, int], float]:


    # ---------- Convert to grayscale ----------
    detect_gray = cv2.cvtColor(detect_roi_image, cv2.COLOR_BGR2GRAY)
    template_gray = cv2.cvtColor(object_template, cv2.COLOR_BGR2GRAY)

    dh, dw = detect_gray.shape[:2]
    th, tw = template_gray.shape[:2]

    # ---------- Size validation ----------
    if dh < th or dw < tw:
        raise ValueError(
            f"Template larger than search image "
            f"(template={tw}x{th}, search={dw}x{dh})"
        )

    # ---------- Template matching ----------
    result = cv2.matchTemplate(
        detect_gray,
        template_gray,
        cv2.TM_CCOEFF_NORMED
    )

    _, max_val, _, max_loc = cv2.minMaxLoc(result)

    if debug:
        print(f"[DEBUG] Object match score: {max_val:.4f}")

    if max_val < threshold:
        return False, (0, 0, 0, 0), max_val

    # ---------- Bounding box ----------
    x_min = max_loc[0]
    y_min = max_loc[1]
    x_max = x_min + tw
    y_max = y_min + th

    # ---------- Debug visualization ----------
    if debug:
        vis = detect_roi_image.copy()
        cv2.rectangle(
            vis,
            (x_min, y_min),
            (x_max, y_max),
            (0, 255, 0),
            2
        )
        cv2.putText(
            vis,
            f"{max_val:.3f}",
            (x_min, y_min - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )
        # cv2.imshow("Object Matching Result", vis)
        # cv2.waitKey(0)
        # cv2.destroyAllWindows()

    return True, (x_min, y_min, x_max, y_max), max_val, vis






