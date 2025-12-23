
import re
from ._vendor import relaxedjson

class Storage:

    def __init__(self, connection, namespace, auto_update: bool=False ,silent: bool=True):
        self.__connection__ = connection
        self.__silent__ = silent
        
        if not re.match(r"^([_\-.a-zA-Z0-9]+:)?[_\-.a-zA-Z0-9]+(\/[_\-.a-zA-Z0-9]+)*$", namespace):
            raise ValueError("Invalid namespace")
        self.__namespace__ = namespace
        self.__auto_update__ = auto_update

        self.update()
    

    @property
    def auto_update(self) -> bool:
        """
        If true, will retrieve all data from the storage after any operation is performed.

        It is recommended to leave this off and use `update()` unless you are careful of how often you are performing operations.
        """
        return self.__auto_update__
    @auto_update.getter
    def auto_update(self, value: bool):
        self.__auto_update__ = value


    @property
    def data(self) -> dict:
        """
        The last retrieved data from the NBT storage. Does not respect `auto_update` for performance reasons
        """
        return self.__data__
    @data.getter
    def data(self, value):
        self.__data__ = value
        return self.__data__
    

    def update(self) -> dict:
        """
        Updates the NBT storage data, and returns it.
        """
        return self.get()
    

    def get(self, path: str|None=None) -> dict:
        """
        Retrieves all data in the NBT storage, or just the data at the provide path.<br><br>

        Does not store the data if a path is provided
        """
        cmd = "data get storage " + self.__namespace__
        if not path:
            cmd += " " + path
        response = self.__connection__.run(cmd)

        if re.match(r"^Found no elements matching.*$", response) is not None:
            raise ValueError("Invalid target")

        # Remove trailing number type designation /leading array number type designation (10b or [I; 0, 1, 2])
        response = re.sub(r"((?<=[0-9])[bBdDlLsSfFiI](?=[^0-9]))|((?<=\[)[bBdDlLsSfFiI];)", "", response)

        cleaned = ' '.join(response.split(" ")[6:])

        value = relaxedjson.parse(cleaned)

        if not path:
            self.__data__ = value

        return value
    

    def merge(self, nbt):
        """
        Merges the provided NBT data into the NBT storage.
        """
        cmd = "data merge storage " + self.__namespace__ + " " + nbt
        response = self.__connection__.run(cmd)

        if re.match(r"^Unknown or incomplete command.*$", response) is not None:
            raise ValueError("No value given to merge")
        elif re.match(r"^Expected.*$", response) is not None:
            raise ValueError("Invalid value")
        
        if self.__auto_update__:
            self.update()
    

    def remove(self, path: str):
        """
        Removes data at the path in the NBT storage.
        """
        cmd = "data remove storage " + self.__namespace__ + " " + path
        response = self.__connection__.run(cmd)

        if re.match(r"^Invalid NBT.*$", response) is not None:
            raise ValueError("Invalid path")
        if re.match(r"^Unknown or incomplete command.*$", response) is not None:
            raise ValueError("No path given to merge")
        
        if self.__auto_update__:
            self.update()
    

    def modifyfrom(self, path: str, method: str, source: str, parameters: str):
        """
        Applies the data from the provided source to the data at the path in the NBT storage
        """
        methods = ["append", "insert", "merge", "prepend", "set"]
        sources = ["block", "entity", "storage"]

        if not method in methods:
            raise ValueError("Invalid method")
        if not source in sources:
            raise ValueError("Invalid source")
        
        cmd = "data modify storage " + self.__namespace__ + " " + path + " " + method + " from " + source + " " + parameters
        response = self.__connection__.run(cmd)

        if re.match(r"^Invalid NBT.*$", response) is not None:
            raise ValueError("Invalid path")
        if re.match(r"^Unknown or incomplete command.*$", response) is not None:
            raise ValueError("Incomplete command")
        if re.match(r"^The target block.*$", response) is not None:
            raise ValueError("Invalid coordinate target")
        if re.match(r"^No entity was.*$", response) is not None:
            raise ValueError("Invalid selector")
        if re.match(r"^Expected whitespace.*$", response) is not None:
            raise ValueError("Invalid namespace")
        
        if self.__auto_update__:
            self.update()
    
    def modifyvalue(self, path: str, method: str, nbt: str):
        """
        Applies the provided data to the data at the path in the NBT storage
        """
        methods = ["append", "insert", "merge", "prepend", "set"]

        if not method in methods:
            raise ValueError("Invalid method")
        
        cmd = "data modify storage " + self.__namespace__ + " " + path + " " + method + " value " + nbt
        response = self.__connection__.run(cmd)

        if re.match(r"^Invalid NBT.*$", response) is not None:
            raise ValueError("Invalid path")
        if re.match(r"^Unknown or incomplete command.*$", response) is not None:
            raise ValueError("Incomplete command")
        if re.match(r"^Expected whitespace.*$", response) is not None:
            raise ValueError("Invalid namespace")
        
        if self.__auto_update__:
            self.update()
