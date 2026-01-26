from Create_image_queue import image_queue_part_1, image_queue_part_2
import cv2
import numpy as np
from PIL import Image, ImageFilter
from typing import List, Optional
import threading
import time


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
                # frame_1 = self._image_handler.resize_letterbox(frame_1, 480, 270)
                frame_1 = self.first_derivative(np.array(frame_1))
                cv2.imshow("Camera Group 1", frame_1)

            if frame_2 is not None:
                # frame_2 = self._image_handler.resize_letterbox(frame_2, 480, 270)
                frame_2 = self.first_derivative(np.array(frame_2))
                cv2.imshow("Camera Group 2", frame_2)

            # waitKey bắt buộc phải được gọi thường xuyên
            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.stop()

            time.sleep(0.005)  # tránh ăn CPU 100%

        cv2.destroyAllWindows()


