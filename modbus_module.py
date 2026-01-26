import time
from pyModbusTCP.client import ModbusClient
from iniparser import IniConfigLoader
from typing import List, Optional
import threading

class ModbusClientWrapper:
    def __init__(
        self,
        config_file
    ):
        self._client = None
        self.config_loader = IniConfigLoader(config_file)
        self.stop_event = threading.Event()
        self.load_config()
        self.connect()

    def stop(self):
        self.stop_event.set()

    def load_config(self):
        print("Loading Modbus configuration...")
        self.config_loader.reload()
        self._host = self.config_loader.readString("MODBUS", "host")
        self._port = self.config_loader.readInt("MODBUS", "port")
        self._unit_id = self.config_loader.readInt("MODBUS", "device_id")
    # -------------------------
    # Connection
    # -------------------------
    def connect(self) -> bool:
        print(f"Connecting to Modbus at {self._host}:{self._port}...")
        self._client = ModbusClient(
            host=self._host,
            port=self._port,
            unit_id=self._unit_id,
            auto_open=False,
            auto_close=False,
            timeout=3
        )

        try:
            return self._client.open()
        except Exception:
            self._client = None
            return False
    
    def disconnect(self):
        if self._client:
            try:
                self._client.close()
            finally:
                self._client = None

    def is_connected(self) -> bool:
        return self._client is not None and self._client.is_open
    # -------------------------
    # Holding Register
    # -------------------------
    def read_holding_registers(
        self,
        address: int,
        count: int
    ) -> Optional[List[int]]:
        if not self.is_connected():
            self._client = None
            return None

        try:
            return self._client.read_holding_registers(address, count)
        except Exception:
            return None

    def write_single_register(
        self,
        address: int,
        value: int
    ) -> bool:
        if not self.is_connected():
            self._client = None
            return False

        try:
            return self._client.write_single_register(address, value)
        except Exception:
            return False

    def write_multiple_registers(
        self,
        address: int,
        values: List[int]
    ) -> bool:
        if not self.is_connected():
            self._client = None
            return False

        try:
            return self._client.write_multiple_registers(address, values)
        except Exception:
            return False

    # -------------------------
    # Coil
    # -------------------------
    def read_coils(
        self,
        address: int,
        count: int
    ) -> Optional[List[bool]]:
        if not self.is_connected():
            self._client = None
            return None

        try:
            return self._client.read_coils(address, count)
        except Exception:
            return None

    def write_single_coil(
        self,
        address: int,
        value: bool
    ) -> bool:
        if not self.is_connected():
            self._client = None
            return False

        try:
            return self._client.write_single_coil(address, value)
        except Exception:
            return False

    def write_multiple_coils(
        self,
        address: int,
        values: List[bool]
    ) -> bool:
        if not self.is_connected():
            self._client = None
            return False

        try:
            return self._client.write_multiple_coils(address, values)
        except Exception:
            return False
