
import re
from ._vendor import relaxedjson

## For Chat-GPT code
import struct
import uuid
from typing import Iterable, List
##


class Entity:
    """
    A single entity. Uses its UUID to guarantee consistency.
    """

    @property
    def uuid(self) -> str:
        """
        The entity's UUID in string format
        """
        return int_array_to_uuid(self.__uuid__)
    
    @property
    def data(self) -> dict:
        """
        The data of the entity when last updated
        """
        return self.__data__

    @property
    def name(self):
        """
        The entity's name. Is the entity type (like 'Sheep') if it is not named.
        """
        return self.__entity_name__
    
    def __str__(self):
        return self.name
    
    def __getitem__(self, key):
        if self.__state__ != "SUCCESS":
            return None

        if not key in self.data:
            return None

        return self.data[key]

    __uuid_match_regex__ = r"^(?P<NAME>.*) has the following entity data: (?P<UUID_RAW>\[I; (?P<UUID0>-?[0-9]+), (?P<UUID1>-?[0-9]+), (?P<UUID2>-?[0-9]+), (?P<UUID3>-?[0-9]+)\])$"
    __uuid_no_match_regex__ = r"^No entity was found$"
    def __init__(self, connection, selector : str, prefix, silent):
        """
        :param selector: The selector including the prepending targeter (@p, @e, etc.) must only find a single entity
        """ 
        self.__connection__ = connection
        self.__silent__ = silent
        
        self.__uuid__ : list[int] = [ 0, 0, 0, 0 ]
        self.__data__ = {}
        self.__entity_name__ = "None"
        self.__found_entity__ : bool = False
        self.__state__: str = "UNINITIALIZED"

        try:

            raw_uuid_message = self.__connection__.run(f"{prefix}data get entity {selector} UUID")

            if re.fullmatch(Entity.__uuid_no_match_regex__, raw_uuid_message):
                self.__state__ = "NOT_ENTITY_FOUND"
                return

            # Some error
            found_match = re.fullmatch(Entity.__uuid_match_regex__, raw_uuid_message)
            if not found_match:
                self.__state__ = "SELECTOR ERROR"
                return
            
            self.__found_entity__ = True
            self.__state__ = "SUCCESS"

            uuid0 = int(found_match["UUID0"])
            uuid1 = int(found_match["UUID1"])
            uuid2 = int(found_match["UUID2"])
            uuid3 = int(found_match["UUID3"])
            self.__uuid__[0] = uuid0
            self.__uuid__[1] = uuid1
            self.__uuid__[2] = uuid2
            self.__uuid__[3] = uuid3
        
            self.update()
        
        except:
            self.__found_entity__ : bool = False
            self.__state__: str = "PYTHON_EXCEPTION"


    __data_match_regex__ = r"^(?P<FOUND>(?P<NAME>.*) has the following entity data: (?P<NBT_DATA>.*))|(?P<NONE_FOUND>No entity was found)$"
    def update(self) -> bool:
        """
        Updates the data from the entity's UUID<br><br>
        Returns true if it updated successfully and the entity still exists
        """

        self.__data__ = {}
        self.__entity_name__ = "None"
        self.__found_entity__ : bool = False
        self.__state__: str = "UNINITIALIZED"

        if not self.exists():
            self.__state__ = "NOT_ENTITY_FOUND"
            return False
        
        raw_message = self.__connection__.run(f"data get entity {self.uuid}")

        # Some error
        found_match = re.fullmatch(Entity.__data_match_regex__, raw_message)
        if found_match["NONE_FOUND"]:
            self.__state__ = "NOT_ENTITY_FOUND"
            return False
        elif found_match["FOUND"]:
            raw_data = found_match["NBT_DATA"]

            # Remove trailing number type designation / leading array number type designation (10b or [I; 0, 1, 2])
            raw_data = re.sub(r"((?<=[0-9])[bBdDlLsSfFiI](?=[^0-9]))|((?<=\[)[bBdDlLsSfFiI];)", "", raw_data)

            self.__entity_name__ = found_match["NAME"]
            self.__data__ = relaxedjson.parse(raw_data)
            self.__found_entity__ : bool = True
            self.__state__: str = "SUCCESS"
            return True
        else:
            self.__state__ = "SELECTOR_ERROR"
            if not self.__silent__:
                print(f"Server error message: {raw_message}")
            return False
    
    
    __exists_match_regex__ = r"^(?P<SUCCESS>Test passed, count: (?P<COUNT>\d+))|(?P<FAILURE>Test failed)$"
    def exists(self) -> bool:
        """
        Returns true if the entity still exists and is still loaded on the server
        """

        raw_message = self.__connection__.run(f"execute if entity {self.uuid}")

        message_match = re.fullmatch(Entity.__exists_match_regex__, raw_message)

        if message_match["FAILURE"]:
            return False

        if message_match["SUCCESS"]:
            return True

        raise Exception(f"Unknown message from the server: \"{raw_message}\"")

    __kill_status_regex__ = r"^(?P<SUCCESS>Killed (?P<NAME>.*))|(?P<FAILURE>)No entity was found$"
    def kill(self) -> bool|str:
        """
        Returns the name of this entity if it was killed, or False if it was not found or successfully killed
        """

        if not self.exists():
            return False

        raw_message = self.__connection__.run(f"kill {self.uuid}")
        
        message_match = re.fullmatch(Entity.__kill_status_regex__, raw_message)

        if message_match["FAILURE"]:
            return False

        if message_match["SUCCESS"]:
            return message_match["NAME"]
    
    def run(self, command: str):
        """
        Run a command as this entity at its current position
        """
        self.__connection__.run(f"execute as {self.uuid} at @s run {command}")





        
            

def int_array_to_uuid(ints: Iterable[int]) -> str:
    """
    Built by Chat-GPT -><br>
    Minecraft's UUID int array -> canonical UUID string (8-4-4-4-12 hex).<br>
    Expects four 32-bit integers in big-endian word order.
    """
    a, b, c, d = list(ints)
    # NBT Ints are signed 32-bit, but bytes are what matter:
    # use '>iiii' (signed) for standard NBT ranges; '>IIII' works too.
    data = struct.pack('>iiii', a, b, c, d)
    return str(uuid.UUID(bytes=data))

def uuid_to_int_array(u: str) -> List[int]:
    """
    Built by Chat-GPT -> <br>
    Reverse: UUID string -> four 32-bit signed ints (big-endian words).
    """
    b = uuid.UUID(u).bytes
    return list(struct.unpack('>iiii', b))

