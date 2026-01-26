import configparser
from pathlib import Path

class IniConfigLoader:
    def __init__(self, config_path):
        self._path = Path(config_path)
        self._config = configparser.ConfigParser()

        if not self._path.exists():
            raise FileNotFoundError(f"Config file not found {self._path}")
        
        self._config.read(self._path, encoding="utf-8")

    def reload(self):
        self._config.read(self._path, encoding="utf-8")

    def readString(self, section, key, default = ""):
        try:
            return self._config.get(section, key, fallback=default)
        except(configparser.NoSectionError, configparser.NoOptionError):
            return default
    def readInt(self, section, key, default = 0):
        try:
            return self._config.getint(section, key, fallback=default)
        except(ValueError, configparser.Error):
            return default
    def readFloat(self, section, key, default = 0.0):
        try:
            return self._config.getfloat(section,key, fallback=default)
        except(ValueError, configparser.Error):
            return default
    def readBool(self, section, key, default = False):
        try:
            return self._config.getboolean(section, key, default = False)
        except (ValueError, configparser.Error):
            return default
        
    def write_string(self, section, key, value):
        if not self._config.has_section(section):
            self._config.add_section(section)

        self._config.set(section, key, str(value))

        with open(self._path, "w", encoding="utf-8") as config_file:
            self._config.write(config_file)