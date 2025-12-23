
import re
import os, io
from datetime import datetime

from .Connection import Connection
from .Scoreboard import Scoreboard
from .Storage import Storage
from .Entity import Entity


class ServerVersion:

    def __init__(self, major, minor, changeset):
        self.__major__ = major
        self.__minor__ = minor
        self.__changeset__ = changeset


class Server:

    def __init__(self, ip, port, pwd, log_file: str|None=None, silent: bool=True, timeout: int=1000):
        self.__connection__ = Connection(ip, port, pwd, log_file, silent, timeout)
        self.__silent__ = silent
        
        self.__whitelist__ = None
        self.__banhammer__ = None
        self.__datapacks__ = None
        self.__gamerules__ = None
        self.__logs__ = None
        

    def __enter__(self):
        self.__connection__.__enter__()
        return self
 
    def __exit__(self, a, b, c):
        self.__connection__.__exit__(a, b, c)
        return self

    
    def is_connected(self):
        """
        Returns whether the server is available. Not sure what occurs if the server shuts down mid-connection, so use with care.
        """

        if not self.__connection__.__is_connected__():
            self.__connection__.__attempt_connection__()

        return self.__connection__.__connected__
        

    def run(self, command: list[str]|str) -> list[str]|str:
        """
        Runs the single or list of commands and returns the output of every command
        """
        return self.__connection__.run(command)
    
    
    __list_regex__ = r"^(There are (?P<COUNT>\d+) of a max of (?P<MAX_PLAYERS>\d+) players online: (?P<PLAYERS>.*))$"
    def get_players(self) -> list[str]:
        """
        Returns the list of current players
        """
        raw_message = self.__connection__.run("list")

        message_match = re.fullmatch(Server.__list_regex__, raw_message)

        if message_match["COUNT"] == "0":
            return []
        
        return message_match["PLAYERS"].split(", ")

    
    __op_regex__ = r"^(?P<FAILED>Nothing changed. The player already is an operator)|(?P<SUCCESS>Made (?P<NAME>.*) a server operator)$"
    def op(self, player: str):
        """
        Returns the player's name if they were opped. Returns false otherwise
        """
        raw_message = self.__connection__.run(f"op {player}")
        message_match = re.fullmatch(Server.__op_regex__, raw_message)

        if message_match["FAILED"]:
            return False

        if message_match["SUCCESS"]:
            return message_match["NAME"]
        
        raise Exception(f"Unknown op state. Server error message: {raw_message}")
        
    
    __deop_regex__ = r"^(?P<FAILED>Nothing changed. The player is not an operator)|(?P<SUCCESS>Made (?P<NAME>.*) no longer a server operator)$"
    def deop(self, player: str):
        """
        Returns the player's name if they were deopped. Returns false otherwise
        """
        raw_message = self.__connection__.run(f"deop {player}")
        message_match = re.fullmatch(Server.__deop_regex__, raw_message)

        if message_match["FAILED"]:
            return False

        if message_match["SUCCESS"]:
            return message_match["NAME"]
        
        raise Exception(f"Unknown deop state. Server error message: {raw_message}")
    
    
    __kick_regex__ = r"^(?P<FAILED>No player was found)|(?P<SUCCESS>Kicked (?P<NAME>.+): (?P<REASON>.*))+$"
    def kick(self, player: str):
        """
        Returns whether a player was kicked
        """
        raw_message = self.__connection__.run(f"kick {player}")
        message_match = re.fullmatch(Server.__kick_regex__, raw_message)

        if message_match["FAILED"]:
            return False

        if message_match["SUCCESS"]:
            return True
        
        raise Exception(f"Unknown kick state. Server error message: {raw_message}")
        
    
    __difficulty_regex__ = r"^The difficulty is (?P<DIFFICULTY>.*)$"
    @property
    def difficulty(self: str):
        """
        The current server difficulty
        """
        raw_message = self.__connection__.run("difficulty")
        message_match = re.fullmatch(Server.__difficulty_regex__, raw_message)

        return message_match["DIFFICULTY"].lower()
    
    __allowed_difficulties__ = ["peaceful", "easy", "normal", "hard"]
    @difficulty.setter
    def difficulty(self, difficulty: str):
        difficulty = difficulty.lower()

        if not difficulty in Server.__allowed_difficulties__:
            raise Exception(f"Unknown difficulty '{difficulty}'")
    
        self.__connection__.run(f"difficulty {difficulty}")

    
    __seed_regex__ = r"^Seed: \[(?P<SEED>\d+)\]$"
    @property
    def seed(self):
        """
        Gets the seed
        """
        raw_message = self.__connection__.run("seed")
        message_match = re.fullmatch(Server.__seed_regex__, raw_message)

        return message_match["SEED"]
    

    __version_regex__ = r"^Server version info:id = (?P<ID>.*)name = (?P<NAME>.*)data = (?P<DATA>.*)series = (?P<SERIES>.*)protocol = (?P<PROTOCOL>.*)build_time = (?P<BUILD_TIME>.*)pack_resource = (?P<PACK_RESOURCE>.*)pack_data = (?P<PACK_DATA>.*)stable = (?P<STABLE>.*)$"
    @property
    def version(self):
        """
        Gets the server version technical information
        """
        raw_message = self.__connection__.run("version")
        message_match = re.fullmatch(Server.__version_regex__, raw_message)
        
        splt = message_match["ID"].split(".")
        version = ServerVersion(int(splt[0]), int(splt[1]), int(splt[2]))

        return {
            "id": message_match["ID"],
            "name": message_match["NAME"],
            "data": message_match["DATA"],
            "series": message_match["SERIES"],
            "protocol": message_match["PROTOCOL"],
            "build_time": message_match["BUILD_TIME"],
            "pack_resource": message_match["PACK_RESOURCE"],
            "pack_data": message_match["PACK_DATA"],
            "stable": message_match["STABLE"],
            "version": version
        }


    __transfer_split_regex__ = r"(Transferring )|( to )"
    __transfer_removals__ = ['', None, "Transferring ", " to "]
    def transfer(self, selector: str, ip: str, port: int = None):
        """
        Transfers matching players to the target IP
        """
        if port:
            port = " " + port
        else:
            port = ""
        
        raw_message = self.__connection__.run(f"execute as {selector} run transfer {ip}{port}")

        splt = [x for x in re.split(Server.__transfer_split_regex__, raw_message) if not x in Server.__transfer_removals__][::2]

        return splt


    __forceload_query_regex__ = r"^(?P<FAILED>No force loaded chunks were found in (?P<FAILED_DIMENSION>.*))|(?P<MULTIPLE_SUCCESS>(?P<COUNT>\d+) force loaded chunks were found in (?P<MULTIPLE_SUCCESS_DIMENSION>.*) at: (?P<MULTIPLE_POSITIONS>(\[-?\d, -?\d\](, )?)+))+|(?P<SUCCESS>A force loaded chunk was found in (?P<SUCCESS_DIMENSION>.*) at: (?P<POSITIONS>(\[-?\d, -?\d\](, )?)+))$"
    def forceload_query(self):
        """
        Returns the dimension name and a list of tuples of all forceloaded chunks
        """
        raw_message = self.__connection__.run("forceload query")
        message_match = re.fullmatch(Server.__forceload_query_regex__, raw_message)

        if message_match["FAILED"]:
            return message_match["FAILED_DIMENSION"], []
        
        
        access_prefix = ""
        if message_match["MULTIPLE_SUCCESS"]:
            access_prefix = "MULTIPLE_"
        if message_match[access_prefix + "SUCCESS"]:

            csv = message_match[access_prefix + "POSITIONS"].split(", ")
            index = 0
            first = 0
            which = 0
            coll = []
            while index < len(csv):
                if which == 0:
                    which = 1
                    first = csv[index][1:]
                elif which == 1:
                    which = 0
                    second = csv[index][:-1]
                    coll.append((int(first), int(second)))
                index += 1
            
            return message_match[access_prefix + "SUCCESS_DIMENSION"], coll
        
        raise Exception(f"Unknown forceload query state. Server error message: {raw_message}")
        

    __forceload_add_regex__ = r"^(?P<FAILED>No chunks were marked for force loading)|(?P<SUCCESS>[^N].*)$"
    def forceload_add(self, start: tuple[int, int], end: tuple[int, int]|None = None, relative: bool = False):
        """
        Returns whether the chunk was successfully forceloaded
        """
        prefix = ""
        if relative:
            prefix = "~"
        
        start = f"{prefix}{start[0]} {prefix}{start[1]}"

        if end:
            end = f" {prefix}{end[0]} {prefix}{end[1]}"
        else:
            end = ""


        raw_message = self.__connection__.run(f"forceload add {start}{end}")
        message_match = re.fullmatch(Server.__forceload_add_regex__, raw_message)

        if message_match["FAILED"]:
            return False
        
        return True


    __forceload_remove_regex__ = r"^(?P<FAILED>No chunks were removed from force loading)|(?P<ALL_FAILED>Unmarked all force loaded chunks in (?P<ALL_FAILED_DIMENSION>.*))|(?P<SUCCESS>[^N].*)$"
    def forceload_remove(self, start: tuple[int, int]|None, end: tuple[int, int]|None = None, relative: bool = False):
        """
        Returns whether the chunks were successfully unmarked

        :parameter start: The starting coordinates to forceload. Leave as None to remove all regions.
        :parameter end: Optional. The end coordinates, defining a region to forceload
        :parameter relative: Optional. Whether the coordinates are relative. Prefixes all coordinates with '~'
        """
        overwrite = False
        if not start:
            overwrite = True
        
        prefix = ""
        if relative:
            prefix = "~"

        if end:
            end = f" {prefix}{end[0]} {prefix}{end[1]}"
        else:
            end = ""

        command = ""
        if overwrite:
            command = "forceload remove all"
        else:
            start = f"{prefix}{start[0]} {prefix}{start[1]}"
            command = f"forceload remove {start}{end}"
        
        raw_message = self.__connection__.run(command)
        message_match = re.fullmatch(Server.__forceload_remove_regex__, raw_message)

        if message_match["FAILED"]:
            return False
        
        return True
    

    @property
    def whitelist(self):
        """
        An abstraction of the server whitelist.
        """
        if not self.__whitelist__:
            self.__whitelist__ = Whitelist(self.__connection__, self.__silent__)
        return self.__whitelist__
    
    @property
    def ban(self):
        """
        An abstraction of the server ban mechanism.
        """
        if not self.__banhammer__:
            self.__banhammer__ = BanHammer(self.__connection__, self.__silent__)
        return self.__banhammer__
    
    @property
    def datapack(self):
        """
        An abstraction of all available datapacks within the server.
        """
        if not self.__datapacks__:
            self.__datapacks__ = Datapacks(self.__connection__, self.__silent__)
        return self.__datapacks__
    
    @property
    def gamerules(self):
        """
        Abstracts all gamerules in the server.<br><br>

        No intellisense for this class, but the gamerules can be accessed as fields, using both camelCase or snake_case. Ex:
        ```python
        gamerules: GameRules = ...
        gamerules.spawn_radius = 2
        print(gamerules.disableRaids) # Returns bool
        ```
        """
        if not self.__gamerules__:
            self.__gamerules__ = GameRules(self.__connection__, self.__silent__)
        return self.__gamerules__
    
    @property
    def logs(self):
        """
        An abstraction of the server logs. Returns `None` if the log files were not provided or found.
        """
        if not self.__logs__:
            if not self.__connection__.__log_file_exists__():
                return None
            self.__logs__ = ServerLogs(self, True, True, self.__silent__)
        return self.__logs__
    

    def get_entity(self, selector: str, prefix: str = "") -> Entity:
        """
        Retrieves an abstraction of a specific entity. Will throw an exception if the selector has an error or doesn't match a single entity.

        :parameter prefix: What to prepend to the `data` command. Ex: prefix=`"execute in minecraft:overworld run "`
        """
        return Entity(self, selector, prefix, self.__silent__)
    
    def get_storage(self, namespace: str, auto_update: bool = False) -> Storage:
        """
        An abstraction of the NBT storage within the given namespace.
        """
        return Storage(self, namespace, auto_update, self.__silent__)
    
    def get_scoreboard(self, objective: str, ensure_created: bool=True, criteria: str="dummy", display_name: str|None=None) -> Scoreboard:
        """
        An abstraction of a scoreboard objective.

        :parameter ensure_created: Whether to attempt to create the scoreboard to ensure it exists.
        """
        return Scoreboard(self, objective, ensure_created, criteria, display_name)
    
    def get_scoreboards(self) -> list[str]:
        """
        Retrieves a list of all the scoreboard's names on the server.<br><br>

        Unfortunately due to technical limitations, this may not necessarily be the scoreboard's "id-name", so use with caution.
        """
        cmd = "scoreboard objectives list"
        response = self.run(cmd)
        artifacts = response.split(" ")

        values = ' '.join(artifacts[4:])
        values = [str(x) for x in re.findall(r"\[[^ \]]+\]", values)]

        return values
    


class ServerLogs:
    """
    An abstraction of the server logs.
    """

    __encoding__: str = "utf-8"
    __error_handling__: str = "replace"

    def __init__(self, server: Server, start_at_end: bool, continuous_update: bool, silent: bool = True):
        self.__server__ = server
        self.__continuous_update__ = continuous_update
        self.__silent__ = silent
        
        seek_target = os.SEEK_CUR
        if start_at_end:
            seek_target = os.SEEK_END
        server.__connection__.__log_file__.seek(0, seek_target)
        self.__text_reader__ = io.TextIOWrapper(server.__connection__.__log_file__, encoding=ServerLogs.__encoding__, newline="")

        self.__all_logs__ = []
        self.__log_groups__ = {}


    __log_parsing_regex__ = r"^(?P<TIMESTAMP_FULL>\[(?P<TIMESTAMP>\d+:\d+:\d+)\]) (?P<HEADER>\[(?P<THREAD_NAME>[^\]]+)\/(?P<MESSAGE_TYPE>[^\/\]]+)\]): (?P<MESSAGE>.*)$"
    def parse_log(self, line: str) -> tuple[datetime, str, dict]:
        """
        Best-effort parses the log

        :return: (timestamp, message, data)
        """
        log_match = re.fullmatch(ServerLogs.__log_parsing_regex__, line)

        if not log_match:
            if not self.__silent__:
                print(f"Could not parse log file: \"{line}\"")
            return (datetime.now(), line, {"thread_name": "UNKNOWN", "message_type": "UNKNOWN", "message_data": {}})
        
        timestamp = datetime.strptime(log_match["TIMESTAMP"].strip(), "%H:%M:%S").time()
        thread_name = log_match["THREAD_NAME"]
        message_type = log_match["MESSAGE_TYPE"]

        message = log_match["MESSAGE"]
        message_data = self.__parse_message__(message)

        return (timestamp, message, {"thread_name": thread_name, "message_type": message_type, "message_data": message_data})
    

    __log_type_parsing_regex__ = r"^((?P<SYSTEM_CHAT>\[System\] \[CHAT\](?P<SYSTEM_CHAT_MESSAGE>[^\n]*))|(?P<SERVER_CHAT_COPY>\[Not Secure\] ((?P<SERVER_CHAT_COPY_SAY>\[)|(?P<SERVER_CHAT_COPY_REAL><))(?P<SERVER_CHAT_COPY_SOURCE>[^\]\n]+)[\]>] (?P<SERVER_CHAT_COPY_MESSAGE>[^\n]*))|(?P<CHAT>\[CHAT\] ((?P<CHAT_COPY_SAY>\[)|(?P<CHAT_COPY_REAL><))(?P<CHAT_SOURCE>[^\]\n]+)[\]>] (?P<CHAT_MESSAGE>[^\n]*))|(?P<MISC_COMMAND>(?P<MISC_COMMAND_MESSAGE>\[[^\n]*))|(?P<UUID_DECLARATION>UUID of player (?P<UUID_DECLARATION_SOURCE>[^\n ]+) is (?P<UUID_DECLARATION_UUID>[^\n]*))|^(?P<LOGGED_IN>(?P<LOGGED_IN_SOURCE>[^\n\[]+)\[\/(?P<LOGGED_IN_IP>[^\n\]]+)\] logged in with entity id \d+ at \((?P<LOGGED_IN_COORDINATES>[^\n]*)\))|(?P<LOGGED_OUT>(?P<LOGGED_OUT_SOURCE>[^\n\[]+) lost connection: Disconnected)|(?P<SERVER_MESSAGE>[^\n\[][^\n]*))$"
    def __parse_message__(self, message: str):
        """
        Parses the log message, giving best-effort to identify the message type. Fallback is `type=server_message`
        """
        message_match = re.fullmatch(ServerLogs.__log_type_parsing_regex__, message)

        data = ()
        if message_match["SERVER_MESSAGE"]:
            data = {
                "type": "server_message", 
                "message": message_match["SERVER_MESSAGE"]
            }
        elif message_match["MISC_COMMAND"]:
            data = {
                "type": "miscellaneous_command", 
                "message": message_match["MISC_COMMAND_MESSAGE"]
            }
        elif message_match["LOGGED_OUT"]:
            data = {
                "type": "logout",
                "source": message_match["LOGGED_OUT_SOURCE"]
            }
        elif message_match["LOGGED_IN"]:
            coordinates = [float(x) for x in message_match["LOGGED_IN_COORDINATES"].split(", ")]

            data = {
                "type": "login",
                "source": message_match["LOGGED_IN_SOURCE"],
                "ip": message_match["LOGGED_IN_IP"],
                "coordinates": coordinates
            }
        elif message_match["UUID_DECLARATION"]:
            data = {
                "type": "uuid_declaration",
                "source": message_match["UUID_DECLARATION_SOURCE"],
                "uuid": message_match["UUID_DECLARATION_UUID"]
            }
        elif message_match["SYSTEM_CHAT"]:
            data = {
                "type": "system_chat",
                "message": message_match["SYSTEM_CHAT_MESSAGE"]
            }
        elif message_match["SERVER_CHAT_COPY"]:
            sender_type = "real"
            if message_match["SERVER_CHAT_COPY_SAY"]:
                sender_type = "say_command"
            data = {
                "type": "system_chat_copy",
                "sender_type": sender_type,
                "source": message_match["SERVER_CHAT_COPY_SOURCE"],
                "message": message_match["SERVER_CHAT_COPY_MESSAGE"]
            }
        elif message_match["CHAT"]:
            sender_type = "real"
            if message_match["CHAT_COPY_SAY"]:
                sender_type = "say_command"
            data = {
                "type": "chat",
                "sender_type": sender_type,
                "source": message_match["CHAT_SOURCE"],
                "message": message_match["CHAT_MESSAGE"]
            }
        
        return data


    def __read_logs__(self) -> list[str]:
        return self.__text_reader__.readlines()
    
    def __parse_logs__(self):
        # Read logs with no crlf
        new_logs = [self.parse_log(x[:-2]) for x in self.__read_logs__()]

        self.__all_logs__ += new_logs
    

    def update(self):
        """
        Retrieves all new logs
        """
        self.__parse_logs__()
    

    def get_all(self, consume_logs: bool = False)-> list[tuple[datetime, str, dict]]:
        """
        Returns all available logs.

        :parameter consume_logs: Whether to delete the logs that are returned

        :return: A list of log entries in the format (timestamp, message, data)
        """
        if self.__continuous_update__:
            self.__parse_logs__()
        
        logs = self.__all_logs__

        if consume_logs:
            self.__all_logs__ = []
        
        return logs




class GameRules:
    """
    Abstracts all gamerules in the server.<br><br>

    No intellisense for this class, but the gamerules can be accessed as fields, using both camelCase or snake_case. Ex:
    ```python
    gamerules: GameRules = ...
    gamerules.spawn_radius = 2
    print(gamerules.disableRaids) # Returns bool
    ```
    """

    __included_attributes__ = [
        "__included_attributes__",
        "__connection__",
        "__silent__",
        "__rec_prev__",
        "__gamerules__",
    ]

    __gamerules_regex__ = r"^\/gamerule (?P<NAME>[a-zA-Z]+) \[\<value\>\]$"

    def __init__(self, connection: Connection, silent: bool):
        self.__connection__ = connection
        self.__silent__ = silent
        self.__rec_prev__ = False

        gamerules = []
        output = connection.run("help gamerule").replace("]/", "]\n/")
        for line in output.split("\n"):
            line_match = re.fullmatch(GameRules.__gamerules_regex__, line)

            cleaned_name = re.sub(r"(?=[A-Z])", "_", line_match["NAME"]).lower()
            gamerules.append(cleaned_name)
        
        self.__gamerules__ = gamerules


    __get_regex__ = r"^Gamerule (?P<NAME>.*) is currently set to: (?P<VALUE>.*)$"
    def __getattribute__(self, name):
        if name in GameRules.__included_attributes__:
            return super().__getattribute__(name)

        cleaned_name = re.sub(r"(?=[A-Z])", "_", name).lower()

        if cleaned_name in self.__gamerules__:
            gamerule_name = (cleaned_name.lower()[0] + cleaned_name.title()[1:]).replace("_", "")
            raw_message = self.__connection__.run(f"gamerule {gamerule_name}")
            message_match = re.fullmatch(GameRules.__get_regex__, raw_message)

            if not message_match:
                return None

            return GameRules.__parse_value__(message_match["VALUE"])

        return super().__getattribute__(name)

    __set_regex__ = r"^Gamerule (?P<NAME>.*) is now set to: (?P<VALUE>.*)$"
    def __setattr__(self, name, value):
        cleaned_name = re.sub(r"(?=[A-Z])", "_", name).lower()

        if not name in GameRules.__included_attributes__ and cleaned_name in self.__gamerules__:  
            gamerule_name = (cleaned_name.lower()[0] + cleaned_name.title()[1:]).replace("_", "")
            raw_message = self.__connection__.run(f"gamerule {gamerule_name} {value}")
            message_match = re.fullmatch(GameRules.__set_regex__, raw_message)

            return bool(message_match)

        return super().__setattr__(name, value)

    
    def __parse_value__(value: str):
        if re.fullmatch(r"^(true|false)$", value):
            return bool(value)
        elif re.fullmatch(r"^-?\d+$", value):
            return int(value)
        
        return value


        

class Datapacks:
    """
    An abstraction of all available datapacks within the server.
    """

    def __init__(self, connection, silent):
        self.__connection__ = connection
        self.__silent__ = silent
    

    __list_regex__ = r"^(?P<ENABLED>(There are (?P<ENABLED_COUNT>\d+) data pack\(s\) enabled: (?P<ENABLED_DATAPACKS>\[.*\](, )?)+)|(?P<NONE_ENABLED>There are no more data packs available))(?P<DISABLED>(There are (?P<DISABLED_COUNT>\d+) data pack\(s\) disabled: (?P<DISABLED_DATAPACKS>\[.*\](, )?)+)|(?P<NONE_DISABLED>There are no more data packs available))$"
    def list_datapacks(self) -> tuple[list[str], list[str]]:
        """
        Returns two lists: The enabled datapacks and the disabled datapacks
        """
        raw_message = self.__connection__.run("datapack list")
        message_match = re.fullmatch(Datapacks.__list_regex__, raw_message)

        enabled = []
        disabled = []

        if message_match["NONE_ENABLED"]:
            enabled = []
        else:
            enabled = [name[1:-1] for name in message_match["ENABLED_DATAPACKS"].split(", ")]
        
        if message_match["NONE_DISABLED"]:
            disabled = []
        else:
            disabled = [name[1:-1] for name in message_match["DISABLED_DATAPACKS"].split(", ")]
        
        return enabled, disabled


    __enable_regex__ = r"^(?P<FAILED>Pack '.*' is already enabled!)|(?P<SUCCESS>Enabling data pack \[.*\])$"
    def enable(self, datapack: str) -> bool:
        """
        Returns whether enabling the datapack was successful
        """

        raw_message = self.__connection__.run(f"datapack enable {datapack}")
        message_match = re.fullmatch(Datapacks.__enable_regex__, raw_message)
        
        if message_match["FAILED"]:
            return False
        
        if message_match["SUCCESS"]:
            return True
        
        raise Exception(f"Unknown datapack enablement state. Server error message: {raw_message}")


    __disable_regex__ = r"^(?P<FAILED>Pack '.*' is not enabled!)|(?P<SUCCESS>Disabling data pack \[.*\])$"
    def disable(self, datapack: str) -> bool:
        """
        Returns whether disabling the datapack was successful
        """

        raw_message = self.__connection__.run(f"datapack disable {datapack}")
        message_match = re.fullmatch(Datapacks.__disable_regex__, raw_message)
        
        if message_match["FAILED"]:
            return False
        
        if message_match["SUCCESS"]:
            return True
        
        raise Exception(f"Unknown datapack disablement state. Server error message: {raw_message}")




class BanHammer:
    """
    An abstraction of the server ban mechanism.
    """

    def __init__(self, connection, silent):
        self.__connection__ = connection
        self.__silent__ = silent

    
    __ban_list_regex__ = r"^(?P<NONE>There are no bans)|(?P<FOUND>There are (?P<COUNT>\d+) ban\(s\):(?P<LIST>.*))$"
    def banlist(self, ban_type: str="Any") -> int:
        """
        Returns the number of bans for the specified type: Players, IPs, Any
        """
        parsed_ban_type = ""
        if ban_type == "Players":
            parsed_ban_type = " players"
        elif ban_type == "IPs":
            parsed_ban_type = " ips"
        elif ban_type != "Any":
            raise Exception(f"Unknown ban type '{ban_type}'.")
        
        raw_message = self.__connection__.run(f"banlist{parsed_ban_type}")
        message_match = re.fullmatch(BanHammer.__ban_list_regex__, raw_message)

        if message_match["NONE"]:
            return 0
        
        return int(message_match["COUNT"])
    

    __ban_player_regex__ = r"^(?P<ALREADY_BANNED>Nothing changed\. The player is already banned)|(?P<BANNED>Banned (?P<TARGET>.*): (?P<REASON>.*))$"
    def ban_player(self, player: str, reason: str=None) -> str|bool:
        """
        Bans the specified player. Takes in an optional reason.

        :return: The name of the banned player, or False on failure
        """

        if player.startswith("@"):
            raise Exception("Player banning does not support selectors.")

        reason_code = ""
        if reason:
            reason_code = " " + reason.strip()
        
        raw_message = self.__connection__.run(f"ban {player}{reason_code}")
        message_match = re.fullmatch(BanHammer.__ban_player_regex__, raw_message)

        if message_match["ALREADY_BANNED"]:
            return False
        
        if message_match["BANNED"]:
            return message_match["TARGET"]

        raise Exception(f"Unknown ban state. Server error message: {raw_message}")
    

    __pardon_player_regex__ = r"^(?P<ALREADY_PARDONED>Nothing changed\. The player isn't banned)|(?P<PARDONED>Unbanned (?P<TARGET>.*))$"
    def pardon_player(self, player: str) -> str|bool:
        """
        Pardons the specified player

        :return: The name of the pardoned player, or False on failure
        """

        if player.startswith("@"):
            raise Exception("Player pardoning does not support selectors.")

        raw_message = self.__connection__.run(f"pardon {player}")
        message_match = re.fullmatch(BanHammer.__pardon_player_regex__, raw_message)

        if message_match["ALREADY_PARDONED"]:
            return False
        
        if message_match["PARDONED"]:
            return message_match["TARGET"]

        raise Exception(f"Unknown pardon state. Server error message: {raw_message}")


    __ban_ip_regex__ = r"^(?P<ALREADY_BANNED>Nothing changed\. That IP is already banned)|(?P<BANNED>Banned IP (?P<TARGET>.*): (?P<REASON>.*))$"
    def ban_ip(self, ip: str, reason: str=None) -> str|bool:
        """
        Bans the specified IP. Takes in an optional reason.

        :return: The IP address, or False on failure
        """

        reason_code = ""
        if reason:
            reason_code = " " + reason.strip()
        
        raw_message = self.__connection__.run(f"ban-ip {ip}{reason_code}")
        message_match = re.fullmatch(BanHammer.__ban_ip_regex__, raw_message)

        if message_match["ALREADY_BANNED"]:
            return False
        
        if message_match["BANNED"]:
            return message_match["TARGET"]

        raise Exception(f"Unknown ban state. Server error message: {raw_message}")
    

    __pardon_ip_regex__ = r"^(?P<ALREADY_PARDONED>Nothing changed\. That IP isn't banned)|(?P<PARDONED>Unbanned IP (?P<TARGET>.*))$"
    def pardon_ip(self, ip: str) -> str|bool:
        """
        Pardons the specified IP

        :return: The name of the pardoned player, or False on failure
        """

        raw_message = self.__connection__.run(f"pardon-ip {ip}")
        message_match = re.fullmatch(BanHammer.__pardon_ip_regex__, raw_message)

        if message_match["ALREADY_PARDONED"]:
            return False
        
        if message_match["PARDONED"]:
            return message_match["TARGET"]

        raise Exception(f"Unknown pardon state. Server error message: {raw_message}")


class Whitelist:
    """
    An abstraction of the server whitelist.
    """

    def __init__(self, connection, silent):
        self.__connection__ = connection
        self.__silent__ = silent
    

    __list_regex__ = r"^There are (?P<COUNT>\d+) whitelisted player\(s\): (?P<PLAYERS>.*)$"
    def list_players(self) -> list[str]:
        """
        Returns a list of all whitelisted players
        """
        raw_message = self.__connection__.run("whitelist list")

        message_match = re.fullmatch(Whitelist.__list_regex__, raw_message)

        if message_match["COUNT"] == "0":
            return []
        
        return message_match["PLAYERS"].split(", ")
    
    
    def reload(self):
        """
        Reloads/refreshes the whitelist.
        """
        self.__connection__.run(f"whitelist reload")


    __add_regex__ = r"^(?P<ALREADY_ADDED>Player is already whitelisted)|(?P<ADDED>Added (?P<PLAYER>.*) to the whitelist)$"
    def add(self, players: str|list[str]) -> list[str]:
        """
        Adds one more more players to the whitelist.

        :return: A list of players that were successfully added
        """
        if type(players) == str:
            players = [players]
        
        successes = []
        for player in players:
            raw_message = self.__connection__.run(f"whitelist add {player}")
            message_match = re.fullmatch(Whitelist.__add_regex__, raw_message)

            if message_match["ADDED"]:
                successes.append(message_match["PLAYER"])
        
        return successes


    __remove_regex__ = r"^(?P<NOT_WHITELISTED>Player is not whitelisted)|(?P<REMOVED>Removed (?P<PLAYER>.*) from the whitelist)$"
    def remove(self, players: str|list[str]) -> list[str]:
        """
        Removes one more more players to the whitelist.

        :return: A list of players that were successfully removed
        """
        if type(players) == str:
            players = [players]
        
        successes = []
        for player in players:
            raw_message = self.__connection__.run(f"whitelist remove {player}")
            message_match = re.fullmatch(Whitelist.__remove_regex__, raw_message)

            if message_match["REMOVED"]:
                successes.append(message_match["PLAYER"])
        
        return successes


    __on_regex__ = r"^Whitelist is ((?P<TURNED_ON>now)|(?P<ALREADY_ON>already)) turned on$"
    def turn_on(self) -> bool:
        """
        Returns true if the whitelist was changed
        """
        
        raw_message = self.__connection__.run(f"whitelist on")
        message_match = re.fullmatch(Whitelist.__on_regex__, raw_message)
        
        return bool(message_match["TURNED_ON"])


    __off_regex__ = r"^Whitelist is ((?P<TURNED_OFF>now)|(?P<ALREADY_OFF>already)) turned off$"
    def turn_off(self) -> bool:
        """
        Returns true if the whitelist was changed
        """
        
        raw_message = self.__connection__.run(f"whitelist off")
        message_match = re.fullmatch(Whitelist.__off_regex__, raw_message)
        
        return bool(message_match["TURNED_OFF"])


