import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from PIL import ImageTk
from modbus_module import ModbusClientWrapper
from iniparser import IniConfigLoader
from FileSystemEventHandler import RootFolderMonitor, global_vars
from enum import Enum, auto
import time
from datetime import datetime
import threading
import os
import queue
from typing import List
from Image_processing import DisplayThread, ImageHandler

#
#
ROOT_FOLDER = r"D:\personalProject\FPC_Trace\root"
ROOT_FOLDER_CAM1 = os.path.join(ROOT_FOLDER, "cam1")
ROOT_FOLDER_CAM2 = os.path.join(ROOT_FOLDER, "cam2")

modbus = ModbusClientWrapper(".\config\config.ini")
iniparser = IniConfigLoader(".\config\config.ini")

class buttonEvent(Enum):
    STOP = auto()
    CONNECT = auto()

class stateModbus:

    DISCONNECTED = False
    CONNECTED = False
    READ_FAIL = False
    WRITE_FAIL = False

class idOfCam:
    id_1 = ""
    id_2 = ""

class pathImage:

    cam1_new_path: List[str] = []
    cam2_new_path: List[str] = []

    new_cam1_paths = []
    new_cam2_paths = []

    show_old_IMAGE_PATH_1 = None
    show_old_IMAGE_PATH_2 = None

class mainUI:
    def __init__(self, app: ttk.Window):
        self.app = app
        self._setup_layout()
        self._create_header()
        self._create_tab()
        self._create_footer()
        self.update_state()
        self.on_new_image_1()
        self.on_new_image_2()
        
        self.canvases = [
            self.canvas1,
            self.canvas2,
            self.canvas3,
            self.canvas4,
        ]
        self.canvas_index = 0 
        self.tk_images = [None] * 4

        self.canvases_2 = [
            self.canvas5,
            self.canvas6,
            self.canvas7,
            self.canvas8,
        ]
        self.canvas_index_2 = 0 
        self.tk_images_2 = [None] * 4

    def _setup_layout(self):
        # Cấu hình grid cho root
        self.app.columnconfigure(0, weight=1)
        # self.app.columnconfigure(1, weight=5)

        self.app.rowconfigure(0, weight=0)  # header
        self.app.rowconfigure(1, weight=1)  # body
        self.app.rowconfigure(2, weight=0)  # footer
    def _create_header(self):
        self.header = ttk.Frame(self.app, padding=10)
        self.header.grid(row=0, column=0, columnspan=2, sticky="nsew")

        ttk.Label(
            self.header,
            text="FPC Trace Inspection System - Công ty TNHH Giải Pháp Công Nghệ LOTODA",
            font=("Segoe UI", 18,"bold")
        ).pack(anchor=W, side=LEFT)

    def _create_tab(self):
        self.left_panel = ttk.Frame(self.app, bootstyle=DARK, padding=10, relief="ridge")
        self.left_panel.grid(row=1, column=0, sticky="nsew")  # Đảm bảo có sticky

        # Config cho left_panel
        self.left_panel.columnconfigure(0, weight=1)
        self.left_panel.rowconfigure(0, weight=1)

        # Tạo Notebook
        nb = ttk.Notebook(self.left_panel, bootstyle="dark-tab")
        nb.grid(row=0, column=0, sticky="nsew")

        # ========== Tab Main ==========
        tab_main = ttk.Frame(nb)
        tab_main.columnconfigure(0, weight=1)
        tab_main.rowconfigure(0, weight=1)
        nb.add(tab_main, text="Main View")
        self._create_main_panel(tab_main)

        # ========== Tab Modbus ==========
        tab_modbus = ttk.Frame(nb)
        tab_modbus.columnconfigure(0, weight=0)
        tab_modbus.rowconfigure(0, weight=0)
        nb.add(tab_modbus, text='Modbus Config')
        self._modbus_config(tab_modbus)

        # ========== Tab Log ==========
        tab_log = ttk.Frame(nb)
        tab_log.columnconfigure(0, weight=1)
        tab_log.rowconfigure(0, weight=1)
        nb.add(tab_log, text="Logs")
        self._logs(tab_log)
        # ==============================
        tab_sample_template = ttk.Frame(nb)
        tab_sample_template.columnconfigure(0, weight=1)
        tab_sample_template.rowconfigure(0, weight=1)
        nb.add(tab_sample_template, text="Sample Template")
        self._create_sample_template(tab_sample_template)

    def _modbus_config(self, parent):
        self.ip_group = ttk.Labelframe(
            parent,
            text="Modbus Configuration",
            bootstyle=WARNING,
            padding=10
        )
        self.ip_group.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # Cấu hình grid
        self.ip_group.columnconfigure(0, weight=0)  # label
        self.ip_group.columnconfigure(1, weight=0)  # entry
        self.ip_group.rowconfigure((0,1,2,3), weight=0)
        self.ip_group.rowconfigure(4, weight=0)

        # Labels
        ttk.Label(self.ip_group, bootstyle=PRIMARY, text="Host").grid(
            row=0, column=0, sticky="nsew", padx=(0, 8), pady=4
        )
        ttk.Label(self.ip_group, bootstyle=WARNING, text="Port").grid(
            row=1, column=0, sticky="nsew", padx=(0, 8), pady=4
        )
        ttk.Label(self.ip_group, bootstyle=DANGER, text="Device ID").grid(
            row=2, column=0, sticky="nsew", padx=(0, 8), pady=4
        )

        # Entries
        self.entry_host = ttk.Entry(self.ip_group, bootstyle=DANGER)
        self.entry_host.grid(row=0, column=1, sticky="ew", pady=4)
        self.entry_host.insert(END, modbus._host)

        self.entry_port = ttk.Entry(self.ip_group, bootstyle=DANGER, width=8)
        self.entry_port.grid(row=1, column=1, sticky="w", pady=4)
        self.entry_port.insert(END, modbus._port)

        self.entry_device_id = ttk.Entry(self.ip_group, bootstyle=DANGER, width=8)
        self.entry_device_id.grid(row=2, column=1, sticky="w", pady=4)
        self.entry_device_id.insert(END, modbus._unit_id)

        # Buttons
        button_frame = ttk.Frame(self.ip_group)
        button_frame.grid(row=3, column=0, columnspan=2, pady=(20, 0))

        self.b_connect = ttk.Button(
            button_frame,
            text="Connect",
            width=12,
            bootstyle=(PRIMARY, OUTLINE),
            command=self.on_connect_button_pressed
        )
        self.b_connect.pack(side="left", padx=0)

        self.b_stop = ttk.Button(
            button_frame,
            text="Stop",
            width=12,
            bootstyle=(DANGER, OUTLINE),
            command=self.on_stop_button_pressed
        )
        self.b_stop.pack(side="left", padx=10)


    def _logs(self, parent):
        self.log_group = ttk.Labelframe(
            parent,
            text="Log",
            bootstyle=DANGER,
            padding=10
        )
        self.log_group.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # Grid configuration
        self.log_group.columnconfigure(0, weight=1)  # Text
        self.log_group.columnconfigure(1, weight=0)  # Scrollbar
        self.log_group.rowconfigure(0, weight=1)

        # Text widget
        self.txt = ttk.Text(
            self.log_group,
            wrap="word"
        )
        self.txt.grid(row=0, column=0, sticky="nsew")

        # Scrollbar
        scrollbar = ttk.Scrollbar(
            self.log_group,
            orient="vertical",
            command=self.txt.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Bind scrollbar
        self.txt.configure(yscrollcommand=scrollbar.set)

    def _create_main_panel(self, parent):
        VIDEO_WIDTH  = 480
        VIDEO_HEIGHT = 270

        self.main_panel = ttk.Frame(parent, padding=5, bootstyle=SUCCESS, relief="ridge")
        self.main_panel.grid(row=0, column=0, sticky="nsew")

        # Chỉ cần config 2 columns cho 2 groups
        self.main_panel.columnconfigure(0, weight=1)  # Column cho left_group
        self.main_panel.columnconfigure(1, weight=1)  # Column cho right_group
        self.main_panel.rowconfigure(0, weight=1)     # QUAN TRỌNG: phải config row

        # Tạo 2 groups chính
        self.left_group = ttk.Labelframe(
            self.main_panel,
            text="LEFT CAMERA GROUP",
            padding=5,
        )
        self.right_group = ttk.Labelframe(
            self.main_panel,
            text="RIGHT CAMERA GROUP",
            padding=5
        )

        # Đặt 2 groups vào column 0 và 1 (không phải 0 và 2)
        self.left_group.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.right_group.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)

        # Config grid cho left_group
        self.left_group.columnconfigure(0, weight=1)
        self.left_group.columnconfigure(1, weight=1)
        self.left_group.rowconfigure(0, weight=1)
        self.left_group.rowconfigure(1, weight=1)

        # Config grid cho right_group
        self.right_group.columnconfigure(0, weight=1)
        self.right_group.columnconfigure(1, weight=1)
        self.right_group.rowconfigure(0, weight=1)
        self.right_group.rowconfigure(1, weight=1)

        # Tạo các video groups
        self.video1_group = ttk.Labelframe(self.left_group, text="Image 1", bootstyle=PRIMARY, padding=5)
        self.video2_group = ttk.Labelframe(self.left_group, text="Image 2", bootstyle=PRIMARY, padding=5)
        self.video3_group = ttk.Labelframe(self.left_group, text="Image 3", bootstyle=PRIMARY, padding=5)
        self.video4_group = ttk.Labelframe(self.left_group, text="Image 4", bootstyle=PRIMARY, padding=5)
        
        self.video5_group = ttk.Labelframe(self.right_group, text="Image 5", bootstyle=PRIMARY, padding=5)
        self.video6_group = ttk.Labelframe(self.right_group, text="Image 6", bootstyle=PRIMARY, padding=5)
        self.video7_group = ttk.Labelframe(self.right_group, text="Image 7", bootstyle=PRIMARY, padding=5)
        self.video8_group = ttk.Labelframe(self.right_group, text="Image 8", bootstyle=PRIMARY, padding=5)

        # Đặt video groups vào left_group (lưới 2x2)
        self.video1_group.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.video2_group.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        self.video3_group.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.video4_group.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)

        # Đặt video groups vào right_group (lưới 2x2)
        self.video5_group.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.video6_group.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        self.video7_group.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.video8_group.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)

        # Tạo các canvas
        self.canvas1 = ttk.Canvas(
            self.video1_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
        )
        self.canvas1.pack(fill="both", expand=True)

        self.canvas2 = ttk.Canvas(
            self.video2_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black"
        )
        self.canvas2.pack(fill="both", expand=True)

        self.canvas3 = ttk.Canvas(
            self.video3_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black"
        )
        self.canvas3.pack(fill="both", expand=True)

        self.canvas4 = ttk.Canvas(
            self.video4_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black"
        )
        self.canvas4.pack(fill="both", expand=True)

        self.canvas5 = ttk.Canvas(
            self.video5_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black"
        )
        self.canvas5.pack(fill="both", expand=True)

        self.canvas6 = ttk.Canvas(
            self.video6_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black"
        )
        self.canvas6.pack(fill="both", expand=True)

        self.canvas7 = ttk.Canvas(
            self.video7_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black"
        )
        self.canvas7.pack(fill="both", expand=True)

        self.canvas8 = ttk.Canvas(
            self.video8_group,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black"
        )
        self.canvas8.pack(fill="both", expand=True)
    
    def _create_sample_template(self, parent):
        self.sample_template_group = ttk.Labelframe(
            parent,
            text="Sample Template",
            bootstyle=INFO,
            padding=10
        )
        self.sample_template_group.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # Cấu hình grid
        self.sample_template_group.columnconfigure(0, weight=1)
        self.sample_template_group.rowconfigure(0, weight=1)

        # Placeholder label
        placeholder_label = ttk.Label(
            self.sample_template_group,
            text="Sample Template Functionality Coming Soon...",
            font=("Segoe UI", 14),
            anchor="center"
        )
        placeholder_label.grid(row=0, column=0, sticky="nsew")


    def _create_footer(self):
        self.footer = ttk.Frame(self.app, padding=5)
        self.footer.grid(row=2, column=0, columnspan=2, sticky="ew")

        self.footer.columnconfigure(0, weight=1)
        self.footer.columnconfigure(1, weight=0)

        self.status_label = ttk.Label(self.footer, text="Status: IDLE", font=("bold"))
        self.status_label.grid(row=0, column=0, sticky="w")

        self.version = ttk.Label(self.footer, text="LOTODA v1.1.0 (Build 20260115)")
        self.version.grid(row=0, column=1, sticky="e")

    def write_modbus_config(self, host: str, port: str, device_id: str) -> None:
        iniparser.write_string("MODBUS", "host", host)
        iniparser.write_string("MODBUS", "port", port)
        iniparser.write_string("MODBUS", "device_id", device_id)

    # def update_status(self, status: str) -> None:
    #     self.status_label.config(text=f"Status: {status}")

    def update_status(self, status: str) -> None:
        self.app.after(0, self._update_status_ui, status)

    def _update_status_ui(self, status: str) -> None:
        self.status_label.config(text=f"Modbus Status: {status}")
        
    def on_stop_button_pressed(self) -> None:
        event = buttonEvent.STOP
        self.handle_event(event)

    def on_connect_button_pressed(self) -> None:
        event = buttonEvent.CONNECT
        self.handle_event(event)

    def handle_event(self, event: buttonEvent) -> None:
        if event == buttonEvent.STOP:
            print("Stop button pressed")
            modbus.disconnect()
        elif event == buttonEvent.CONNECT:
            print("Connect button pressed")
            modbus.disconnect()
            self.write_modbus_config(
                self.entry_host.get(),
                self.entry_port.get(),
                self.entry_device_id.get()
            )
            modbus.load_config()
            modbus.connect()

    def update_state(self):

        if stateModbus.CONNECTED:
            if stateModbus.READ_FAIL:
                self.update_status("READ ERROR")
            else:
                self.update_status("CONNECTED")
        else:
            self.update_status("DISCONNECTED")     

        self.app.after(100, self.update_state)

    def write_log(self, level: str, module: str, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")
        log_line = f"[{timestamp}] [{level}] [{module}] {message}"

        self.txt.insert(END, log_line + "\n")
        line_count = int(self.txt.index("end-1c").split(".")[0])
        if line_count > 200:
            self.txt.delete("1.0", "2.0")
        self.txt.see(END)

    def log_new_id1(self, id1):
        if id1 != idOfCam.id_1:
            self.left_group.configure(text="PART 1 ID - {}".format(id1))
            self.write_log(level="ID", module="Part 1", message=id1)
            idOfCam.id_1 = id1
            
    def log_new_id2(self, id2):
        if id2 != idOfCam.id_2:
            self.right_group.configure(text="PART 2 ID - {}".format(id2))
            self.write_log(level="ID", module="Part 2", message=id2)
            idOfCam.id_2 = id2

    def on_new_image_1(self) -> None:

        if global_vars.cam1_images:
            id1 = global_vars.cam1_images[2]
            self.log_new_id1(id1)
            pathImage.new_cam1_paths = [global_vars.cam1_images[0], global_vars.cam1_images[1], global_vars.cam1_images[3], global_vars.cam1_images[4]]
            global_vars.cam1_images.clear()

        if pathImage.new_cam1_paths:
            current_path = pathImage.new_cam1_paths[0]

            if current_path != pathImage.show_old_IMAGE_PATH_1:
                print(f"Show new image detected in cam 1: {current_path}")
                filename = os.path.split(current_path)
                self.write_log(level="INFO", module="Path 1", message="File Name {}".format(filename))

                image = image_handler.safe_open_image(current_path)
                image = image_handler.resize_letterbox(image, 480, 270)

                canvas = self.canvases[self.canvas_index]
                self.tk_images[self.canvas_index] = ImageTk.PhotoImage(image)

                canvas.delete("all")
                canvas.create_image(0, 0, anchor="nw",
                                    image=self.tk_images[self.canvas_index])

                self.canvas_index = (self.canvas_index + 1) % len(self.canvases)
                pathImage.show_old_IMAGE_PATH_1 = current_path
            pathImage.new_cam1_paths.pop(0)
        self.app.after(100, self.on_new_image_1)

    def on_new_image_2(self) -> None:

        if global_vars.cam2_images: #lấy dữ liệu từ global var xử lý ảnh xong add biến mới vào đây. 
            id2 = global_vars.cam2_images[2]
            self.log_new_id2(id2)
            pathImage.new_cam2_paths = [global_vars.cam2_images[0],global_vars.cam2_images[1] ,global_vars.cam2_images[3], global_vars.cam2_images[4]]
            global_vars.cam2_images.clear()

        if pathImage.new_cam2_paths:
            current_path = pathImage.new_cam2_paths[0]

            if current_path != pathImage.show_old_IMAGE_PATH_2:
                print(f"Show new image detected in cam 2: {current_path}")
                filename = os.path.split(current_path)
                self.write_log(level="INFO", module="Path 2", message="File Name {}".format(filename))

                image = image_handler.safe_open_image(current_path)
                image = image_handler.resize_letterbox(image, 480, 270)

                canvas = self.canvases_2[self.canvas_index_2]
                self.tk_images_2[self.canvas_index_2] = ImageTk.PhotoImage(image)

                canvas.delete("all")
                canvas.create_image(0, 0, anchor="nw",
                                    image=self.tk_images_2[self.canvas_index_2])

                self.canvas_index_2 = (self.canvas_index_2 + 1) % len(self.canvases_2)
                pathImage.show_old_IMAGE_PATH_2 = current_path
            pathImage.new_cam2_paths.pop(0)
        self.app.after(100, self.on_new_image_2)

def run_modbus(modbus: ModbusClientWrapper) -> None:
    last_reconnect_time = 0.0
    while True:
        try:
            connected = modbus.is_connected()
            # print(f"Modbus status {connected }")
            registers = modbus.read_holding_registers(0, 1)
            # print(f"Modbus registers: {registers}")
            if not connected and registers is None:
                stateModbus.CONNECTED = False
            else:
                stateModbus.CONNECTED = True
                
            if connected and registers is None:
                stateModbus.READ_FAIL = True
                print("Read modbus fail")

            if stateModbus.READ_FAIL:
                now = time.monotonic()
                if (now - last_reconnect_time) >= 5:
                    last_reconnect_time = now
                    modbus.connect()

            if connected and registers is not None:
                stateModbus.CONNECTED = True
                stateModbus.READ_FAIL = False

            time.sleep(0.1)

        except KeyboardInterrupt:
            print("Stream stopped by user")
        except Exception as exc:
            print(f"[Modbus] Runtime error: {exc}")
            stateModbus.CONNECTED = False
            time.sleep(1)

def main_app():
    try:
        app = ttk.Window(
            title="Circuit testing tool",
            themename="flatly",
            size=(1920, 1080)
        )
        mainUI(app)
        app.mainloop()
    except Exception as e:
        print(f"Error in main_app: {e}")


# monitor = RootFolderMonitor(ROOT_FOLDER_CAM1, ROOT_FOLDER_CAM2)
# monitor_thread = threading.Thread(
#     target=monitor.run,
#     name="RootFolderMonitorThread",
#     daemon=True
# )
# monitor_thread.start()

# modbus_thread = threading.Thread(
#     target=run_modbus,
#     args=(modbus, ),
#     daemon=True
# )
# modbus_thread.start()

if __name__ == "__main__":

    image_handler = ImageHandler()
    display_thread = DisplayThread(image_handler)

    # print("Starting image display thread...")
    # display_thread.start()
    main_app()
    try:
        while True:
            pass
    except KeyboardInterrupt:
        # modbus.stop()
        # monitor.stop()
        # monitor_thread.join()
        # modbus_thread.join()
        print("Program stopped cleanly")

