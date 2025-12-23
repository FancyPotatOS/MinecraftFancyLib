
from mcrcon import *
import os, io, time, random, json

###
#   Height Transfer
#
#   This python script is a useless demo.
#
#   Any player above Y=90 gets transferred to another server. This happens between "server1" and "server2" in .secrets.json.
#
#   Useful to see:
#   1. How server references are created
#   2. How to run batch commands
#   3. Creating scoreboard (line 33 and 34)
#
###


### JSON file with the secrets like password, ips, etc.
# An example can be found in `demo/sample_secrets.json`
servers = {}
with open(".secrets.json", "r") as file:
    servers = json.load(file)

def main():

    with Server(servers["server1"]["rcon"]["address"], servers["server1"]["rcon"]["port"], servers["server1"]["rcon"]["pwd"]) as server1:
        servers['server1']["ref"] = server1
        with Server(servers["server2"]["rcon"]["address"], servers["server2"]["rcon"]["port"], servers["server2"]["rcon"]["pwd"]) as server2:
            servers['server2']["ref"] = server2

            server1.get_scoreboard("server.height")
            server2.get_scoreboard("server.height")

            for _ in range(300):

                convert_players(server1)
                convert_players(server2)

                time.sleep(1)


def get_server_data(server):
    for key in servers.keys():

        if server == servers[key]["ref"]:
            return servers[key]
    return None


def convert_players(server):
    current_server = get_server_data(server)

    server.run([
        "execute as @a store result score @s server.height run data get entity @s Pos[1]",
        "execute as @a if score @s server.height matches 90.. run scoreboard players set @s server.height -1000",
        "execute as @a if score @s server.height matches -1000 at @s run tp @s ~ 88 ~",
        f"execute as @a if score @s server.height matches -1000 run transfer {current_server["transfer"]["address"]} {current_server["transfer"]["port"]}"
    ])






if __name__ == "__main__":
    main()