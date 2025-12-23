
from rcon.source import Client
import os, sys

IS_WINDOWS = sys.platform.startswith("win")

if IS_WINDOWS:
    import msvcrt
    try:
        import win32con
        import win32file
    except ImportError:  # pywin32 not installed
        win32con = None
        win32file = None

class Connection:
    """
    The class which wraps both the RCON connection and potentially a log file.<br>
    Mostly for internal use, but the `run` command is exposed.
    """

    def __init__(self, ip, port, pwd, log_file=None, silent=True, timeout: int=1000):
        self.__ip__ = ip
        self.__port__ = int(port)
        self.__pwd__ = pwd
        self.__silent__ = silent
        self.__timeout__ = timeout
        
        # Server logs
        self.__log_file_opened___ = False
        self.__log_file__ = None
        self.__log_file_path__ = None

        # RCON Connection
        self.__conn__ = None
        self.__attempt_connection__()

    def __attempt_connection__(self):
        try:
            if self.__conn__:
                self.__conn__.close()

            self.__conn__ = Client(self.__ip__, self.__port__, passwd=self.__pwd__)
            self.__conn__.timeout = self.__timeout__ / 1000
            self.__conn__.__enter__()
            self.__connected__ = True
        except:
            self.__connected__ = False
            
    def __is_connected__(self) -> bool:
        try:
            self.__conn__.run("help")
            self.__connected__ = True
            return True
        except Exception:
            self.__connected__ = False
            return False
     
    def __enter__(self):
        if not self.__silent__:
            print("RCON connection opened.")
        return self
 
    def __exit__(self, a, b, c):
        if not self.__silent__:
            print("RCON connection closed.")
        self.__conn__.close()
        self.__close_log_file__()
        return self
        

    def __log_file_exists__(self) -> bool:
        if not IS_WINDOWS:
            return False
        if win32file is None:
            print("MinecraftFancyLib: **pywin32 is required for log tailing on Windows**")
        
        return self.__log_file_path__ and os.path.exists(self.__log_file_path__) and os.path.isfile(self.__log_file_path__)

    def __log_file_connected__(self) -> bool:
        if not IS_WINDOWS:
            return False
        if win32file is None:
            print("MinecraftFancyLib: **pywin32 is required for log tailing on Windows**")
        
        try:
            return self.__log_file__ and self.__log_file__.readable()
        except: return False

    def __close_log_file__(self) -> bool:
        if not IS_WINDOWS:
            return False
        if win32file is None:
            print("MinecraftFancyLib: **pywin32 is required for log tailing on Windows**")
        
        if self.__log_file_opened___:
            try:
                self.__log_file__.close()
                if not self.__silent__:
                    print("Server logs closed.")
        
                self.__log_file_opened___ = False
                self.__log_file__ = None
                return True
            except: return False

    def __connect_log_file__(self, new_log_file = None) -> bool:
        self.__close_log_file__()
        if new_log_file:
            self.__log_file_path__ = new_log_file

        if not IS_WINDOWS:
            return False
        if win32file is None:
            print("MinecraftFancyLib: **pywin32 is required for log tailing on Windows**")
        
        try:
            ### CHATGPT CODE
            h = win32file.CreateFile(
                self.__log_file_path__,
                win32con.GENERIC_READ,
                win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
                None,
                win32con.OPEN_EXISTING,
                win32con.FILE_ATTRIBUTE_NORMAL,
                None,
            )
            # Wrap the HANDLE as a Python file object
            fd = msvcrt.open_osfhandle(int(h.Detach()), os.O_RDONLY)

            self.__log_file_opened___ = True
            self.__log_file__ = os.fdopen(fd, "rb", buffering=0)
            ###
            return True
        except Exception as e:
            if not self.__silent__:
                print(f"Could not open log file: '{e}'")
            self.__log_file__ = None
            self.__log_file_opened___ = False
            return False
        
    def __log_file_seek__(self, pos: int, whence: int = 0):
        if not IS_WINDOWS:
            return False
        if win32file is None:
            print("MinecraftFancyLib: **pywin32 is required for log tailing on Windows**")
        
        if self.__log_file__:
            return self.__log_file__.seek(pos, whence)

    def run(self, command: list[str]|str) -> list[str]|str:
        """
        Runs the single or list of commands and returns the output of every command
        """
        if type(command) == str:
            return self.__conn__.run(command)
        else:
            returns = []
            for specific_command in command:
                returns.append(self.__conn__.run(specific_command))
            return returns

        
