import os
import time
import threading
from typing import Dict, List, Optional, Tuple, Set
from enum import Enum, auto
import queue
from Image_processing import ImageHandler
from Create_image_queue import image_queue_part_1, image_queue_part_2

image_handler = ImageHandler()

class CycleState(Enum):
    WAIT_A = auto()
    WAIT_ID = auto()
    WAIT_B = auto()
    DONE = auto()

class global_vars:
    CycleState = CycleState.WAIT_A

    cam1_images: List[str] = []
    cam2_images: List[str] = []

class ImageMonitor:

    # Theo dõi ảnh mới nhất trong 1 folder.

    def __init__(self, folder_path: str):
        self.folder_path = folder_path
        self.last_mtime_ns: int = 0  # Biến lưu thời gian sửa đổi của ảnh mới nhất (tính bằng nano giây)
        self.initialized: bool = False
        self._initialize_baseline()

    def _initialize_baseline(self) -> None:
        max_mtime = 0

        for entry in os.scandir(self.folder_path):
            if not entry.is_file():
                continue

            if not entry.name.lower().endswith(
                ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp')
            ):
                continue
            mtime = entry.stat().st_mtime_ns
            if mtime > max_mtime:
                max_mtime = mtime

        self.last_mtime_ns = max_mtime
        self.initialized = True

    def check_new_image(self) -> Optional[str]:
        latest_file = None
        latest_time = self.last_mtime_ns  # Lấy thời gian của ảnh mới nhất trước đó

        if not self.initialized:
            self._initialize_baseline()
            return None
        
        for entry in os.scandir(self.folder_path):
            if not entry.is_file():
                print(f"[DEBUG] Found entry: {entry.name}")
                continue

            if not entry.name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp')):
                continue

            mtime = entry.stat().st_mtime_ns # Lấy thời gian sửa đổi với độ chính xác nano giây
            # So sánh với ảnh mới nhất hiện tại
            if mtime > latest_time:
                latest_time = mtime
                latest_file = entry.path

        # Nếu tìm thấy file mới hơn
        if latest_file:
            print(f"[RESULT] Latest image: {latest_file}")
            self.last_mtime_ns = latest_time

        return latest_file # Trả về đường dẫn ảnh mới nhất hoặc None nếu không có ảnh mới

class IDMonitor:
    # Theo dõi file id.txt, chỉ đọc khi file thay đổi.

    def __init__(self, id_file_path: str):
        self.id_file_path = id_file_path
        self.last_mtime_ns: int = 0

    def check_new_id(self) -> Optional[str]:
        if not os.path.exists(self.id_file_path):
            return None

        stat = os.stat(self.id_file_path)
        if stat.st_mtime_ns <= self.last_mtime_ns:
            return None

        self.last_mtime_ns = stat.st_mtime_ns

        with open(self.id_file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        if not lines:
            return None
        
        # Trả về dòng cuối cùng (bỏ khoảng trắng đầu/cuối)
        return lines[-1].strip()

class ImageCycleCollector:
    # Gom ảnh theo chu kỳ:
    # - Folder A: 4 ảnh
    # - Folder B: 4 ảnh

    def __init__(self):
        self.cam1_images: List[str] = []
        self.cam2_images: List[str] = []

        self._count_a = 0
        self._count_b = 0

        global_vars.CycleState = CycleState.WAIT_A

    def add_image_a(self, image_path: str) -> None:
        if global_vars.CycleState != CycleState.WAIT_A:
            return
        self._count_a += 1
        print(f"[DEBUG] add_image_a called, count_a: {self._count_a}", flush=True)

        if self._count_a <= 2:
            self.cam1_images.append(image_path)

            image_queue_part_1.enqueue(image_path)
            print(f"[A] -> Cam1: {image_path}", flush=True)

        elif self._count_a <= 4:
            self.cam2_images.append(image_path)

            image_queue_part_2.enqueue(image_path)
            print(f"[A] -> Cam2: {image_path}", flush=True)

        if self._count_a == 4:
            global_vars.CycleState = CycleState.WAIT_ID
            print("[STATE] WAIT_ID")

    def add_id(self, id_value: str) -> None:
        if global_vars.CycleState != CycleState.WAIT_ID:
            return

        if len(self.cam1_images) == 2:
            self.cam1_images.append(id_value)
            print(f"[ID] -> Cam1: {id_value}")

        elif len(self.cam2_images) == 2:
            self.cam2_images.append(id_value)
            print(f"[ID] -> Cam2: {id_value}")

        if len(self.cam1_images) == 3 and len(self.cam2_images) == 3:
            global_vars.CycleState = CycleState.WAIT_B
            print("[STATE] WAIT_B")
            
    def add_image_b(self, image_path: str) -> None:
        if global_vars.CycleState != CycleState.WAIT_B:
            return
        self._count_b += 1

        if self._count_b <= 2:
            self.cam1_images.append(image_path)

            image_queue_part_1.enqueue(image_path)
            print(f"[B] -> Cam1: {image_path}")
            
        elif self._count_b <= 4:
            self.cam2_images.append(image_path)

            image_queue_part_2.enqueue(image_path)
            print(f"[B] -> Cam2: {image_path}")

        if self._count_b == 4:
            global_vars.CycleState = CycleState.DONE
            print(f"[STATE] DONE {global_vars.CycleState}")
    def is_cycle_complete(self) -> bool:
        return self._count_a >= 4 and self._count_b >= 4

    def fetch_and_reset(self) -> Tuple[List[str], List[str]]:

        # Lấy snapshot dữ liệu của 1 chu kỳ và reset collector.
        cam1_snapshot = self.cam1_images.copy()
        cam2_snapshot = self.cam2_images.copy()

        # Giải phóng bộ nhớ
        self.cam1_images.clear()
        self.cam2_images.clear()
        self._count_a = 0
        self._count_b = 0
        global_vars.CycleState = CycleState.WAIT_A

        return cam1_snapshot, cam2_snapshot

    def reset_cycle(self) -> None:
        print("[CYCLE] Completed. Reset for next cycle.")
        self._count_a = 0
        self._count_b = 0

class DayFolderManager:
    def __init__(self, cam_root_path: str):
        self.cam_root_path: str = cam_root_path

        self._active_folder: Optional[str] = None

    def _get_latest_folder(self) -> Optional[str]:
        """
        Trả về tên folder mới nhất dựa trên mtime,
        chỉ dùng để chọn folder, không dùng để trigger switch liên tục.
        """
        try:
            latest_folder: Optional[str] = None
            latest_mtime_ns: int = -1

            for entry in os.scandir(self.cam_root_path):
                if not entry.is_dir():
                    continue

                mtime_ns = entry.stat().st_mtime_ns

                if mtime_ns > latest_mtime_ns:
                    latest_mtime_ns = mtime_ns
                    latest_folder = entry.name

            return latest_folder

        except OSError:
            return None

    def update(self) -> bool:
        """
        Return True CHỈ khi folder active THAY ĐỔI TÊN.
        """
        latest_folder = self._get_latest_folder()

        if latest_folder is None:
            return False

        # Lần đầu
        if self._active_folder is None:
            self._active_folder = latest_folder
            return True

        # Folder mới thật sự (name khác)
        if latest_folder != self._active_folder:
            self._active_folder = latest_folder
            return True
        # Vẫn folder cũ → KHÔNG switch
        return False

    def get_active_folder_path(self) -> Optional[str]:
        if self._active_folder is None:
            return None

        return os.path.join(self.cam_root_path, self._active_folder)
    
class RootFolderMonitor:
    def __init__(self, cam1_root: str, cam2_root: str):
        print(f"[SYSTEM] Initializing RootFolderMonitor")
        print(f"[SYSTEM] Cam1 Root: {cam1_root}")
        print(f"[SYSTEM] Cam2 Root: {cam2_root}")

        self.cam1_manager = DayFolderManager(cam1_root)
        self.cam2_manager = DayFolderManager(cam2_root)

        self.image_monitor_a: Optional[ImageMonitor] = None
        self.image_monitor_b: Optional[ImageMonitor] = None

        self.id_monitor: Optional[IDMonitor] = None
        self.image_collector = ImageCycleCollector()
        self.allow_image_scan = True
        self.stop_event = threading.Event()

    def stop(self):
        self.stop_event.set()

    def _switch_cam1(self, folder_path: str):
        print(f"[INFO] Cam1 switch to {folder_path}")
        self.image_monitor_a = ImageMonitor(folder_path)

    def _switch_cam2(self, folder_path: str):
        print(f"[INFO] Cam2 switch to {folder_path}")
        self.image_monitor_b = ImageMonitor(folder_path)

        id_file = os.path.join(folder_path, "id.txt")
        self.id_monitor = IDMonitor(id_file)

    def run(self):
        print("[SYSTEM] Root Folder Monitor Started")

        while not self.stop_event.is_set():
            # --- Cam1 ---
            if self.cam1_manager.update():
                cam1_path = self.cam1_manager.get_active_folder_path()
                if cam1_path:
                    self._switch_cam1(cam1_path)

            # --- Cam2 ---
            if self.cam2_manager.update():
                cam2_path = self.cam2_manager.get_active_folder_path()
                if cam2_path:
                    self._switch_cam2(cam2_path)

            # --- Scan images ---
            if self.image_monitor_a:
                image_a = self.image_monitor_a.check_new_image()
                if image_a:
                    self.image_collector.add_image_a(image_a)

            if self.id_monitor:
                new_id = self.id_monitor.check_new_id()
                if new_id:
                    self.image_collector.add_id(new_id)

            if self.image_monitor_b:
                image_b = self.image_monitor_b.check_new_image()
                if image_b:
                    self.image_collector.add_image_b(image_b)

            # --- Check cycle ---
            if self.image_collector.is_cycle_complete():
                global_vars.cam1_images, global_vars.cam2_images = self.image_collector.fetch_and_reset()
                self.image_collector.reset_cycle()
            time.sleep(0.05)

# ROOT_FOLDER = r"D:\personalProject\FPC_Trace\root"
# ROOT_FOLDER_CAM1 = os.path.join(ROOT_FOLDER, "cam1")
# ROOT_FOLDER_CAM2 = os.path.join(ROOT_FOLDER, "cam2")

# if __name__ == "__main__":
#     ROOT_FOLDER = r"D:\personalProject\FPC_Trace\root"  

#     monitor = RootFolderMonitor(ROOT_FOLDER_CAM1, ROOT_FOLDER_CAM2)
#     monitor.run()
