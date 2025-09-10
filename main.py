"""
Pokemon Console Game Skeleton
Author: <Your Name>
"""

# =====================
# Imports
# =====================
import requests
import random
import json
import os

# =====================
# Data Models
# =====================

class Pokemon:
    def __init__(self, name, level=50):
        self.name = name
        self.level = level
        self.hp = 0
        self.max_hp = 0
        self.stats = {}
        self.moves = []
        self.status = None  # e.g., "paralyzed", "burned", "confused"
        self.types = []

        data = PokeAPI.get_pokemon(self.name)
        if data:
            self._init_from_api(data)

    def _init_from_api(self, data):
        """Initialize stats, HP, and moves from pokeapi response."""
        self.types = [t["type"]["name"] for t in data["types"]]

        for s in data["stats"]:
            stat_name = s["stat"]["name"]
            base = s["base_stat"]

            if stat_name == "hp":
                self.max_hp = ((2 * base * self.level) // 100) + self.level + 10
                self.hp = self.max_hp
            else:
                self.stats[stat_name] = ((2 * base * self.level) // 100) + 5

        move_pool = data["moves"]
        if move_pool:
            chosen = random.sample(move_pool, min(4, len(move_pool)))
            for m in chosen:
                move_name = m["move"]["name"]
                move_data = PokeAPI.get_move(move_name)
                if move_data:
                    power = move_data.get("power") or 0
                    acc = move_data.get("accuracy") or 100
                    mtype = move_data["type"]["name"]
                    self.moves.append(Move(move_name, power, acc, mtype))

    def is_fainted(self):
        return self.hp <= 0

    def __str__(self):
        return f"{self.name} Lv{self.level} HP:{self.hp}/{self.max_hp}"

class Move:
    def __init__(self, name, power, accuracy, move_type, effect=None):
        self.name = name
        self.power = power
        self.accuracy = accuracy
        self.move_type = move_type
        self.effect = effect

    def __str__(self):
        return f"{self.name} (Pow:{self.power}, Acc:{self.accuracy}, Type:{self.move_type})"

class Trainer:
    def __init__(self, name="Trainer"):
        self.name = name
        self.team = []
        self.active_pokemon = None

    def set_team(self, pokemon_names):
        self.team = [Pokemon(n) for n in pokemon_names]
        if self.team:
            self.active_pokemon = self.team[0]

    def switch(self, index):
        if 0 <= index < len(self.team):
            if not self.team[index].is_fainted():
                self.active_pokemon = self.team[index]
                print(f"{self.name} switched to {self.active_pokemon.name}!")
            else:
                print("That Pokemon has fainted!")

    def has_pokemon_left(self):
        return any(not p.is_fainted() for p in self.team)

# =====================
# API Integration
# =====================

class PokeAPI:
    BASE_URL = "https://pokeapi.co/api/v2/"
    CACHE = {"pokemon": {}, "move": {}}

    @staticmethod
    def get_pokemon(name):
        name = name.lower()
        if name in PokeAPI.CACHE["pokemon"]:
            return PokeAPI.CACHE["pokemon"][name]
        url = PokeAPI.BASE_URL + f"pokemon/{name}"
        r = requests.get(url)
        if r.status_code == 200:
            data = r.json()
            PokeAPI.CACHE["pokemon"][name] = data
            return data
        print("Pokemon not found.")
        return None

    @staticmethod
    def get_move(name):
        name = name.lower()
        if name in PokeAPI.CACHE["move"]:
            return PokeAPI.CACHE["move"][name]
        url = PokeAPI.BASE_URL + f"move/{name}"
        r = requests.get(url)
        if r.status_code == 200:
            data = r.json()
            PokeAPI.CACHE["move"][name] = data
            return data
        print("Move not found.")
        return None

# =====================
# Battle System
# =====================

class Battle:
    def __init__(self, trainer1, trainer2, mode="pvp"):
        self.trainer1 = trainer1
        self.trainer2 = trainer2
        self.mode = mode  # "pvp" or "pvc"
        self.turn = 1

    def start(self):
        print(f"Battle start! {self.trainer1.name} vs {self.trainer2.name}")
        self.trainer1.active_pokemon = self.trainer1.team[0]
        self.trainer2.active_pokemon = self.trainer2.team[0]

        while self.trainer1.has_pokemon_left() and self.trainer2.has_pokemon_left():
            print(f"\nTurn {self.turn}")
            self.display_status()

            move1 = self.choose_move(self.trainer1)
            if self.mode == "pvp":
                move2 = self.choose_move(self.trainer2)
            else:
                move2 = random.choice(self.trainer2.active_pokemon.moves)

            # speed check
            first, second = (self.trainer1, self.trainer2) if self.trainer1.active_pokemon.stats["speed"] >= self.trainer2.active_pokemon.stats["speed"] else (self.trainer2, self.trainer1)
            first_move = move1 if first == self.trainer1 else move2
            second_move = move2 if second == self.trainer2 else move1

            self.apply_move(first.active_pokemon, second.active_pokemon, first_move)
            if second.active_pokemon.is_fainted():
                print(f"{second.active_pokemon.name} fainted!")
                self.handle_faint(second)
                continue

            self.apply_move(second.active_pokemon, first.active_pokemon, second_move)
            if first.active_pokemon.is_fainted():
                print(f"{first.active_pokemon.name} fainted!")
                self.handle_faint(first)
                continue

            self.turn += 1

        winner = self.trainer1 if self.trainer1.has_pokemon_left() else self.trainer2
        print(f"\n{winner.name} wins the battle!")

    def display_status(self):
        print(f"{self.trainer1.name}: {self.trainer1.active_pokemon}")
        print(f"{self.trainer2.name}: {self.trainer2.active_pokemon}")

    def choose_move(self, trainer):
        print(f"\n{trainer.name}, choose a move:")
        for i, m in enumerate(trainer.active_pokemon.moves):
            print(f"{i+1}. {m}")
        choice = int(input("Enter move number: ")) - 1
        return trainer.active_pokemon.moves[choice]

    def apply_move(self, attacker, defender, move):
        if random.randint(1, 100) > move.accuracy:
            print(f"{attacker.name}'s {move.name} missed!")
            return

        # basic damage formula (simplified)
        attack = attacker.stats.get("attack", 10)
        defense = defender.stats.get("defense", 10)
        damage = max(1, ((2 * attacker.level / 5 + 2) * move.power * attack / max(1, defense)) // 50 + 2)

        defender.hp = max(0, defender.hp - int(damage))
        print(f"{attacker.name} used {move.name}! It dealt {int(damage)} damage.")

    def handle_faint(self, trainer):
        if trainer.has_pokemon_left():
            print(f"{trainer.name}, choose a new Pokémon:")
            for i, p in enumerate(trainer.team):
                status = "FAINTED" if p.is_fainted() else f"HP:{p.hp}/{p.max_hp}"
                print(f"{i+1}. {p.name} ({status})")
            choice = int(input("Enter Pokémon number: ")) - 1
            trainer.switch(choice)

# =====================
# Menus & Profiles
# =====================

class Profile:
    def __init__(self, name="Player"):
        self.name = name
        self.wins = 0
        self.losses = 0
        self.settings = {}

    def save(self, filename="profile.json"):
        with open(filename, "w") as f:
            json.dump(self.__dict__, f)

    @staticmethod
    def load(filename="profile.json"):
        if os.path.exists(filename):
            with open(filename, "r") as f:
                data = json.load(f)
                p = Profile()
                p.__dict__.update(data)
                return p
        return Profile()

def team_editor():
    team = []
    while len(team) < 3:  # small team for testing
        name = input("Enter Pokémon name: ")
        team.append(name)
    return team

def main_menu():
    profile = Profile.load()
    while True:
        print("\n=== Main Menu ===")
        print(f"Welcome, {profile.name}!")
        print("1. Edit Profile")
        print("2. Team Editor")
        print("3. Start PvP Battle")
        print("4. Start PvC Battle")
        print("5. Quit")

        choice = input("Choose: ")
        if choice == "1":
            profile.name = input("Enter new name: ")
            profile.save()
        elif choice == "2":
            team = team_editor()
            with open("team.json", "w") as f:
                json.dump(team, f)
        elif choice == "3":
            with open("team.json") as f:
                team = json.load(f)
            t1 = Trainer(profile.name)
            t1.set_team(team)
            t2 = Trainer("Player 2")
            t2.set_team(team_editor())
            Battle(t1, t2, mode="pvp").start()
        elif choice == "4":
            with open("team.json") as f:
                team = json.load(f)
            t1 = Trainer(profile.name)
            t1.set_team(team)
            t2 = Trainer("Computer")
            t2.set_team(random.sample(["pikachu", "charmander", "bulbasaur", "squirtle"], 3))
            Battle(t1, t2, mode="pvc").start()
        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("Invalid choice")

# =====================
# Entry Point
# =====================

if __name__ == "__main__":
    main_menu()
