
import re

class Scoreboard:
    def __init__(self, connection, objective, ensure_created, criteria, display_name, silent=True):
        self.__connection__ = connection
        self.__objective__ = objective
        self.__criteria__ = criteria
        self.__display_name__ = display_name
        self.__silent__ = silent
        
        if ensure_created:
            query = f"scoreboard objectives add {objective} {criteria}"
            if display_name:
                query = query + " " + display_name
            self.__connection__.run(query)
    

    def get(self, selector: str) -> str|tuple[None, str]:
        """
        Gets the score based on the selector.<br><br>

        Returns the value, or `None, output` if an error occurs.
        """
        cmd = "scoreboard players get " + selector + " " + self.__objective__
        response: str = self.__connection__.run(cmd)

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
        elif re.match(r"^.*none is set$", response) is not None:
            return None, response
        elif re.match(r"^Only one entity is allowed, but the provided selector allows more than one$", response) is not None:
            return None, response

        value = int(response.split(" ")[2])
        return int(value)
    

    def set(self, selector: str, value:int) -> bool | tuple[None, str]:
        """
        Sets the score using the selector.<br><br>

        Returns true if successful, or `None, output` if an error occurs.
        """
        cmd = "scoreboard players set " + selector + " " + self.__objective__ + " " + str(value)
        response = self.__connection__.run(cmd)

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
        elif re.match(r"^Invalid integer.*$", response) is not None:
            return None, response
    
        return True
    

    def add(self, selector: str, value:int) -> bool | tuple[None, str]:
        """
        Adds the score using the selector.<br><br>

        Returns true if successful, or `None, output` if an error occurs.
        """
        cmd = "scoreboard players add " + selector + " " + self.__objective__ + " " + str(value)
        response = self.__connection__.run(cmd)

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
        elif re.match(r"^Invalid integer.*$", response) is not None:
            return None, response
    
        return True
    

    def remove(self, selector: str, value:int) -> bool | tuple[None, str]:
        """
        Subtracts the score using the selector.<br><br>

        Returns true if successful, or `None, output` if an error occurs.
        """
        cmd = "scoreboard players remove " + selector + " " + self.__objective__ + " " + str(value)
        response = self.__connection__.run(cmd)

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
        elif re.match(r"^Invalid integer.*$", response) is not None:
            return None, response
    
        return True
    

    def enable(self, selector: str) -> bool | tuple[None, str]:
        """
        Enables the trigger objective of all matching entities using the selector.<br><br>

        Returns true if successful, or `None, output` if an error occurs.
        """
        cmd = f"scoreboard players enable {selector} {self.__objective__}"
        response = self.__connection__.run(cmd)

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
    
        return True
    

    def list_value(self, selector: str) -> dict | tuple[None, str]:
        """
        Lists all scores of the entity using the selector

        Returns a dictionary of all values the entity holds, or `None, output` if an error occurs.
        """
        cmd = "scoreboard players list " + selector
        response = self.__connection__.run(cmd)

        if re.match(r"^.*has no scores to show$", response) is not None:
            return None, response

        if re.match(r"^No relevant score holders could be found$", response) is not None:
            return None, response
        
        liszt = re.split(r"(?<=[0-9])(?=\[)", response)
        pairs = {}
        for item in liszt:
            name = re.findall(r"(?<=\[)[^\]]+(?=\])", item)[0]
            value = int(re.findall(r"(?<=: )-?[0-9]+$", item)[0])
            pairs[name] = value

        return pairs
    

    def operation(self, selector: str, operation: str, op_selector: str, op_objective: str) -> bool | tuple[None, str]:
        """
        Performs an operation using the selector and the provided operation and scoreboard targets

        Returns true if successful, or `None, output` if an error occurs.
        """
        accepted_ops = ["%=", "*=", "+=", "-=", "/=", "<", "=", ">", "><"]
        if not operation in accepted_ops:
            raise ValueError("Invalid operation '" + operation + "'")

        cmd = "scoreboard players operation " + selector + " " + self.__objective__ + " " + operation + " " + op_selector + " " + op_objective
        response = self.__connection__.run(cmd)

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
    
        return True
    

    def reset(self, selector: str, universal: bool=False) -> bool | tuple[None, str]:
        """
        Resets the score using the selector. Will reset every score using the selector if `universal`=True

        Returns true if successful, or `None, output` if an error occurs.
        """
        cmd = "scoreboard players reset " + selector

        if not universal:
            cmd += " " + self.__objective__

        response = self.__connection__.run(cmd)

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
    
        return True
        

    __display_types__ = ["below_name", "list", "sidebar", "sidebar.team.black", "sidebar.team.dark_blue", "sidebar.team.dark_green", "sidebar.team.dark_aqua", "sidebar.team.dark_red", "sidebar.team.dark_purple", "sidebar.team.gold", "sidebar.team.gray", "sidebar.team.dark_gray", "sidebar.team.blue", "sidebar.team.green", "sidebar.team.aqua", "sidebar.team.red", "sidebar.team.light_purple", "sidebar.team.yellow", "sidebar.team.white", ]
    def set_display(self, display_type: str, clear: bool=False) -> bool | tuple[None, str]:
        """
        Displays this scoreboard given the display type. Setting `clear` to True clears the display instead.

        Returns true if successful, or `None, output` if an error occurs.
        """

        if not display_type in Scoreboard.__display_types__:
            raise ValueError(f"Display type '{display_type}' is not valid")

        suffix = ""
        if not clear:
            suffix = f" {self.__objective__}"
        response = self.__connection__.run(f"scoreboard objectives setdisplay {display_type}{suffix}")

        if re.match(r"^Unknown scoreboard objective.*$", response) is not None:
            return None, response
    
        return True


    def display_manual_rows(self, rows: list[str]):
        """
        Displays the rows in the order provided. <br>
        ***THIS WILL RESET ALL SCORES IN THIS SCOREBOARD!!!***

        :parameter rows: The list of rows. Must be compliant with Minecraft's SNBT
        """
        # Reset all rows
        self.__connection__.run(f"scoreboard players reset * {self.__objective__}")

        index = 0
        for row in rows:
            self.__connection__.run(f"scoreboard players display name {index} {self.__objective__} {row}")
            index += 1


    def set_display_auto_update(self, value: bool):
        """
        Sets the display_auto_update value
        """
        value = str(value).lower()
        self.__connection__.run(f"scoreboard objectives modify {self.__objective__} displayautoupdate {value}")


    def set_display_name(self, value: str):
        """
        Sets the display_name value
        """
        value = value.lower()
        self.__connection__.run(f"scoreboard objectives modify {self.__objective__} displayname {value}")
    
    __number_format_values__ = [("", False), ("blank", False), ("fixed", True), ("styled", True)]
    def set_number_format(self, format: tuple[str]):
        """
        Sets the display_name value with any required parameters. Leave format empty to reset it.<br><br>
        Ex: [ 'styled', '{"bold": true}' ]
        """
        parameter = None
        if len(format) == 2:
            parameter = format[1]
        elif type(format) == str:
            pass
        elif len(format) != 1:
            raise ValueError(f"Expected two values provided in the tuple for number format.")
        else:
            format = format[0]

        if not format in [x[0] for x in Scoreboard.__number_format_values__]:
            raise ValueError(f"Invalid format type '{format}'")
        
        index = [x[0] for x in Scoreboard.__number_format_values__].index(format)
        needs_parameter = Scoreboard.__number_format_values__[index][1]
        if needs_parameter and not parameter:
            raise ValueError(f"Format type '{format}' requires a parameter")
        if not needs_parameter and parameter:
            raise ValueError(f"Format type '{format}' does not require a parameter")

        if parameter:
            parameter = " " + parameter
        else:
            parameter = ""
        if format:
            format = " " + format
        self.__connection__.run(f"scoreboard objectives modify {self.__objective__} numberformat{format}{parameter}")
    
    __render_type_values__ = ["", "integer", "hearts"]
    def set_render_type(self, display_render_type: str):
        """
        Sets the render_type value. Leave as an empty string to reset it.
        """
        if not display_render_type in Scoreboard.__render_type_values__:
            raise ValueError(f"Invalid render type '{display_render_type}'")
        
        if display_render_type:
            display_render_type = " " + display_render_type
        self.__connection__.run(f"scoreboard objectives modify {self.__objective__} rendertype{display_render_type}")

    

            
