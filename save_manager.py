import json
import os
from models import Beast, FarmPlot

SAVE_FILE = os.path.join(os.path.dirname(__file__), "savegame.json")
BACKUP_FILE = SAVE_FILE + ".bak"

def get_default_data():
    # Thú khởi đầu mặc định: Rồng Lửa Con (Pyragon)
    starter = Beast("Rồng Lửa Nhỏ", "Rồng Lửa", "Hỏa", level=1)
    
    # 8 ô đất nông trại
    plots = [FarmPlot() for _ in range(8)]
    
    # Kho đồ ban đầu: Tặng một ít hạt giống và vàng
    inventory = {
        "seed_fire": 3,
        "seed_water": 3,
        "seed_wood": 2,
        "seed_thunder": 1,
        "crop_fire": 2,
        "crop_water": 2,
        "crop_wood": 0,
        "crop_thunder": 0,
        "crop_golden": 0,
        "potion_heal": 3,
        "potion_mana": 2
    }
    
    return {
        "gold": 250,
        "player_gender": None,
        "story_seen": [],
        "seal_fragments": [],
        "abyss_cleared": False,
        "max_unlocked_stage": 1,
        "active_beast_idx": 0,
        "beasts": [starter],
        "plots": plots,
        "inventory": inventory
    }

def save_game(data):
    tmp_path = SAVE_FILE + ".tmp"
    try:
        save_dict = {
            "gold": data["gold"],
            "player_gender": data.get("player_gender"),
            "story_seen": data.get("story_seen", []),
            "seal_fragments": data.get("seal_fragments", []),
            "abyss_cleared": data.get("abyss_cleared", False),
            "max_unlocked_stage": data["max_unlocked_stage"],
            "active_beast_idx": data["active_beast_idx"],
            "beasts": [b.to_dict() for b in data["beasts"]],
            "plots": [p.to_dict() for p in data["plots"]],
            "inventory": data["inventory"]
        }
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(save_dict, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        # Validate the temp file before swapping it in
        with open(tmp_path, "r", encoding="utf-8") as f:
            json.load(f)
        # Keep the previous good save as backup before replacing it
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    json.load(f)
                with open(SAVE_FILE, "rb") as src, open(BACKUP_FILE, "wb") as dst:
                    dst.write(src.read())
            except Exception:
                pass
        os.replace(tmp_path, SAVE_FILE)
        return True
    except Exception as e:
        print(f"Error saving game: {e}")
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        return False

def _data_from_raw(raw):
    beasts = [Beast.from_dict(b) for b in raw.get("beasts", [])]
    if not beasts:
        beasts = [Beast("Rồng Lửa Nhỏ", "Rồng Lửa", "Hỏa", level=1)]

    plots = [FarmPlot.from_dict(p) for p in raw.get("plots", [])]
    while len(plots) < 8:
        plots.append(FarmPlot())

    return {
        "gold": raw.get("gold", 250),
        "player_gender": raw.get("player_gender"),
        "story_seen": raw.get("story_seen", []),
        "seal_fragments": raw.get("seal_fragments", []),
        "abyss_cleared": raw.get("abyss_cleared", False),
        "max_unlocked_stage": raw.get("max_unlocked_stage", 1),
        "active_beast_idx": max(0, min(len(beasts) - 1, int(raw.get("active_beast_idx", 0)))),
        "beasts": beasts,
        "plots": plots,
        "inventory": raw.get("inventory", {})
    }

def _load_from(path):
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return _data_from_raw(raw)

def load_game():
    if os.path.exists(SAVE_FILE):
        try:
            return _load_from(SAVE_FILE)
        except Exception as e:
            print(f"Error loading game: {e}, trying backup...")
            if os.path.exists(BACKUP_FILE):
                try:
                    data = _load_from(BACKUP_FILE)
                    # Restore the backup over the corrupted main file
                    try:
                        with open(BACKUP_FILE, "rb") as src, open(SAVE_FILE, "wb") as dst:
                            dst.write(src.read())
                        print("Save restored from backup.")
                    except Exception:
                        pass
                    return data
                except Exception as e2:
                    print(f"Backup also corrupted: {e2}, using default.")
            return get_default_data()
    if os.path.exists(BACKUP_FILE):
        try:
            return _load_from(BACKUP_FILE)
        except Exception:
            pass
    return get_default_data()
