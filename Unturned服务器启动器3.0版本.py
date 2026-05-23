
# ============================================================
# 一、标准库导入区域
# ============================================================

import os
import re
import sys
import json
import time
import queue
import html
import webbrowser
import traceback
import threading
import subprocess
import ssl
import urllib.request
import urllib.parse
import tkinter.ttk as ttk
import tkinter as tk

from pathlib import Path
from datetime import datetime
from urllib.request import urlopen, Request
from tkinter import messagebox, simpledialog
from tkinter import ttk
from tkinter import filedialog
from tkinter import colorchooser

def safe_json_save(path, data):
    """
    安全保存 JSON 文件。
    会自动创建目录，并使用 UTF-8 保存。
    """
    folder = os.path.dirname(path)

    if folder and not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)

    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    os.replace(temp_path, path)


def safe_json_load(path, default=None):
    """
    安全读取 JSON 文件。
    文件不存在或格式错误时返回 default。
    """
    if default is None:
        default = {}

    if not os.path.exists(path):
        return default

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return data

    except Exception:
        return default

# ============================================================
# 三、全局路径与基础常量区域
# ============================================================

APP_NAME = "Unturned服务器启动器"
APP_VERSION = "1.0.0 单文件版"

BASE_DIR = Path(os.path.abspath(os.path.dirname(__file__)))
DATA_DIR = BASE_DIR / "launcher_data"
CONFIG_FILE = DATA_DIR / "config.json"
PRESET_DIR = DATA_DIR / "presets"
BACKEND_LOG_FILE = DATA_DIR / "backend.log"

DATA_DIR.mkdir(exist_ok=True)
PRESET_DIR.mkdir(exist_ok=True)

STEAM_WORKSHOP_URL = "https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"


# ============================================================
# 四、后台日志与崩溃捕获区域
# ============================================================

def write_backend_log(text: str):
    """
    写入后台日志。
    用于记录程序崩溃、异常、关键操作。
    """
    try:
        DATA_DIR.mkdir(exist_ok=True)
        with open(BACKEND_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {text}\n")
    except Exception:
        pass


def install_exception_hook():
    """
    安装全局异常捕获。
    如果程序发生未处理错误，会写入 backend.log。
    """
    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return

        err = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        write_backend_log("========== 启动器崩溃 ==========")
        write_backend_log(err)

        try:
            messagebox.showerror(
                "启动器发生错误",
                "启动器发生了一个错误，详情已写入 backend.log。\n"
                f"日志位置：\n{BACKEND_LOG_FILE}"
            )
        except Exception:
            pass

    sys.excepthook = handle_exception


install_exception_hook()


# ============================================================
# 五、通用工具函数区域
# ============================================================

def now_text():
    return datetime.now().strftime("%H:%M:%S")


def safe_int(value, default=0, min_value=None, max_value=None):
    """
    安全转换整数。
    """
    try:
        value = int(str(value).strip())
    except Exception:
        value = default

    if min_value is not None:
        value = max(value, min_value)

    if max_value is not None:
        value = min(value, max_value)

    return value


def normalize_server_folder_name(name: str) -> str:
    """
    自动修正服务器文件夹名称。
    Windows 文件夹不能包含：
    \\ / : * ? " < > |
    这里额外去除用户提到的 ./ * - 等容易出问题的字符。
    """
    if not name:
        return "MyServer"

    name = name.strip()

    # Windows 非法字符
    name = re.sub(r'[\\/:*?"<>|]', "", name)

    # 用户要求去除的特殊符号
    name = name.replace(".", "")
    name = name.replace("/", "")
    name = name.replace("*", "")
    name = name.replace("-", "")

    # 连续空格转单空格
    name = re.sub(r"\s+", " ", name).strip()

    if not name:
        name = "MyServer"

    return name

def open_folder(path):
    """
    打开文件夹。
    """
    try:
        path = str(path)
        if not os.path.exists(path):
            messagebox.showwarning("文件夹不存在", f"路径不存在：\n{path}")
            return

        if sys.platform.startswith("win"):
            os.startfile(path)
        elif sys.platform.startswith("darwin"):
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception as e:
        write_backend_log(traceback.format_exc())
        messagebox.showerror("打开失败", str(e))


def open_url(url):
    """
    打开网页。
    """
    try:
        webbrowser.open(url)
    except Exception as e:
        messagebox.showerror("打开网页失败", str(e))


def read_text_file(path):
    """
    读取文本文件，自动容错编码。
    """
    path = Path(path)
    if not path.exists():
        return ""

    for enc in ("utf-8", "utf-8-sig", "gbk", "latin-1"):
        try:
            return path.read_text(encoding=enc, errors="ignore")
        except Exception:
            pass

    return ""


def write_text_file(path, text):
    """
    写入文本文件。
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def read_json_file(path, default=None):
    """
    读取 JSON 文件。
    """
    if default is None:
        default = {}

    try:
        path = Path(path)
        if not path.exists():
            return default

        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    except Exception:
        write_backend_log(traceback.format_exc())
        return default


def write_json_file(path, data):
    """
    写入 JSON 文件。
    """
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception:
        write_backend_log(traceback.format_exc())
        raise


def get_u3ds_root_from_exe(exe_path):
    """
    根据 Unturned.exe 路径获取 U3DS 根目录。
    例如：
        F:/SteamLibrary/steamapps/common/U3DS/Unturned.exe
    返回：
        F:/SteamLibrary/steamapps/common/U3DS
    """
    if not exe_path:
        return None

    exe_path = Path(exe_path)
    if exe_path.name.lower() != "unturned.exe":
        return exe_path.parent

    return exe_path.parent

def get_server_folder_path(exe_path, server_folder):
    """
    获取服务器文件夹路径：
        U3DS/Servers/服务器文件夹名
    """
    root = get_u3ds_root_from_exe(exe_path)
    if not root:
        return None

    return Path(root) / "Servers" / server_folder

def get_commands_dat_path(exe_path, server_folder):
    """
    获取 Commands.dat 路径。
    """
    sf = get_server_folder_path(exe_path, server_folder)
    if not sf:
        return None

    return sf / "Server" / "Commands.dat"

def get_config_json_path(exe_path, server_folder):
    """
    获取 Config.json 路径。
    """
    sf = get_server_folder_path(exe_path, server_folder)
    if not sf:
        return None

    return sf / "Config.json"

def get_workshop_download_config_path(exe_path, server_folder):
    """
    获取 WorkshopDownloadConfig.json 路径。
    """
    sf = get_server_folder_path(exe_path, server_folder)
    if not sf:
        return None

    return sf / "WorkshopDownloadConfig.json"

def find_latest_server_log_file(exe_path, server_folder):
    """
    尝试查找 Unturned 服务器自身日志文件。
    注意：
        不修改、不删除、不接管服务器日志。
        这里只查找也无法映射显示。
    """
    sf = get_server_folder_path(exe_path, server_folder)
    if not sf or not sf.exists():
        return None

    candidates = []

    # 常见日志目录尝试
    possible_dirs = [
        sf,
        sf / "Logs",
        sf / "Server" / "Logs",
    ]

    for d in possible_dirs:
        if not d.exists():
            continue

        for p in d.rglob("*.log"):
            try:
                candidates.append(p)
            except Exception:
                pass

        for p in d.rglob("*.txt"):
            name = p.name.lower()
            if "log" in name or "latest" in name:
                candidates.append(p)

    if not candidates:
        return None

    candidates.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    return candidates[0]


# ============================================================
# 六、默认配置区域
# ============================================================

def default_config():
    """
    默认配置。
    """
    return {
        "exe_path": "",
        "steamcmd_path": "",
        "server_display_name": "MyServer",
        "server_folder_name": "MyServer",
        "launch_mode": "安全公网服务器 - secureserver",
        "map": "PEI",
        "custom_map_name": "",
        "port": 27015,
        "max_players": 8,
        "auto_save_enabled": True,
        "auto_save_minutes": 10,
        "cheats_enabled": True,
        "auto_download_workshop": False,

        "selected_mods": [],
        "workshop_search_results": [],

        "map_settings": default_map_settings(),

        "theme": default_theme(),

        "last_preset": "",
    }


def default_theme():
    """
    默认配色。
    """
    return {
        "main_bg": "#eaf3ff",
        "top_bg": "#d9eaff",
        "panel_bg": "#d9eaff",
        "border": "#8fb7e8",
        "button_bg": "#2f80ed",
        "button_fg": "#ffffff",
        "button_active": "#1c64c8",
        "accent": "#2f80ed",
        "entry_bg": "#ffffff",
        "entry_fg": "#1d2433",
        "log_bg": "#0f172a",
        "log_fg": "#dbeafe",
        "title_fg": "#1455a3",
        "status_fg": "#1d4ed8",
    }


def builtin_themes():
    """
    官方预设配色。
    """
    return {
        "官方预设-蓝色系": {
            "main_bg": "#eaf3ff",
            "top_bg": "#d9eaff",
            "panel_bg": "#d9eaff",
            "border": "#8fb7e8",
            "button_bg": "#2f80ed",
            "button_fg": "#ffffff",
            "button_active": "#1c64c8",
            "accent": "#2f80ed",
            "entry_bg": "#ffffff",
            "entry_fg": "#1d2433",
            "log_bg": "#0f172a",
            "log_fg": "#dbeafe",
            "title_fg": "#1455a3",
            "status_fg": "#1d4ed8",
        },
        "官方预设-灰色系": {
            "main_bg": "#f3f4f6",
            "top_bg": "#e5e7eb",
            "panel_bg": "#e5e7eb",
            "border": "#9ca3af",
            "button_bg": "#4b5563",
            "button_fg": "#ffffff",
            "button_active": "#374151",
            "accent": "#6b7280",
            "entry_bg": "#ffffff",
            "entry_fg": "#111827",
            "log_bg": "#111827",
            "log_fg": "#e5e7eb",
            "title_fg": "#111827",
            "status_fg": "#374151",
        },
        "官方预设-粉色系": {
            "main_bg": "#fff1f7",
            "top_bg": "#ffd9e8",
            "panel_bg": "#ffe4ef",
            "border": "#f9a8d4",
            "button_bg": "#ec4899",
            "button_fg": "#ffffff",
            "button_active": "#be185d",
            "accent": "#db2777",
            "entry_bg": "#ffffff",
            "entry_fg": "#3b1025",
            "log_bg": "#2a0f1d",
            "log_fg": "#ffe4ef",
            "title_fg": "#be185d",
            "status_fg": "#db2777",
        },
        "官方预设-绿色系": {
            "main_bg": "#ecfdf5",
            "top_bg": "#d1fae5",
            "panel_bg": "#d1fae5",
            "border": "#6ee7b7",
            "button_bg": "#10b981",
            "button_fg": "#ffffff",
            "button_active": "#047857",
            "accent": "#059669",
            "entry_bg": "#ffffff",
            "entry_fg": "#052e16",
            "log_bg": "#052e16",
            "log_fg": "#d1fae5",
            "title_fg": "#047857",
            "status_fg": "#059669",
        },
        "官方预设-暗色系": {
            "main_bg": "#1f2937",
            "top_bg": "#111827",
            "panel_bg": "#374151",
            "border": "#6b7280",
            "button_bg": "#2563eb",
            "button_fg": "#ffffff",
            "button_active": "#1d4ed8",
            "accent": "#60a5fa",
            "entry_bg": "#111827",
            "entry_fg": "#f9fafb",
            "log_bg": "#020617",
            "log_fg": "#e5e7eb",
            "title_fg": "#93c5fd",
            "status_fg": "#bfdbfe",
        },
    }


def default_map_settings():
    """
    基于 Config_NormalDifficulty.txt 的真实配置项重建的默认值。
    所有键均可在服务器文件中直接写入。
    """
    return {
        "Browser": {
            "Links": [],
            "Icon": "",
            "Thumbnail": "",
            "Desc_Hint": "",
            "Desc_Full": "",
            "Desc_Server_List": "",
            "Login_Token": "",
            "BookmarkHost": "",
            "Is_Using_Anycast_Proxy": False,
            "Monetization": "Unspecified",
        },
        "Server": {
            "Enable_Kick_Input_Spam": True,
            "Enable_Kick_Input_Timeout": True,
            "VAC_Secure": True,
            "BattlEye_Secure": True,
            "Max_Ping_Milliseconds": 750,
            "Timeout_Queue_Seconds": 15,
            "Timeout_Game_Seconds": 30,
            "Max_Packets_Per_Second": 50,
            "Join_Rate_Limit_Window_Seconds": 40,      # 默认40
            "Bad_Packet_Rate_Limit_Window_Seconds": 2.5,
            "Bad_Packet_Rate_Limit_Threshold": 10,
            "Rate_Limit_Kick_Threshold": 10,
            "Max_Clients_With_Same_IP_Address": 64,
            "Max_Clients_With_Same_IP_Address_Log_Warnings": True,
            "Fake_Lag_Threshold_Seconds": 3,
            "Fake_Lag_Log_Warnings": False,
            "Fake_Lag_Damage_Penalty_Multiplier": 0.1,
            "Enable_Scheduled_Shutdown": False,
            "Scheduled_Shutdown_Time": "1:30 am",
            "Scheduled_Shutdown_Warnings": [],
            "Enable_Update_Shutdown": False,
            "Update_Steam_Beta_Name": "public",
            "Update_Shutdown_Warnings": [],
            "Chat_Always_Use_Rich_Text": False,
            "Validate_EconInfo_Hash": True,
            "Use_FakeIP": False,
            "Reset_Vehicles_Outside_Horizontal_Distance": 40000,
        },
        "UnityEvents": {
            "Allow_Server_Messages": False,
            "Allow_Server_Commands": False,
            "Allow_Client_Messages": False,
            "Allow_Client_Commands": False,
        },
        "Gameplay": {
            "Repair_Level_Max": 3,
            "Hitmarkers": True,
            "Crosshair": True,
            "Ballistics": True,
            "Chart": True,
            "Satellite": False,
            "Compass": False,
            "Group_Map": True,
            "Group_HUD": True,
            "Group_Player_List": True,
            "Allow_Static_Groups": True,
            "Allow_Dynamic_Groups": True,
            "Allow_Lobby_Groups": True,
            "Allow_Shoulder_Camera": True,
            "Can_Suicide": True,
            "Friendly_Fire": False,
            "Bypass_Buildable_Mobility": False,
            "Bypass_No_Building_Zones": False,
            "Bypass_Building_In_Safezones": False,
            "Allow_Holidays": True,
            "Allow_Freeform_Buildables": True,
            "Allow_Freeform_Buildables_On_Vehicles": True,
            "Enable_Damage_Flinch": True,
            "Enable_Explosion_Camera_Shake": True,
            "Enable_Workstation_Requirements": True,
            "Disable_Motion_Sickness_Options": False,
            "Disable_Foliage_Off": False,
            "Use_2D_Scope_Overlay": False,
            "Enable_Fishing_Catch_Challenge": True,
            "Timer_Exit": 10,
            "Timer_Respawn": 10,
            "Timer_Home": 30,
            "Timer_Leave_Group": 30,
            "Max_Group_Members": 0,
            "Explosion_Launch_Speed_Multiplier": 1.0,
            "AirStrafing_Acceleration_Multiplier": 1.0,
            "AirStrafing_Deceleration_Multiplier": 1.0,
            "FirstPerson_RecoilMultiplier": 1.0,
            "FirstPerson_AimingRecoilMultiplier": 1.0,
            "FirstPerson_AimingZoomRecoilReduction": 0.25,
            "ThirdPerson_RecoilMultiplier": 1.0,
            "ThirdPerson_SpreadMultiplier": 1.0,
            "Viewmodel_AimingJumpLandMultiplier": 1.0,
            "Viewmodel_AimingMisalignmentMultiplier": 0.2,
            "Min_Fishing_Bite_Interval": 35,
            "Max_Fishing_Bite_Interval": 48,
            "Fishing_MaxStrength_Bite_Interval_Multiplier": 0.3,
            # Perspective 从 Common 迁移到这里，实际写入 Commands.dat
            "Perspective": "Both",
        },
        "Players": {
            "Health_Default": 100,
            "Health_Regen_Min_Food": 90,
            "Health_Regen_Min_Water": 90,
            "Health_Regen_Ticks": 60,
            "Food_Default": 100,
            "Food_Use_Ticks": 350,
            "Food_Damage_Ticks": 15,
            "Water_Default": 100,
            "Water_Use_Ticks": 320,
            "Water_Damage_Ticks": 20,
            "Virus_Default": 100,
            "Virus_Infect": 50,
            "Virus_Use_Ticks": 125,
            "Virus_Damage_Ticks": 25,
            "Leg_Regen_Ticks": 750,
            "Bleed_Damage_Ticks": 10,
            "Bleed_Regen_Ticks": 750,
            "Armor_Multiplier": 1.0,
            "Experience_Multiplier": 1.0,
            "Detect_Radius_Multiplier": 1.0,
            "Ray_Aggressor_Distance": 8.0,
            "Lose_Skills_PvP": 1.0,
            "Lose_Skills_PvE": 1.0,
            "Lose_Skill_Levels_PvP": 1,
            "Lose_Skill_Levels_PvE": 1,
            "Lose_Experience_PvP": 0.5,
            "Lose_Experience_PvE": 0.5,
            "Skill_Cost_Multiplier": 1.0,
            "Lose_Items_PvP": 1.0,
            "Lose_Items_PvE": 1.0,
            "Lose_Clothes_PvP": True,
            "Lose_Clothes_PvE": True,
            "Lose_Weapons_PvP": True,
            "Lose_Weapons_PvE": True,
            "Can_Hurt_Legs": True,
            "Can_Break_Legs": True,
            "Can_Fix_Legs": True,
            "Can_Start_Bleeding": True,
            "Can_Stop_Bleeding": True,
            "Spawn_With_Max_Skills": False,
            "Spawn_With_Stamina_Skills": False,
            "Skillset_Reduces_Skill_Cost": True,
            "Skillset_Prevents_Skill_Loss": True,
            "Prevent_Level_Skill_Overrides": False,
            "Allow_Instakill_Headshots": False,
            "Allow_Per_Character_Saves": False,
            "Enable_Terrain_Color_Kick": True,
        },
        "Zombies": {
            "Spawn_Chance": 0.2,
            "Loot_Chance": 0.55,
            "Crawler_Chance": 0.15,
            "Sprinter_Chance": 0.15,
            "Flanker_Chance": 0.025,
            "Burner_Chance": 0.025,
            "Acid_Chance": 0.025,
            "Boss_Electric_Chance": 0.0,
            "Boss_Wind_Chance": 0.0,
            "Boss_Fire_Chance": 0.0,
            "Spirit_Chance": 0.0,
            "DL_Red_Volatile_Chance": 0.0,
            "DL_Blue_Volatile_Chance": 0.0,
            "Boss_Elver_Stomper_Chance": 0.0,
            "Boss_Kuwait_Chance": 0.0,
            "Respawn_Day_Time": 360,
            "Respawn_Night_Time": 30,
            "Respawn_Beacon_Time": 0,
            "Quest_Boss_Respawn_Interval": 600,
            "Damage_Multiplier": 1.0,
            "Armor_Multiplier": 1.0,
            "Backstab_Multiplier": 1.25,
            "NonHeadshot_Armor_Multiplier": 1.0,
            "Beacon_Experience_Multiplier": 1.0,
            "Full_Moon_Experience_Multiplier": 2.0,
            "Min_Drops": 1,
            "Max_Drops": 1,
            "Min_Mega_Drops": 5,
            "Max_Mega_Drops": 7,
            "Min_Boss_Drops": 8,
            "Max_Boss_Drops": 10,
            "Slow_Movement": False,          # 文件中是布尔值，但你的文件写0.5，可能是错误，改为False
            "Can_Stun": True,
            "Only_Critical_Stuns": False,
            "Weapons_Use_Player_Damage": False,
            "Can_Target_Barricades": True,
            "Can_Target_Structures": True,
            "Can_Target_Vehicles": True,
            "Can_Target_Objects": True,
            "Beacon_Max_Rewards": 0,
            "Beacon_Max_Participants": 0,
            "Beacon_Rewards_Multiplier": 1.0,
        },
        "Animals": {
            "Respawn_Time": 180,
            "Damage_Multiplier": 1.0,
            "Armor_Multiplier": 1.0,
            "Max_Instances_Tiny": 4,
            "Max_Instances_Small": 8,
            "Max_Instances_Medium": 16,
            "Max_Instances_Large": 32,
            "Max_Instances_Insane": 64,
            "Weapons_Use_Player_Damage": False,
        },
        "Vehicles": {
            "Decay_Time": 604800,
            "Decay_Damage_Per_Second": 10,
            "Has_Battery_Chance": 1.0,
            "Min_Battery_Charge": 0.8,
            "Max_Battery_Charge": 1.0,
            "Has_Tire_Chance": 1.0,
            "Respawn_Time": 300,
            "Unlocked_After_Seconds_In_Safezone": 3600,
            "Armor_Multiplier": 1.0,
            "Child_Explosion_Armor_Multiplier": 1.0,
            "Gun_Lowcal_Damage_Multiplier": 1.0,
            "Gun_Highcal_Damage_Multiplier": 1.0,
            "Melee_Damage_Multiplier": 1.0,
            "Melee_Repair_Multiplier": 1.0,
            "Max_Instances_Tiny": 4,
            "Max_Instances_Small": 8,
            "Max_Instances_Medium": 16,
            "Max_Instances_Large": 32,
            "Max_Instances_Insane": 64,
            "Min_Natural_Vehicles": 16,
        },
        "Items": {
            "Spawn_Chance": 0.35,
            "Despawn_Dropped_Time": 900,
            "Despawn_Natural_Time": 900,
            "Respawn_Time": 300,
            "Quality_Full_Chance": 0.1,
            "Quality_Multiplier": 1.0,
            "Gun_Bullets_Full_Chance": 0.05,
            "Gun_Bullets_Multiplier": 1.0,
            "Magazine_Bullets_Full_Chance": 0.05,
            "Magazine_Bullets_Multiplier": 1.0,
            "Crate_Bullets_Full_Chance": 0.05,
            "Crate_Bullets_Multiplier": 1.0,
            "Has_Durability": True,
            "Food_Spawns_At_Full_Quality": False,
            "Water_Spawns_At_Full_Quality": False,
            "Clothing_Spawns_At_Full_Quality": False,
            "Weapons_Spawn_At_Full_Quality": False,
            "Default_Spawns_At_Full_Quality": False,
            "Clothing_Has_Durability": True,
            "Weapons_Have_Durability": True,
        },
        "Objects": {
            "Binary_State_Reset_Multiplier": 1.0,
            "Fuel_Reset_Multiplier": 1.0,
            "Water_Reset_Multiplier": 1.0,
            "Resource_Reset_Multiplier": 1.0,
            "Resource_Drops_Multiplier": 1.0,
            "Rubble_Reset_Multiplier": 1.0,
            "Allow_Holiday_Drops": True,
            "Items_Obstruct_Tree_Respawns": True,
        },
        "Events": {
            "Rain_Frequency_Min": 2.3,
            "Rain_Frequency_Max": 5.6,
            "Rain_Duration_Min": 0.05,
            "Rain_Duration_Max": 0.15,
            "Snow_Frequency_Min": 1.3,
            "Snow_Frequency_Max": 4.6,
            "Snow_Duration_Min": 0.2,
            "Snow_Duration_Max": 0.5,
            "Weather_Frequency_Multiplier": 1.0,
            "Weather_Duration_Multiplier": 1.0,
            "Airdrop_Frequency_Min": 0.8,
            "Airdrop_Frequency_Max": 6.5,
            "Airdrop_Speed": 128.0,
            "Airdrop_Force": False,
            "Arena_Min_Players": 2,
            "Arena_Compactor_Damage": 9,
            "Arena_Compactor_Extra_Damage_Per_Second": 1,
            "Arena_Clear_Timer": 5,
            "Arena_Finale_Timer": 10,
            "Arena_Restart_Timer": 15,
            "Arena_Compactor_Delay_Timer": 1,
            "Arena_Compactor_Pause_Timer": 5,
            "Use_Airdrops": True,
            "Arena_Use_Compactor_Pause": True,
            "Arena_Compactor_Speed_Tiny": 0.5,
            "Arena_Compactor_Speed_Small": 1.5,
            "Arena_Compactor_Speed_Medium": 3.0,
            "Arena_Compactor_Speed_Large": 4.5,
            "Arena_Compactor_Speed_Insane": 6.0,
            "Arena_Compactor_Shrink_Factor": 0.5,
        },
        "Barricades": {
            "Decay_Time": 604800,
            "Armor_Lowtier_Multiplier": 1.0,
            "Armor_Hightier_Multiplier": 0.5,
            "Gun_Lowcal_Damage_Multiplier": 1.0,
            "Gun_Highcal_Damage_Multiplier": 1.0,
            "Melee_Damage_Multiplier": 1.0,
            "Melee_Repair_Multiplier": 1.0,
            "Allow_Item_Placement_On_Vehicle": True,
            "Allow_Trap_Placement_On_Vehicle": True,
            "Max_Item_Distance_From_Hull": 64,
            "Max_Trap_Distance_From_Hull": 16,
        },
        "Structures": {
            "Decay_Time": 604800,
            "Armor_Lowtier_Multiplier": 1.0,
            "Armor_Hightier_Multiplier": 0.5,
            "Gun_Lowcal_Damage_Multiplier": 1.0,
            "Gun_Highcal_Damage_Multiplier": 1.0,
            "Melee_Damage_Multiplier": 1.0,
            "Melee_Repair_Multiplier": 1.0,
        },
    }
# ============================================================
# 七、Steam 创意工坊信息获取区域
# ============================================================

def fetch_steam_workshop_info(mod_id):
    """
    宽松模式获取 Steam 创意工坊信息。

    新逻辑：
        1. 只要 Mod ID 是数字，就一定返回一个可用条目。
        2. 能读取 Steam 网页，就使用网页名称和作者。
        3. 不能读取网页，就使用占位名称。
        4. 启动器不负责下载 Mod，只负责写入 ID。
    """
    mod_id = str(mod_id or "").strip()

    if not mod_id.isdigit():
        raise ValueError("Mod ID 必须是数字。")

    url = STEAM_WORKSHOP_URL.format(mod_id=mod_id)

    fallback_info = {
        "id": mod_id,
        "name": f"名称未找到：ID{mod_id}",
        "version": "",
        "type": "普通Mod",
        "author": "未知",
        "url": url,
        "custom_map_name": "",
        "is_map": False,
    }

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0 Safari/537.36"
        )
    }

    req = Request(url, headers=headers)

    try:
        with urlopen(req, timeout=8) as resp:
            page_html = resp.read().decode("utf-8", errors="ignore")
    except Exception:
        # 关键：这里不再报错，直接返回占位信息
        return fallback_info

    title = ""

    m = re.search(
        r'<div[^>]*class="workshopItemTitle"[^>]*>(.+?)</div>',
        page_html,
        re.S | re.I
    )
    if m:
        title = re.sub(r"<.*?>", "", m.group(1))
        title = re.sub(r"\s+", " ", title).strip()

    if not title:
        m = re.search(r"<title>(.+?)</title>", page_html, re.S | re.I)
        if m:
            title = re.sub(r"\s+", " ", m.group(1)).strip()
            title = title.replace("Steam Workshop::", "").strip()

    author = ""

    m = re.search(
        r'<div[^>]*class="friendBlockContent"[^>]*>\s*(.+?)\s*<br',
        page_html,
        re.S | re.I
    )
    if m:
        author = re.sub(r"<.*?>", "", m.group(1))
        author = re.sub(r"\s+", " ", author).strip()

    if not author:
        m = re.search(
            r'workshopItemAuthorName[^>]*>(.+?)<',
            page_html,
            re.S | re.I
        )
        if m:
            author = re.sub(r"<.*?>", "", m.group(1))
            author = re.sub(r"\s+", " ", author).strip()

    if not title:
        title = fallback_info["name"]

    if not author:
        author = "未知"

    mod_type = "普通Mod"
    is_map = False

    if re.search(r"\bMap\b|地图", page_html, re.I):
        mod_type = "地图"
        is_map = True

    return {
        "id": mod_id,
        "name": title,
        "version": "",
        "type": mod_type,
        "author": author,
        "url": url,
        "custom_map_name": title if is_map else "",
        "is_map": is_map,
    }

# ============================================================
# 八、主程序类区域
# ============================================================

class UnturnedLauncherApp(tk.Tk):
    """
    Unturned 服务器启动器主窗口。
    """

    # ------------------------------------------------------------
    # 初始化区域
    # ------------------------------------------------------------

    def __init__(self):
        super().__init__()

        self.title(APP_NAME)
        self.geometry("1280x720")
        self.minsize(1100, 650)

        self.protocol("WM_DELETE_WINDOW", self.on_window_close)

        self.config_data = self.load_config()
        self.theme = self.config_data.get("theme", default_theme())

        self.server_process = None
        self.server_running = False

        self.output_queue = queue.Queue()
        self.server_log_tail_thread = None
        self.server_log_tail_stop = threading.Event()
        self.last_log_file = None
        self.last_log_position = 0

        self.auto_save_job = None

        self.widget_groups = {
            "buttons": [],
            "entries": [],
            "text_logs": [],
            "labels": [],
            "frames": [],
            "labelframes": [],
            "trees": [],
        }

        self.build_ui()
        self.apply_theme()
        self.load_values_to_ui()
        self.refresh_map_list()
        self.refresh_preset_list()
        self.refresh_backend_log()
        self.after(300, self.process_output_queue)

        write_backend_log("启动器正常启动")

    # ------------------------------------------------------------
    # 配置读取与保存区域
    # ------------------------------------------------------------

    def load_config(self):
        """
        读取启动器配置。
        """
        data = read_json_file(CONFIG_FILE, default_config())

        # 补齐新增字段，避免旧配置缺字段导致报错
        def merge_default(default, current):
            if isinstance(default, dict):
                if not isinstance(current, dict):
                    current = {}
                for k, v in default.items():
                    current[k] = merge_default(v, current.get(k))
                return current
            else:
                return current if current is not None else default

        data = merge_default(default_config(), data)
        return data

    def collect_config_from_ui(self):
        """
        从界面收集当前配置。
        """
        cfg = self.config_data

        cfg["exe_path"] = self.exe_path_var.get().strip()
        cfg["steamcmd_path"] = self.steamcmd_path_var.get().strip()
        cfg["server_display_name"] = self.server_name_var.get().strip() or "MyServer"
        cfg["server_folder_name"] = normalize_server_folder_name(self.server_folder_var.get())
        cfg["launch_mode"] = self.launch_mode_var.get()
        cfg["map"] = self.map_var.get().strip() or "PEI"
        cfg["custom_map_name"] = self.custom_map_var.get().strip()
        cfg["port"] = safe_int(self.port_var.get(), 27015, 1, 65535)
        cfg["max_players"] = safe_int(self.max_players_var.get(), 8, 1, 128)
        cfg["auto_save_enabled"] = bool(self.auto_save_enabled_var.get())
        cfg["auto_save_minutes"] = safe_int(self.auto_save_minutes_var.get(), 10, 1, 1440)
        cfg["cheats_enabled"] = bool(self.cheats_enabled_var.get())
        cfg["auto_download_workshop"] = bool(self.auto_download_workshop_var.get())

        cfg["theme"] = self.theme

        return cfg

    def save_config(self, silent=False):
        """
        保存当前配置。
        """
        try:
            self.collect_config_from_ui()
            write_json_file(CONFIG_FILE, self.config_data)
            self.log_launcher("当前服务器配置已保存。")
            if not silent:
                messagebox.showinfo("保存成功", "当前服务器配置已保存。")
        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("保存失败", str(e))

    # ------------------------------------------------------------
    # 界面基础组件区域
    # ------------------------------------------------------------

    def build_ui(self):
        """
        构建主界面。
        """
        self.configure(bg=self.theme.get("main_bg"))

        # 顶部标题栏
        self.top_frame = tk.Frame(self)
        self.top_frame.pack(fill="x")
        self.widget_groups["frames"].append(self.top_frame)

        self.title_label = tk.Label(
            self.top_frame,
            text=APP_NAME,
            font=("Microsoft YaHei UI", 18, "bold"),
            anchor="w"
        )
        self.title_label.pack(side="left", padx=12, pady=4)
        self.widget_groups["labels"].append(self.title_label)

        self.status_label = tk.Label(
            self.top_frame,
            text="未启动",
            font=("Microsoft YaHei UI", 12, "bold"),
            anchor="e"
        )
        self.status_label.pack(side="right", padx=16)
        self.widget_groups["labels"].append(self.status_label)

        # 选项卡
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=4)

        self.tab_server = tk.Frame(self.notebook)
        self.tab_workshop = tk.Frame(self.notebook)
        self.tab_map = tk.Frame(self.notebook)
        self.tab_presets = tk.Frame(self.notebook)
        self.tab_theme = tk.Frame(self.notebook)
        self.tab_tutorial = tk.Frame(self.notebook)
        self.tab_creator = tk.Frame(self.notebook)
        self.tab_backend = tk.Frame(self.notebook)

        for f in [
            self.tab_server,
            self.tab_workshop,
            self.tab_map,
            self.tab_presets,
            self.tab_theme,
            self.tab_tutorial,
            self.tab_creator,
            self.tab_backend,
        ]:
            self.widget_groups["frames"].append(f)

        self.notebook.add(self.tab_server, text="服务器")
        self.notebook.add(self.tab_workshop, text="创意工坊")
        self.notebook.add(self.tab_map, text="地图设置")
        self.notebook.add(self.tab_presets, text="综合预设")
        self.notebook.add(self.tab_theme, text="启动器配色")
        self.notebook.add(self.tab_tutorial, text="新手教学")
        self.notebook.add(self.tab_creator, text="创作者")
        self.notebook.add(self.tab_backend, text="后台日志")

        self.build_server_tab()
        self.build_workshop_tab()
        self.build_map_tab()
        self.build_presets_tab()
        self.build_theme_tab()
        self.build_tutorial_tab()
        self.build_creator_tab()
        self.build_backend_tab()

    def make_label_frame(self, parent, text):
        """
        创建带标题的区域。
        """
        lf = tk.LabelFrame(
            parent,
            text=text,
            font=("Microsoft YaHei UI", 9, "bold")
        )
        self.widget_groups["labelframes"].append(lf)
        return lf

    def make_button(self, parent, text, command, width=None):
        """
        创建统一风格按钮。
        """
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            relief="flat",
            cursor="hand2",
            width=width
        )
        self.widget_groups["buttons"].append(btn)
        return btn

    def make_entry(self, parent, textvariable=None, width=None):
        """
        创建输入框。
        """
        ent = tk.Entry(parent, textvariable=textvariable, width=width)
        self.widget_groups["entries"].append(ent)
        return ent

    def make_text(self, parent, height=10, wrap="word"):
        """
        创建文本框。
        """
        txt = tk.Text(parent, height=height, wrap=wrap)
        self.widget_groups["text_logs"].append(txt)
        return txt

    def make_tree(self, parent, columns, headings):
        """
        创建表格。
        """
        tree = ttk.Treeview(parent, columns=columns, show="headings")
        for col, head in zip(columns, headings):
            tree.heading(col, text=head)
            tree.column(col, anchor="center", width=120)

        self.widget_groups["trees"].append(tree)
        return tree
    # ------------------------------------------------------------
    # 鼠标滚轮绑定辅助区域
    # ------------------------------------------------------------

    def bind_mousewheel_to_widget(self, widget, canvas):
        """
        将鼠标滚轮绑定到指定 Canvas。
        用于服务器设置区、地图设置区等滚动区域。

        Windows/macOS/Linux 做了兼容处理。
        鼠标进入区域时绑定，离开区域时解绑，避免影响其它区域。
        """
        def _on_mousewheel(event):
            try:
                if event.num == 4:
                    canvas.yview_scroll(-1, "units")
                elif event.num == 5:
                    canvas.yview_scroll(1, "units")
                else:
                    delta = int(-1 * (event.delta / 120))
                    canvas.yview_scroll(delta, "units")
            except Exception:
                pass

        def _bind(_event=None):
            try:
                widget.bind_all("<MouseWheel>", _on_mousewheel)
                widget.bind_all("<Button-4>", _on_mousewheel)
                widget.bind_all("<Button-5>", _on_mousewheel)
            except Exception:
                pass

        def _unbind(_event=None):
            try:
                widget.unbind_all("<MouseWheel>")
                widget.unbind_all("<Button-4>")
                widget.unbind_all("<Button-5>")
            except Exception:
                pass

        widget.bind("<Enter>", _bind)
        widget.bind("<Leave>", _unbind)

    def get_map_setting_chinese_name(self, section_name, full_key):
        """
        返回地图设置项的中英对照显示名。
        """
        mapping = {
            # ==================== Gameplay ====================
            "Gameplay.Repair_Level_Max": "最大修理等级",
            "Gameplay.Hitmarkers": "命中标记",
            "Gameplay.Crosshair": "准星",
            "Gameplay.Ballistics": "弹道系统（重力/飞行时间）",
            "Gameplay.Chart": "简易地图（纸质）",
            "Gameplay.Satellite": "卫星地图（GPS）",
            "Gameplay.Compass": "指南针",
            "Gameplay.Group_Map": "地图显示队伍成员",
            "Gameplay.Group_HUD": "HUD显示队友名字",
            "Gameplay.Group_Player_List": "玩家列表显示队伍",
            "Gameplay.Allow_Static_Groups": "允许Steam群组作为静态队伍",
            "Gameplay.Allow_Dynamic_Groups": "允许动态组队",
            "Gameplay.Allow_Lobby_Groups": "允许Steam大厅自动组队",
            "Gameplay.Allow_Shoulder_Camera": "允许肩射视角",
            "Gameplay.Can_Suicide": "允许玩家自杀",
            "Gameplay.Friendly_Fire": "队友伤害",
            "Gameplay.Bypass_Buildable_Mobility": "绕过建筑移动限制",
            "Gameplay.Bypass_No_Building_Zones": "无视禁止建造区域",
            "Gameplay.Bypass_Building_In_Safezones": "允许在安全区建造",
            "Gameplay.Allow_Holidays": "启用节日活动",
            "Gameplay.Allow_Freeform_Buildables": "允许自由放置建筑",
            "Gameplay.Allow_Freeform_Buildables_On_Vehicles": "允许载具上自由放置建筑",
            "Gameplay.Enable_Damage_Flinch": "受伤时准星晃动",
            "Gameplay.Enable_Explosion_Camera_Shake": "爆炸镜头抖动",
            "Gameplay.Enable_Workstation_Requirements": "合成需要工作台",
            "Gameplay.Disable_Motion_Sickness_Options": "禁用防晕眩选项",
            "Gameplay.Disable_Foliage_Off": "强制植被密度不低于低",
            "Gameplay.Use_2D_Scope_Overlay": "使用2D瞄准镜叠加层",
            "Gameplay.Enable_Fishing_Catch_Challenge": "钓鱼需要QTE挑战",
            "Gameplay.Timer_Exit": "退出倒计时/秒",
            "Gameplay.Timer_Respawn": "重生倒计时/秒",
            "Gameplay.Timer_Home": "回家倒计时/秒",
            "Gameplay.Timer_Leave_Group": "离开队伍倒计时/秒",
            "Gameplay.Max_Group_Members": "最大队伍人数",
            "Gameplay.Explosion_Launch_Speed_Multiplier": "爆炸击飞速度倍率",
            "Gameplay.AirStrafing_Acceleration_Multiplier": "空中转向加速倍率",
            "Gameplay.AirStrafing_Deceleration_Multiplier": "空中减速倍率",
            "Gameplay.FirstPerson_RecoilMultiplier": "第一人称后坐力倍率",
            "Gameplay.FirstPerson_AimingRecoilMultiplier": "第一人称瞄准后坐力倍率",
            "Gameplay.FirstPerson_AimingZoomRecoilReduction": "第一人称瞄准缩放减后坐力",
            "Gameplay.ThirdPerson_RecoilMultiplier": "第三人称后坐力倍率",
            "Gameplay.ThirdPerson_SpreadMultiplier": "第三人称散布倍率",
            "Gameplay.Viewmodel_AimingJumpLandMultiplier": "瞄准时跳落武器晃动倍率",
            "Gameplay.Viewmodel_AimingMisalignmentMultiplier": "瞄准时武器偏移倍率",
            "Gameplay.Min_Fishing_Bite_Interval": "钓鱼最短咬钩间隔/秒",
            "Gameplay.Max_Fishing_Bite_Interval": "钓鱼最长咬钩间隔/秒",
            "Gameplay.Fishing_MaxStrength_Bite_Interval_Multiplier": "满力抛竿咬钩间隔倍率",
            "Gameplay.Perspective": "视角许可（Commands.dat）",   # 写入 Commands.dat
    
            # ==================== Browser ====================
            "Browser.Links": "服务器链接列表",
            "Browser.Icon": "服务器图标URL（64x64）",
            "Browser.Thumbnail": "服务器缩略图URL（32x32）",
            "Browser.Desc_Hint": "简短描述（大厅菜单）",
            "Browser.Desc_Full": "完整描述（大厅右下角）",
            "Browser.Desc_Server_List": "服务器列表简短描述",
            "Browser.Login_Token": "Steam游戏服务器登录令牌",
            "Browser.BookmarkHost": "自定义主机地址（用于假IP）",
            "Browser.Is_Using_Anycast_Proxy": "是否使用任播代理",
            "Browser.Monetization": "变现方式",
    
            # ==================== Server ====================
            "Server.Enable_Kick_Input_Spam": "踢出输入刷包玩家",
            "Server.Enable_Kick_Input_Timeout": "踢出输入超时玩家",
            "Server.VAC_Secure": "启用VAC反作弊",
            "Server.BattlEye_Secure": "启用BattlEye反作弊",
            "Server.Max_Ping_Milliseconds": "最大允许延迟/毫秒",
            "Server.Timeout_Queue_Seconds": "排队超时/秒",
            "Server.Timeout_Game_Seconds": "游戏超时/秒",
            "Server.Max_Packets_Per_Second": "每秒最大数据包数",
            "Server.Join_Rate_Limit_Window_Seconds": "加入限流窗口/秒",
            "Server.Bad_Packet_Rate_Limit_Window_Seconds": "坏包限流窗口/秒",
            "Server.Bad_Packet_Rate_Limit_Threshold": "坏包限流阈值",
            "Server.Rate_Limit_Kick_Threshold": "限流踢出阈值",
            "Server.Max_Clients_With_Same_IP_Address": "同一IP最大客户端数",
            "Server.Max_Clients_With_Same_IP_Address_Log_Warnings": "同IP限制记录警告",
            "Server.Fake_Lag_Threshold_Seconds": "假延迟检测阈值/秒",
            "Server.Fake_Lag_Log_Warnings": "记录假延迟警告",
            "Server.Fake_Lag_Damage_Penalty_Multiplier": "假延迟惩罚伤害倍率",
            "Server.Enable_Scheduled_Shutdown": "启用定时关机",
            "Server.Scheduled_Shutdown_Time": "定时关机时间",
            "Server.Scheduled_Shutdown_Warnings": "定时关机警告间隔",
            "Server.Enable_Update_Shutdown": "更新时自动关机",
            "Server.Update_Steam_Beta_Name": "更新Steam分支名",
            "Server.Update_Shutdown_Warnings": "更新关机警告间隔",
            "Server.Chat_Always_Use_Rich_Text": "聊天始终使用富文本",
            "Server.Validate_EconInfo_Hash": "验证EconInfo哈希",
            "Server.Use_FakeIP": "使用假IP",
            "Server.Reset_Vehicles_Outside_Horizontal_Distance": "重置超边界载具距离阈值",
    
            # ==================== UnityEvents ====================
            "UnityEvents.Allow_Server_Messages": "允许服务器消息广播",
            "UnityEvents.Allow_Server_Commands": "允许服务器执行命令",
            "UnityEvents.Allow_Client_Messages": "允许客户端消息广播",
            "UnityEvents.Allow_Client_Commands": "允许客户端执行命令",
    
            # ==================== Players ====================
            "Players.Health_Default": "初始生命值",
            "Players.Health_Regen_Min_Food": "回血所需最低食物",
            "Players.Health_Regen_Min_Water": "回血所需最低水分",
            "Players.Health_Regen_Ticks": "回血间隔Tick",
            "Players.Food_Default": "初始饥饿值",
            "Players.Food_Use_Ticks": "饥饿消耗间隔Tick",
            "Players.Food_Damage_Ticks": "饥饿伤害间隔Tick",
            "Players.Water_Default": "初始口渴值",
            "Players.Water_Use_Ticks": "口渴消耗间隔Tick",
            "Players.Water_Damage_Ticks": "口渴伤害间隔Tick",
            "Players.Virus_Default": "初始免疫力",
            "Players.Virus_Infect": "感染触发阈值",
            "Players.Virus_Use_Ticks": "感染消耗间隔Tick",
            "Players.Virus_Damage_Ticks": "感染伤害间隔Tick",
            "Players.Leg_Regen_Ticks": "腿伤恢复间隔Tick",
            "Players.Bleed_Damage_Ticks": "流血伤害间隔Tick",
            "Players.Bleed_Regen_Ticks": "流血自愈间隔Tick",
            "Players.Armor_Multiplier": "玩家护甲倍率",
            "Players.Experience_Multiplier": "经验获取倍率",
            "Players.Detect_Radius_Multiplier": "被怪物发现距离倍率",
            "Players.Ray_Aggressor_Distance": "射线攻击者判定距离",
            "Players.Lose_Skills_PvP": "PVP死亡技能保留比例",
            "Players.Lose_Skills_PvE": "PVE死亡技能保留比例",
            "Players.Lose_Skill_Levels_PvP": "PVP死亡技能等级损失数",
            "Players.Lose_Skill_Levels_PvE": "PVE死亡技能等级损失数",
            "Players.Lose_Experience_PvP": "PVP死亡经验保留比例",
            "Players.Lose_Experience_PvE": "PVE死亡经验保留比例",
            "Players.Skill_Cost_Multiplier": "技能购买花费倍率",
            "Players.Lose_Items_PvP": "PVP死亡物品掉落概率",
            "Players.Lose_Items_PvE": "PVE死亡物品掉落概率",
            "Players.Lose_Clothes_PvP": "PVP死亡衣物掉落",
            "Players.Lose_Clothes_PvE": "PVE死亡衣物掉落",
            "Players.Lose_Weapons_PvP": "PVP死亡武器掉落",
            "Players.Lose_Weapons_PvE": "PVE死亡武器掉落",
            "Players.Can_Hurt_Legs": "允许摔落受伤腿",
            "Players.Can_Break_Legs": "允许摔断腿",
            "Players.Can_Fix_Legs": "允许腿伤自动恢复",
            "Players.Can_Start_Bleeding": "允许开始流血",
            "Players.Can_Stop_Bleeding": "允许流血自愈",
            "Players.Spawn_With_Max_Skills": "出生即满技能",
            "Players.Spawn_With_Stamina_Skills": "出生即满耐力相关技能",
            "Players.Skillset_Reduces_Skill_Cost": "专精减半技能花费",
            "Players.Skillset_Prevents_Skill_Loss": "专精防止技能丢失",
            "Players.Prevent_Level_Skill_Overrides": "禁止等级覆盖技能",
            "Players.Allow_Instakill_Headshots": "狙击枪爆头无视护甲",
            "Players.Allow_Per_Character_Saves": "每个角色独立存档",
            "Players.Enable_Terrain_Color_Kick": "皮肤颜色接近地形时踢出",
    
            # ==================== Zombies ====================
            "Zombies.Spawn_Chance": "僵尸生成概率",
            "Zombies.Loot_Chance": "僵尸掉落概率",
            "Zombies.Crawler_Chance": "爬行僵尸概率",
            "Zombies.Sprinter_Chance": "奔跑僵尸概率",
            "Zombies.Flanker_Chance": "包抄僵尸概率",
            "Zombies.Burner_Chance": "燃烧僵尸概率",
            "Zombies.Acid_Chance": "酸液僵尸概率",
            "Zombies.Boss_Electric_Chance": "电系Boss概率",
            "Zombies.Boss_Wind_Chance": "风系Boss概率",
            "Zombies.Boss_Fire_Chance": "火系Boss概率",
            "Zombies.Spirit_Chance": "幽灵僵尸概率",
            "Zombies.DL_Red_Volatile_Chance": "消逝的光芒红色夜魔概率",
            "Zombies.DL_Blue_Volatile_Chance": "消逝的光芒蓝色夜魔概率",
            "Zombies.Boss_Elver_Stomper_Chance": "Elver最终Boss概率",
            "Zombies.Boss_Kuwait_Chance": "Kuwait最终Boss概率",
            "Zombies.Respawn_Day_Time": "白天僵尸刷新时间/秒",
            "Zombies.Respawn_Night_Time": "夜晚僵尸刷新时间/秒",
            "Zombies.Respawn_Beacon_Time": "信标僵尸刷新时间/秒",
            "Zombies.Quest_Boss_Respawn_Interval": "任务Boss重生间隔/秒",
            "Zombies.Damage_Multiplier": "僵尸伤害倍率",
            "Zombies.Armor_Multiplier": "僵尸护甲倍率（受到伤害的倒数）",
            "Zombies.Backstab_Multiplier": "背刺伤害倍率",
            "Zombies.NonHeadshot_Armor_Multiplier": "非爆头伤害倍率",
            "Zombies.Beacon_Experience_Multiplier": "信标经验倍率",
            "Zombies.Full_Moon_Experience_Multiplier": "满月经验倍率",
            "Zombies.Min_Drops": "普通僵尸最少掉落物品数",
            "Zombies.Max_Drops": "普通僵尸最多掉落物品数",
            "Zombies.Min_Mega_Drops": "巨型僵尸最少掉落",
            "Zombies.Max_Mega_Drops": "巨型僵尸最多掉落",
            "Zombies.Min_Boss_Drops": "Boss最少掉落",
            "Zombies.Max_Boss_Drops": "Boss最多掉落",
            "Zombies.Slow_Movement": "僵尸减速（布尔）",
            "Zombies.Can_Stun": "僵尸可被击晕",
            "Zombies.Only_Critical_Stuns": "仅爆头/背刺可击晕",
            "Zombies.Weapons_Use_Player_Damage": "武器使用玩家伤害值对僵尸",
            "Zombies.Can_Target_Barricades": "僵尸可攻击路障",
            "Zombies.Can_Target_Structures": "僵尸可攻击建筑",
            "Zombies.Can_Target_Vehicles": "僵尸可攻击载具",
            "Zombies.Can_Target_Objects": "僵尸可攻击地图物体",
            "Zombies.Beacon_Max_Rewards": "信标最大掉落物品数",
            "Zombies.Beacon_Max_Participants": "信标最大参与玩家数",
            "Zombies.Beacon_Rewards_Multiplier": "信标掉落倍率",
    
            # ==================== Animals ====================
            "Animals.Respawn_Time": "动物刷新时间/秒",
            "Animals.Damage_Multiplier": "动物伤害倍率",
            "Animals.Armor_Multiplier": "动物护甲倍率",
            "Animals.Max_Instances_Tiny": "极小地图动物上限",
            "Animals.Max_Instances_Small": "小地图动物上限",
            "Animals.Max_Instances_Medium": "中地图动物上限",
            "Animals.Max_Instances_Large": "大地图动物上限",
            "Animals.Max_Instances_Insane": "巨型地图动物上限",
            "Animals.Weapons_Use_Player_Damage": "武器使用玩家伤害值对动物",
    
            # ==================== Vehicles ====================
            "Vehicles.Decay_Time": "载具衰退时间/秒",
            "Vehicles.Decay_Damage_Per_Second": "衰退每秒伤害",
            "Vehicles.Has_Battery_Chance": "生成时带电池概率",
            "Vehicles.Min_Battery_Charge": "最小初始电量",
            "Vehicles.Max_Battery_Charge": "最大初始电量",
            "Vehicles.Has_Tire_Chance": "每个轮胎存在概率",
            "Vehicles.Respawn_Time": "载具重生时间/秒",
            "Vehicles.Unlocked_After_Seconds_In_Safezone": "安全区自动解锁时间/秒",
            "Vehicles.Armor_Multiplier": "载具护甲倍率（受到伤害）",
            "Vehicles.Child_Explosion_Armor_Multiplier": "路障阻挡爆炸伤害倍率",
            "Vehicles.Gun_Lowcal_Damage_Multiplier": "轻武器对载具伤害倍率",
            "Vehicles.Gun_Highcal_Damage_Multiplier": "重武器对载具伤害倍率",
            "Vehicles.Melee_Damage_Multiplier": "近战对载具伤害倍率",
            "Vehicles.Melee_Repair_Multiplier": "近战修理载具倍率",
            "Vehicles.Max_Instances_Tiny": "极小地图载具自然生成上限",
            "Vehicles.Max_Instances_Small": "小地图载具自然生成上限",
            "Vehicles.Max_Instances_Medium": "中地图载具自然生成上限",
            "Vehicles.Max_Instances_Large": "大地图载具自然生成上限",
            "Vehicles.Max_Instances_Insane": "巨型地图载具自然生成上限",
            "Vehicles.Min_Natural_Vehicles": "最少自然载具数量",
    
            # ==================== Items ====================
            "Items.Spawn_Chance": "物品生成概率（比例）",
            "Items.Despawn_Dropped_Time": "丢弃物品消失时间/秒",
            "Items.Despawn_Natural_Time": "自然物品消失时间/秒",
            "Items.Respawn_Time": "物品重生时间/秒",
            "Items.Quality_Full_Chance": "满品质概率",
            "Items.Quality_Multiplier": "品质倍率",
            "Items.Gun_Bullets_Full_Chance": "枪械满弹概率",
            "Items.Gun_Bullets_Multiplier": "枪械子弹倍率",
            "Items.Magazine_Bullets_Full_Chance": "弹匣满弹概率",
            "Items.Magazine_Bullets_Multiplier": "弹匣子弹倍率",
            "Items.Crate_Bullets_Full_Chance": "弹药箱满量概率",
            "Items.Crate_Bullets_Multiplier": "弹药箱弹药倍率",
            "Items.Has_Durability": "启用物品耐久度",
            "Items.Food_Spawns_At_Full_Quality": "食物生成满品质",
            "Items.Water_Spawns_At_Full_Quality": "水源生成满品质",
            "Items.Clothing_Spawns_At_Full_Quality": "衣物生成满品质",
            "Items.Weapons_Spawn_At_Full_Quality": "武器生成满品质",
            "Items.Default_Spawns_At_Full_Quality": "默认物品生成满品质",
            "Items.Clothing_Has_Durability": "衣物有耐久度",
            "Items.Weapons_Have_Durability": "武器有耐久度",
    
            # ==================== Objects ====================
            "Objects.Binary_State_Reset_Multiplier": "二元状态重置倍率",
            "Objects.Fuel_Reset_Multiplier": "燃料重置倍率",
            "Objects.Water_Reset_Multiplier": "水资源重置倍率",
            "Objects.Resource_Reset_Multiplier": "资源重生倍率",
            "Objects.Resource_Drops_Multiplier": "资源掉落倍率",
            "Objects.Rubble_Reset_Multiplier": "可破坏物修复倍率",
            "Objects.Allow_Holiday_Drops": "节日特殊掉落",
            "Objects.Items_Obstruct_Tree_Respawns": "树桩上物品阻止树木再生",
    
            # ==================== Events ====================
            "Events.Rain_Frequency_Min": "雨天最小间隔/天",
            "Events.Rain_Frequency_Max": "雨天最大间隔/天",
            "Events.Rain_Duration_Min": "雨天最短持续时间/天",
            "Events.Rain_Duration_Max": "雨天最长持续时间/天",
            "Events.Snow_Frequency_Min": "雪天最小间隔/天",
            "Events.Snow_Frequency_Max": "雪天最大间隔/天",
            "Events.Snow_Duration_Min": "雪天最短持续时间/天",
            "Events.Snow_Duration_Max": "雪天最长持续时间/天",
            "Events.Weather_Frequency_Multiplier": "天气频率倍率",
            "Events.Weather_Duration_Multiplier": "天气持续时间倍率",
            "Events.Airdrop_Frequency_Min": "空投最小间隔/天",
            "Events.Airdrop_Frequency_Max": "空投最大间隔/天",
            "Events.Airdrop_Speed": "空投飞机速度/米每秒",
            "Events.Airdrop_Force": "空投上升力（反重力）",
            "Events.Arena_Min_Players": "竞技场最小队伍数",
            "Events.Arena_Compactor_Damage": "竞技场缩圈每秒伤害",
            "Events.Arena_Compactor_Extra_Damage_Per_Second": "每秒额外累积伤害",
            "Events.Arena_Clear_Timer": "准备传送时间/秒",
            "Events.Arena_Finale_Timer": "宣布胜利后等待时间/秒",
            "Events.Arena_Restart_Timer": "中场休息时间/秒",
            "Events.Arena_Compactor_Delay_Timer": "首次缩圈延迟/秒",
            "Events.Arena_Compactor_Pause_Timer": "每次缩圈暂停时间/秒",
            "Events.Use_Airdrops": "启用空投",
            "Events.Arena_Use_Compactor_Pause": "竞技场使用多阶段缩圈",
            "Events.Arena_Compactor_Speed_Tiny": "极小地图缩圈速度",
            "Events.Arena_Compactor_Speed_Small": "小地图缩圈速度",
            "Events.Arena_Compactor_Speed_Medium": "中地图缩圈速度",
            "Events.Arena_Compactor_Speed_Large": "大地图缩圈速度",
            "Events.Arena_Compactor_Speed_Insane": "巨型地图缩圈速度",
            "Events.Arena_Compactor_Shrink_Factor": "缩圈半径保留比例",
    
            # ==================== Barricades ====================
            "Barricades.Decay_Time": "路障衰退时间/秒",
            "Barricades.Armor_Lowtier_Multiplier": "低等级路障护甲倍率",
            "Barricades.Armor_Hightier_Multiplier": "高等级路障护甲倍率",
            "Barricades.Gun_Lowcal_Damage_Multiplier": "轻武器对路障伤害倍率",
            "Barricades.Gun_Highcal_Damage_Multiplier": "重武器对路障伤害倍率",
            "Barricades.Melee_Damage_Multiplier": "近战对路障伤害倍率",
            "Barricades.Melee_Repair_Multiplier": "近战修理路障倍率",
            "Barricades.Allow_Item_Placement_On_Vehicle": "允许载具上放置物品",
            "Barricades.Allow_Trap_Placement_On_Vehicle": "允许载具上放置陷阱",
            "Barricades.Max_Item_Distance_From_Hull": "载具物品最大放置距离",
            "Barricades.Max_Trap_Distance_From_Hull": "载具陷阱最大放置距离",
    
            # ==================== Structures ====================
            "Structures.Decay_Time": "建筑衰退时间/秒",
            "Structures.Armor_Lowtier_Multiplier": "低等级建筑护甲倍率",
            "Structures.Armor_Hightier_Multiplier": "高等级建筑护甲倍率",
            "Structures.Gun_Lowcal_Damage_Multiplier": "轻武器对建筑伤害倍率",
            "Structures.Gun_Highcal_Damage_Multiplier": "重武器对建筑伤害倍率",
            "Structures.Melee_Damage_Multiplier": "近战对建筑伤害倍率",
            "Structures.Melee_Repair_Multiplier": "近战修理建筑倍率",
        }
    
        full_path = f"{section_name}.{full_key}"
    
        if full_path in mapping:
            return f"{mapping[full_path]}（{full_key}）"
    
        if full_key in mapping:
            return f"{mapping[full_key]}（{full_key}）"
    
        for suffix, cn in mapping.items():
            if full_path.endswith("." + suffix) or full_key.endswith("." + suffix):
                return f"{cn}（{full_key}）"

        return full_key

    # ------------------------------------------------------------
    # 日志输出区域
    # ------------------------------------------------------------

    def log_launcher(self, text):
        """
        输出启动器日志到上方日志框。
        """
        msg = f"[启动器 {now_text()}] {text}\n"
        self.output_queue.put(("launcher", msg))
        write_backend_log(text)

    def log_server(self, text):
        """
        输出映射的服务器日志到下方日志框。
        """
        self.output_queue.put(("server", text))

    def process_output_queue(self):
        """
        处理启动器输出队列。

        最终整理：
            所有队列输出都进入启动器日志区。
            不再区分 server_log_text。
        """
        try:
            while True:
                target, text = self.output_queue.get_nowait()

                if hasattr(self, "launcher_log_text"):
                    self.launcher_log_text.configure(state="normal")
                    self.launcher_log_text.insert("end", text)
                    self.launcher_log_text.see("end")
                    self.launcher_log_text.configure(state="disabled")

        except queue.Empty:
            pass

        except Exception:
            write_backend_log(traceback.format_exc())

        try:
            self.after(100, self.process_output_queue)
        except Exception:
            pass

    # ------------------------------------------------------------
    # 服务器选项卡区域
    # ------------------------------------------------------------

    def build_server_tab(self):
        """
        构建服务器设置页。

        最终修复版：
            1. 修复服务器设置左侧滚动时被强制拉回顶部的问题。
            2. 保留启动服务器、强制关闭服务器按钮。
            3. 保持服务器设置区、启动器日志区、快捷命令复制区布局。
            4. 不恢复服务器日志区，不恢复发送命令模块。
        """
        main = tk.PanedWindow(self.tab_server, orient="horizontal", sashwidth=6)
        main.pack(fill="both", expand=True, padx=8, pady=8)

        left_container = tk.Frame(main)
        right_container = tk.Frame(main)

        self.widget_groups["frames"].append(left_container)
        self.widget_groups["frames"].append(right_container)

        main.add(left_container, width=500, minsize=470)
        main.add(right_container, minsize=560)

        # ------------------------------------------------------------
        # 左侧滚动区域
        # ------------------------------------------------------------

        left_canvas = tk.Canvas(left_container, highlightthickness=0)
        left_scroll = tk.Scrollbar(left_container, orient="vertical", command=left_canvas.yview)
        self.left_server_inner = tk.Frame(left_canvas)

        self.widget_groups["frames"].append(self.left_server_inner)

        canvas_window = left_canvas.create_window(
            (0, 0),
            window=self.left_server_inner,
            anchor="nw"
        )

        def _update_scroll_region(event=None):
            """
            更新滚动范围。

            重要修复：
                这里不能调用 left_canvas.yview_moveto(0)。
                否则每次内容区域刷新/尺寸变化时，滚动条都会被强制拉回顶部，
                导致鼠标滚轮向下滚动无效。
            """
            try:
                left_canvas.configure(scrollregion=left_canvas.bbox("all"))
            except Exception:
                pass

        def _resize_inner(event):
            try:
                left_canvas.itemconfig(canvas_window, width=event.width)
            except Exception:
                pass

        self.left_server_inner.bind("<Configure>", _update_scroll_region)
        left_canvas.bind("<Configure>", _resize_inner)
        left_canvas.configure(yscrollcommand=left_scroll.set)

        left_canvas.pack(side="left", fill="both", expand=True)
        left_scroll.pack(side="right", fill="y")

        self.bind_mousewheel_to_widget(left_canvas, left_canvas)

        # ------------------------------------------------------------
        # 变量
        # ------------------------------------------------------------

        self.exe_path_var = tk.StringVar()
        self.steamcmd_path_var = tk.StringVar()
        self.server_name_var = tk.StringVar()
        self.server_folder_var = tk.StringVar()
        self.launch_mode_var = tk.StringVar()
        self.map_var = tk.StringVar()
        self.custom_map_var = tk.StringVar()
        self.port_var = tk.StringVar()
        self.max_players_var = tk.StringVar()
        self.auto_save_enabled_var = tk.BooleanVar()
        self.auto_save_minutes_var = tk.StringVar()
        self.cheats_enabled_var = tk.BooleanVar()
        self.auto_download_workshop_var = tk.BooleanVar()

        # 兼容旧配置，不再显示命令输入模块
        self.command_var = tk.StringVar()

        # ------------------------------------------------------------
        # 服务器设置
        # ------------------------------------------------------------

        lf = self.make_label_frame(self.left_server_inner, "服务器设置")
        lf.pack(fill="x", padx=6, pady=(0, 8))

        label_width = 20
        btn_width = 10

        # EXE 标题行
        exe_top = tk.Frame(lf)
        exe_top.pack(fill="x", padx=8, pady=(8, 3))
        self.widget_groups["frames"].append(exe_top)

        tk.Label(
            exe_top,
            text="Dedicated Server EXE",
            width=label_width,
            anchor="w"
        ).pack(side="left")

        self.make_button(
            exe_top,
            "浏览",
            self.browse_exe,
            width=btn_width
        ).pack(side="right", padx=(4, 0))

        self.make_button(
            exe_top,
            "这是什么？",
            self.explain_exe,
            width=btn_width
        ).pack(side="right", padx=(4, 0))

        # EXE 路径行
        exe_path_row = tk.Frame(lf)
        exe_path_row.pack(fill="x", padx=8, pady=3)
        self.widget_groups["frames"].append(exe_path_row)

        self.exe_entry = self.make_entry(exe_path_row, self.exe_path_var)
        self.exe_entry.pack(fill="x", expand=True)

        self.make_button(
            lf,
            "预览 EXE 所在文件夹",
            self.preview_exe_folder
        ).pack(fill="x", padx=8, pady=(3, 8))

        # 服务器显示名称
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=4)
        self.widget_groups["frames"].append(row)

        tk.Label(row, text="服务器显示名称", width=label_width, anchor="w").pack(side="left")
        self.server_name_entry = self.make_entry(row, self.server_name_var)
        self.server_name_entry.pack(side="left", fill="x", expand=True)

        # 服务器文件夹名
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=4)
        self.widget_groups["frames"].append(row)

        tk.Label(row, text="服务器文件夹名", width=label_width, anchor="w").pack(side="left")
        self.server_folder_entry = self.make_entry(row, self.server_folder_var)
        self.server_folder_entry.pack(side="left", fill="x", expand=True)
        self.make_button(
            row,
            "自动修正",
            self.fix_server_folder_name,
            width=btn_width
        ).pack(side="left", padx=(4, 0))

        # 启动模式
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=4)
        self.widget_groups["frames"].append(row)

        tk.Label(row, text="启动模式", width=label_width, anchor="w").pack(side="left")
        self.launch_mode_combo = ttk.Combobox(
            row,
            textvariable=self.launch_mode_var,
            state="readonly",
            values=[
                "安全公网服务器 - secureserver",
                "非安全公网服务器 - insecureserver",
                "局域网服务器 - lanserver",
            ]
        )
        self.launch_mode_combo.pack(side="left", fill="x", expand=True)
        self.make_button(
            row,
            "说明",
            self.explain_launch_mode,
            width=btn_width
        ).pack(side="left", padx=(4, 0))

        # 地图
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=4)
        self.widget_groups["frames"].append(row)

        tk.Label(row, text="地图", width=label_width, anchor="w").pack(side="left")
        self.map_combo = ttk.Combobox(row, textvariable=self.map_var)
        self.map_combo.pack(side="left", fill="x", expand=True)
        self.make_button(
            row,
            "刷新",
            self.refresh_map_list,
            width=btn_width
        ).pack(side="left", padx=(4, 0))

        # 地图自定义名称
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=4)
        self.widget_groups["frames"].append(row)

        tk.Label(row, text="地图自定义名称", width=label_width, anchor="w").pack(side="left")
        self.custom_map_entry = self.make_entry(row, self.custom_map_var)
        self.custom_map_entry.pack(side="left", fill="x", expand=True)
        self.make_button(
            row,
            "地图文件",
            self.open_current_map_folder_base,
            width=btn_width
        ).pack(side="left", padx=(4, 0))
        self.make_button(
            row,
            "说明",
            self.explain_custom_map,
            width=btn_width
        ).pack(side="left", padx=(4, 0))

        # 端口 / 最大人数
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=4)
        self.widget_groups["frames"].append(row)

        tk.Label(row, text="端口", width=label_width, anchor="w").pack(side="left")
        self.port_entry = self.make_entry(row, self.port_var, width=10)
        self.port_entry.pack(side="left")

        tk.Label(row, text="最大人数", width=10, anchor="e").pack(side="left", padx=(12, 4))
        self.max_players_entry = self.make_entry(row, self.max_players_var, width=10)
        self.max_players_entry.pack(side="left")

        # 自动保存提醒
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=4)
        self.widget_groups["frames"].append(row)

        self.auto_save_check = tk.Checkbutton(
            row,
            text="启用保存提醒",
            variable=self.auto_save_enabled_var
        )
        self.auto_save_check.pack(side="left")

        tk.Label(row, text="提醒间隔/分钟").pack(side="left", padx=(12, 4))
        self.auto_save_entry = self.make_entry(row, self.auto_save_minutes_var, width=10)
        self.auto_save_entry.pack(side="left")

        # 作弊
        row = tk.Frame(lf)
        row.pack(fill="x", padx=8, pady=(4, 8))
        self.widget_groups["frames"].append(row)

        self.cheats_check = tk.Checkbutton(
            row,
            text="开启作弊 - Cheats Enabled",
            variable=self.cheats_enabled_var
        )
        self.cheats_check.pack(side="left")

        # ------------------------------------------------------------
        # 端口提示
        # ------------------------------------------------------------

        lf_port = self.make_label_frame(self.left_server_inner, "端口提示")
        lf_port.pack(fill="x", padx=6, pady=8)

        port_text = (
            "公网联机通常需要放行 UDP：端口、端口+1、端口+2。\n"
            "例如端口 27015，建议放行：27015、27016、27017 UDP。\n\n"
            "还需要检查：\n"
            "1. Windows 防火墙是否允许 Unturned.exe。\n"
            "2. 路由器是否设置端口映射。\n"
            "3. 云服务器安全组是否放行 UDP 端口。\n"
            "4. 是否拥有公网 IP。"
        )

        lbl = tk.Label(lf_port, text=port_text, justify="left", anchor="w")
        lbl.pack(fill="x", padx=8, pady=8)
        self.widget_groups["labels"].append(lbl)

        # ------------------------------------------------------------
        # 操作按钮
        # ------------------------------------------------------------

        lf_ops = self.make_label_frame(self.left_server_inner, "操作")
        lf_ops.pack(fill="x", padx=6, pady=8)

        ops_grid = tk.Frame(lf_ops)
        ops_grid.pack(fill="x", padx=8, pady=8)
        self.widget_groups["frames"].append(ops_grid)

        ops_grid.columnconfigure(0, weight=1)
        ops_grid.columnconfigure(1, weight=1)

        self.make_button(
            ops_grid,
            "启动服务器",
            self.start_server
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=4)

        self.make_button(
            ops_grid,
            "强制关闭服务器",
            self.force_stop_server
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=4)

        self.make_button(
            ops_grid,
            "保存当前启动器配置",
            self.save_config
        ).grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=4)

        self.make_button(
            ops_grid,
            "打开服务器目录",
            self.open_server_root_folder
        ).grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=4)

        self.make_button(
            ops_grid,
            "打开服务器存档目录",
            self.open_server_instance_folder
        ).grid(row=2, column=0, sticky="ew", padx=(0, 4), pady=4)

        self.make_button(
            ops_grid,
            "打开新手教学",
            self.jump_to_tutorial
        ).grid(row=2, column=1, sticky="ew", padx=(4, 0), pady=4)

        # ------------------------------------------------------------
        # 右侧：启动器日志区
        # ------------------------------------------------------------

        log_lf = self.make_label_frame(right_container, "启动器日志")
        log_lf.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        log_top = tk.Frame(log_lf)
        log_top.pack(fill="x", padx=8, pady=6)
        self.widget_groups["frames"].append(log_top)

        log_tip = tk.Label(
            log_top,
            text="这里显示启动器运行信息和错误日志。服务器自己的真实控制台窗口仍由服务器 EXE 打开。",
            anchor="w"
        )
        log_tip.pack(side="left", fill="x", expand=True)
        self.widget_groups["labels"].append(log_tip)

        self.make_button(
            log_top,
            "刷新日志",
            self.refresh_backend_log,
            width=10
        ).pack(side="right", padx=(4, 0))

        self.make_button(
            log_top,
            "打开日志文件夹",
            lambda: open_folder(DATA_DIR),
            width=14
        ).pack(side="right", padx=(4, 0))

        self.launcher_log_text = self.make_text(log_lf, height=20, wrap="none")
        self.launcher_log_text.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.launcher_log_text.configure(state="disabled")

        # ------------------------------------------------------------
        # 快捷命令复制区
        # ------------------------------------------------------------

        quick_lf = self.make_label_frame(right_container, "快捷命令复制区")
        quick_lf.pack(fill="x", padx=6, pady=(0, 0))

        quick_text = self.make_text(quick_lf, height=10, wrap="word")
        quick_text.pack(fill="x", padx=8, pady=8)

        quick_content = """
下面的命令属于便携复制，请自行复制到服务器的控制台窗口中执行。

    save    保存地图和服务器数据。关闭服务器前建议先执行。

    shutdown    正常关闭服务器。推荐先 save，再 shutdown。

    players     查看当前在线玩家列表。

    say 内容    向服务器内玩家发送公告。

    day    ←设置为白天   night    ←设置为夜晚。

    kick 玩家名     踢出指定玩家。

    ban 玩家名    封禁指定玩家。

    unban 玩家名    解除封禁指定玩家。
"""
        quick_text.insert("end", quick_content.strip())
        quick_text.configure(state="disabled")

    def append_backend_log_to_launcher_log(self):
        """
        兼容旧代码：
        现在后台日志已经统一改名为启动器日志。
        """
        self.refresh_backend_log()

    # ------------------------------------------------------------
    # 服务器页按钮功能区域
    # ------------------------------------------------------------

    def browse_exe(self):
        """
        浏览选择 Unturned.exe。
        """
        path = filedialog.askopenfilename(
            title="请选择 Unturned Dedicated Server 的 Unturned.exe",
            filetypes=[
                ("Unturned.exe", "Unturned.exe"),
                ("EXE 文件", "*.exe"),
                ("所有文件", "*.*")
            ]
        )

        if path:
            self.exe_path_var.set(path)
            self.log_launcher(f"已定位 Dedicated Server EXE：{path}")
            self.refresh_map_list()

    def explain_exe(self):
        """
        Dedicated Server EXE 说明。
        """
        messagebox.showinfo(
            "Dedicated Server EXE 是什么？",
            "Dedicated Server EXE 指的是 Unturned Dedicated Server 的 Unturned.exe。\n\n"

            "你需要先定位服务器程序，地址类似于：\n"

            "SteamLibrary/steamapps/common/U3DS/Unturned.exe\n"

            "查找方式：\n"
            "1、打开steam\n"
            "2、进入你的游戏库\n"
            "3、在左侧目录的搜索栏中输入Unturned\n"
            "4、选择下方工具栏中的》Unturned Dedicated Server《如果没有，请调整筛选项目为全部或工具\n"
            "5、下载并安装，这是Unturned服务器的启动程序和服务器文件的保存地\n"
            "6、安装后右键目录中的Unturned Dedicated Server，然后指针拖到管理》点击预览本地文件\n"
            "7、在上方复制文件夹地址，或记住地址\n"
            "8、回到启动器找到在服务器》服务器设置的最上方的Dedicated Server EXE\n"
            "9、点击右侧的预览，在打开的文件夹上方输入地址，或手动找到对应文件夹，然后选中其中的Unturned.exe\n"
            "最终的地址将会类似于\n"

            "——SteamLibrary/steamapps/common/U3DS/Unturned.exe\n\n"
        )

    def preview_exe_folder(self):
        """
        预览 EXE 所在文件夹。
        """
        exe = self.exe_path_var.get().strip()
        if not exe:
            messagebox.showwarning("未选择 EXE", "请先选择 Unturned.exe。")
            return

        open_folder(Path(exe).parent)

    def fix_server_folder_name(self):
        """
        自动修正服务器文件夹名称。
        """
        old = self.server_folder_var.get()
        new = normalize_server_folder_name(old)
        self.server_folder_var.set(new)

        if old != new:
            self.log_launcher(f"服务器文件夹名已自动修正：{old} -> {new}")
        else:
            self.log_launcher("服务器文件夹名无需修正。")

    def explain_launch_mode(self):
        """
        启动模式说明。
        """
        messagebox.showinfo(
            "服务器启动模式说明",
            "Unturned 常见启动模式有 3 种：\n\n"
            "1. 安全公网服务器 - secureserver\n"
            "   推荐正式公网服务器使用。\n"
            "   需要 Steam 后端正常、端口放行、防火墙放行。\n"
            "   适合想让其他玩家通过互联网加入的服务器。\n\n"
            "2. 非安全公网服务器 - insecureserver\n"
            "   主要用于测试。\n"
            "   安全认证要求较低，不推荐正式长期使用。\n\n"
            "3. 局域网服务器 - lanserver\n"
            "   只适合同一个局域网内玩家加入。\n"
            "   不需要公网端口映射，但外网玩家通常无法直接加入。\n\n"
            "如果公网服务器提示 Steam 连接错误、超时、端口失败，\n"
            "请检查：公网 IP、路由器端口映射、Windows 防火墙、服务器端口。\n\n"
             "如果遇到自己或朋友无法进入的情况，建议先使用加速器加速游戏，通常就能解决"
        )

    def explain_custom_map(self):
        """
        自定义地图名说明。
        """
        messagebox.showinfo(
            "地图自定义名称说明",
            "有些创意工坊地图的网页名称和实际地图文件夹名称不一致。\n\n"
            "例如：\n"
            "Steam 创意工坊名称：中南\n"
            "实际地图文件夹名称：中国南方\n\n"
            "这时服务器真正需要写入 Commands.dat 的地图名称是：\n"
            "中国南方\n\n"
            "所以你可以在“地图自定义名称”里手动输入：\n"
            "中国南方\n\n"
            "如果不填写自定义名称，启动器会使用上面选择的地图名称。\n\n"

            "如果你已经在创意工坊的mod上填入了自定义地图名称，就不要在这里填入名称了，防止地图识别出问题"

        )

    def jump_to_tutorial(self):
        """
        跳转到新手教学页。
        """
        self.notebook.select(self.tab_tutorial)

    def open_server_root_folder(self):
        """
        快捷打开 U3DS 根目录。
        """
        exe = self.exe_path_var.get().strip()
        if not exe:
            messagebox.showwarning("未选择 EXE", "请先定位 Unturned.exe。")
            return

        root = get_u3ds_root_from_exe(exe)
        open_folder(root)

    def open_server_instance_folder(self):
        """
        快捷打开 Servers/服务器文件夹名。
        如果不存在则提示先启动服务器生成。
        """
        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())

        path = get_server_folder_path(exe, folder)

        if not path:
            messagebox.showwarning("路径无效", "请先定位 Unturned.exe。")
            return

        if not path.exists():
            messagebox.showwarning(
                "服务器文件夹不存在",
                "当前服务器文件夹还不存在。\n\n"
                "通常需要先启动一次服务器，让 Unturned 自动生成：\n"
                f"{path}"
            )
            return

        open_folder(path)

    def open_current_map_folder_base(self):
        """
        打开当前服务器文件夹，便于用户查看地图文件。
        """
        self.open_server_instance_folder()

    # ------------------------------------------------------------
    # 地图刷新与地图识别区域
    # ------------------------------------------------------------

    def extract_workshop_id(self, text):
        """
        从用户输入中提取 Steam 创意工坊 ID。

        支持：
            2617687827
            https://steamcommunity.com/sharedfiles/filedetails/?id=2617687827
            https://steamcommunity.com/workshop/filedetails/?id=2617687827
            steam://url/CommunityFilePage/2617687827
        """
        text = str(text or "").strip()

        if not text:
            return ""

        if re.fullmatch(r"\d{6,20}", text):
            return text

        try:
            parsed = urllib.parse.urlparse(text)
            query = urllib.parse.parse_qs(parsed.query)

            for key in ["id", "publishedfileid", "fileid"]:
                if key in query and query[key]:
                    value = str(query[key][0]).strip()
                    if re.fullmatch(r"\d{6,20}", value):
                        return value
        except Exception:
            pass

        m = re.search(r"CommunityFilePage/(\d{6,20})", text, re.IGNORECASE)
        if m:
            return m.group(1)

        m = re.search(r"(\d{6,20})", text)
        if m:
            return m.group(1)

        return ""

    def workshop_log(self, text):
        """
        创意工坊日志输出。
        兼容旧版 append_log 和新版 log_launcher。
        """
        try:
            if hasattr(self, "append_log"):
                self.append_log(text)
                return
        except Exception:
            pass

        try:
            if hasattr(self, "log_launcher"):
                self.log_launcher(text)
                return
        except Exception:
            pass

        try:
            print(text)
        except Exception:
            pass

    def ui_after(self, delay, func, *args):
        """
        兼容 self.root.after 和 self.after。
        """
        try:
            if hasattr(self, "root") and self.root:
                return self.root.after(delay, func, *args)
        except Exception:
            pass

        try:
            return self.after(delay, func, *args)
        except Exception:
            try:
                func(*args)
            except Exception:
                pass

    def get_workshop_search_var(self):
        """
        自动寻找创意工坊搜索输入框绑定的变量。
        """
        candidate_names = [
            "workshop_mod_id_var",
            "mod_search_var",
            "workshop_search_var",
            "workshop_id_var",
            "workshop_mod_id_var",
            "mod_id_var",
            "search_mod_var",
            "workshop_input_var",
            "workshop_url_var",
            "mod_url_var",
        ]

        for name in candidate_names:
            try:
                if hasattr(self, name):
                    var = getattr(self, name)
                    if hasattr(var, "get") and hasattr(var, "set"):
                        return var, name
            except Exception:
                pass

        try:
            for name, value in vars(self).items():
                if not hasattr(value, "get") or not hasattr(value, "set"):
                    continue

                lower_name = str(name).lower()

                if (
                    "workshop" in lower_name
                    or "mod" in lower_name
                    or "steam" in lower_name
                ):
                    return value, name
        except Exception:
            pass

        return None, ""

    def guess_workshop_type(self, name="", tags=None):
        """
        粗略判断是地图还是普通 Mod。
        判断失败默认普通Mod。
        """
        try:
            tags = tags or []
            text = f"{name} {' '.join([str(t) for t in tags])}".lower()

            if "map" in text or "地图" in text:
                return "地图"

            return "普通Mod"
        except Exception:
            return "普通Mod"

    def normalize_workshop_type_safe(self, asset_type="", tags=None, name=""):
        """
        兼容旧函数名。
        本版本不依赖 Steam API 的 asset_type，只根据网页标题和标签猜测。
        """
        return self.guess_workshop_type(name, tags)

    def make_workshop_fallback_info(self, mod_id, reason=""):
        """
        当无法连接 Steam 或无法读取网页时，创建一个可用的占位信息。

        注意：
            这不是失败。
            只要 ID 正确，就允许添加并写入 WorkshopDownloadConfig.json。
        """
        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效。")

        return {
            "id": mod_id,
            "name": f"名称未找到：ID{mod_id}",
            "version": "未知",
            "type": "普通Mod",
            "author": "未知",
            "tags": [],
            "asset_type": "",
            "source": "本地占位",
            "url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}",
            "note": reason or "未能读取 Steam 网页，已使用本地占位信息。",
            "custom_map_name": "",
            "is_map": False,
        }

    def try_fetch_workshop_page_info(self, mod_id):
        """
        只从 Steam 创意工坊网页读取名称、作者、标签。
        不使用 Steam API。
        """
        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效。")

        url = f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"

        self.workshop_log(f"[创意工坊] 正在读取网页：{url}")

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "close",
        }

        req = urllib.request.Request(url, headers=headers, method="GET")

        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read()

        page = raw.decode("utf-8", errors="ignore")

        if not page.strip():
            raise RuntimeError("Steam 网页返回空内容。")

        lower_page = page.lower()

        if "there was a problem accessing the item" in lower_page:
            raise RuntimeError("Steam 提示无法访问该项目，可能已删除、隐藏或无权限。")

        if "the item is either marked as hidden" in lower_page:
            raise RuntimeError("该创意工坊项目可能已隐藏或不可见。")

        if "captcha" in lower_page and "workshopitemtitle" not in lower_page:
            raise RuntimeError("Steam 可能返回了验证页，未得到正常创意工坊详情页。")

        name = ""

        name_patterns = [
            r'<div[^>]*class="workshopItemTitle"[^>]*>(.*?)</div>',
            r'<title>\s*Steam Workshop::(.*?)</title>',
            r'<meta\s+property=["\']og:title["\']\s+content=["\'](.*?)["\']',
            r'<meta\s+name=["\']twitter:title["\']\s+content=["\'](.*?)["\']',
        ]

        for pattern in name_patterns:
            m = re.search(pattern, page, re.IGNORECASE | re.DOTALL)
            if m:
                name = m.group(1)
                break

        name = re.sub(r"<.*?>", "", name)
        name = html.unescape(name).strip()

        if name.startswith("Steam Workshop::"):
            name = name.replace("Steam Workshop::", "", 1).strip()

        if not name:
            raise RuntimeError("已打开 Steam 网页，但没有解析到名称。")

        author = "未知"

        author_patterns = [
            r'<div[^>]*class=["\'][^"\']*friendBlockContent[^"\']*["\'][^>]*>\s*(.*?)\s*<br',
            r'<meta\s+name=["\']author["\']\s+content=["\'](.*?)["\']',
        ]

        for pattern in author_patterns:
            m = re.search(pattern, page, re.IGNORECASE | re.DOTALL)
            if m:
                author = m.group(1)
                break

        author = re.sub(r"<.*?>", "", author)
        author = html.unescape(author).strip() or "未知"

        tags = []

        for m in re.finditer(
            r'<div[^>]*class=["\'][^"\']*workshopItemTag[^"\']*["\'][^>]*>(.*?)</div>',
            page,
            re.IGNORECASE | re.DOTALL
        ):
            tag = re.sub(r"<.*?>", "", m.group(1))
            tag = html.unescape(tag).strip()

            if tag and tag not in tags:
                tags.append(tag)

        item_type = self.guess_workshop_type(name, tags)
        is_map = item_type == "地图"

        return {
            "id": mod_id,
            "name": name,
            "version": "未知",
            "type": item_type,
            "author": author,
            "tags": tags,
            "asset_type": "",
            "source": "Steam 网页",
            "url": url,
            "note": "",
            "custom_map_name": "",
            "is_map": is_map,
        }

    def fetch_workshop_info_lenient(self, mod_id):
        """
        宽松模式获取创意工坊信息。

        逻辑：
            1. ID 无效：真正失败。
            2. ID 有效：尝试读取 Steam 网页。
            3. 网页成功：返回真实名称和作者。
            4. 网页失败：返回占位信息，不影响添加和写入配置。
        """
        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效。")

        try:
            return self.try_fetch_workshop_page_info(mod_id)

        except Exception as e:
            reason = str(e)
            self.workshop_log(
                f"[创意工坊] 无法读取 Steam 网页信息，已使用占位信息：{reason}"
            )
            return self.make_workshop_fallback_info(mod_id, reason)

    def fetch_steam_workshop_info(self, mod_id):
        """
        兼容旧函数名。
        注意：本函数不走 Steam API，只走网页读取。
        """
        return self.fetch_workshop_info_lenient(mod_id)

    def fetch_steam_workshop_info_from_page(self, mod_id):
        """
        兼容旧函数名。
        注意：本函数不走 Steam API，只走网页读取。
        """
        return self.try_fetch_workshop_page_info(mod_id)

    def search_mod(self):
        """
        搜索创意工坊资源。

        本版本：
            - 只通过 Steam 创意工坊网页读取资料。
            - 不使用 Steam API。
            - 网页失败时，只要 ID 正确，就生成占位条目。
        """
        try:
            self.workshop_log("[创意工坊] 开始处理输入。")

            search_var, var_name = self.get_workshop_search_var()

            if search_var is None:
                messagebox.showerror(
                    "查询失败",
                    "没有找到创意工坊输入框变量。\n\n"
                    "请检查 Entry 的 textvariable。"
                )
                return

            raw = str(search_var.get() or "").strip()
            mod_id = self.extract_workshop_id(raw)

            self.workshop_log(f"[创意工坊] 输入框变量：self.{var_name}")
            self.workshop_log(f"[创意工坊] 输入内容：{raw}")
            self.workshop_log(f"[创意工坊] 提取 ID：{mod_id}")

            if not mod_id:
                messagebox.showwarning(
                    "提示",
                    "请输入正确的创意工坊 ID 或链接。\n\n"
                    "例如：\n"
                    "2617687827\n"
                    "https://steamcommunity.com/sharedfiles/filedetails/?id=2617687827"
                )
                return

            try:
                search_var.set(mod_id)
            except Exception:
                pass

            try:
                if hasattr(self, "workshop_status_var"):
                    self.workshop_status_var.set(f"正在读取创意工坊网页：{mod_id}")
            except Exception:
                pass

            def worker():
                try:
                    info = self.fetch_workshop_info_lenient(mod_id)
                    self.ui_after(0, self._on_search_mod_done, info)
                except Exception as e:
                    self.ui_after(0, self._on_search_mod_failed, e)

            threading.Thread(target=worker, daemon=True).start()

        except Exception as e:
            messagebox.showerror("查询失败", str(e))

    def search_workshop_mod(self):
        """
        兼容旧按钮或回车绑定。
        """
        return self.search_mod()

    def _on_search_mod_done(self, info):
        try:
            self.search_results = [info]

            self.config_data.setdefault("workshop_search_results", [])
            self.config_data["workshop_search_results"] = [info]

            self.refresh_search_result_tree()

            source = info.get("source", "")
            note = info.get("note", "")

            try:
                if hasattr(self, "workshop_status_var"):
                    self.workshop_status_var.set(
                        f"已生成条目：{info.get('name', '')} ({info.get('id', '')})"
                    )
            except Exception:
                pass

            self.workshop_log(
                f"[创意工坊] 条目已生成：{info.get('id', '')} / "
                f"{info.get('name', '')} / 作者：{info.get('author', '未知')} / "
                f"来源：{source}"
            )

            if note:
                self.workshop_log(f"[创意工坊] 说明：{note}")

        except Exception as e:
            messagebox.showerror("处理结果失败", str(e))

    def _on_search_mod_failed(self, error):
        try:
            self.workshop_log(f"[创意工坊] 处理失败：{error}")

            try:
                if hasattr(self, "workshop_status_var"):
                    self.workshop_status_var.set(f"处理失败：{error}")
            except Exception:
                pass

            messagebox.showerror("处理失败", str(error))
        except Exception:
            pass

    def refresh_workshop_result_tree(self):
        """
        兼容旧函数名。
        """
        return self.refresh_search_result_tree()

    def get_selected_mod_tree(self):
        """
        自动寻找右侧“已选择创意工坊 Mod”表格。
        """
        if hasattr(self, "selected_mod_tree"):
            tree = self.selected_mod_tree
            if hasattr(tree, "get_children") and hasattr(tree, "insert"):
                return tree, "selected_mod_tree"

        candidate_names = [
            "selected_mod_tree",
            "workshop_selected_tree",
            "selected_workshop_tree",
            "selected_mods_tree",
            "selected_tree",
            "mod_selected_tree",
            "right_mod_tree",
        ]

        for name in candidate_names:
            try:
                if hasattr(self, name):
                    tree = getattr(self, name)
                    if hasattr(tree, "get_children") and hasattr(tree, "insert"):
                        return tree, name
            except Exception:
                pass

        return None, ""

    def find_treeviews_recursive(self, widget):
        """
        从指定控件开始，递归查找所有 ttk.Treeview。
        """
        result = []

        try:
            if isinstance(widget, ttk.Treeview):
                result.append(widget)
        except Exception:
            pass

        try:
            for child in widget.winfo_children():
                result.extend(self.find_treeviews_recursive(child))
        except Exception:
            pass

        return result

    def get_selected_mod_tree_force(self):
        """
        强制从界面控件树中寻找右侧“已选择创意工坊 Mod”表格。
        """
        tree, name = self.get_selected_mod_tree()
        if tree is not None:
            return tree

        roots = []

        if hasattr(self, "root"):
            roots.append(self.root)

        roots.append(self)

        all_trees = []

        for root in roots:
            try:
                all_trees.extend(self.find_treeviews_recursive(root))
            except Exception:
                pass

        unique_trees = []
        for tree in all_trees:
            if tree not in unique_trees:
                unique_trees.append(tree)

        best_tree = None

        for tree in unique_trees:
            try:
                columns = list(tree["columns"])
            except Exception:
                columns = []

            heading_texts = []

            for col in columns:
                try:
                    heading_texts.append(str(tree.heading(col).get("text", "")))
                except Exception:
                    heading_texts.append(str(col))

            joined = " ".join(heading_texts)

            if "地图" in joined:
                best_tree = tree
                break

        if best_tree is not None:
            self.selected_mod_tree = best_tree
            return best_tree

        for tree in unique_trees:
            try:
                columns = list(tree["columns"])
            except Exception:
                columns = []

            heading_texts = []

            for col in columns:
                try:
                    heading_texts.append(str(tree.heading(col).get("text", "")))
                except Exception:
                    heading_texts.append(str(col))

            joined = " ".join(heading_texts)

            if (
                "ID" in joined
                and "名称" in joined
                and "作者" in joined
                and "类型" in joined
            ):
                best_tree = tree
                break

        if best_tree is not None:
            self.selected_mod_tree = best_tree
            return best_tree

        return None
    
    def add_selected_workshop_result(self):
        """
        兼容旧按钮名。
        实际添加逻辑统一交给 add_selected_search_result。
        """
        return self.add_selected_search_result()

    def get_selected_workshop_ids(self):
        """
        获取右侧已选择 Mod 的 ID 列表。
        用于写入 WorkshopDownloadConfig.json。
        """
        ids = []

        selected = self.sync_selected_mods_from_config()

        for x in selected:
            if isinstance(x, dict):
                raw = x.get("id", "")
            else:
                raw = x

            mid = self.extract_workshop_id(raw)

            if mid and mid not in ids:
                ids.append(mid)

        return ids

    def edit_selected_mod_custom_map(self, event=None):
        """
        双击右侧已选择 Mod，设置地图自定义名称。
        """
        try:
            tree = self.get_selected_mod_tree_force()

            if tree is None:
                return

            sel = tree.selection()

            if not sel:
                return

            values = tree.item(sel[0], "values")
            if not values:
                return

            mod_id = self.extract_workshop_id(values[0])

            if not mod_id:
                return

            selected = self.sync_selected_mods_from_config()
            target = None

            for mod in selected:
                if self.extract_workshop_id(mod.get("id", "")) == mod_id:
                    target = mod
                    break

            if not target:
                return

            old = target.get("custom_map_name", "")

            new = simpledialog.askstring(
                "地图自定义名称",
                "如果创意工坊名称与实际地图文件夹名称不一致，\n"
                "请在这里输入实际地图文件夹名称。\n\n"
                "例如：创意工坊叫“中南”，实际文件夹叫“中国南方”。\n\n"
                "不需要自定义时留空即可。",
                initialvalue=old
            )

            if new is None:
                return

            target["custom_map_name"] = new.strip()

            self.config_data["selected_mods"] = selected
            self.selected_mods = selected

            self.refresh_selected_mod_tree()
            self.refresh_map_list()

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

            self.log_launcher(f"已设置 Mod {mod_id} 的地图自定义名称：{new.strip()}")

        except Exception as e:
            messagebox.showerror("设置失败", str(e))

    def delete_selected_mod(self):
        """
        删除选中的已选择 Mod。
        """
        try:
            tree = self.get_selected_mod_tree_force()

            if tree is None:
                messagebox.showwarning("未找到列表", "没有找到右侧已选择 Mod 表格。")
                return

            sel = tree.selection()

            if not sel:
                messagebox.showwarning("未选择", "请先选择要删除的 Mod。")
                return

            values = tree.item(sel[0], "values")
            if not values:
                return

            mod_id = self.extract_workshop_id(values[0])

            if not mod_id:
                return

            selected = self.sync_selected_mods_from_config()

            selected = [
                m for m in selected
                if self.extract_workshop_id(m.get("id", "") if isinstance(m, dict) else m) != mod_id
            ]

            self.config_data["selected_mods"] = selected
            self.selected_mods = selected

            self.refresh_selected_mod_tree()
            self.refresh_map_list()

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

            self.log_launcher(f"已删除创意工坊 Mod：{mod_id}")

        except Exception as e:
            messagebox.showerror("删除失败", str(e))

    def clear_selected_mods(self):
        """
        清空已选择 Mod 目录。
        """
        if not messagebox.askyesno("确认清空", "确定要清空所有已选择 Mod 吗？"):
            return

        self.config_data["selected_mods"] = []
        self.selected_mods = []

        self.refresh_selected_mod_tree()
        self.refresh_map_list()

        try:
            self.save_config(silent=True)
        except TypeError:
            self.save_config()
        except Exception:
            pass

        self.log_launcher("已清空创意工坊已选择目录。")

    def open_workshop_id_url(self):
        """
        按输入的 Mod ID 或链接打开网页。
        """
        search_var, var_name = self.get_workshop_search_var()

        if search_var is None:
            messagebox.showwarning("提示", "没有找到创意工坊输入框。")
            return

        raw = str(search_var.get() or "").strip()
        mod_id = self.extract_workshop_id(raw)

        if not mod_id:
            messagebox.showwarning("Mod ID 错误", "请输入正确的创意工坊 ID 或链接。")
            return

        open_url(f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}")

    def open_workshop_page(self):
        """
        兼容旧函数名。
        """
        return self.open_workshop_id_url()

    def on_workshop_result_double_click(self, event=None):
        """
        双击搜索结果打开网页。
        """
        self.open_selected_workshop_result_url()

    def open_selected_workshop_result_url(self):
        """
        打开搜索结果中选中的网页。
        """
        try:
            if hasattr(self, "workshop_result_tree"):
                tree = self.workshop_result_tree
            elif hasattr(self, "search_result_tree"):
                tree = self.search_result_tree
            elif hasattr(self, "workshop_search_tree"):
                tree = self.workshop_search_tree
            else:
                messagebox.showwarning("未找到列表", "没有找到搜索结果表格。")
                return

            sel = tree.selection()

            if not sel:
                messagebox.showwarning("未选择", "请先选择一条搜索结果。")
                return

            values = tree.item(sel[0], "values")
            if not values:
                return

            url = ""

            try:
                columns = list(tree["columns"])
                if "url" in columns:
                    index = columns.index("url")
                    if index < len(values):
                        url = values[index]
            except Exception:
                pass

            if not url and len(values) >= 5:
                url = values[4]

            if not url:
                mod_id = self.extract_workshop_id(values[0])
                if mod_id:
                    url = f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"

            if url:
                open_url(url)

        except Exception as e:
            messagebox.showerror("打开失败", str(e))

    def write_workshop_config_json(self, workshop_path):
        """
        写入服务器 WorkshopDownloadConfig.json。

        注意：
            这里只写入创意工坊 ID。
            名称、作者、类型只保存在启动器自己的 config_data 中。
        """
        ids = self.get_selected_workshop_ids()

        file_ids = []

        for mid in ids:
            try:
                file_ids.append(int(mid))
            except Exception:
                pass

        data = {
            "File_IDs": file_ids,
            "Ignore_Children_File_IDs": [],
            "Query_Cache_Max_Age_Seconds": 600,
            "Max_Query_Retries": 2,
            "Use_Cached_Downloads": True,
            "Should_Monitor_Updates": True,
            "Shutdown_Update_Detected_Timer": 600,
            "Shutdown_Update_Detected_Message": "Workshop update detected. Server will restart.",
        }

        write_json_file(workshop_path, data)

        self.log_launcher(
            f"已写入 WorkshopDownloadConfig.json：{workshop_path}，共 {len(file_ids)} 个创意工坊项目。"
        )

    def write_workshop_config(self):
        """
        兼容旧函数。
        """
        server_root = self.get_server_data_root()
        path = os.path.join(server_root, "WorkshopDownloadConfig.json")
        self.write_workshop_config_json(path)
        return path

    def write_workshop_config_safely(self):
        """
        尝试自动写入 WorkshopDownloadConfig.json。
        如果 EXE 未设置，则静默跳过，不影响添加右侧列表。
        """
        try:
            exe = self.exe_path_var.get().strip()
            folder = normalize_server_folder_name(self.server_folder_var.get())

            if not exe:
                return

            workshop_path = get_workshop_download_config_path(exe, folder)
            workshop_path.parent.mkdir(parents=True, exist_ok=True)
            self.write_workshop_config_json(workshop_path)

        except Exception as e:
            self.workshop_log(f"[创意工坊] 自动写入 WorkshopDownloadConfig.json 失败：{e}")

    def write_workshop_to_server_button(self):
        """
        按钮：写入创意工坊配置到服务器。
        """
        try:
            try:
                self.collect_config_from_ui()
            except Exception:
                pass

            exe = self.exe_path_var.get().strip()
            folder = normalize_server_folder_name(self.server_folder_var.get())

            if not exe:
                messagebox.showwarning("未定位 EXE", "请先定位 Unturned.exe。")
                return

            workshop_path = get_workshop_download_config_path(exe, folder)
            workshop_path.parent.mkdir(parents=True, exist_ok=True)

            self.write_workshop_config_json(workshop_path)

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

            messagebox.showinfo("写入完成", "创意工坊配置已写入服务器。")

        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("写入失败", str(e))

    def preview_workshop_config(self):
        """
        预览 WorkshopDownloadConfig.json。
        """
        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())
        path = get_workshop_download_config_path(exe, folder)

        if not path or not path.exists():
            messagebox.showwarning(
                "文件不存在",
                "WorkshopDownloadConfig.json 还不存在，请先写入创意工坊配置。"
            )
            return

        self.show_text_window("WorkshopDownloadConfig.json 预览", read_text_file(path))

    def refresh_map_list(self):
        """
        刷新地图列表。

        来源包括：
            1. 官方内置地图
            2. U3DS/Maps
            3. U3DS/Bundles/Maps
            4. U3DS/Workshop/Maps
            5. U3DS/Servers/服务器名/Workshop/Maps
            6. steamapps/workshop/content/304930 内已下载地图
            7. 右侧已选择创意工坊 Mod 中，被手动标记为“地图”的条目

        新版重点：
            1. 会读取手动配置库 workshop_manual_db。
            2. selected_mods 中的旧数据会被 manual_db 覆盖修正。
            3. 只有类型为“地图”的 Mod 才会加入地图下拉框。
            4. 前置Mod、普通Mod 不会进入地图下拉框。
            5. 地图实际名优先使用 custom_map_name。
        """
        maps = set()

        # 一、官方常见地图
        builtin_maps = [
            "PEI",
            "Washington",
            "Yukon",
            "Russia",
            "Germany",
            "Hawaii",
            "Greece",
            "France",
            "Belgium",
            "California",
            "Rio de Janeiro",
            "Ireland",
            "Arid",
            "A6 Polaris",
            "Buak",
            "Escalation",
        ]

        for m in builtin_maps:
            if m:
                maps.add(m)

        # 二、读取 U3DS 根目录
        exe = ""

        try:
            if hasattr(self, "exe_path_var"):
                exe = self.exe_path_var.get().strip()
        except Exception:
            exe = ""

        if not exe:
            try:
                exe = self.config_data.get("exe_path", "")
            except Exception:
                exe = ""

        server_folder = ""

        try:
            if hasattr(self, "server_folder_var"):
                server_folder = normalize_server_folder_name(self.server_folder_var.get())
        except Exception:
            server_folder = ""

        if not server_folder:
            try:
                server_folder = self.config_data.get("server_folder_name", "MyServer")
            except Exception:
                server_folder = "MyServer"

        root = None

        try:
            root = get_u3ds_root_from_exe(exe) if exe else None
        except Exception:
            root = None

        possible_map_dirs = []

        if root:
            root = Path(root)

            possible_map_dirs.extend([
                root / "Maps",
                root / "Bundles" / "Maps",
                root / "Workshop" / "Maps",
                root / "steamapps" / "workshop" / "content" / "304930",
            ])

            if server_folder:
                possible_map_dirs.extend([
                    root / "Servers" / server_folder / "Workshop" / "Maps",
                    root / "Servers" / server_folder / "Workshop" / "Content",
                ])

        # 三、扫描本地地图目录
        for d in possible_map_dirs:
            try:
                if not d or not d.exists():
                    continue

                for child in d.iterdir():
                    if not child.is_dir():
                        continue

                    # steamapps/workshop/content/304930/数字ID
                    # 这种目录需要继续往里面找真正的地图文件夹。
                    if child.name.isdigit():
                        try:
                            for sub in child.rglob("*"):
                                if not sub.is_dir():
                                    continue

                                if self.looks_like_unturned_map_folder(sub):
                                    maps.add(sub.name)
                        except Exception:
                            write_backend_log(traceback.format_exc())

                    else:
                        # 普通 Maps 目录下的直接子目录
                        try:
                            if self.looks_like_unturned_map_folder(child):
                                maps.add(child.name)
                            else:
                                # 有些地图文件夹不完全符合标准，仍然显示给用户选择。
                                maps.add(child.name)
                        except Exception:
                            maps.add(child.name)

            except Exception:
                write_backend_log(traceback.format_exc())

        # 四、加入“右侧已选择 Mod 中手动标记为地图”的条目
        try:
            # 优先使用同步函数。
            # 这个函数会用 workshop_manual_db 修正 selected_mods 里的名称、类型、地图名。
            if hasattr(self, "sync_selected_mods_from_config"):
                selected_mods = self.sync_selected_mods_from_config()
            else:
                selected_mods = self.config_data.get("selected_mods", [])
        except Exception:
            selected_mods = self.config_data.get("selected_mods", [])

        for mod in selected_mods:
            try:
                if not isinstance(mod, dict):
                    continue

                mod_id = ""

                try:
                    mod_id = self.extract_workshop_id(mod.get("id", ""))
                except Exception:
                    mod_id = str(mod.get("id", "")).strip()

                # 如果手动配置库里有这个 ID，以手动配置库为准。
                manual = None

                try:
                    if hasattr(self, "get_workshop_manual_record"):
                        manual = self.get_workshop_manual_record(mod_id)
                except Exception:
                    manual = None

                if isinstance(manual, dict):
                    mod = manual

                mod_type = str(mod.get("type", "")).strip()

                try:
                    if hasattr(self, "normalize_workshop_manual_type"):
                        mod_type = self.normalize_workshop_manual_type(mod_type)
                except Exception:
                    pass

                is_map = False

                try:
                    if hasattr(self, "is_workshop_type_map"):
                        is_map = self.is_workshop_type_map(mod_type)
                    else:
                        is_map = mod_type == "地图" or "地图" in mod_type or "map" in mod_type.lower()
                except Exception:
                    is_map = mod_type == "地图" or "地图" in mod_type or "map" in mod_type.lower()

                # 关键修复：
                # 只有被标记为“地图”的 Mod 才加入地图列表。
                # 普通Mod、前置Mod 不加入。
                if not is_map:
                    continue

                name = str(mod.get("name", "") or "").strip()
                custom_name = str(mod.get("custom_map_name", "") or "").strip()

                # 地图实际文件夹名称优先。
                if custom_name:
                    maps.add(custom_name)
                elif name:
                    maps.add(name)

            except Exception:
                write_backend_log(traceback.format_exc())

        # 五、可选：如果当前左侧正在编辑的是地图，也临时加入地图列表
        # 这样用户保存为地图后，即使还没重启界面，也能马上看到。
        try:
            if hasattr(self, "workshop_edit_type_var"):
                current_type = self.workshop_edit_type_var.get().strip()

                if hasattr(self, "normalize_workshop_manual_type"):
                    current_type = self.normalize_workshop_manual_type(current_type)

                current_is_map = False

                if hasattr(self, "is_workshop_type_map"):
                    current_is_map = self.is_workshop_type_map(current_type)
                else:
                    current_is_map = current_type == "地图"

                if current_is_map:
                    current_custom = ""

                    if hasattr(self, "workshop_edit_custom_map_var"):
                        current_custom = self.workshop_edit_custom_map_var.get().strip()

                    current_name = ""

                    if hasattr(self, "workshop_edit_name_var"):
                        current_name = self.workshop_edit_name_var.get().strip()

                    if current_custom:
                        maps.add(current_custom)
                    elif current_name:
                        maps.add(current_name)

        except Exception:
            pass

        # 六、更新地图下拉框
        maps = sorted([m for m in maps if str(m).strip()])

        if hasattr(self, "map_combo"):
            self.map_combo["values"] = maps

            try:
                current = self.map_var.get().strip() if hasattr(self, "map_var") else ""

                if not current and maps:
                    self.map_var.set(maps[0])

                # 如果当前选择的地图不在列表中，但它有值，不强行覆盖。
                # 因为有些自定义地图可能还没下载完成，但用户已经手动填写。
            except Exception:
                pass

        self.log_launcher(f"地图列表已刷新，共找到 {len(maps)} 个地图候选。")

    def looks_like_unturned_map_folder(self, path):
        """
        判断一个文件夹是否像 Unturned 地图文件夹。
        这只是辅助判断，不会强制排除所有非标准地图。
        """
        try:
            path = Path(path)
            common_files = [
                path / "Level.dat",
                path / "Level.info",
                path / "Spawns.dat",
                path / "Editor",
                path / "Terrain",
            ]

            for p in common_files:
                if p.exists():
                    return True

            # 如果内部有 .dat 文件，也可能是地图
            dat_count = len(list(path.glob("*.dat")))
            if dat_count > 0:
                return True

        except Exception:
            pass

        return False

    def get_visible_map_root_sections(self):
        return [
            "Gameplay",
            "Browser",
            "Server",
            "UnityEvents",
            "Players",
            "Zombies",
            "Animals",
            "Vehicles",
            "Items",
            "Objects",
            "Events",
            "Barricades",
            "Structures",
        ]

    def get_section_chinese_name(self, section_name):
        """将英文分类名转换为中文显示名"""
        mapping = {
            "Gameplay": "游戏玩法",
            "Browser": "服务器信息",
            "Server": "服务器网络",
            "UnityEvents": "Unity事件",
            "Players": "玩家",
            "Zombies": "僵尸",
            "Animals": "动物",
            "Vehicles": "载具",
            "Items": "物品",
            "Objects": "物体",
            "Events": "事件",
            "Barricades": "路障",
            "Structures": "建筑",
        }
        return mapping.get(section_name, section_name)
    
    def ui_after(self, delay, func, *args):
        """
        兼容 self.root.after 和 self.after。
        """
        try:
            if hasattr(self, "root") and self.root:
                return self.root.after(delay, func, *args)
        except Exception:
            pass

        try:
            return self.after(delay, func, *args)
        except Exception:
            try:
                func(*args)
            except Exception:
                pass

    def workshop_log(self, text):
        """
        创意工坊日志输出。
        兼容旧版 append_log 和新版 log_launcher。
        """
        try:
            if hasattr(self, "append_log"):
                self.append_log(text)
                return
        except Exception:
            pass

        try:
            if hasattr(self, "log_launcher"):
                self.log_launcher(text)
                return
        except Exception:
            pass

        try:
            print(text)
        except Exception:
            pass

    def normalize_workshop_type_safe(self, asset_type="", tags=None, name=""):
        try:
            tags = tags or []

            text = " ".join([
                str(asset_type or ""),
                str(name or ""),
                " ".join([str(t) for t in tags])
            ]).lower()

            if "map" in text or "地图" in text:
                return "地图"

            return "普通Mod"

        except Exception:
            return "普通Mod"

    def fetch_steam_workshop_info(self, mod_id):
        self.workshop_log("[创意工坊调试] 已进入 fetch_steam_workshop_info")

        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效。")

        return self.fetch_steam_workshop_info_from_page(mod_id)

    def fetch_steam_workshop_info_from_page(self, mod_id):
        self.workshop_log("[创意工坊调试] 已进入 fetch_steam_workshop_info_from_page")

        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效。")

        url = f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"

        self.workshop_log(f"[创意工坊调试] 正在打开网页：{url}")

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "close",
        }

        req = urllib.request.Request(url, headers=headers, method="GET")

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()

            page = raw.decode("utf-8", errors="ignore")

        except Exception as e:
            raise RuntimeError(f"无法打开创意工坊详情页：{e}")

        self.workshop_log(f"[创意工坊调试] 页面长度：{len(page)}")

        if not page.strip():
            raise RuntimeError("创意工坊详情页返回空内容。")

        lower_page = page.lower()

        if "there was a problem accessing the item" in lower_page:
            raise RuntimeError("Steam 提示无法访问该创意工坊项目，可能已删除、隐藏或无权限。")

        if "the item is either marked as hidden" in lower_page:
            raise RuntimeError("该创意工坊项目可能已隐藏或不可见。")

        name = ""

        patterns = [
            r'<div[^>]*class="workshopItemTitle"[^>]*>(.*?)</div>',
            r'<title>\s*Steam Workshop::(.*?)</title>',
            r'<meta\s+property="og:title"\s+content="(.*?)"',
            r'<meta\s+name="twitter:title"\s+content="(.*?)"',
        ]

        for pattern in patterns:
            m = re.search(pattern, page, re.IGNORECASE | re.DOTALL)
            if m:
                name = m.group(1)
                break

        name = re.sub(r"<.*?>", "", name)
        name = html.unescape(name).strip()

        if name.startswith("Steam Workshop::"):
            name = name.replace("Steam Workshop::", "", 1).strip()

        if not name:
            raise RuntimeError(
                "已经打开创意工坊网页，但没有解析到标题。\n\n"
                "这通常说明 Steam 返回的不是正常详情页，可能是验证页、错误页或地区限制页面。"
            )

        author = "未知"

        author_patterns = [
            r'<div[^>]*class="friendBlockContent"[^>]*>\s*(.*?)\s*<br',
            r'<meta\s+name="author"\s+content="(.*?)"',
        ]

        for pattern in author_patterns:
            m = re.search(pattern, page, re.IGNORECASE | re.DOTALL)
            if m:
                author = m.group(1)
                break

        author = re.sub(r"<.*?>", "", author)
        author = html.unescape(author).strip() or "未知"

        tags = []

        for m in re.finditer(
            r'<div[^>]*class="[^"]*workshopItemTag[^"]*"[^>]*>(.*?)</div>',
            page,
            re.IGNORECASE | re.DOTALL
        ):
            tag = re.sub(r"<.*?>", "", m.group(1))
            tag = html.unescape(tag).strip()

            if tag and tag not in tags:
                tags.append(tag)

        item_type = self.normalize_workshop_type_safe("", tags, name)

        return {
            "id": mod_id,
            "name": name,
            "version": "未知",
            "type": item_type,
            "author": author,
            "tags": tags,
            "asset_type": "",
            "source": "Steam 创意工坊详情页",
            "url": url,
        }

    def search_mod(self):
        """
        搜索创意工坊资源。

        新定位：
            搜索的主要目的不是验证 Mod 是否存在，
            而是生成一个可以写入 WorkshopDownloadConfig.json 的条目。

        所以：
            - 有网络：读取名称和作者。
            - 没网络：使用“名称未找到：IDxxxx”。
            - 只要 ID 合法，就允许添加。
        """
        try:
            self.workshop_log("[创意工坊] 开始处理输入。")

            search_var, var_name = self.get_workshop_search_var()

            if search_var is None:
                messagebox.showerror(
                    "查询失败",
                    "没有找到创意工坊输入框变量。\n\n"
                    "请检查 Entry 的 textvariable。"
                )
                return

            raw = str(search_var.get() or "").strip()
            mod_id = self.extract_workshop_id(raw)

            self.workshop_log(f"[创意工坊] 输入框变量：self.{var_name}")
            self.workshop_log(f"[创意工坊] 输入内容：{raw}")
            self.workshop_log(f"[创意工坊] 提取 ID：{mod_id}")

            if not mod_id:
                messagebox.showwarning(
                    "提示",
                    "请输入正确的创意工坊 ID 或链接。\n\n"
                    "例如：\n"
                    "2617687827\n"
                    "https://steamcommunity.com/sharedfiles/filedetails/?id=2617687827"
                )
                return

            try:
                search_var.set(mod_id)
            except Exception:
                pass

            self.workshop_log(f"[创意工坊] 正在生成条目：{mod_id}")

            def worker():
                try:
                    info = self.fetch_workshop_info_lenient(mod_id)
                    self.ui_after(0, self._on_search_mod_done, info)
                except Exception as e:
                    self.ui_after(0, self._on_search_mod_failed, e)

            threading.Thread(target=worker, daemon=True).start()

        except Exception as e:
            messagebox.showerror("查询失败", str(e))

    def get_workshop_search_var(self):
        """
        自动寻找创意工坊搜索输入框绑定的变量。
        """
        candidate_names = [
            "mod_search_var",
            "workshop_search_var",
            "workshop_id_var",
            "workshop_mod_id_var",
            "mod_id_var",
            "search_mod_var",
            "workshop_input_var",
            "workshop_url_var",
            "mod_url_var",
        ]

        for name in candidate_names:
            try:
                if hasattr(self, name):
                    var = getattr(self, name)
                    if hasattr(var, "get") and hasattr(var, "set"):
                        return var, name
            except Exception:
                pass

        try:
            for name, value in vars(self).items():
                if not hasattr(value, "get") or not hasattr(value, "set"):
                    continue

                lower_name = str(name).lower()

                if (
                    "workshop" in lower_name
                    or "mod" in lower_name
                    or "steam" in lower_name
                ):
                    return value, name
        except Exception:
            pass

        return None, ""

    def _on_search_mod_done(self, info):
        try:
            self.search_results = [info]
            self.refresh_search_result_tree()

            source = info.get("source", "")
            note = info.get("note", "")

            self.workshop_log(
                f"[创意工坊] 条目已生成：{info.get('id', '')} / "
                f"{info.get('name', '')} / 作者：{info.get('author', '未知')} / "
                f"来源：{source}"
            )

            if note:
                self.workshop_log(f"[创意工坊] 说明：{note}")

        except Exception as e:
            messagebox.showerror("处理结果失败", str(e))

    def _on_search_mod_failed(self, error):
        try:
            self.workshop_log(f"[创意工坊] 处理失败：{error}")
            messagebox.showerror("处理失败", str(error))
        except Exception:
            pass

    def guess_workshop_type(self, name="", tags=None):
        """
        粗略判断是地图还是普通 Mod。
        判断失败默认普通Mod。
        """
        try:
            tags = tags or []
            text = f"{name} {' '.join([str(t) for t in tags])}".lower()

            if "map" in text or "地图" in text:
                return "地图"

            return "普通Mod"
        except Exception:
            return "普通Mod"

    def make_workshop_fallback_info(self, mod_id, reason=""):
        """
        当无法连接 Steam 或无法读取网页时，创建一个可用的占位信息。

        注意：
            这不是失败。
            只要 ID 正确，就允许添加并写入 WorkshopDownloadConfig.json。
        """
        mod_id = str(mod_id or "").strip()

        return {
            "id": mod_id,
            "name": f"名称未找到：ID{mod_id}",
            "version": "未知",
            "type": "普通Mod",
            "author": "未知",
            "tags": [],
            "asset_type": "",
            "source": "本地占位",
            "url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}",
            "note": reason or "未连接 Steam 网页，已使用本地占位信息。",
        }

    def try_fetch_workshop_page_info(self, mod_id):
        """
        尝试从 Steam 创意工坊网页读取名称和作者。

        重要：
            这个函数失败不代表搜索失败。
            外层会自动使用占位信息。
        """
        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效。")

        url = f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "close",
        }

        req = urllib.request.Request(url, headers=headers, method="GET")

        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read()

        page = raw.decode("utf-8", errors="ignore")

        if not page.strip():
            raise RuntimeError("Steam 网页返回空内容。")

        lower_page = page.lower()

        if "there was a problem accessing the item" in lower_page:
            raise RuntimeError("Steam 提示无法访问该项目，可能已删除、隐藏或无权限。")

        if "the item is either marked as hidden" in lower_page:
            raise RuntimeError("该创意工坊项目可能已隐藏。")

        name = ""

        name_patterns = [
            r'<div[^>]*class="workshopItemTitle"[^>]*>(.*?)</div>',
            r'<title>\s*Steam Workshop::(.*?)</title>',
            r'<meta\s+property="og:title"\s+content="(.*?)"',
            r'<meta\s+name="twitter:title"\s+content="(.*?)"',
        ]

        for pattern in name_patterns:
            m = re.search(pattern, page, re.IGNORECASE | re.DOTALL)
            if m:
                name = m.group(1)
                break

        name = re.sub(r"<.*?>", "", name)
        name = html.unescape(name).strip()

        if name.startswith("Steam Workshop::"):
            name = name.replace("Steam Workshop::", "", 1).strip()

        if not name:
            raise RuntimeError("已打开 Steam 网页，但没有解析到名称。")

        author = "未知"

        author_patterns = [
            r'<div[^>]*class="friendBlockContent"[^>]*>\s*(.*?)\s*<br',
            r'<meta\s+name="author"\s+content="(.*?)"',
        ]

        for pattern in author_patterns:
            m = re.search(pattern, page, re.IGNORECASE | re.DOTALL)
            if m:
                author = m.group(1)
                break

        author = re.sub(r"<.*?>", "", author)
        author = html.unescape(author).strip() or "未知"

        tags = []

        for m in re.finditer(
            r'<div[^>]*class="[^"]*workshopItemTag[^"]*"[^>]*>(.*?)</div>',
            page,
            re.IGNORECASE | re.DOTALL
        ):
            tag = re.sub(r"<.*?>", "", m.group(1))
            tag = html.unescape(tag).strip()

            if tag and tag not in tags:
                tags.append(tag)

        item_type = self.guess_workshop_type(name, tags)

        return {
            "id": mod_id,
            "name": name,
            "version": "未知",
            "type": item_type,
            "author": author,
            "tags": tags,
            "asset_type": "",
            "source": "Steam 网页",
            "url": url,
            "note": "",
        }

    def fetch_workshop_info_lenient(self, mod_id):
        """
        宽松模式获取创意工坊信息。

        逻辑：
            1. ID 无效：真正失败。
            2. ID 有效：尝试读取 Steam 网页。
            3. 网页成功：返回真实名称和作者。
            4. 网页失败：返回占位信息，不影响添加和写入配置。
        """
        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效。")

        try:
            self.workshop_log(f"[创意工坊] 尝试读取 Steam 网页信息：{mod_id}")
            return self.try_fetch_workshop_page_info(mod_id)

        except Exception as e:
            reason = str(e)
            self.workshop_log(
                f"[创意工坊] 无法读取 Steam 网页信息，已使用占位信息：{reason}"
            )
            return self.make_workshop_fallback_info(mod_id, reason)

    def get_selected_mod_tree(self):
        """
        自动寻找右侧“已选择创意工坊 Mod”表格。
        """
        candidate_names = [
            "selected_mod_tree",
            "workshop_selected_tree",
            "selected_workshop_tree",
            "selected_mods_tree",
            "selected_tree",
            "mod_selected_tree",
            "right_mod_tree",
        ]

        # 1. 优先按常见变量名找
        for name in candidate_names:
            try:
                if hasattr(self, name):
                    tree = getattr(self, name)
                    if hasattr(tree, "get_children") and hasattr(tree, "insert"):
                        return tree, name
            except Exception:
                pass

        # 2. 扫描 self 里的所有 Treeview
        try:
            for name, value in vars(self).items():
                if not hasattr(value, "get_children") or not hasattr(value, "insert"):
                    continue

                try:
                    columns = list(value["columns"])
                except Exception:
                    columns = []

                lower_name = str(name).lower()
                lower_columns = " ".join([str(c).lower() for c in columns])

                if (
                    "selected" in lower_name
                    or "right" in lower_name
                    or "workshop" in lower_name
                    or "mod" in lower_name
                    or "map" in lower_columns
                    or "地图" in lower_columns
                ):
                    return value, name
        except Exception:
            pass

        return None, ""

    # ------------------------------------------------------------
    # 启动命令与配置写入区域
    # ------------------------------------------------------------

    def get_launch_token(self):
        """
        根据启动模式返回 Unturned 命令行参数。
        """
        mode = self.launch_mode_var.get()

        if "secureserver" in mode:
            return "secureserver"

        if "insecureserver" in mode:
            return "insecureserver"

        if "lanserver" in mode:
            return "lanserver"

        return "secureserver"

    def get_effective_map_name(self):
        """
        获取真正写入服务器的地图名称。
        如果填写了自定义地图名称，优先使用自定义名称。
        """
        custom = self.custom_map_var.get().strip()
        if custom:
            return custom

        return self.map_var.get().strip() or "PEI"

    def ensure_server_files(self):
        """
        确保服务器目录存在，并写入 Commands.dat / Config_NormalDifficulty.txt / WorkshopDownloadConfig.json。

        注意：
            1. 如果服务器文件夹还没生成，会由启动器先创建必要目录。
            2. 不再写入已废弃的 Config.json。
            3. 地图设置只会按真实支持项写入：
               - Config_NormalDifficulty.txt
               - Commands.dat
        """
        exe = self.exe_path_var.get().strip()
        server_folder = normalize_server_folder_name(self.server_folder_var.get())

        if not exe:
            raise RuntimeError("请先定位 Unturned.exe。")

        if not Path(exe).exists():
            raise RuntimeError(f"Unturned.exe 不存在：\n{exe}")

        root = get_u3ds_root_from_exe(exe)
        if not root:
            raise RuntimeError("无法识别 U3DS 根目录。")

        server_path = get_server_folder_path(exe, server_folder)
        commands_path = get_commands_dat_path(exe, server_folder)
        workshop_path = get_workshop_download_config_path(exe, server_folder)

        server_path.mkdir(parents=True, exist_ok=True)
        commands_path.parent.mkdir(parents=True, exist_ok=True)

        # 写入 Commands.dat（基础服务器命令 + 少量真实地图命令）
        self.write_commands_dat(commands_path)

        # 写入地图配置到 Config_NormalDifficulty.txt / Commands.dat
        self.write_server_config_txt_normaldifficulty()

        # 写入 WorkshopDownloadConfig.json
        self.write_workshop_config_json(workshop_path)

        return server_path

    def write_commands_dat(self, commands_path):
        """
        写入服务器 Commands.dat。
        仅更新启动器管理的命令，保留用户手动添加的其它内容。

        当前除了基础命令外，还支持少量已确认的地图命令：
            - Perspective First / Third / Both
        """
        display_name = self.server_name_var.get().strip() or "MyServer"
        map_name = self.get_effective_map_name()
        port = safe_int(self.port_var.get(), 27015, 1, 65535)
        max_players = safe_int(self.max_players_var.get(), 8, 1, 128)
        cheats_enabled = bool(self.cheats_enabled_var.get())
        workshop_enabled = bool(self.auto_download_workshop_var.get())

        managed_values = {
            "name": f"Name {display_name}",
            "map": f"Map {map_name}",
            "port": f"Port {port}",
            "maxplayers": f"MaxPlayers {max_players}",
            "cheats": "Cheats Enabled" if cheats_enabled else "Cheats Disabled",
        }

        # 读取地图设置中的 Perspective
        perspective_line = None
        try:
            map_settings = self.collect_map_settings_from_ui()
            perspective_value = self.get_nested_map_setting_value(map_settings, "Common.Perspective", None)
            if perspective_value is not None:
                perspective_text = self.format_server_setting_value(perspective_value, "perspective")
                perspective_line = f"Perspective {perspective_text}"
        except Exception:
            perspective_line = None

        old_lines = []
        if commands_path.exists():
            try:
                old_text = read_text_file(commands_path)
                old_lines = old_text.splitlines()
            except Exception:
                old_lines = []

        new_lines = []
        found_keys = set()

        for line in old_lines:
            stripped = line.strip()

            if not stripped:
                new_lines.append(line)
                continue

            lower = stripped.lower()

            if lower.startswith("name "):
                new_lines.append(managed_values["name"])
                found_keys.add("name")
            elif lower.startswith("map "):
                new_lines.append(managed_values["map"])
                found_keys.add("map")
            elif lower.startswith("port "):
                new_lines.append(managed_values["port"])
                found_keys.add("port")
            elif lower.startswith("maxplayers "):
                new_lines.append(managed_values["maxplayers"])
                found_keys.add("maxplayers")
            elif lower.startswith("cheats "):
                new_lines.append(managed_values["cheats"])
                found_keys.add("cheats")
            elif lower.startswith("workshopdownloadconfig "):
                if workshop_enabled:
                    new_lines.append("WorkshopDownloadConfig Enabled")
                    found_keys.add("workshopdownloadconfig")
                else:
                    found_keys.add("workshopdownloadconfig")
            elif lower.startswith("perspective "):
                if perspective_line:
                    new_lines.append(perspective_line)
                    found_keys.add("perspective")
                else:
                    new_lines.append(line)
            else:
                new_lines.append(line)

        if "name" not in found_keys:
            new_lines.append(managed_values["name"])
        if "map" not in found_keys:
            new_lines.append(managed_values["map"])
        if "port" not in found_keys:
            new_lines.append(managed_values["port"])
        if "maxplayers" not in found_keys:
            new_lines.append(managed_values["maxplayers"])
        if "cheats" not in found_keys:
            new_lines.append(managed_values["cheats"])

        if workshop_enabled and "workshopdownloadconfig" not in found_keys:
            new_lines.append("WorkshopDownloadConfig Enabled")

        if perspective_line and "perspective" not in found_keys:
            new_lines.append(perspective_line)

        text = "\n".join(new_lines).rstrip() + "\n"

        write_text_file(commands_path, text)
        self.log_launcher(f"已更新 Commands.dat：{commands_path}")

    def write_server_config_json(self, config_path):
        """
        兼容旧函数名。

        注意：
            旧式 Config.json 已废弃。
            现在该函数仅转发到真实地图配置写入逻辑。
        """
        self.write_server_config_txt_normaldifficulty()

    def write_workshop_config(self):
        server_root = self.get_server_data_root()
        ids = self.get_selected_workshop_ids()

        path = os.path.join(server_root, "WorkshopDownloadConfig.json")

        safe_json_save(path, {
            "File_IDs": ids,
            "Ignore_Children_File_IDs": [],
            "Query_Cache_Max_Age_Seconds": 600,
            "Max_Query_Retries": 2,
            "Use_Cached_Downloads": True,
            "Should_Monitor_Updates": True,
            "Shutdown_Update_Detected_Timer": 600,
            "Shutdown_Update_Detected_Message": "Workshop update detected. Server will restart.",
        })

        return path

    def deep_merge(self, old, new):
        """
        递归合并字典。
        new 中的内容覆盖 old。
        """
        if not isinstance(old, dict):
            old = {}

        if not isinstance(new, dict):
            return new

        result = dict(old)

        for k, v in new.items():
            if isinstance(v, dict):
                result[k] = self.deep_merge(result.get(k, {}), v)
            else:
                result[k] = v

        return result

    def ensure_critical_map_settings(self, settings):
        """
        确保地图设置中存在所有真实有效的配置项（基于 Config_NormalDifficulty.txt 和 Commands.dat）。
        """
        if not isinstance(settings, dict):
            settings = {}

        # 直接调用本模块中的 default_map_settings 函数
        full_default = default_map_settings()

        # 递归合并：将 full_default 中缺失的键补入 settings，不覆盖已有值
        def merge(target, source):
            for key, value in source.items():
                if key not in target:
                    target[key] = value if not isinstance(value, dict) else {}
                if isinstance(value, dict):
                    merge(target[key], value)

        # 清理旧版无效分组
        for invalid in ["Common", "Mode", "Time", "Easy", "Normal", "Hard"]:
            settings.pop(invalid, None)

        merge(settings, full_default)
        return settings
    
    # ------------------------------------------------------------
    # 启动、保存、关闭服务器区域
    # ------------------------------------------------------------

    def start_server(self):
        """
        启动 Unturned 服务器。

        最终原则：
            1. 运行用户选择的 Unturned.exe。
            2. Windows 下保留服务器自己的真实控制台窗口。
            3. 启动器不接管服务器 stdin/stdout/stderr。
            4. 启动器不显示服务器日志区。
            5. 需要 save/shutdown 时，到服务器自己的控制台输入。
        """
        if self.server_running:
            messagebox.showwarning("服务器已运行", "服务器已经在运行。")
            return

        try:
            self.collect_config_from_ui()
            self.fix_server_folder_name()

            exe = self.exe_path_var.get().strip()
            server_folder = normalize_server_folder_name(self.server_folder_var.get())
            launch_token = self.get_launch_token()

            if not exe:
                messagebox.showwarning("未定位 EXE", "请先定位 Unturned.exe。")
                return

            if not Path(exe).exists():
                messagebox.showerror("EXE 不存在", f"文件不存在：\n{exe}")
                return

            self.ensure_server_files()
            self.save_config(silent=True)

            cwd = str(Path(exe).parent)

            args = [
                exe,
                "-nographics",
                "-batchmode",
                f"+{launch_token}/{server_folder}",
            ]

            self.log_launcher("准备启动服务器。")
            self.log_launcher(f"启动程序：{exe}")
            self.log_launcher(f"工作目录：{cwd}")
            self.log_launcher(f"启动参数：{' '.join(args[1:])}")

            creationflags = 0

            if sys.platform.startswith("win"):
                creationflags = subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP

            self.server_process = subprocess.Popen(
                args,
                cwd=cwd,
                stdin=None,
                stdout=None,
                stderr=None,
                creationflags=creationflags
            )

            self.server_running = True

            try:
                self.status_label.config(text="运行中")
            except Exception:
                pass

            self.log_launcher("服务器进程已启动。")
            self.log_launcher("服务器自己的真实控制台窗口已经打开。")
            self.log_launcher("启动器不会接管服务器后台。")
            self.log_launcher("保存地图请到服务器控制台输入：save")
            self.log_launcher("关闭服务器建议输入：save 然后 shutdown")

            threading.Thread(
                target=self.monitor_server_process_thread,
                daemon=True
            ).start()

            self.setup_auto_save()

        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("启动失败", str(e))
            self.log_launcher(f"启动失败：{e}")

    def monitor_server_process_thread(self):
        """
        监控服务器进程是否退出。

        不读取服务器输出，不代理服务器控制台。
        """
        try:
            if not self.server_process:
                return

            code = self.server_process.wait()

            self.server_running = False
            self.server_process = None

            try:
                self.cancel_auto_save()
            except Exception:
                pass

            self.output_queue.put(
                ("launcher", f"[启动器 {now_text()}] 服务器进程已退出，退出码：{code}\n")
            )

            try:
                self.status_label.after(0, lambda: self.status_label.config(text="未启动"))
            except Exception:
                pass

        except Exception:
            write_backend_log(traceback.format_exc())

    def start_tail_server_log_file(self):
        """
        开始映射原始服务器日志文件。
        警告：
            不代理、不接管、不替代原始日志。
            这里只是尾随读取并显示。
        """
        self.stop_tail_server_log_file()

        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())

        log_file = find_latest_server_log_file(exe, folder)

        if not log_file:
            self.log_launcher("暂未找到服务器原始日志文件，将继续显示进程输出。")
            return

        self.last_log_file = log_file
        self.last_log_position = 0
        self.server_log_tail_stop.clear()

        self.server_log_tail_thread = threading.Thread(
            target=self.tail_server_log_thread,
            daemon=True
        )
        self.server_log_tail_thread.start()

        self.log_launcher(f"已开始映射原始服务器日志：{log_file}")

    def force_stop_server(self, from_thread=False):
        """
        强制停止服务器。
        """
        if not self.server_process:
            if not from_thread:
                messagebox.showinfo("服务器未运行", "服务器当前没有运行。")
            return

        if not from_thread:
            if not messagebox.askyesno(
                "确认强制停止",
                "强制停止可能导致未保存数据丢失。\n"
                "确定要强制停止服务器吗？"
            ):
                return

        try:
            self.log_launcher("正在强制停止服务器进程。")

            proc = self.server_process

            if sys.platform.startswith("win"):
                try:
                    proc.terminate()
                    time.sleep(2)
                    if proc.poll() is None:
                        proc.kill()
                except Exception:
                    proc.kill()
            else:
                try:
                    proc.terminate()
                    time.sleep(2)
                    if proc.poll() is None:
                        proc.kill()
                except Exception:
                    proc.kill()

            self.server_running = False
            self.server_process = None
            self.stop_tail_server_log_file()
            self.cancel_auto_save()

            try:
                self.status_label.config(text="未启动")
            except Exception:
                pass

            self.log_launcher("服务器已被强制停止。")

        except Exception:
            write_backend_log(traceback.format_exc())

    # ------------------------------------------------------------
    # 自动保存区域
    # ------------------------------------------------------------

    def setup_auto_save(self):
        """
        设置保存提醒。

        注意：
            当前启动器不接管服务器控制台。
            所以这里不再自动发送 save。
            只按照设定时间提醒用户去服务器真实控制台输入 save。
        """
        self.cancel_auto_save()

        try:
            if not hasattr(self, "auto_save_enabled_var"):
                return

            if not self.auto_save_enabled_var.get():
                return

            minutes = safe_int(
                self.auto_save_minutes_var.get(),
                10,
                1,
                1440
            )

            self.auto_save_stop.clear()

            self.auto_save_thread = threading.Thread(
                target=self.auto_save_loop,
                args=(minutes,),
                daemon=True
            )
            self.auto_save_thread.start()

            self.log_launcher(f"保存提醒已启用，间隔：{minutes} 分钟。")

        except Exception:
            write_backend_log(traceback.format_exc())

    def cancel_auto_save(self):
        """
        取消自动保存。
        """
        try:
            if self.auto_save_job:
                self.after_cancel(self.auto_save_job)
                self.auto_save_job = None
        except Exception:
            pass

    def auto_save_tick(self):
        """
        自动保存定时触发。
        """
        try:
            if self.server_running:
                self.send_command_to_server("save")
                self.log_launcher("自动保存：已向服务器发送 save。")

            self.setup_auto_save()

        except Exception:
            write_backend_log(traceback.format_exc())

    # ------------------------------------------------------------
    # 创意工坊选项卡区域
    # ------------------------------------------------------------

    def build_workshop_tab(self):
        """
        构建创意工坊管理页。

        布局：
            1. 顶部搜索区。
            2. 很小的待选条目区。
            3. 手动编辑区，按钮在编辑区上方。
            4. 已选择操作按钮区。
            5. 已选择大表格。
        """
        self.ensure_workshop_manual_db()
        self.rebuild_workshop_hook_relations()
        self.sync_selected_mods_from_config()

        main = tk.Frame(self.tab_workshop)
        main.pack(fill="both", expand=True, padx=6, pady=6)
        self.widget_groups["frames"].append(main)

        self.workshop_mod_id_var = tk.StringVar()
        self.workshop_status_var = tk.StringVar(value="请输入创意工坊 Mod ID 或链接。")

        self.workshop_edit_name_var = tk.StringVar()
        self.workshop_edit_author_var = tk.StringVar(value="未知")
        self.workshop_edit_type_var = tk.StringVar(value="普通Mod")
        self.workshop_edit_custom_map_var = tk.StringVar()
        self.workshop_edit_hook_to_var = tk.StringVar()

        # =========================
        # 1. 搜索区
        # =========================
        search_lf = self.make_label_frame(main, "创意工坊 Mod ID 快速查找")
        search_lf.pack(fill="x", padx=4, pady=3)

        search_row = tk.Frame(search_lf)
        search_row.pack(fill="x", padx=6, pady=5)
        self.widget_groups["frames"].append(search_row)

        tk.Label(search_row, text="Mod ID/链接", width=12, anchor="w").pack(side="left")

        self.workshop_id_entry = self.make_entry(search_row, self.workshop_mod_id_var)
        self.workshop_id_entry.pack(side="left", fill="x", expand=True, padx=3)
        self.workshop_id_entry.bind("<Return>", lambda e: self.search_mod())

        self.make_button(search_row, "查询", self.search_mod).pack(side="left", padx=2)
        self.make_button(search_row, "打开网页", self.open_workshop_id_url).pack(side="left", padx=2)

        self.auto_download_check = tk.Checkbutton(
            search_lf,
            text="启动服务器时写入 WorkshopDownloadConfig.json，让服务器自行下载创意工坊内容",
            variable=self.auto_download_workshop_var
        )
        self.auto_download_check.pack(anchor="w", padx=8, pady=2)

        status_label = tk.Label(search_lf, textvariable=self.workshop_status_var, anchor="w", justify="left")
        status_label.pack(fill="x", padx=8, pady=3)
        self.widget_groups["labels"].append(status_label)

        # =========================
        # 2. 小型待选区
        # =========================
        result_lf = self.make_label_frame(main, "待选条目")
        result_lf.pack(fill="x", padx=4, pady=3)

        result_columns = (
            "id",
            "name",
            "author",
            "type",
            "hook_to",
            "hooked_children",
            "source",
        )

        result_headings = (
            "ID",
            "名称",
            "作者",
            "类型",
            "挂钩主Mod ID",
            "挂钩子Mod ID",
            "来源",
        )

        self.workshop_result_tree = self.make_tree(result_lf, result_columns, result_headings)
        self.workshop_result_tree.pack(fill="x", padx=6, pady=4)

        self.workshop_result_tree.column("id", width=110)
        self.workshop_result_tree.column("name", width=260)
        self.workshop_result_tree.column("author", width=100)
        self.workshop_result_tree.column("type", width=90)
        self.workshop_result_tree.column("hook_to", width=140)
        self.workshop_result_tree.column("hooked_children", width=150)
        self.workshop_result_tree.column("source", width=90)

        # 约 1.5 行空间，Treeview 只能设置整数，所以设为 2 行。
        try:
            self.workshop_result_tree.configure(height=2)
        except Exception:
            pass

        self.workshop_result_tree.bind("<<TreeviewSelect>>", self.apply_selected_search_result_to_editor)
        self.workshop_result_tree.bind("<Double-1>", self.on_workshop_result_double_click)

        self.bind_tree_id_copy(self.workshop_result_tree)

        # =========================
        # 3. 手动编辑区
        # =========================
        edit_lf = self.make_label_frame(main, "手动编辑当前条目")
        edit_lf.pack(fill="x", padx=4, pady=3)

        # 编辑区按钮放在编辑区上方
        edit_btn_row = tk.Frame(edit_lf)
        edit_btn_row.pack(fill="x", padx=6, pady=(5, 2))
        self.widget_groups["frames"].append(edit_btn_row)

        self.make_button(edit_btn_row, "保存当前条目到配置", self.save_current_workshop_editor_to_config).pack(side="left", padx=3)
        self.make_button(edit_btn_row, "加入已选择", self.add_selected_search_result).pack(side="left", padx=3)
        self.make_button(edit_btn_row, "打开选中网页", self.open_selected_workshop_result_url).pack(side="left", padx=3)

        edit_grid = tk.Frame(edit_lf)
        edit_grid.pack(fill="x", padx=6, pady=(2, 5))
        self.widget_groups["frames"].append(edit_grid)

        tk.Label(edit_grid, text="名称", width=12, anchor="w").grid(row=0, column=0, sticky="w", pady=2)
        name_entry = self.make_entry(edit_grid, self.workshop_edit_name_var)
        name_entry.grid(row=0, column=1, sticky="ew", padx=3, pady=2)

        tk.Label(edit_grid, text="作者", width=12, anchor="w").grid(row=0, column=2, sticky="w", pady=2)
        author_entry = self.make_entry(edit_grid, self.workshop_edit_author_var)
        author_entry.grid(row=0, column=3, sticky="ew", padx=3, pady=2)

        tk.Label(edit_grid, text="类型", width=12, anchor="w").grid(row=1, column=0, sticky="w", pady=2)

        self.workshop_type_combo = ttk.Combobox(
            edit_grid,
            textvariable=self.workshop_edit_type_var,
            values=("普通Mod", "地图", "前置Mod"),
            state="readonly",
            width=16
        )
        self.workshop_type_combo.grid(row=1, column=1, sticky="ew", padx=3, pady=2)

        tk.Label(edit_grid, text="地图实际名", width=12, anchor="w").grid(row=1, column=2, sticky="w", pady=2)
        custom_map_entry = self.make_entry(edit_grid, self.workshop_edit_custom_map_var)
        custom_map_entry.grid(row=1, column=3, sticky="ew", padx=3, pady=2)

        tk.Label(edit_grid, text="挂钩主Mod ID", width=12, anchor="w").grid(row=2, column=0, sticky="w", pady=2)
        hook_entry = self.make_entry(edit_grid, self.workshop_edit_hook_to_var)
        hook_entry.grid(row=2, column=1, sticky="ew", padx=3, pady=2)

        explain = tk.Label(
            edit_grid,
            text="前置Mod填写主Mod ID；主Mod会自动显示挂钩子Mod ID。",
            anchor="w",
            justify="left"
        )
        explain.grid(row=2, column=2, columnspan=2, sticky="ew", padx=3, pady=2)
        self.widget_groups["labels"].append(explain)

        edit_grid.columnconfigure(1, weight=1)
        edit_grid.columnconfigure(3, weight=1)

        # =========================
        # 4. 已选择操作按钮区
        # =========================
        selected_action_lf = self.make_label_frame(main, "已选择操作")
        selected_action_lf.pack(fill="x", padx=4, pady=3)

        selected_btn_row = tk.Frame(selected_action_lf)
        selected_btn_row.pack(fill="x", padx=6, pady=5)
        self.widget_groups["frames"].append(selected_btn_row)

        self.make_button(selected_btn_row, "删除选中", self.delete_selected_mod).pack(side="left", padx=3)
        self.make_button(selected_btn_row, "清空目录", self.clear_selected_mods).pack(side="left", padx=3)
        self.make_button(selected_btn_row, "保存配置", self.save_config).pack(side="left", padx=3)
        self.make_button(selected_btn_row, "写入服务器", self.write_workshop_to_server_button).pack(side="left", padx=3)
        self.make_button(selected_btn_row, "刷新地图", self.refresh_map_list).pack(side="left", padx=3)

        # =========================
        # 5. 已选择大表格
        # =========================
        selected_lf = self.make_label_frame(main, "已选择创意工坊 Mod")
        selected_lf.pack(fill="both", expand=True, padx=4, pady=3)

        selected_columns = (
            "id",
            "name",
            "author",
            "type",
            "custom_map",
            "hook_to",
            "hooked_children",
        )

        selected_headings = (
            "ID",
            "名称",
            "作者",
            "类型",
            "地图自定义名",
            "挂钩主Mod ID",
            "挂钩子Mod ID",
        )

        self.selected_mod_tree = self.make_tree(selected_lf, selected_columns, selected_headings)
        self.selected_mod_tree.pack(fill="both", expand=True, padx=6, pady=6)

        self.selected_mod_tree.column("id", width=110)
        self.selected_mod_tree.column("name", width=260)
        self.selected_mod_tree.column("author", width=100)
        self.selected_mod_tree.column("type", width=90)
        self.selected_mod_tree.column("custom_map", width=130)
        self.selected_mod_tree.column("hook_to", width=140)
        self.selected_mod_tree.column("hooked_children", width=150)

        self.selected_mod_tree.bind("<Double-1>", self.edit_selected_mod_custom_map)

        self.bind_tree_id_copy(self.selected_mod_tree)

        # =========================
        # 6. 底部说明
        # =========================
        tip = (
            "说明：搜索优先读取本地手动配置；前置Mod填写主Mod ID；"
            "主Mod会显示挂钩子Mod ID；加入主Mod时会自动带入前置Mod；"
            "点击表格 ID 可复制。"
        )

        tip_label = tk.Label(main, text=tip, anchor="w", justify="left")
        tip_label.pack(fill="x", padx=8, pady=3)
        self.widget_groups["labels"].append(tip_label)

        self.refresh_search_result_tree()
        self.refresh_selected_mod_tree()

    def find_first_entry_in_widget(self, widget):
        """
        在指定区域递归查找第一个输入框 Entry。

        用于创意工坊搜索框变量名不确定时兜底。
        """
        try:
            if isinstance(widget, tk.Entry) or isinstance(widget, ttk.Entry):
                return widget

            for child in widget.winfo_children():
                found = self.find_first_entry_in_widget(child)
                if found is not None:
                    return found

        except Exception:
            pass

        return None

    def refresh_workshop_result_tree(self):
        """
        刷新搜索结果表格。
        """
        if not hasattr(self, "workshop_result_tree"):
            return

        for item in self.workshop_result_tree.get_children():
            self.workshop_result_tree.delete(item)

        for mod in self.config_data.get("workshop_search_results", []):
            self.workshop_result_tree.insert(
                "",
                "end",
                values=(
                    mod.get("id", ""),
                    mod.get("name", ""),
                    mod.get("author", ""),
                    mod.get("type", ""),
                    mod.get("url", ""),
                )
            )

    def open_workshop_id_url(self):
        """
        按输入的 Mod ID 打开网页。
        """
        mod_id = self.workshop_mod_id_var.get().strip()

        if not mod_id or not mod_id.isdigit():
            messagebox.showwarning("Mod ID 错误", "请输入正确的数字 Mod ID。")
            return

        open_url(STEAM_WORKSHOP_URL.format(mod_id=mod_id))

    def on_workshop_result_double_click(self, event=None):
        """
        双击搜索结果打开网页。
        """
        self.open_selected_workshop_result_url()

    def open_selected_workshop_result_url(self):
        """
        打开搜索结果中选中的网页。
        """
        sel = self.workshop_result_tree.selection()

        if not sel:
            messagebox.showwarning("未选择", "请先选择一条搜索结果。")
            return

        values = self.workshop_result_tree.item(sel[0], "values")
        url = values[4] if len(values) >= 5 else ""

        if url:
            open_url(url)

    def add_selected_workshop_result(self):
        """
        将搜索结果加入已选择 Mod。
        """
        sel = self.workshop_result_tree.selection()

        if not sel:
            messagebox.showwarning("未选择", "请先选择一条搜索结果。")
            return

        values = self.workshop_result_tree.item(sel[0], "values")

        mod = {
            "id": str(values[0]),
            "name": str(values[1]),
            "author": str(values[2]),
            "type": str(values[3]),
            "url": str(values[4]),
            "custom_map_name": ""
        }

        selected = self.config_data.setdefault("selected_mods", [])

        for old in selected:
            if str(old.get("id")) == str(mod["id"]):
                messagebox.showinfo("已经存在", "这个 Mod 已经在已选择列表中。")
                return

        selected.append(mod)

        self.refresh_selected_mod_tree()
        self.refresh_map_list()
        self.save_config(silent=True)

        self.log_launcher(f"已加入创意工坊 Mod：{mod['name']} ({mod['id']})")

    def get_selected_workshop_ids(self):
        ids = []

        if not hasattr(self, "selected_mods"):
            self.selected_mods = []

        for x in self.selected_mods:
            if isinstance(x, dict):
                raw = x.get("id", "")
            else:
                raw = x

            mid = self.extract_workshop_id(raw)

            if mid and mid not in ids:
                ids.append(mid)

        return ids

    def edit_selected_mod_custom_map(self, event=None):
        """
        双击右侧已选择 Mod，设置地图自定义名称。
        """
        sel = self.selected_mod_tree.selection()

        if not sel:
            return

        values = self.selected_mod_tree.item(sel[0], "values")
        mod_id = str(values[0])

        selected = self.config_data.get("selected_mods", [])
        target = None

        for mod in selected:
            if str(mod.get("id")) == mod_id:
                target = mod
                break

        if not target:
            return

        old = target.get("custom_map_name", "")

        new = simpledialog.askstring(
            "地图自定义名称",
            "如果创意工坊名称与实际地图文件夹名称不一致，\n"
            "请在这里输入实际地图文件夹名称。\n\n"
            "例如：创意工坊叫“中南”，实际文件夹叫“中国南方”。\n\n"
            "不需要自定义时留空即可。",
            initialvalue=old
        )

        if new is None:
            return

        target["custom_map_name"] = new.strip()

        self.refresh_selected_mod_tree()
        self.refresh_map_list()
        self.save_config(silent=True)

        self.log_launcher(f"已设置 Mod {mod_id} 的地图自定义名称：{new.strip()}")

    def delete_selected_mod(self):
        """
        删除选中的已选择 Mod。
        """
        sel = self.selected_mod_tree.selection()

        if not sel:
            messagebox.showwarning("未选择", "请先选择要删除的 Mod。")
            return

        values = self.selected_mod_tree.item(sel[0], "values")
        mod_id = str(values[0])

        self.config_data["selected_mods"] = [
            m for m in self.config_data.get("selected_mods", [])
            if str(m.get("id")) != mod_id
        ]

        self.refresh_selected_mod_tree()
        self.refresh_map_list()
        self.save_config(silent=True)

        self.log_launcher(f"已删除创意工坊 Mod：{mod_id}")

    def clear_selected_mods(self):
        """
        清空已选择 Mod 目录。
        """
        if not messagebox.askyesno("确认清空", "确定要清空所有已选择 Mod 吗？"):
            return

        self.config_data["selected_mods"] = []

        self.refresh_selected_mod_tree()
        self.refresh_map_list()
        self.save_config(silent=True)

        self.log_launcher("已清空创意工坊已选择目录。")

    def write_workshop_to_server_button(self):
        """
        按钮：写入创意工坊配置到服务器。
        """
        try:
            self.collect_config_from_ui()

            exe = self.exe_path_var.get().strip()
            folder = normalize_server_folder_name(self.server_folder_var.get())

            if not exe:
                messagebox.showwarning("未定位 EXE", "请先定位 Unturned.exe。")
                return

            workshop_path = get_workshop_download_config_path(exe, folder)
            workshop_path.parent.mkdir(parents=True, exist_ok=True)

            self.write_workshop_config_json(workshop_path)
            self.save_config(silent=True)

            messagebox.showinfo("写入完成", "创意工坊配置已写入服务器。")

        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("写入失败", str(e))

    def find_treeviews_recursive(self, widget):
        """
        从指定控件开始，递归查找所有 ttk.Treeview。
        """
        result = []

        try:
            import tkinter.ttk as ttk

            if isinstance(widget, ttk.Treeview):
                result.append(widget)
        except Exception:
            pass

        try:
            for child in widget.winfo_children():
                result.extend(self.find_treeviews_recursive(child))
        except Exception:
            pass

        return result

    def get_selected_mod_tree_force(self):
        """
        强制从界面控件树中寻找右侧“已选择创意工坊 Mod”表格。

        判断依据：
            优先寻找表头包含：ID、名称、作者、类型、地图 的 Treeview。
        """
        # 如果已经手动绑定过，优先使用
        if hasattr(self, "selected_mod_tree"):
            tree = self.selected_mod_tree
            if hasattr(tree, "get_children") and hasattr(tree, "insert"):
                return tree

        roots = []

        if hasattr(self, "root"):
            roots.append(self.root)

        roots.append(self)

        all_trees = []

        for root in roots:
            try:
                all_trees.extend(self.find_treeviews_recursive(root))
            except Exception:
                pass

        # 去重
        unique_trees = []
        for tree in all_trees:
            if tree not in unique_trees:
                unique_trees.append(tree)

        best_tree = None

        for tree in unique_trees:
            try:
                columns = list(tree["columns"])
            except Exception:
                columns = []

            heading_texts = []

            for col in columns:
                try:
                    heading_texts.append(str(tree.heading(col).get("text", "")))
                except Exception:
                    heading_texts.append(str(col))

            joined = " ".join(heading_texts)

            # 日志调试
            try:
                self.workshop_log(f"[调试] Treeview 表头：{joined}")
            except Exception:
                pass

            # 右侧表格最明显的特征是有“地图”列
            if "地图" in joined:
                best_tree = tree
                break

        if best_tree is not None:
            self.selected_mod_tree = best_tree
            return best_tree

        # 如果没有地图列，则找 ID/名称/作者/类型 都存在的表格
        for tree in unique_trees:
            try:
                columns = list(tree["columns"])
            except Exception:
                columns = []

            heading_texts = []

            for col in columns:
                try:
                    heading_texts.append(str(tree.heading(col).get("text", "")))
                except Exception:
                    heading_texts.append(str(col))

            joined = " ".join(heading_texts)

            if (
                "ID" in joined
                and "名称" in joined
                and "作者" in joined
                and "类型" in joined
            ):
                best_tree = tree

        if best_tree is not None:
            self.selected_mod_tree = best_tree
            return best_tree

        return None

    def ensure_workshop_manual_db(self):
        """
        确保 self.config_data['workshop_manual_db'] 存在并且是 dict。
        """
        if not isinstance(getattr(self, "config_data", None), dict):
            self.config_data = {}

        db = self.config_data.get("workshop_manual_db")

        if not isinstance(db, dict):
            db = {}
            self.config_data["workshop_manual_db"] = db

        return db

    def normalize_workshop_manual_type(self, mod_type):
        """
        标准化创意工坊手动配置类型。
        """
        text = str(mod_type or "").strip()

        if not text:
            return "普通Mod"

        mapping = {
            "普通": "普通Mod",
            "普通mod": "普通Mod",
            "普通Mod": "普通Mod",
            "mod": "普通Mod",
            "Mod": "普通Mod",
            "MOD": "普通Mod",

            "前置": "前置Mod",
            "前置mod": "前置Mod",
            "前置Mod": "前置Mod",
            "依赖": "前置Mod",
            "依赖Mod": "前置Mod",

            "地图": "地图",
            "自定义地图": "地图",
            "map": "地图",
            "Map": "地图",
            "MAP": "地图",
        }

        return mapping.get(text, text)

    def is_workshop_type_map(self, mod_type):
        """
        判断创意工坊条目类型是否属于地图。
        """
        mod_type = str(mod_type or "").strip()

        return mod_type in {
            "地图",
            "Map",
            "map",
            "MAP",
            "自定义地图",
            "CustomMap",
            "Custom Map",
        }

    def get_info_from_workshop_editor(self):
        """
        从手动编辑区读取当前条目。
        """
        mod_id = self.extract_workshop_id(self.workshop_mod_id_var.get())

        if not mod_id:
            raise ValueError("请先输入正确的创意工坊 ID。")

        name = self.workshop_edit_name_var.get().strip()
        author = self.workshop_edit_author_var.get().strip()
        mod_type = self.normalize_workshop_manual_type(self.workshop_edit_type_var.get())
        custom_map_name = self.workshop_edit_custom_map_var.get().strip()
        hook_to = self.extract_workshop_id(self.workshop_edit_hook_to_var.get())

        if not name:
            name = f"名称未找到：ID{mod_id}"

        if not author:
            author = "未知"

        old_record = self.get_workshop_manual_record(mod_id)
        hooked_children = []

        if isinstance(old_record, dict):
            hooked_children = old_record.get("hooked_children", [])

        if not isinstance(hooked_children, list):
            hooked_children = []

        clean_children = []

        for child_id in hooked_children:
            child_id = self.extract_workshop_id(child_id)
            if child_id and child_id not in clean_children:
                clean_children.append(child_id)

        if mod_type == "前置Mod":
            clean_children = []

        info = {
            "id": mod_id,
            "name": name,
            "author": author,
            "type": mod_type,
            "custom_map_name": custom_map_name,
            "hook_to": hook_to,
            "hooked_children": clean_children,
            "is_map": self.is_workshop_type_map(mod_type),
            "url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}",
            "source": "手动编辑",
            "note": "",
        }

        return info

    def load_info_to_workshop_editor(self, info):
        """
        把条目信息填入手动编辑区。
        """
        if not isinstance(info, dict):
            return

        mod_id = self.extract_workshop_id(info.get("id", ""))

        if mod_id:
            self.workshop_mod_id_var.set(mod_id)

        self.workshop_edit_name_var.set(str(info.get("name", "") or f"名称未找到：ID{mod_id}"))
        self.workshop_edit_author_var.set(str(info.get("author", "") or "未知"))
        self.workshop_edit_type_var.set(self.normalize_workshop_manual_type(info.get("type", "普通Mod")))
        self.workshop_edit_custom_map_var.set(str(info.get("custom_map_name", "") or ""))
        self.workshop_edit_hook_to_var.set(str(info.get("hook_to", "") or ""))

    def save_current_workshop_editor_to_config(self):
        """
        按钮：保存当前编辑区资料到配置文件。
        """
        try:
            info = self.get_info_from_workshop_editor()
            saved = self.save_workshop_manual_record(info)

            self.search_results = [saved]
            self.config_data["workshop_search_results"] = [saved]

            self.refresh_search_result_tree()
            self.refresh_selected_mod_tree()
            self.refresh_map_list()

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

            messagebox.showinfo(
                "保存成功",
                f"已保存创意工坊手动资料：\n\n"
                f"ID：{saved['id']}\n"
                f"名称：{saved['name']}\n"
                f"类型：{saved['type']}\n"
                f"挂钩主 Mod：{saved.get('hook_to', '') or '无'}\n"
                f"挂钩子 Mod：{', '.join(saved.get('hooked_children', [])) or '无'}"
            )

            self.workshop_log(
                f"[创意工坊] 已保存手动资料：{saved['id']} / "
                f"{saved['name']} / {saved['type']} / "
                f"hook_to={saved.get('hook_to', '')} / "
                f"children={saved.get('hooked_children', [])}"
            )

        except Exception as e:
            messagebox.showerror("保存失败", str(e))

    def _on_search_mod_done(self, info):
        """
        搜索完成后显示待选条目，并填入手动编辑区。
        """
        try:
            if not isinstance(info, dict):
                raise ValueError("搜索结果格式不正确。")

            mod_id = self.extract_workshop_id(info.get("id", ""))

            if not mod_id:
                raise ValueError("搜索结果中没有有效 Mod ID。")

            manual = self.get_workshop_manual_record(mod_id)

            if manual:
                info = manual

            mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))

            info["id"] = mod_id
            info["type"] = mod_type
            info["is_map"] = self.is_workshop_type_map(mod_type)
            info.setdefault("custom_map_name", "")
            info["hook_to"] = self.extract_workshop_id(info.get("hook_to", ""))
            info.setdefault("hooked_children", [])
            info.setdefault("url", f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}")

            if not isinstance(info["hooked_children"], list):
                info["hooked_children"] = []

            self.search_results = [info]
            self.config_data["workshop_search_results"] = [info]

            self.refresh_search_result_tree()
            self.load_info_to_workshop_editor(info)

            if hasattr(self, "workshop_status_var"):
                children_text = ",".join(info.get("hooked_children", [])) or "无"
                self.workshop_status_var.set(
                    f"当前条目：{info.get('name', '')} / "
                    f"类型：{info.get('type', '')} / "
                    f"挂钩主Mod：{info.get('hook_to', '') or '无'} / "
                    f"子Mod：{children_text} / "
                    f"来源：{info.get('source', '')}"
                )

            self.workshop_log(
                f"[创意工坊] 条目已载入：{info.get('id', '')} / "
                f"{info.get('name', '')} / 类型：{info.get('type', '')} / "
                f"hook_to={info.get('hook_to', '')} / "
                f"children={info.get('hooked_children', [])}"
            )

        except Exception as e:
            messagebox.showerror("处理结果失败", str(e))

    def sync_selected_mods_from_config(self):
        """
        同步右侧已选择列表数据。

        功能：
            1. 优先使用 workshop_manual_db 中的最新手动记录。
            2. 自动重建 hook_to / hooked_children 关系。
            3. 如果已选择主 Mod，会自动加入它挂钩的子 Mod。
            4. 保持 self.config_data['selected_mods'] 和 self.selected_mods 一致。
        """
        if not isinstance(getattr(self, "config_data", None), dict):
            self.config_data = {}

        self.rebuild_workshop_hook_relations()

        selected = self.config_data.setdefault("selected_mods", [])

        if not isinstance(selected, list):
            selected = []
            self.config_data["selected_mods"] = selected

        fixed = []
        seen = set()

        # 第一轮：修正当前已选择列表
        for item in selected:
            if isinstance(item, dict):
                raw_id = item.get("id", "")
            else:
                raw_id = item

            mod_id = self.extract_workshop_id(raw_id)

            if not mod_id or mod_id in seen:
                continue

            seen.add(mod_id)

            manual = self.get_workshop_manual_record(mod_id)

            if manual:
                info = dict(manual)
            elif isinstance(item, dict):
                info = dict(item)
            else:
                info = {
                    "id": mod_id,
                    "name": f"名称未找到：ID{mod_id}",
                    "author": "未知",
                    "type": "普通Mod",
                }

            mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))

            info["id"] = mod_id
            info["name"] = info.get("name") or f"名称未找到：ID{mod_id}"
            info["author"] = info.get("author") or "未知"
            info["type"] = mod_type
            info["custom_map_name"] = info.get("custom_map_name", "")
            info["hook_to"] = self.extract_workshop_id(info.get("hook_to", ""))
            info["is_map"] = self.is_workshop_type_map(mod_type)
            info.setdefault(
                "url",
                f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"
            )
            info.setdefault("source", "手动配置")
            info.setdefault("note", "")

            children = info.get("hooked_children", [])

            if not isinstance(children, list):
                children = []

            clean_children = []

            for child_id in children:
                child_id = self.extract_workshop_id(child_id)

                if child_id and child_id not in clean_children:
                    clean_children.append(child_id)

            info["hooked_children"] = clean_children

            fixed.append(info)

        # 第二轮：如果已选择主 Mod，自动加入它挂钩的子 Mod
        index = 0

        while index < len(fixed):
            item = fixed[index]
            main_id = self.extract_workshop_id(item.get("id", ""))

            if main_id:
                children = self.get_prerequisite_mods_for_main(main_id)

                for child in children:
                    if not isinstance(child, dict):
                        continue

                    child_id = self.extract_workshop_id(child.get("id", ""))

                    if not child_id or child_id in seen:
                        continue

                    seen.add(child_id)

                    child_info = dict(child)
                    child_type = self.normalize_workshop_manual_type(
                        child_info.get("type", "普通Mod")
                    )

                    child_info["id"] = child_id
                    child_info["name"] = child_info.get("name") or f"名称未找到：ID{child_id}"
                    child_info["author"] = child_info.get("author") or "未知"
                    child_info["type"] = child_type
                    child_info["custom_map_name"] = child_info.get("custom_map_name", "")
                    child_info["hook_to"] = self.extract_workshop_id(child_info.get("hook_to", ""))
                    child_info["is_map"] = self.is_workshop_type_map(child_type)
                    child_info.setdefault(
                        "url",
                        f"https://steamcommunity.com/sharedfiles/filedetails/?id={child_id}"
                    )
                    child_info.setdefault("source", "手动配置")
                    child_info.setdefault("note", "")

                    fixed.append(child_info)

            index += 1

        self.config_data["selected_mods"] = fixed
        self.selected_mods = fixed

        return fixed

    def get_info_from_workshop_editor(self):
        """
        从左侧手动编辑区读取当前条目。
        """
        mod_id = self.extract_workshop_id(self.workshop_mod_id_var.get())

        if not mod_id:
            raise ValueError("请先输入正确的创意工坊 ID。")

        name = self.workshop_edit_name_var.get().strip()
        author = self.workshop_edit_author_var.get().strip()
        mod_type = self.normalize_workshop_manual_type(self.workshop_edit_type_var.get())
        custom_map_name = self.workshop_edit_custom_map_var.get().strip()
        hook_to = self.extract_workshop_id(self.workshop_edit_hook_to_var.get())

        if not name:
            name = f"名称未找到：ID{mod_id}"

        if not author:
            author = "未知"

        is_map = self.is_workshop_type_map(mod_type)

        info = {
            "id": mod_id,
            "name": name,
            "author": author,
            "type": mod_type,
            "custom_map_name": custom_map_name,
            "hook_to": hook_to,
            "is_map": is_map,
            "url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}",
            "source": "手动编辑",
            "note": "",
        }

        return info

    def load_info_to_workshop_editor(self, info):
        """
        把条目信息填入左侧手动编辑区。
        """
        if not isinstance(info, dict):
            return

        mod_id = self.extract_workshop_id(info.get("id", ""))

        if mod_id:
            self.workshop_mod_id_var.set(mod_id)

        self.workshop_edit_name_var.set(str(info.get("name", "") or f"名称未找到：ID{mod_id}"))
        self.workshop_edit_author_var.set(str(info.get("author", "") or "未知"))
        self.workshop_edit_type_var.set(self.normalize_workshop_manual_type(info.get("type", "普通Mod")))
        self.workshop_edit_custom_map_var.set(str(info.get("custom_map_name", "") or ""))
        self.workshop_edit_hook_to_var.set(str(info.get("hook_to", "") or ""))

    def save_current_workshop_editor_to_config(self):
        """
        按钮：保存当前左侧编辑区资料到配置文件。
        """
        try:
            info = self.get_info_from_workshop_editor()
            saved = self.save_workshop_manual_record(info)

            self.search_results = [saved]
            self.config_data["workshop_search_results"] = [saved]

            self.refresh_search_result_tree()

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

            messagebox.showinfo(
                "保存成功",
                f"已保存创意工坊手动资料：\n\n"
                f"ID：{saved['id']}\n"
                f"名称：{saved['name']}\n"
                f"类型：{saved['type']}"
            )

            self.workshop_log(
                f"[创意工坊] 已保存手动资料：{saved['id']} / {saved['name']} / {saved['type']}"
            )

        except Exception as e:
            messagebox.showerror("保存失败", str(e))

    def apply_selected_search_result_to_editor(self, event=None):
        """
        单击或双击左侧搜索结果时，把表格内容带入编辑区。
        """
        try:
            if not hasattr(self, "workshop_result_tree"):
                return

            sel = self.workshop_result_tree.selection()

            if not sel:
                return

            values = self.workshop_result_tree.item(sel[0], "values")

            if not values:
                return

            mod_id = self.extract_workshop_id(values[0])

            if not mod_id:
                return

            info = None

            if hasattr(self, "search_results"):
                for item in self.search_results:
                    if isinstance(item, dict) and self.extract_workshop_id(item.get("id", "")) == mod_id:
                        info = dict(item)
                        break

            if info is None:
                info = self.get_workshop_manual_record(mod_id)

            if info is None:
                info = {
                    "id": mod_id,
                    "name": values[1] if len(values) > 1 else f"名称未找到：ID{mod_id}",
                    "author": values[2] if len(values) > 2 else "未知",
                    "type": values[3] if len(values) > 3 else "普通Mod",
                    "custom_map_name": "",
                    "hook_to": "",
                    "is_map": False,
                    "url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}",
                    "source": "表格行",
                }

            self.load_info_to_workshop_editor(info)

        except Exception as e:
            messagebox.showerror("读取条目失败", str(e))

    def search_mod(self):
        """
        搜索创意工坊条目。

        新逻辑：
            1. 先查配置文件 workshop_manual_db。
            2. 配置里有，直接使用手动配置。
            3. 配置里没有，再尝试读 Steam 网页。
            4. Steam 网页失败则生成占位。
        """
        try:
            raw = str(self.workshop_mod_id_var.get() or "").strip()
            mod_id = self.extract_workshop_id(raw)

            if not mod_id:
                messagebox.showwarning(
                    "提示",
                    "请输入正确的创意工坊 ID 或链接。\n\n"
                    "例如：\n"
                    "2617687827\n"
                    "https://steamcommunity.com/sharedfiles/filedetails/?id=2617687827"
                )
                return

            self.workshop_mod_id_var.set(mod_id)

            manual = self.get_workshop_manual_record(mod_id)

            if manual:
                manual["source"] = "手动配置"
                self._on_search_mod_done(manual)
                return

            if hasattr(self, "workshop_status_var"):
                self.workshop_status_var.set(f"本地没有记录，正在尝试读取 Steam 网页：{mod_id}")

            def worker():
                try:
                    info = self.fetch_workshop_info_lenient(mod_id)
                    self.ui_after(0, self._on_search_mod_done, info)
                except Exception as e:
                    fallback = self.make_workshop_fallback_info(mod_id, str(e))
                    self.ui_after(0, self._on_search_mod_done, fallback)

            threading.Thread(target=worker, daemon=True).start()

        except Exception as e:
            messagebox.showerror("查询失败", str(e))

    def search_workshop_mod(self):
        """
        兼容旧回车绑定。
        """
        return self.search_mod()

    def _on_search_mod_done(self, info):
        """
        搜索完成后显示左侧待选条目，并填入手动编辑区。
        """
        try:
            if not isinstance(info, dict):
                raise ValueError("搜索结果格式不正确。")

            mod_id = self.extract_workshop_id(info.get("id", ""))

            if not mod_id:
                raise ValueError("搜索结果中没有有效 Mod ID。")

            manual = self.get_workshop_manual_record(mod_id)

            if manual:
                info = manual

            mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))

            info["id"] = mod_id
            info["type"] = mod_type
            info["is_map"] = self.is_workshop_type_map(mod_type)
            info.setdefault("custom_map_name", "")
            info.setdefault("hook_to", "")
            info.setdefault("url", f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}")

            self.search_results = [info]
            self.config_data["workshop_search_results"] = [info]

            self.refresh_search_result_tree()
            self.load_info_to_workshop_editor(info)

            if hasattr(self, "workshop_status_var"):
                self.workshop_status_var.set(
                    f"当前条目：{info.get('name', '')} / 类型：{info.get('type', '')} / 来源：{info.get('source', '')}"
                )

            self.workshop_log(
                f"[创意工坊] 条目已载入：{info.get('id', '')} / "
                f"{info.get('name', '')} / 类型：{info.get('type', '')} / 来源：{info.get('source', '')}"
            )

        except Exception as e:
            messagebox.showerror("处理结果失败", str(e))

    def add_selected_workshop_result(self):
        """
        兼容旧按钮名。
        """
        return self.add_selected_search_result()

    def get_selected_workshop_ids(self):
        """
        获取右侧已选择 Mod 的 ID。
        """
        ids = []
        selected = self.sync_selected_mods_from_config()

        for item in selected:
            if isinstance(item, dict):
                raw = item.get("id", "")
            else:
                raw = item

            mod_id = self.extract_workshop_id(raw)

            if mod_id and mod_id not in ids:
                ids.append(mod_id)

        return ids

    def write_workshop_config_json(self, workshop_path):
        """
        写入服务器 WorkshopDownloadConfig.json。
        """
        ids = self.get_selected_workshop_ids()

        file_ids = []

        for mod_id in ids:
            try:
                file_ids.append(int(mod_id))
            except Exception:
                pass

        data = {
            "File_IDs": file_ids,
            "Ignore_Children_File_IDs": [],
            "Query_Cache_Max_Age_Seconds": 600,
            "Max_Query_Retries": 2,
            "Use_Cached_Downloads": True,
            "Should_Monitor_Updates": True,
            "Shutdown_Update_Detected_Timer": 600,
            "Shutdown_Update_Detected_Message": "Workshop update detected. Server will restart.",
        }

        write_json_file(workshop_path, data)

        self.log_launcher(
            f"已写入 WorkshopDownloadConfig.json：{workshop_path}，共 {len(file_ids)} 个创意工坊项目。"
        )

    def delete_selected_mod(self):
        """
        删除右侧选中的已选择 Mod。
        """
        try:
            if not hasattr(self, "selected_mod_tree"):
                return

            sel = self.selected_mod_tree.selection()

            if not sel:
                messagebox.showwarning("未选择", "请先选择要删除的 Mod。")
                return

            values = self.selected_mod_tree.item(sel[0], "values")

            if not values:
                return

            mod_id = self.extract_workshop_id(values[0])

            if not mod_id:
                return

            selected = self.sync_selected_mods_from_config()

            selected = [
                item for item in selected
                if self.extract_workshop_id(item.get("id", "") if isinstance(item, dict) else item) != mod_id
            ]

            self.config_data["selected_mods"] = selected
            self.selected_mods = selected

            self.refresh_selected_mod_tree()
            self.refresh_map_list()

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

            self.log_launcher(f"已删除创意工坊 Mod：{mod_id}")

        except Exception as e:
            messagebox.showerror("删除失败", str(e))

    def clear_selected_mods(self):
        """
        清空右侧已选择 Mod。
        """
        if not messagebox.askyesno("确认清空", "确定要清空所有已选择 Mod 吗？"):
            return

        self.config_data["selected_mods"] = []
        self.selected_mods = []

        self.refresh_selected_mod_tree()
        self.refresh_map_list()

        try:
            self.save_config(silent=True)
        except TypeError:
            self.save_config()
        except Exception:
            pass

        self.log_launcher("已清空创意工坊已选择目录。")

    def open_workshop_id_url(self):
        """
        打开当前输入 ID 的创意工坊网页。
        """
        mod_id = self.extract_workshop_id(self.workshop_mod_id_var.get())

        if not mod_id:
            messagebox.showwarning("Mod ID 错误", "请输入正确的创意工坊 ID 或链接。")
            return

        open_url(f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}")

    def open_selected_workshop_result_url(self):
        """
        打开左侧选中结果的网页。
        """
        try:
            mod_id = ""

            if hasattr(self, "workshop_result_tree"):
                sel = self.workshop_result_tree.selection()

                if sel:
                    values = self.workshop_result_tree.item(sel[0], "values")
                    if values:
                        mod_id = self.extract_workshop_id(values[0])

            if not mod_id:
                mod_id = self.extract_workshop_id(self.workshop_mod_id_var.get())

            if not mod_id:
                messagebox.showwarning("未选择", "请先选择或输入一个 Mod ID。")
                return

            open_url(f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}")

        except Exception as e:
            messagebox.showerror("打开失败", str(e))

    def on_workshop_result_double_click(self, event=None):
        """
        双击左侧结果：
            1. 先带入编辑区。
            2. 再打开网页确认。
        """
        self.apply_selected_search_result_to_editor(event)
        self.open_selected_workshop_result_url()

    def edit_selected_mod_custom_map(self, event=None):
        """
        双击右侧已选择 Mod，修改地图自定义名称。
        """
        try:
            if not hasattr(self, "selected_mod_tree"):
                return

            sel = self.selected_mod_tree.selection()

            if not sel:
                return

            values = self.selected_mod_tree.item(sel[0], "values")

            if not values:
                return

            mod_id = self.extract_workshop_id(values[0])

            if not mod_id:
                return

            selected = self.sync_selected_mods_from_config()

            target = None

            for item in selected:
                if self.extract_workshop_id(item.get("id", "")) == mod_id:
                    target = item
                    break

            if not target:
                return

            old = target.get("custom_map_name", "")

            new = simpledialog.askstring(
                "地图自定义名称",
                "如果创意工坊名称与实际地图文件夹名称不一致，\n"
                "请在这里输入实际地图文件夹名称。\n\n"
                "不需要自定义时留空即可。",
                initialvalue=old
            )

            if new is None:
                return

            target["custom_map_name"] = new.strip()

            self.save_workshop_manual_record(target)

            self.config_data["selected_mods"] = selected
            self.selected_mods = selected

            self.refresh_selected_mod_tree()
            self.refresh_map_list()

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

        except Exception as e:
            messagebox.showerror("修改失败", str(e))

    def format_hook_display(self, value):
        """
        用于表格显示挂钩 ID。

        要求：
            1. 只显示纯数字 ID。
            2. 空值显示“无”。
            3. 列表显示为 2450493125,1234567890。
            4. 不显示链接。
            5. 不显示“手动配置”。
        """
        ids = []

        if isinstance(value, list):
            for x in value:
                mid = self.extract_workshop_id(x)
                if mid and mid not in ids:
                    ids.append(mid)
        else:
            mid = self.extract_workshop_id(value)
            if mid:
                ids.append(mid)

        if not ids:
            return "无"

        return ",".join(ids)

    def copy_tree_id_to_clipboard(self, tree, event=None):
        """
        点击 Treeview 的 ID 列时复制 ID。
        """
        try:
            if tree is None or event is None:
                return

            row_id = tree.identify_row(event.y)
            col_id = tree.identify_column(event.x)

            # #1 是第一列，也就是 ID 列
            if not row_id or col_id != "#1":
                return

            values = tree.item(row_id, "values")
            if not values:
                return

            mod_id = self.extract_workshop_id(values[0])

            if not mod_id:
                return

            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(mod_id)
            except Exception:
                try:
                    self.clipboard_clear()
                    self.clipboard_append(mod_id)
                except Exception:
                    pass

            try:
                tree.selection_set(row_id)
                tree.focus(row_id)
            except Exception:
                pass

            self.workshop_log(f"[创意工坊] 已复制 Mod ID：{mod_id}")

            try:
                if hasattr(self, "workshop_status_var"):
                    self.workshop_status_var.set(f"已复制 Mod ID：{mod_id}")
            except Exception:
                pass

        except Exception as e:
            messagebox.showerror("复制失败", str(e))

    def on_tree_id_motion(self, tree, event=None):
        """
        鼠标移动到 ID 列时：
            1. 鼠标变成手型。
            2. 高亮当前行，类似蓝色选中效果。
        """
        try:
            if tree is None or event is None:
                return

            row_id = tree.identify_row(event.y)
            col_id = tree.identify_column(event.x)

            if row_id and col_id == "#1":
                tree.configure(cursor="hand2")
                tree.selection_set(row_id)
                tree.focus(row_id)
            else:
                tree.configure(cursor="")
        except Exception:
            pass

    def on_tree_id_leave(self, tree, event=None):
        """
        鼠标离开表格时恢复鼠标样式。
        """
        try:
            if tree is not None:
                tree.configure(cursor="")
        except Exception:
            pass

    def bind_tree_id_copy(self, tree):
        """
        给 Treeview 绑定：
            1. 鼠标移到 ID 列时高亮。
            2. 点击 ID 列复制 ID。
        """
        try:
            tree.bind("<Motion>", lambda e, t=tree: self.on_tree_id_motion(t, e))
            tree.bind("<Leave>", lambda e, t=tree: self.on_tree_id_leave(t, e))
            tree.bind("<Button-1>", lambda e, t=tree: self.copy_tree_id_to_clipboard(t, e), add="+")
        except Exception:
            pass

    def get_workshop_manual_record(self, mod_id):
        """
        获取创意工坊手动配置记录。

        会自动补齐字段，避免旧配置缺字段导致界面刷新异常。
        """
        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            return None

        db = self.ensure_workshop_manual_db()

        info = db.get(mod_id)

        if not isinstance(info, dict):
            return None

        fixed = dict(info)

        mod_type = self.normalize_workshop_manual_type(fixed.get("type", "普通Mod"))

        fixed["id"] = mod_id
        fixed["name"] = fixed.get("name") or f"名称未找到：ID{mod_id}"
        fixed["author"] = fixed.get("author") or "未知"
        fixed["type"] = mod_type
        fixed["custom_map_name"] = fixed.get("custom_map_name", "")
        fixed["hook_to"] = self.extract_workshop_id(fixed.get("hook_to", ""))

        children = fixed.get("hooked_children", [])

        if not isinstance(children, list):
            children = []

        clean_children = []

        for child_id in children:
            child_id = self.extract_workshop_id(child_id)

            if child_id and child_id not in clean_children:
                clean_children.append(child_id)

        fixed["hooked_children"] = clean_children
        fixed["is_map"] = self.is_workshop_type_map(mod_type)
        fixed.setdefault(
            "url",
            f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"
        )
        fixed.setdefault("source", "手动配置")
        fixed.setdefault("note", "")

        return fixed

    def rebuild_workshop_hook_relations(self):
        """
        重建创意工坊 Mod 挂钩关系。

        规则：
            子 Mod 自己保存 hook_to。
            主 Mod 的 hooked_children 自动根据 hook_to 反向生成。

        重要：
            只要 hook_to 有值，就认为它挂钩到了主 Mod。
            不再强制要求类型必须是“前置Mod”。
        """
        db = self.ensure_workshop_manual_db()

        # 第一轮：清理基础字段，并清空所有 hooked_children
        for key, info in list(db.items()):
            if not isinstance(info, dict):
                continue

            real_id = self.extract_workshop_id(info.get("id", key))

            if not real_id:
                continue

            if real_id != key:
                db[real_id] = info
                try:
                    del db[key]
                except Exception:
                    pass

            info["id"] = real_id
            info["name"] = info.get("name") or f"名称未找到：ID{real_id}"
            info["author"] = info.get("author") or "未知"

            mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))
            info["type"] = mod_type

            info["custom_map_name"] = info.get("custom_map_name", "")
            info["hook_to"] = self.extract_workshop_id(info.get("hook_to", ""))
            info["hooked_children"] = []
            info["is_map"] = self.is_workshop_type_map(mod_type)
            info.setdefault(
                "url",
                f"https://steamcommunity.com/sharedfiles/filedetails/?id={real_id}"
            )
            info.setdefault("source", "手动配置")
            info.setdefault("note", "")

        # 第二轮：根据每个子 Mod 的 hook_to，反向写入主 Mod 的 hooked_children
        for key, info in list(db.items()):
            if not isinstance(info, dict):
                continue

            child_id = self.extract_workshop_id(info.get("id", key))
            parent_id = self.extract_workshop_id(info.get("hook_to", ""))

            if not child_id or not parent_id:
                continue

            parent = db.get(parent_id)

            if not isinstance(parent, dict):
                parent = {
                    "id": parent_id,
                    "name": f"名称未找到：ID{parent_id}",
                    "author": "未知",
                    "type": "普通Mod",
                    "custom_map_name": "",
                    "hook_to": "",
                    "hooked_children": [],
                    "is_map": False,
                    "url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={parent_id}",
                    "source": "自动生成",
                    "note": "由子 Mod 挂钩关系自动生成",
                }
                db[parent_id] = parent

            children = parent.setdefault("hooked_children", [])

            if not isinstance(children, list):
                children = []
                parent["hooked_children"] = children

            if child_id not in children:
                children.append(child_id)

        return db

    def save_workshop_manual_record(self, record=None, *args, **kwargs):
        """
        保存创意工坊手动配置记录。

        支持两种用法：

        1. 传入 dict：
            self.save_workshop_manual_record({
                "id": "2450493125",
                "name": "中国资源包-中南前置",
                "author": "未知",
                "type": "普通Mod",
                "hook_to": "2617687827"
            })

        2. 传入关键字：
            self.save_workshop_manual_record(
                mod_id="2450493125",
                name="中国资源包-中南前置",
                author="未知",
                mod_type="普通Mod",
                hook_to="2617687827"
            )
        """
        if isinstance(record, dict):
            data = dict(record)
        else:
            data = {}

            if record:
                data["id"] = record

            if len(args) >= 1:
                data["name"] = args[0]
            if len(args) >= 2:
                data["author"] = args[1]
            if len(args) >= 3:
                data["type"] = args[2]
            if len(args) >= 4:
                data["custom_map_name"] = args[3]
            if len(args) >= 5:
                data["hook_to"] = args[4]

            if "mod_id" in kwargs:
                data["id"] = kwargs.get("mod_id")
            if "id" in kwargs:
                data["id"] = kwargs.get("id")

            if "name" in kwargs:
                data["name"] = kwargs.get("name")
            if "author" in kwargs:
                data["author"] = kwargs.get("author")
            if "type" in kwargs:
                data["type"] = kwargs.get("type")
            if "mod_type" in kwargs:
                data["type"] = kwargs.get("mod_type")
            if "custom_map_name" in kwargs:
                data["custom_map_name"] = kwargs.get("custom_map_name")
            if "hook_to" in kwargs:
                data["hook_to"] = kwargs.get("hook_to")
            if "source" in kwargs:
                data["source"] = kwargs.get("source")
            if "note" in kwargs:
                data["note"] = kwargs.get("note")

        mod_id = self.extract_workshop_id(data.get("id", ""))

        if not mod_id:
            raise ValueError("创意工坊 ID 无效，无法保存。")

        db = self.ensure_workshop_manual_db()

        old = db.get(mod_id)

        if isinstance(old, dict):
            info = dict(old)
            info.update(data)
        else:
            info = dict(data)

        mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))

        info["id"] = mod_id
        info["name"] = info.get("name") or f"名称未找到：ID{mod_id}"
        info["author"] = info.get("author") or "未知"
        info["type"] = mod_type
        info["custom_map_name"] = info.get("custom_map_name", "")
        info["hook_to"] = self.extract_workshop_id(info.get("hook_to", ""))
        info["is_map"] = self.is_workshop_type_map(mod_type)
        info.setdefault(
            "url",
            f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"
        )
        info.setdefault("source", "手动配置")
        info.setdefault("note", "")

        children = info.get("hooked_children", [])

        if not isinstance(children, list):
            children = []

        clean_children = []

        for child_id in children:
            child_id = self.extract_workshop_id(child_id)

            if child_id and child_id not in clean_children:
                clean_children.append(child_id)

        info["hooked_children"] = clean_children

        db[mod_id] = info

        # 重建挂钩关系
        self.rebuild_workshop_hook_relations()

        # 如果这个 Mod 已经在右侧已选择列表中，同步更新右侧数据
        selected = self.config_data.setdefault("selected_mods", [])

        if not isinstance(selected, list):
            selected = []
            self.config_data["selected_mods"] = selected

        for index, item in enumerate(selected):
            if isinstance(item, dict):
                item_id = self.extract_workshop_id(item.get("id", ""))
            else:
                item_id = self.extract_workshop_id(item)

            if item_id == mod_id:
                selected[index] = self.get_workshop_manual_record(mod_id)
                break

        self.refresh_workshop_after_change(save=True)

        try:
            self.workshop_log(f"[创意工坊] 已保存手动配置：{info['name']} / {mod_id}")
        except Exception:
            pass

        return self.get_workshop_manual_record(mod_id)

    def get_prerequisite_mods_for_main(self, main_mod_id):
        """
        获取挂钩到主 Mod 的所有子 Mod / 前置 Mod。

        判断标准：
            只要某个 Mod 的 hook_to 指向 main_mod_id，
            就认为它是 main_mod_id 的关联子 Mod。
        """
        main_mod_id = self.extract_workshop_id(main_mod_id)

        if not main_mod_id:
            return []

        db = self.rebuild_workshop_hook_relations()

        result = []
        seen = set()

        # 第一种方式：扫描所有条目的 hook_to
        for key, info in db.items():
            if not isinstance(info, dict):
                continue

            child_id = self.extract_workshop_id(info.get("id", key))
            hook_to = self.extract_workshop_id(info.get("hook_to", ""))

            if not child_id:
                continue

            if hook_to == main_mod_id and child_id not in seen:
                fixed = self.get_workshop_manual_record(child_id)

                if fixed:
                    seen.add(child_id)
                    result.append(fixed)

        # 第二种方式：读取主 Mod 自己的 hooked_children
        main_info = self.get_workshop_manual_record(main_mod_id)

        if isinstance(main_info, dict):
            children = main_info.get("hooked_children", [])

            if isinstance(children, list):
                for child_id in children:
                    child_id = self.extract_workshop_id(child_id)

                    if not child_id or child_id in seen:
                        continue

                    fixed = self.get_workshop_manual_record(child_id)

                    if fixed:
                        seen.add(child_id)
                        result.append(fixed)

        return result

    def refresh_search_result_tree(self):
        """
        刷新待选条目表格。
        每次搜索只显示 1 条，所以高度会在 build_workshop_tab 中设为 2 行。
        """
        try:
            if not hasattr(self, "workshop_result_tree"):
                return

            tree = self.workshop_result_tree

            for item in tree.get_children():
                tree.delete(item)

            results = getattr(self, "search_results", None)

            if not isinstance(results, list):
                results = self.config_data.get("workshop_search_results", [])

            for info in results:
                if not isinstance(info, dict):
                    continue

                mod_id = self.extract_workshop_id(info.get("id", ""))

                if not mod_id:
                    continue

                manual = self.get_workshop_manual_record(mod_id)
                if manual:
                    info = manual

                name = info.get("name", "") or f"名称未找到：ID{mod_id}"
                author = info.get("author", "") or "未知"
                mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))
                hook_to = self.format_hook_display(info.get("hook_to", ""))
                hooked_children = self.format_hook_display(info.get("hooked_children", []))
                source = info.get("source", "") or "手动配置"

                tree.insert(
                    "",
                    "end",
                    values=(
                        mod_id,
                        name,
                        author,
                        mod_type,
                        hook_to,
                        hooked_children,
                        source,
                    )
                )

        except Exception as e:
            messagebox.showerror("刷新待选条目失败", str(e))

    def refresh_selected_mod_tree(self):
        """
        刷新已选择创意工坊 Mod 表格。
        """
        try:
            if not hasattr(self, "selected_mod_tree"):
                return

            tree = self.selected_mod_tree

            for item in tree.get_children():
                tree.delete(item)

            selected = self.sync_selected_mods_from_config()

            for info in selected:
                if not isinstance(info, dict):
                    continue

                mod_id = self.extract_workshop_id(info.get("id", ""))

                if not mod_id:
                    continue

                manual = self.get_workshop_manual_record(mod_id)
                if manual:
                    info = manual

                name = info.get("name", "") or f"名称未找到：ID{mod_id}"
                author = info.get("author", "") or "未知"
                mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))

                if mod_type == "地图":
                    map_text = str(info.get("custom_map_name", "") or "").strip() or name
                else:
                    map_text = "否"

                hook_to = self.format_hook_display(info.get("hook_to", ""))
                hooked_children = self.format_hook_display(info.get("hooked_children", []))

                tree.insert(
                    "",
                    "end",
                    values=(
                        mod_id,
                        name,
                        author,
                        mod_type,
                        map_text,
                        hook_to,
                        hooked_children,
                    )
                )

            self.workshop_log(f"[创意工坊] 已选择列表刷新完成，数量：{len(selected)}")

        except Exception as e:
            messagebox.showerror("刷新已选择列表失败", str(e))

    def add_selected_search_result(self):
        """
        将当前编辑区条目加入已选择列表。
        """
        try:
            info = self.get_info_from_workshop_editor()
            info = self.save_workshop_manual_record(info)
            self.add_mod_to_selected(info, include_prerequisites=True)

        except Exception as e:
            messagebox.showerror("添加失败", str(e))

    def add_mod_to_selected(self, info, include_prerequisites=True):
        """
        添加 Mod 到已选择列表。

        重要：
            这个函数必须带 include_prerequisites 参数。
            否则就会出现你图 1 的报错。
        """
        try:
            if not isinstance(info, dict):
                raise ValueError("Mod 数据格式不正确。")

            selected = self.sync_selected_mods_from_config()

            mod_id = self.extract_workshop_id(info.get("id", ""))

            if not mod_id:
                raise ValueError("无效的创意工坊 ID。")

            # 加入前先保存，确保 hook_to / hooked_children 已写入配置
            info = self.save_workshop_manual_record(info)

            manual = self.get_workshop_manual_record(mod_id)
            if manual:
                info = manual

            mod_type = self.normalize_workshop_manual_type(info.get("type", "普通Mod"))

            info["id"] = mod_id
            info["type"] = mod_type
            info["is_map"] = self.is_workshop_type_map(mod_type)
            info["name"] = info.get("name") or f"名称未找到：ID{mod_id}"
            info["author"] = info.get("author") or "未知"
            info["custom_map_name"] = info.get("custom_map_name", "")
            info["hook_to"] = self.extract_workshop_id(info.get("hook_to", ""))
            info.setdefault("hooked_children", [])
            info["url"] = f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"

            exists = False

            for old in selected:
                old_id = self.extract_workshop_id(old.get("id", "") if isinstance(old, dict) else old)

                if old_id == mod_id:
                    exists = True
                    break

            if not exists:
                selected.append(dict(info))
                self.workshop_log(f"[创意工坊] 已加入已选择：{info['name']} ({mod_id})")

            auto_added = []

            if include_prerequisites:
                prereqs = self.get_prerequisite_mods_for_main(mod_id)

                for pre in prereqs:
                    pre_id = self.extract_workshop_id(pre.get("id", ""))

                    if not pre_id:
                        continue

                    already = False

                    for old in selected:
                        old_id = self.extract_workshop_id(old.get("id", "") if isinstance(old, dict) else old)

                        if old_id == pre_id:
                            already = True
                            break

                    if already:
                        continue

                    selected.append(dict(pre))
                    auto_added.append(pre_id)

                    self.workshop_log(
                        f"[创意工坊] 已自动加入前置 Mod：{pre.get('name', '')} ({pre_id})，主 Mod：{mod_id}"
                    )

            self.config_data["selected_mods"] = selected
            self.selected_mods = selected

            self.refresh_selected_mod_tree()
            self.refresh_map_list()

            try:
                self.save_config(silent=True)
            except TypeError:
                self.save_config()
            except Exception:
                pass

            if auto_added:
                messagebox.showinfo(
                    "已自动加入前置 Mod",
                    "主 Mod 已加入，同时自动加入以下前置 Mod：\n\n"
                    + "\n".join(auto_added)
                )

        except Exception as e:
            messagebox.showerror("添加失败", str(e))

    def refresh_workshop_after_change(self, save=False):
        """
        创意工坊数据修改后的统一刷新入口。

        用于解决：
            1. 保存后界面不刷新
            2. 需要重启两次才完整显示
            3. 主 Mod 和子 Mod 关联关系延迟更新

        参数：
            save=True 时，会同时保存主配置和独立创意工坊配置文件。
        """
        try:
            self.rebuild_workshop_hook_relations()
        except Exception as e:
            try:
                self.workshop_log(f"[创意工坊] 重建挂钩关系失败：{e}")
            except Exception:
                pass

        try:
            self.sync_selected_mods_from_config()
        except Exception as e:
            try:
                self.workshop_log(f"[创意工坊] 同步已选择列表失败：{e}")
            except Exception:
                pass

        if save:
            try:
                self.save_config()
            except Exception as e:
                try:
                    self.workshop_log(f"[创意工坊] 保存主配置失败：{e}")
                except Exception:
                    pass

            try:
                self.save_workshop_manual_config_file()
            except Exception as e:
                try:
                    self.workshop_log(f"[创意工坊] 保存独立创意工坊配置失败：{e}")
                except Exception:
                    pass

        # 刷新右侧已选择列表
        for func_name in [
            "refresh_selected_mods_list",
            "update_selected_mods_list",
            "refresh_selected_workshop_list",
            "update_selected_workshop_list",
        ]:
            func = getattr(self, func_name, None)

            if callable(func):
                try:
                    func()
                    break
                except Exception as e:
                    try:
                        self.workshop_log(f"[创意工坊] 调用 {func_name} 失败：{e}")
                    except Exception:
                        pass

        # 刷新候选列表
        for func_name in [
            "refresh_workshop_candidate_list",
            "update_workshop_candidate_list",
            "refresh_candidate_mods_list",
            "update_candidate_mods_list",
        ]:
            func = getattr(self, func_name, None)

            if callable(func):
                try:
                    func()
                    break
                except Exception:
                    pass

        # 刷新地图列表
        try:
            self.refresh_map_list()
        except Exception as e:
            try:
                self.workshop_log(f"[创意工坊] 刷新地图列表失败：{e}")
            except Exception:
                pass

    def get_workshop_manual_config_path(self):
        """
        获取独立创意工坊配置文件路径。

        这个文件专门保存创意工坊相关配置，方便发送给别人。
        文件名：WorkshopManualConfig.json
        """
        try:
            if getattr(sys, "frozen", False):
                base_dir = os.path.dirname(sys.executable)
            else:
                base_dir = os.path.dirname(os.path.abspath(__file__))
        except Exception:
            base_dir = os.getcwd()

        return os.path.join(base_dir, "WorkshopManualConfig.json")

    def save_workshop_manual_config_file(self):
        """
        保存独立创意工坊配置文件。

        会保存：
            1. workshop_manual_db
            2. selected_mods

        方便把 WorkshopManualConfig.json 发给别人。
        """
        path = self.get_workshop_manual_config_path()

        db = self.ensure_workshop_manual_db()

        data = {
            "workshop_manual_db": db,
            "selected_mods": self.config_data.get("selected_mods", []),
        }

        safe_json_save(path, data)

        try:
            self.workshop_log(f"[创意工坊] 已保存独立配置文件：{path}")
        except Exception:
            pass

        return path

    def load_workshop_manual_config_file(self):
        """
        读取独立创意工坊配置文件。

        文件名：
            WorkshopManualConfig.json
        """
        path = self.get_workshop_manual_config_path()

        if not os.path.exists(path):
            try:
                self.workshop_log(f"[创意工坊] 独立配置文件不存在：{path}")
            except Exception:
                pass
            return False

        data = safe_json_load(path, default={})

        if not isinstance(data, dict):
            try:
                self.workshop_log("[创意工坊] 独立配置文件格式错误。")
            except Exception:
                pass
            return False

        manual_db = data.get("workshop_manual_db", {})
        selected_mods = data.get("selected_mods", [])

        if isinstance(manual_db, dict):
            self.config_data["workshop_manual_db"] = manual_db

        if isinstance(selected_mods, list):
            self.config_data["selected_mods"] = selected_mods

        self.refresh_workshop_after_change(save=True)

        try:
            self.workshop_log(f"[创意工坊] 已读取独立配置文件：{path}")
        except Exception:
            pass

        return True

    def add_workshop_mod_to_selected(self, mod_or_id):
        """
        加入创意工坊 Mod 到右侧已选择列表。

        支持传入：
            1. Mod ID 字符串
            2. Mod 信息 dict

        会自动加入挂钩到该主 Mod 的子 Mod。
        """
        if not isinstance(getattr(self, "config_data", None), dict):
            self.config_data = {}

        selected = self.config_data.setdefault("selected_mods", [])

        if not isinstance(selected, list):
            selected = []
            self.config_data["selected_mods"] = selected

        if isinstance(mod_or_id, dict):
            raw_id = mod_or_id.get("id", "")
        else:
            raw_id = mod_or_id

        mod_id = self.extract_workshop_id(raw_id)

        if not mod_id:
            raise ValueError("创意工坊 ID 无效，无法加入已选择列表。")

        manual = self.get_workshop_manual_record(mod_id)

        if manual:
            info = dict(manual)
        elif isinstance(mod_or_id, dict):
            info = dict(mod_or_id)
        else:
            info = {
                "id": mod_id,
                "name": f"名称未找到：ID{mod_id}",
                "author": "未知",
                "type": "普通Mod",
                "custom_map_name": "",
                "hook_to": "",
                "hooked_children": [],
                "is_map": False,
                "url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}",
                "source": "手动添加",
                "note": "",
            }

        info["id"] = mod_id

        existing_ids = set()

        for item in selected:
            if isinstance(item, dict):
                item_id = self.extract_workshop_id(item.get("id", ""))
            else:
                item_id = self.extract_workshop_id(item)

            if item_id:
                existing_ids.add(item_id)

        if mod_id not in existing_ids:
            selected.append(info)
            existing_ids.add(mod_id)

        # 自动加入该主 Mod 的子 Mod
        children = self.get_prerequisite_mods_for_main(mod_id)

        for child in children:
            if not isinstance(child, dict):
                continue

            child_id = self.extract_workshop_id(child.get("id", ""))

            if not child_id or child_id in existing_ids:
                continue

            selected.append(child)
            existing_ids.add(child_id)

        self.refresh_workshop_after_change(save=True)

        try:
            self.workshop_log(f"[创意工坊] 已加入已选择：{info.get('name', mod_id)}")
        except Exception:
            pass

        return True

    def remove_workshop_mod_from_selected(self, mod_id):
        """
        从右侧已选择列表删除指定 Mod。
        """
        mod_id = self.extract_workshop_id(mod_id)

        if not mod_id:
            return False

        selected = self.config_data.setdefault("selected_mods", [])

        if not isinstance(selected, list):
            selected = []
            self.config_data["selected_mods"] = selected

        new_selected = []

        for item in selected:
            if isinstance(item, dict):
                item_id = self.extract_workshop_id(item.get("id", ""))
            else:
                item_id = self.extract_workshop_id(item)

            if item_id != mod_id:
                new_selected.append(item)

        self.config_data["selected_mods"] = new_selected

        self.refresh_workshop_after_change(save=True)

        try:
            self.workshop_log(f"[创意工坊] 已从已选择列表删除：{mod_id}")
        except Exception:
            pass

        return True

    # ------------------------------------------------------------
    # 地图设置选项卡区域
    # ------------------------------------------------------------
    
    def build_map_tab(self):
        """
        构建地图设置页。
        """
        outer = tk.Frame(self.tab_map)
        outer.pack(fill="both", expand=True, padx=6, pady=6)
        self.widget_groups["frames"].append(outer)
    
        info_frame = tk.Frame(outer)
        info_frame.pack(fill="x", pady=(2, 4))
        self.widget_groups["frames"].append(info_frame)
    
        info = (
            "地图设置说明：本页仅应保留真实可映射到服务器配置的选项。"
            "写入时，只会处理当前已确认可用的项目。"
            "Config_NormalDifficulty.txt 只替换原本已存在的真实配置项，不会追加伪参数。"
            "Commands.dat 仅对已确认真实有效的命令进行替换或追加，例如 Perspective。"
            "未修改的值不会写入，避免文件臃肿、覆盖手动配置或写入无效项。"
        )
    
        lbl = tk.Label(info_frame, text=info, anchor="w", justify="left")
        lbl.pack(side="left", fill="x", expand=True)
        self.widget_groups["labels"].append(lbl)
    
        button_frame = tk.Frame(outer)
        button_frame.pack(fill="x", pady=(0, 6))
        self.widget_groups["frames"].append(button_frame)
    
        self.make_button(button_frame, "保存地图设置到启动器", self.save_map_settings_to_config).pack(side="left", padx=3)
        self.make_button(button_frame, "写入服务器文件", self.write_map_settings_to_server_files).pack(side="left", padx=3)
        self.make_button(button_frame, "读取服务器配置", self.load_map_settings_from_server).pack(side="left", padx=3)
        self.make_button(button_frame, "恢复默认地图设置", self.reset_map_settings).pack(side="left", padx=3)
    
        search_frame = tk.Frame(outer)
        search_frame.pack(fill="x", pady=(2, 6))
        self.widget_groups["frames"].append(search_frame)
    
        tk.Label(search_frame, text="搜索设置", width=10, anchor="w").pack(side="left")
    
        self.map_setting_search_var = tk.StringVar()
        self.map_setting_search_entry = self.make_entry(search_frame, self.map_setting_search_var)
        self.map_setting_search_entry.pack(side="left", fill="x", expand=True, padx=4)
    
        self.make_button(search_frame, "清空搜索", lambda: self.map_setting_search_var.set("")).pack(side="left", padx=3)
    
        tip = tk.Label(
            search_frame,
            text="提示：仅当前已确认可写入服务器的选项才会真正生效，其它无效项后续应从界面移除。",
            anchor="w"
        )
        tip.pack(side="left", padx=6)
        self.widget_groups["labels"].append(tip)
    
        self.map_settings_notebook = ttk.Notebook(outer)
        self.map_settings_notebook.pack(fill="both", expand=True)
    
        self.map_setting_vars = {}
    
        settings = self.config_data.get("map_settings", default_map_settings())
        settings = self.migrate_legacy_map_settings(settings)
        self.config_data["map_settings"] = settings

        # 关键：绑定搜索事件
        self.map_setting_search_var.trace_add("write", self.on_map_setting_search_changed)
    
        self.rebuild_map_setting_pages()
    
    def build_map_section_widgets(self, parent, section_name, section_data, prefix="", search_text=""):
        """
        递归构建地图设置控件。

        支持搜索：
            搜索时只显示匹配的配置项或包含匹配项的分组。
        """
        if not isinstance(section_data, dict):
            return

        for key, value in section_data.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if search_text:
                label = self.get_map_setting_chinese_name(section_name, full_key)
                haystack = f"{section_name} {full_key} {label} {value}".lower()
                child_match = False
                if isinstance(value, dict):
                    child_match = self.map_setting_matches_search(section_name, value, full_key, search_text)
                self_match = search_text in haystack
                if not self_match and not child_match:
                    continue   # 跳过该项

            if isinstance(value, dict):
                title = self.get_map_setting_chinese_name(section_name, full_key)

                lf = self.make_label_frame(parent, title)
                lf.pack(fill="x", padx=8, pady=6)

                self.build_map_section_widgets(
                    lf,
                    section_name,
                    value,
                    full_key,
                    search_text=search_text
                )
                continue

            row = tk.Frame(parent)
            row.pack(fill="x", padx=8, pady=3)
            self.widget_groups["frames"].append(row)

            label_text = self.get_map_setting_chinese_name(section_name, full_key)

            tk.Label(row, text=label_text, width=52, anchor="w").pack(side="left")

            var_key = f"{section_name}.{full_key}"

            if full_key.endswith("Perspective") or key == "Perspective":
                # 显示文本与存储值的映射
                display_map = {
                    "First": "仅第一人称 (First)",
                    "Third": "仅第三人称 (Third)",
                    "Both": "两者均可 (Both)"
                }
                # 获取当前存储值（默认为 "Both"）
                current_value = str(value) if value in ["First", "Third", "Both"] else "Both"
                current_display = display_map[current_value]
                var = tk.StringVar(value=current_display)
                combo = ttk.Combobox(row, textvariable=var, values=list(display_map.values()), width=22, state="readonly")
                combo.pack(side="left", padx=3)
                # 存储类型、变量、显示映射（用于反向转换）
                self.map_setting_vars[var_key] = ("perspective", var, display_map)
                continue

            if isinstance(value, bool):
                var = tk.BooleanVar(value=value)
                chk = tk.Checkbutton(row, variable=var, text="启用 / True")
                chk.pack(side="left", padx=3)
                self.map_setting_vars[var_key] = ("bool", var)

            elif isinstance(value, int) and not isinstance(value, bool):
                var = tk.StringVar(value=str(value))
                ent = self.make_entry(row, var, width=18)
                ent.pack(side="left", padx=3)
                self.map_setting_vars[var_key] = ("int", var)

            elif isinstance(value, float):
                var = tk.StringVar(value=str(value))
                ent = self.make_entry(row, var, width=18)
                ent.pack(side="left", padx=3)
                self.map_setting_vars[var_key] = ("float", var)

            elif isinstance(value, list):
                var = tk.StringVar(value=json.dumps(value, ensure_ascii=False))
                ent = self.make_entry(row, var)
                ent.pack(side="left", fill="x", expand=True, padx=3)
                self.map_setting_vars[var_key] = ("list", var)

            else:
                var = tk.StringVar(value=str(value))
                ent = self.make_entry(row, var)
                ent.pack(side="left", fill="x", expand=True, padx=3)
                self.map_setting_vars[var_key] = ("str", var)

    def collect_map_settings_from_ui(self):
        """
        从地图设置页收集 Config.json 配置。

        最终修复：
            搜索状态下不会只保存搜索结果。
            而是把当前可见项目更新到完整配置，然后返回完整地图设置。
        """
        try:
            if not hasattr(self, "map_setting_vars"):
                settings = self.config_data.get("map_settings", default_map_settings())
                settings = self.ensure_critical_map_settings(settings)
                self.config_data["map_settings"] = settings
                return settings

            self.update_visible_map_settings_to_config()

            settings = self.config_data.get("map_settings", default_map_settings())
            settings = self.ensure_critical_map_settings(settings)
            self.config_data["map_settings"] = settings

            return settings

        except Exception:
            write_backend_log(traceback.format_exc())
            settings = self.config_data.get("map_settings", default_map_settings())
            return self.ensure_critical_map_settings(settings)

    def save_map_settings_to_config(self):
        """
        保存地图设置到启动器内部配置。

        说明：
            1. 这里只保存到启动器自己的配置文件。
            2. 不会直接写入服务器。
            3. 真正写入服务器请点击“写入服务器 Config_NormalDifficulty.txt”。
        """
        try:
            self.config_data["map_settings"] = self.collect_map_settings_from_ui()
            self.save_config(silent=True)
            self.log_launcher("地图设置已保存到启动器内部配置。")
            messagebox.showinfo("保存成功", "地图设置已保存到启动器内部配置。")
        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("保存失败", str(e))

    def write_map_settings_to_server_button(self):
        """
        按钮：写入地图设置到服务器 Config_NormalDifficulty.txt

        当前逻辑：
            1. 不再写入 Config.json。
            2. 改为写入服务器源配置文件 Config_NormalDifficulty.txt。
            3. 不修改 Config_NormalDifficulty.txt~。
            4. 只更新具体键值，不破坏原文件中的注释和未知内容。
        """
        try:
            self.collect_config_from_ui()

            exe = self.exe_path_var.get().strip()
            folder = normalize_server_folder_name(self.server_folder_var.get())

            if not exe:
                messagebox.showwarning("未定位 EXE", "请先定位 Unturned.exe。")
                return

            config_path = self.get_normal_difficulty_config_path(exe, folder)
            config_path.parent.mkdir(parents=True, exist_ok=True)

            self.write_server_config_txt_normaldifficulty(config_path)
            self.save_config(silent=True)

            messagebox.showinfo("写入完成", "地图设置已写入服务器 Config_NormalDifficulty.txt。")

        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("写入失败", str(e))

    def reset_map_settings(self):
        """
        恢复默认地图设置，并立即保存到启动器配置文件。
        """
        if not messagebox.askyesno(
            "确认恢复默认",
            "确定要恢复默认地图设置吗？\n"
            "当前地图设置页内容会被启动器内置默认值覆盖，并保存到配置文件中。\n"
            "此操作不会修改服务器运行生成的 Config_NormalDifficulty.txt。"
        ):
            return

        # 获取干净的默认设置（基于真实配置）
        settings = default_map_settings()
        # 确保结构正确并移除任何残留的无效项（如 Allow_PVP、Common 等）
        settings = self.ensure_critical_map_settings(settings)

        # 更新内存配置
        self.config_data["map_settings"] = settings
        # 立即保存到磁盘，覆盖旧配置文件
        self.save_config(silent=True)

        # 重建界面
        for child in self.tab_map.winfo_children():
            child.destroy()
        self.build_map_tab()
        self.apply_theme()

        self.log_launcher("地图设置已恢复为启动器内置默认值，并已保存配置文件。")

    def rebuild_map_setting_pages(self):
        """
        根据搜索内容重建地图设置分页。
        修复搜索失效问题：确保搜索过滤逻辑正确执行。
        """
        if not hasattr(self, "map_settings_notebook"):
            return
    
        # 清空所有现有标签页
        for tab_id in self.map_settings_notebook.tabs():
            self.map_settings_notebook.forget(tab_id)
    
        # 重置控件变量字典
        self.map_setting_vars = {}
    
        # 获取当前设置（确保已是最新）
        settings = self.config_data.get("map_settings", default_map_settings())
        settings = self.ensure_critical_map_settings(settings)
        self.config_data["map_settings"] = settings
    
        # 获取搜索文本（小写）
        search_text = ""
        if hasattr(self, "map_setting_search_var"):
            search_text = self.map_setting_search_var.get().strip().lower()
    
        # 获取可见的顶层分类（已去除 Common/Mode/Time 等）
        visible_sections = self.get_visible_map_root_sections()
    
        # 遍历每个分类
        for section_name in visible_sections:
            if section_name not in settings:
                continue
    
            section_data = settings.get(section_name, {})
            if not isinstance(section_data, dict):
                continue
    
            # 如果当前分类没有任何配置项，跳过
            if not section_data:
                continue
    
            # 搜索过滤：检查该分类下是否有任何匹配的项
            if search_text:
                if not self.map_setting_matches_search(section_name, section_data, "", search_text):
                    continue
    
            # 创建标签页（中文名称）
            tab = tk.Frame(self.map_settings_notebook)
            self.map_settings_notebook.add(tab, text=self.get_section_chinese_name(section_name))
            self.widget_groups["frames"].append(tab)
    
            # 滚动区域
            canvas = tk.Canvas(tab, highlightthickness=0)
            scrollbar = tk.Scrollbar(tab, orient="vertical", command=canvas.yview)
            inner = tk.Frame(canvas)
    
            self.widget_groups["frames"].append(inner)
    
            inner.bind(
                "<Configure>",
                lambda e, c=canvas: c.configure(scrollregion=c.bbox("all"))
            )
    
            canvas_window = canvas.create_window((0, 0), window=inner, anchor="nw")
    
            def _resize_inner(event, c=canvas, win=canvas_window):
                try:
                    c.itemconfig(win, width=event.width)
                except Exception:
                    pass
    
            canvas.bind("<Configure>", _resize_inner)
            canvas.configure(yscrollcommand=scrollbar.set)
    
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
    
            self.bind_mousewheel_to_widget(canvas, canvas)
    
            # 构建该分类下的控件（传递搜索文本）
            self.build_map_section_widgets(
                inner,
                section_name,
                section_data,
                prefix="",
                search_text=search_text
            )
    
        # 如果没有任何标签页（搜索结果为空），显示提示页
        if not self.map_settings_notebook.tabs():
            tab = tk.Frame(self.map_settings_notebook)
            self.map_settings_notebook.add(tab, text="无结果")
            self.widget_groups["frames"].append(tab)
    
            lbl = tk.Label(
                tab,
                text="没有找到匹配的地图设置。\n请尝试搜索：PVP、玩家、僵尸、物品、载具、Allow_PVP 等。",
                justify="left",
                anchor="w"
            )
            lbl.pack(fill="x", padx=20, pady=20)
            self.widget_groups["labels"].append(lbl)

    def on_map_setting_search_changed(self, *args):
        """
        搜索框内容改变时触发。
        注意：必须先保存当前界面可见项的修改，再重建页面。
        """
        try:
            # 保存当前界面中所有可见控件的值到 config_data
            self.update_visible_map_settings_to_config()
            # 重建页面（会根据新的搜索词过滤）
            self.rebuild_map_setting_pages()
            self.apply_theme()
        except Exception as e:
            write_backend_log(traceback.format_exc())
            print(f"搜索错误: {e}")  # 调试输出

    def map_setting_matches_search(self, section_name, section_data, prefix, search_text):
        """
        判断某个地图设置节点是否匹配搜索。
        """
        if not search_text:
            return True

        if not isinstance(section_data, dict):
            return False

        for key, value in section_data.items():
            full_key = f"{prefix}.{key}" if prefix else key
            label = self.get_map_setting_chinese_name(section_name, full_key)

            haystack = f"{section_name} {full_key} {label} {value}".lower()

            if search_text in haystack:
                return True

            if isinstance(value, dict):
                if self.map_setting_matches_search(section_name, value, full_key, search_text):
                    return True

        return False

    def update_visible_map_settings_to_config(self):
        """
        只把当前界面上可见的地图设置项更新回完整 config_data。
        支持两种存储格式：
            - (type, var)
            - (type, var, extra)  例如 perspective 的映射字典
        """
        if not hasattr(self, "map_setting_vars"):
            return
    
        settings = self.config_data.get("map_settings", default_map_settings())
        settings = self.ensure_critical_map_settings(settings)
    
        for compound_key, pair in self.map_setting_vars.items():
            # 兼容长度2或3的元组
            if len(pair) == 2:
                value_type, var = pair
                extra = None
            else:
                value_type, var, extra = pair
    
            parts = compound_key.split(".")
    
            try:
                if value_type == "bool":
                    value = bool(var.get())
                elif value_type == "int":
                    value = safe_int(var.get(), 0)
                elif value_type == "float":
                    try:
                        value = float(str(var.get()).strip())
                    except Exception:
                        value = 0.0
                elif value_type == "list":
                    text = str(var.get()).strip()
                    try:
                        value = json.loads(text) if text else []
                        if not isinstance(value, list):
                            value = []
                    except Exception:
                        value = []
                elif value_type == "perspective":
                    display_text = str(var.get()).strip()
                    # 如果有映射字典，则反向查找
                    if extra is not None and isinstance(extra, dict):
                        value = None
                        for key, disp in extra.items():
                            if disp == display_text:
                                value = key
                                break
                        if not value:
                            value = "Both"
                    else:
                        # 兼容旧版：从显示文本提取括号中的英文
                        import re
                        match = re.search(r'\(([^)]+)\)', display_text)
                        value = match.group(1) if match else "Both"
                    # 确保值合法
                    if value not in ["First", "Third", "Both"]:
                        value = "Both"
                else:  # str
                    value = str(var.get())
    
                cur = settings
                for p in parts[:-1]:
                    cur = cur.setdefault(p, {})
                cur[parts[-1]] = value
    
            except Exception:
                write_backend_log(traceback.format_exc())
    
        self.config_data["map_settings"] = settings
    
    def get_normal_difficulty_config_path(self, exe_path, server_folder):
        """
        获取服务器普通难度配置文件路径：
            Config_NormalDifficulty.txt

        重要说明：
            1. 启动器应该修改的是 .txt 源配置文件。
            2. 不应直接修改 .txt~ 文件。
            3. server_folder 会做标准化处理。
        """
        exe_path = Path(exe_path)
        server_folder = normalize_server_folder_name(server_folder)

        return exe_path.parent / "Servers" / server_folder / "Config_NormalDifficulty.txt"

    def flatten_map_settings_for_txt_config(self, settings, prefix=""):
        """
        将地图设置的嵌套 dict 扁平化为：
            {
                "Allow_PVP": True,
                "Enable_Cheats": False,
                "Max_Ping_Milliseconds": 1000,
                ...
            }

        说明：
            1. 新式 Config_NormalDifficulty.txt~ 写入时，实际生效的是具体键名。
            2. 这里不使用 Gameplay.Common.Server 这样的完整路径作为写入键，
               而是取最终叶子节点键名，例如：
                   Gameplay.Allow_PVP -> Allow_PVP
                   Server.Max_Ping_Milliseconds -> Max_Ping_Milliseconds
            3. 如果未来不同分类里出现同名叶子键，后写入的会覆盖先写入的。
               就目前你给出的设置项来看，这些关键项基本可用。
        """
        flat = {}

        if not isinstance(settings, dict):
            return flat

        for key, value in settings.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                flat.update(self.flatten_map_settings_for_txt_config(value, full_key))
            else:
                flat[key] = value

        return flat

    def format_txt_config_value(self, value):
        """
        将 Python 值格式化为 Config_NormalDifficulty.txt~ 可写入的文本值。

        规则：
            bool  -> true / false
            int   -> 123
            float -> 1.0 / 0.5 / 360.0
            str   -> 原样字符串（不额外加引号）
            list  -> JSON 字符串形式（仅保底支持，当前 UI 主要还是单值项）
        """
        if isinstance(value, bool):
            return "true" if value else "false"

        if isinstance(value, int) and not isinstance(value, bool):
            return str(value)

        if isinstance(value, float):
            if value.is_integer():
                return f"{value:.1f}"
            return str(value)

        if isinstance(value, list):
            try:
                return json.dumps(value, ensure_ascii=False)
            except Exception:
                return "[]"

        return str(value)

    def update_txt_config_lines_with_values(self, original_text, value_map):
        """
        只替换 Config_NormalDifficulty.txt 中原本已存在的配置项。
        不追加新项。
        """
        if original_text is None:
            original_text = ""

        lines = original_text.splitlines()
        updated_lines = []

        for line in lines:
            stripped = line.strip()

            if not stripped or stripped.startswith("//") or stripped in ("{", "}"):
                updated_lines.append(line)
                continue

            parts = stripped.split(None, 1)
            key = parts[0].strip()

            if key in value_map:
                indent = line[:len(line) - len(line.lstrip())]
                updated_lines.append(f"{indent}{key} {value_map[key]}")
            else:
                updated_lines.append(line)

        return "\n".join(updated_lines).rstrip() + "\n"

    def write_server_config_txt_normaldifficulty(self, config_path=None):
        """
        将地图设置按真实支持项写入服务器配置文件（自适应 Config_NormalDifficulty.txt 或 Config.txt）。
        返回值：True 表示实际执行了写入（配置有变化且写入成功），False 表示未写入（文件缺失或无变化）。
        """
        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())
    
        if not exe:
            raise ValueError("未定位 Unturned.exe，无法写入服务器地图设置。")
    
        # 自动检测配置文件路径
        config_path = self.get_server_config_path(exe, folder)
        commands_path = get_commands_dat_path(exe, folder)
    
        # 如果配置文件不存在，提示用户并返回 False
        if not config_path.exists():
            msg = (f"未找到服务器配置文件\n"
                f"请先手动启动服务器一次，等待配置文件生成后再进行地图设置写入。")
            self.log_launcher(msg)
            messagebox.showwarning("配置文件缺失", msg)
            return False
    
        # 收集当前 UI 中的地图设置
        map_settings = self.collect_map_settings_from_ui()
        self.config_data["map_settings"] = map_settings
    
        # 获取支持写入的字段映射
        supported = self.get_supported_server_map_fields()
    
        # 读取现有配置文件内容
        config_original_text = read_text_file(config_path) if config_path.exists() else ""
        commands_original_text = read_text_file(commands_path) if commands_path.exists() else ""
    
        # 读取现有配置值（支持无值键）
        existing_config_values = self.read_normal_difficulty_config_values(config_path)
        existing_commands_values = self.read_commands_dat_values(commands_path) if commands_path.exists() else {}
    
        config_updates = {}
        commands_updates = {}
    
        # 遍历支持项，比较 UI 值与现有值
        for compound_key, meta in supported.items():
            ui_value = self.get_nested_map_setting_value(map_settings, compound_key, None)
            if ui_value is None:
                continue
    
            target = meta["target"]
            real_key = meta["key"]
            value_type = meta["type"]
    
            new_write = self.format_server_setting_value(ui_value, value_type)
    
            if target == "normal_config":
                if real_key not in existing_config_values:
                    continue
                old_raw = existing_config_values.get(real_key)
                old_compare = self.normalize_server_setting_value_for_compare(old_raw, value_type)
                new_compare = self.normalize_server_setting_value_for_compare(ui_value, value_type)
                if new_compare != old_compare:
                    config_updates[real_key] = new_write
    
            elif target == "commands":
                old_raw = existing_commands_values.get(real_key)
                old_compare = self.normalize_server_setting_value_for_compare(old_raw, value_type)
                new_compare = self.normalize_server_setting_value_for_compare(ui_value, value_type)
                if old_raw is None or new_compare != old_compare:
                    commands_updates[real_key] = new_write
    
        wrote_any = False
    
        # 写入 Config 文件
        if config_updates:
            new_config_text = self.update_txt_config_lines_with_values(config_original_text, config_updates)
            if new_config_text != config_original_text:
                config_path.parent.mkdir(parents=True, exist_ok=True)
                write_text_file(config_path, new_config_text)
                self.log_launcher(f"已更新 {config_path.name}：{config_path}")
                wrote_any = True
    
        # 写入 Commands.dat
        if commands_updates:
            new_commands_text = self.update_commands_dat_map_commands(commands_original_text, commands_updates)
            if new_commands_text != commands_original_text:
                commands_path.parent.mkdir(parents=True, exist_ok=True)
                write_text_file(commands_path, new_commands_text)
                self.log_launcher(f"已更新 Commands.dat 中的地图相关命令：{commands_path}")
                wrote_any = True
    
        if not wrote_any:
            self.log_launcher("未检测到需要写入的地图设置变化。")
    
        return wrote_any

    def preview_normal_difficulty_config_text(self):
        """
        预览当前 UI 计算后的新式 Config_NormalDifficulty.txt~ 内容。

        说明：
            1. 如果服务器目录下已有文件，则基于现有文件生成预览结果。
            2. 如果没有文件，则基于空文本生成启动器将要写入的内容。
            3. 这个函数主要方便你后续如果想做“预览配置”按钮时复用。
        """
        map_settings = self.collect_map_settings_from_ui()
        map_settings = self.ensure_critical_map_settings(map_settings)
        flat_settings = self.flatten_map_settings_for_txt_config(map_settings)

        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())

        original_text = ""
        if exe:
            config_path = self.get_normal_difficulty_config_path(exe, folder)
            if config_path.exists():
                try:
                    original_text = config_path.read_text(encoding="utf-8")
                except Exception:
                    try:
                        original_text = config_path.read_text(encoding="utf-8-sig")
                    except Exception:
                        original_text = ""

        return self.update_txt_config_lines_with_values(original_text, flat_settings)

    def parse_txt_config_scalar_value(self, text):
        """
        将 Config_NormalDifficulty.txt~ 中读取到的单个值解析成 Python 类型。

        规则：
            true / false -> bool
            整数 -> int
            小数 -> float
            其它 -> str

        说明：
            1. 当前优先服务于地图设置页中的普通单值项。
            2. 不在这里处理复杂块结构。
        """
        text = str(text).strip()

        if not text:
            return ""

        low = text.lower()
        if low == "true":
            return True
        if low == "false":
            return False

        try:
            if "." not in text and "e" not in low:
                return int(text)
        except Exception:
            pass

        try:
            return float(text)
        except Exception:
            pass

        return text

    def read_normal_difficulty_config_values(self, config_path):
        """
        从 Config_NormalDifficulty.txt 或 Config.txt 读取所有键值对。
        对于只有键名没有值的行，值记为 None。
        """
        config_path = Path(config_path)
        if not config_path.exists():
            return {}

        try:
            text = read_text_file(config_path)
        except Exception:
            return {}

        result = {}
        lines = text.splitlines()
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("//") or stripped in ("{", "}"):
                continue
            parts = stripped.split(None, 1)
            key = parts[0]
            if len(parts) == 2:
                value = parts[1].strip()
                result[key] = value
            else:
                result[key] = None   # 无值键
        return result
    
    def apply_flat_txt_values_to_map_settings(self, settings, flat_values):
        """
        将从 Config_NormalDifficulty.txt~ 读取到的扁平键值，回填到嵌套 map_settings 中。

        参数：
            settings:
                类似：
                    {
                        "Gameplay": {"Allow_PVP": True, ...},
                        "Server": {"Max_Ping_Milliseconds": 750, ...}
                    }

            flat_values:
                类似：
                    {
                        "Allow_PVP": False,
                        "Max_Ping_Milliseconds": 1000
                    }

        返回：
            更新后的 settings

        说明：
            1. 只更新 settings 中已经存在的叶子键。
            2. 不会因为 txt 中有未知键就强行创建陌生结构。
            3. 这样可以保证 UI 结构稳定，只填充已有项。
        """
        if not isinstance(settings, dict):
            settings = {}

        if not isinstance(flat_values, dict):
            return settings

        def _walk(node):
            if not isinstance(node, dict):
                return

            for key, value in node.items():
                if isinstance(value, dict):
                    _walk(value)
                else:
                    if key in flat_values:
                        node[key] = flat_values[key]

        _walk(settings)
        return settings

    def load_map_settings_from_server_txt(self, silent=False):
        """
        从服务器读取当前已支持的地图设置，并刷新 UI。
        自动检测 Config_NormalDifficulty.txt 或 Config.txt。
        """
        try:
            exe = self.exe_path_var.get().strip()
            folder = normalize_server_folder_name(self.server_folder_var.get())
    
            if not exe:
                if not silent:
                    messagebox.showwarning("未定位 EXE", "请先定位 Unturned.exe。")
                return False
    
            # 使用动态路径检测
            config_path = self.get_server_config_path(exe, folder)
            commands_path = get_commands_dat_path(exe, folder)
    
            if not config_path.exists():
                if not silent:
                    messagebox.showwarning("配置文件缺失", f"未找到服务器配置文件：{config_path.name}\n请先启动服务器生成配置文件。")
                return False
    
            # 获取当前设置结构
            settings = self.config_data.get("map_settings", default_map_settings())
    
            # 读取配置文件中的键值对（包括无值键）
            config_values = self.read_normal_difficulty_config_values(config_path)
            commands_values = self.read_commands_dat_values(commands_path) if commands_path.exists() else {}
    
            supported = self.get_supported_server_map_fields()
    
            # 遍历支持项，从读取的值中更新 settings
            for compound_key, meta in supported.items():
                target = meta["target"]
                real_key = meta["key"]
                value_type = meta["type"]
    
                raw_value = None
                if target == "normal_config" and real_key in config_values:
                    raw_value = config_values[real_key]
                elif target == "commands" and real_key in commands_values:
                    raw_value = commands_values[real_key]
                else:
                    continue
    
                # 根据类型解析
                if value_type == "bool":
                    if raw_value is None:
                        # 无值键视为 True？通常无值键表示默认值，但这里我们保留原值？策略：无值键不覆盖
                        continue
                    parsed_value = str(raw_value).strip().lower() == "true"
                elif value_type == "int":
                    if raw_value is None:
                        continue
                    try:
                        parsed_value = int(raw_value)
                    except:
                        continue
                elif value_type == "float":
                    if raw_value is None:
                        continue
                    try:
                        parsed_value = float(raw_value)
                    except:
                        continue
                elif value_type == "perspective":
                    if raw_value is None:
                        continue
                    text = str(raw_value).strip().lower()
                    if text == "both":
                        parsed_value = "Both"
                    elif text == "third":
                        parsed_value = "Third"
                    else:
                        parsed_value = "First"
                else:
                    if raw_value is None:
                        continue
                    parsed_value = raw_value
    
                # 将解析后的值写入 settings 的对应路径
                parts = compound_key.split(".")
                cur = settings
                for p in parts[:-1]:
                    cur = cur.setdefault(p, {})
                cur[parts[-1]] = parsed_value
    
            # 更新配置并保存
            self.config_data["map_settings"] = settings
            self.save_config(silent=True)
    
            # 刷新 UI
            for child in self.tab_map.winfo_children():
                child.destroy()
            self.build_map_tab()
            self.apply_theme()
    
            self.log_launcher("已从服务器读取当前已支持的地图设置。")
            if not silent:
                messagebox.showinfo("读取完成", "已从服务器读取当前已支持的地图设置。")
            return True
    
        except Exception as e:
            write_backend_log(traceback.format_exc())
            if not silent:
                messagebox.showerror("读取失败", str(e))
            return False
    
    def load_map_settings_from_server(self):
        """
        从服务器读取当前已支持的配置，并刷新 UI。
        """
        self.load_map_settings_from_server_txt(silent=False)

    def try_load_map_settings_from_server_txt_silent(self):
        """
        静默尝试从服务器 Config_NormalDifficulty.txt 读取地图设置。

        适合在以下场景调用：
            1. 加载预设后
            2. 切换服务器文件夹后
            3. 用户重新定位 Unturned.exe 后

        特点：
            1. 如果文件不存在，不弹报错。
            2. 如果读取失败，也只记日志。
            3. 成功时会刷新 UI。
            4. 不读取 .txt~ 文件。
        """
        try:
            exe = self.exe_path_var.get().strip()
            folder = normalize_server_folder_name(self.server_folder_var.get())

            if not exe:
                return False

            config_path = self.get_normal_difficulty_config_path(exe, folder)
            if not config_path.exists():
                return False

            return self.load_map_settings_from_server_txt(silent=True)

        except Exception:
            write_backend_log(traceback.format_exc())
            return False

    def get_supported_server_map_fields(self):
        """
    动态生成支持写入服务器的配置映射（基于 default_map_settings 的结构）。
    所有叶子节点默认写入 Config_NormalDifficulty.txt，
    Perspective 等特殊项单独处理。
    """
        special = {
            "Gameplay.Perspective": {  # 此项写入 Commands.dat
                "target": "commands",
                "key": "Perspective",
                "type": "perspective",
                "mode": "append_or_replace",
            }
        }

        def walk(settings, prefix=""):
            mapping = {}
            for key, value in settings.items():
                full = f"{prefix}.{key}" if prefix else key
                if isinstance(value, dict):
                    mapping.update(walk(value, full))
                else:
                    # 默认写入 Config_NormalDifficulty.txt
                    target = "normal_config"
                    real_key = key
                    # 推断类型
                    if isinstance(value, bool):
                        typ = "bool"
                    elif isinstance(value, int):
                        typ = "int"
                    elif isinstance(value, float):
                        typ = "float"
                    else:
                        typ = "str"
                    mode = "replace_existing_only"  # 只替换已存在的项
                    # 如果有特殊规则，覆盖
                    if full in special:
                        mapping[full] = special[full]
                    else:
                        mapping[full] = {
                            "target": target,
                            "key": real_key,
                            "type": typ,
                            "mode": mode,
                        }
            return mapping

        settings = default_map_settings()  # 注意：如果 default_map_settings 是独立函数，直接调用；如果是类方法，用 self.default_map_settings()
        return walk(settings)
    
    def get_nested_map_setting_value(self, settings, compound_key, default=None):
        """
        从嵌套 map_settings 中按路径取值。
        例如：Players.Lose_Clothes_PVE
        """
        cur = settings
        for part in compound_key.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def format_server_setting_value(self, value, value_type):
        """
        按服务器配置文件要求格式化值。
        """
        if value_type == "bool":
            return "true" if bool(value) else "false"

        if value_type == "int":
            try:
                return str(int(value))
            except Exception:
                return "0"

        if value_type == "float":
            try:
                v = float(value)
                s = f"{v:.6f}".rstrip("0").rstrip(".")
                return s if s else "0"
            except Exception:
                return "0"

        if value_type == "perspective":
            text = str(value).strip().lower()
            if text == "both":
                return "Both"
            if text == "third":
                return "Third"
            return "First"

        return str(value).strip()

    def normalize_server_setting_value_for_compare(self, value, value_type):
        """
        将值标准化后用于比较，避免 '1' 和 1、'true' 和 True 这种误判。
        """
        if value_type == "bool":
            if isinstance(value, bool):
                return value
            return str(value).strip().lower() == "true"

        if value_type == "int":
            try:
                return int(value)
            except Exception:
                return 0

        if value_type == "float":
            try:
                return float(value)
            except Exception:
                return 0.0

        if value_type == "perspective":
            text = str(value).strip().lower()
            if text == "both":
                return "both"
            if text == "third":
                return "third"
            return "first"

        return str(value).strip()

    def read_commands_dat_values(self, commands_path):
        """
        读取 Commands.dat 中的简单命令。

        返回示例：
            {
                "Name": "MyServer",
                "Map": "PEI",
                "Perspective": "Both"
            }
        """
        if not commands_path or not Path(commands_path).exists():
            return {}

        try:
            text = read_text_file(commands_path)
        except Exception:
            return {}

        result = {}

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("//"):
                continue

            parts = line.split(None, 1)
            if len(parts) < 2:
                continue

            cmd = parts[0].strip()
            val = parts[1].strip()

            if cmd:
                result[cmd] = val

        return result

    def update_commands_dat_map_commands(self, original_text, command_map):
        """
        更新 Commands.dat 中与地图设置有关的命令。

        当前仅支持少量已确认命令，例如：
            Perspective First / Third / Both

        规则：
            1. 已存在同命令则替换。
            2. 不存在则追加到末尾新的一行。
            3. 不插入注释，不插入额外标记。
            4. 没变化则外层不会写文件。
        """
        if original_text is None:
            original_text = ""

        lines = original_text.splitlines()
        updated_lines = []
        found = set()

        for line in lines:
            stripped = line.strip()

            if not stripped:
                updated_lines.append(line)
                continue

            if stripped.startswith("//"):
                updated_lines.append(line)
                continue

            parts = stripped.split(None, 1)
            cmd = parts[0].strip()

            if cmd in command_map:
                updated_lines.append(f"{cmd} {command_map[cmd]}")
                found.add(cmd)
            else:
                updated_lines.append(line)

        for cmd, value in command_map.items():
            if cmd not in found:
                if updated_lines and updated_lines[-1].strip() != "":
                    updated_lines.append("")
                updated_lines.append(f"{cmd} {value}")

        return "\n".join(updated_lines).rstrip() + "\n"

    def migrate_legacy_map_settings(self, settings):

        """
        迁移旧版地图设置结构到新版。
        主要处理：
            - Common.Enable_Third_Person -> Common.Perspective
        """
        if not isinstance(settings, dict):
            return settings

        common = settings.get("Common")
        if isinstance(common, dict):
            if "Perspective" not in common and "Enable_Third_Person" in common:
                old_val = common.get("Enable_Third_Person")
                common["Perspective"] = "Both" if bool(old_val) else "First"

            if "Enable_Third_Person" in common:
                common.pop("Enable_Third_Person", None)

        return settings

    def write_map_settings_to_server_files(self):
        """
        将当前地图设置写入服务器配置文件（按钮入口）。
        """
        try:
            # 先确保界面上的设置已同步到 config_data
            self.collect_config_from_ui()
            # 执行写入，获取是否实际写入
            success = self.write_server_config_txt_normaldifficulty()
            if success:
                messagebox.showinfo("写入完成", "地图设置已成功写入服务器文件。")
            # 注意：文件缺失或无需更改时不会弹任何成功框
        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("写入失败", str(e))

    def get_server_config_path(self, exe_path, server_folder):
        """
        自动检测服务器配置文件路径。
        优先使用 Config_NormalDifficulty.txt，其次 Config.txt。
        如果都不存在，返回 Config_NormalDifficulty.txt 的路径（供创建或提示）。
        """
        server_path = get_server_folder_path(exe_path, server_folder)
        config_normal = server_path / "Config_NormalDifficulty.txt"
        config_old = server_path / "Config.txt"

        if config_normal.exists():
            return config_normal
        elif config_old.exists():
            return config_old
        else:
            # 都不存在时，默认返回 Config_NormalDifficulty.txt（新版本标准）
            return config_normal
    
    # ------------------------------------------------------------
    # 综合预设选项卡区域
    # ------------------------------------------------------------

    def build_presets_tab(self):
        """
        构建综合预设页。
        综合预设用于保存当前启动器的所有设置：
            1. 服务器设置
            2. 创意工坊已选 Mod
            3. 地图设置
            4. 配色
            5. 其他启动参数
        """
        main = tk.PanedWindow(self.tab_presets, orient="horizontal", sashwidth=4)
        main.pack(fill="both", expand=True, padx=6, pady=6)

        left = tk.Frame(main)
        right = tk.Frame(main)

        self.widget_groups["frames"].append(left)
        self.widget_groups["frames"].append(right)

        main.add(left, width=420)
        main.add(right)

        lf = self.make_label_frame(left, "综合预设列表")
        lf.pack(fill="both", expand=True, padx=4, pady=4)

        self.preset_listbox = tk.Listbox(lf)
        self.preset_listbox.pack(fill="both", expand=True, padx=6, pady=6)
        self.preset_listbox.bind("<<ListboxSelect>>", self.on_preset_select)

        btns = tk.Frame(lf)
        btns.pack(fill="x", padx=6, pady=4)
        self.widget_groups["frames"].append(btns)

        self.make_button(btns, "刷新", self.refresh_preset_list).pack(side="left", padx=3)
        self.make_button(btns, "保存为新预设", self.save_as_new_preset).pack(side="left", padx=3)
        self.make_button(btns, "覆盖选中预设", self.overwrite_selected_preset).pack(side="left", padx=3)
        self.make_button(btns, "加载选中预设", self.load_selected_preset).pack(side="left", padx=3)
        self.make_button(btns, "删除选中预设", self.delete_selected_preset).pack(side="left", padx=3)

        explain_lf = self.make_label_frame(right, "预设说明")
        explain_lf.pack(fill="x", padx=4, pady=4)

        text = (
            "综合预设用于在多个服务器或多个方案之间快速切换。\n\n"
            "它会保存当前启动器的大部分设置，包括：\n"
            "1. 定位的 Unturned.exe\n"
            "2. 服务器显示名称与服务器文件夹名称\n"
            "3. 公网/非公网/局域网启动方式\n"
            "4. 地图选择与地图自定义名称\n"
            "5. 端口、最大人数、自动保存间隔\n"
            "6. 创意工坊已选择 Mod 列表\n"
            "7. 地图设置（启动器内部 map_settings，可写入 Config_NormalDifficulty.txt）\n"
            "8. 启动器配色\n\n"
            "说明：\n"
            "启动器修改的是服务器源配置文件 Config_NormalDifficulty.txt，\n"
            "不会直接修改服务器运行生成的 Config_NormalDifficulty.txt~。\n\n"
            "建议：\n"
            "如果你要开多个不同服务器，例如 PVP、PVE、测试服，\n"
            "可以分别保存为不同预设。"
        )

        lbl = tk.Label(explain_lf, text=text, justify="left", anchor="w")
        lbl.pack(fill="x", padx=8, pady=8)
        self.widget_groups["labels"].append(lbl)

        preview_lf = self.make_label_frame(right, "选中预设预览")
        preview_lf.pack(fill="both", expand=True, padx=4, pady=4)

        self.preset_preview_text = self.make_text(preview_lf, height=18, wrap="none")
        self.preset_preview_text.pack(fill="both", expand=True, padx=6, pady=6)
        self.preset_preview_text.configure(state="disabled")

    def preset_name_to_file(self, name):
        """
        将预设名称转换为文件路径。
        """
        safe = normalize_server_folder_name(name)
        safe = safe.replace(" ", "_")
        return PRESET_DIR / f"{safe}.json"

    def refresh_preset_list(self):
        """
        刷新预设列表。
        """
        if not hasattr(self, "preset_listbox"):
            return

        self.preset_listbox.delete(0, "end")

        PRESET_DIR.mkdir(exist_ok=True)

        files = sorted(PRESET_DIR.glob("*.json"))

        for p in files:
            self.preset_listbox.insert("end", p.stem)

        self.log_launcher(f"综合预设列表已刷新，共 {len(files)} 个。")

    def get_selected_preset_name(self):
        """
        获取选中的预设名称。
        """
        if not hasattr(self, "preset_listbox"):
            return ""

        sel = self.preset_listbox.curselection()

        if not sel:
            return ""

        return self.preset_listbox.get(sel[0])

    def save_as_new_preset(self):
        """
        保存为新预设。
        """
        name = simpledialog.askstring(
            "保存为新预设",
            "请输入预设名称：\n例如：PVP服务器、PVE服务器、测试服"
        )

        if not name:
            return

        path = self.preset_name_to_file(name)

        if path.exists():
            if not messagebox.askyesno("预设已存在", "该预设已存在，是否覆盖？"):
                return

        self.save_preset_to_path(path, name)

    def overwrite_selected_preset(self):
        """
        覆盖选中预设。
        """
        name = self.get_selected_preset_name()

        if not name:
            messagebox.showwarning("未选择", "请先选择一个预设。")
            return

        if not messagebox.askyesno("确认覆盖", f"确定要覆盖预设：{name} 吗？"):
            return

        path = PRESET_DIR / f"{name}.json"
        self.save_preset_to_path(path, name)

    def save_preset_to_path(self, path, name):
        """
        保存预设到指定文件。
        """
        try:
            self.collect_config_from_ui()
            self.config_data["map_settings"] = self.collect_map_settings_from_ui()

            data = dict(self.config_data)
            data["preset_name"] = name
            data["saved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            write_json_file(path, data)

            self.config_data["last_preset"] = name
            self.save_config(silent=True)

            self.refresh_preset_list()
            self.log_launcher(f"综合预设已保存：{name}")
            messagebox.showinfo("保存成功", f"综合预设已保存：\n{name}")

        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("保存失败", str(e))

    def load_selected_preset(self):
        """
        加载选中预设。
        """
        name = self.get_selected_preset_name()

        if not name:
            messagebox.showwarning("未选择", "请先选择一个预设。")
            return

        path = PRESET_DIR / f"{name}.json"

        if not path.exists():
            messagebox.showerror("预设不存在", f"找不到预设文件：\n{path}")
            return

        if not messagebox.askyesno(
            "确认加载预设",
            f"确定要加载预设：{name} 吗？\n当前界面设置会被替换。"
        ):
            return

        try:
            data = read_json_file(path, default_config())
            self.config_data = self.deep_merge(default_config(), data)
            self.config_data["last_preset"] = name
            self.theme = self.config_data.get("theme", default_theme())

            self.load_values_to_ui()
            self.rebuild_map_tab_after_load()
            self.apply_theme()
            self.refresh_selected_mod_tree()
            self.refresh_workshop_result_tree()
            self.refresh_map_list()
            self.save_config(silent=True)

            self.log_launcher(f"已加载综合预设：{name}")
            messagebox.showinfo("加载完成", f"已加载综合预设：\n{name}")

        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("加载失败", str(e))

    def delete_selected_preset(self):
        """
        删除选中预设。
        """
        name = self.get_selected_preset_name()

        if not name:
            messagebox.showwarning("未选择", "请先选择一个预设。")
            return

        if not messagebox.askyesno("确认删除", f"确定要删除预设：{name} 吗？"):
            return

        path = PRESET_DIR / f"{name}.json"

        try:
            if path.exists():
                path.unlink()

            self.refresh_preset_list()
            self.clear_preset_preview()
            self.log_launcher(f"已删除综合预设：{name}")

        except Exception as e:
            write_backend_log(traceback.format_exc())
            messagebox.showerror("删除失败", str(e))

    def on_preset_select(self, event=None):
        """
        选择预设时显示预览。
        """
        name = self.get_selected_preset_name()

        if not name:
            self.clear_preset_preview()
            return

        path = PRESET_DIR / f"{name}.json"

        if not path.exists():
            self.clear_preset_preview()
            return

        data = read_json_file(path, {})

        preview = {
            "预设名称": data.get("preset_name", name),
            "保存时间": data.get("saved_at", ""),
            "EXE": data.get("exe_path", ""),
            "服务器显示名称": data.get("server_display_name", ""),
            "服务器文件夹": data.get("server_folder_name", ""),
            "启动模式": data.get("launch_mode", ""),
            "地图": data.get("map", ""),
            "地图自定义名称": data.get("custom_map_name", ""),
            "端口": data.get("port", ""),
            "最大人数": data.get("max_players", ""),
            "创意工坊数量": len(data.get("selected_mods", [])),
        }

        text = json.dumps(preview, ensure_ascii=False, indent=4)

        self.preset_preview_text.configure(state="normal")
        self.preset_preview_text.delete("1.0", "end")
        self.preset_preview_text.insert("end", text)
        self.preset_preview_text.configure(state="disabled")

    def clear_preset_preview(self):
        """
        清空预设预览。
        """
        if hasattr(self, "preset_preview_text"):
            self.preset_preview_text.configure(state="normal")
            self.preset_preview_text.delete("1.0", "end")
            self.preset_preview_text.configure(state="disabled")

    def rebuild_map_tab_after_load(self):
        """
        加载预设后重建地图设置页。

        说明：
            1. 预设中保存的是启动器内部地图设置数据。
            2. 重建页面后，界面会先显示预设中的 map_settings。
            3. 如果当前服务器目录下存在 Config_NormalDifficulty.txt~，
               你也可以手动点击“从服务器读取当前配置”进行同步。
        """
        for child in self.tab_map.winfo_children():
            child.destroy()

        self.build_map_tab()

    # ------------------------------------------------------------
    # 启动器配色选项卡区域
    # ------------------------------------------------------------

    def build_theme_tab(self):
        """
        构建启动器配色页。
        功能：
            1. 官方预设配色
            2. 各区域自定义颜色
            3. 色盘选择
            4. 保存自定义颜色
        """
        main = tk.PanedWindow(self.tab_theme, orient="horizontal", sashwidth=4)
        main.pack(fill="both", expand=True, padx=6, pady=6)

        left = tk.Frame(main)
        right = tk.Frame(main)

        self.widget_groups["frames"].append(left)
        self.widget_groups["frames"].append(right)

        main.add(left, width=420)
        main.add(right)

        preset_lf = self.make_label_frame(left, "官方预设配色")
        preset_lf.pack(fill="x", padx=4, pady=4)

        self.theme_preset_var = tk.StringVar(value="官方预设-蓝色系")

        self.theme_preset_combo = ttk.Combobox(
            preset_lf,
            textvariable=self.theme_preset_var,
            state="readonly",
            values=list(builtin_themes().keys())
        )
        self.theme_preset_combo.pack(fill="x", padx=8, pady=6)

        self.make_button(preset_lf, "应用官方预设", self.apply_builtin_theme).pack(fill="x", padx=8, pady=4)

        custom_lf = self.make_label_frame(left, "自定义颜色库")
        custom_lf.pack(fill="both", expand=True, padx=4, pady=4)

        self.custom_color_listbox = tk.Listbox(custom_lf, height=8)
        self.custom_color_listbox.pack(fill="both", expand=True, padx=6, pady=6)

        color_btns = tk.Frame(custom_lf)
        color_btns.pack(fill="x", padx=6, pady=4)
        self.widget_groups["frames"].append(color_btns)

        self.make_button(color_btns, "添加当前色盘颜色", self.add_custom_color).pack(side="left", padx=3)
        self.make_button(color_btns, "删除选中颜色", self.delete_custom_color).pack(side="left", padx=3)

        right_lf = self.make_label_frame(right, "各区域颜色设置")
        right_lf.pack(fill="both", expand=True, padx=4, pady=4)

        self.theme_vars = {}

        color_descriptions = {
            "main_bg": "主背景",
            "top_bg": "顶部栏背景",
            "panel_bg": "面板背景",
            "border": "边框颜色",
            "button_bg": "按钮背景",
            "button_fg": "按钮文字",
            "button_active": "按钮按下颜色",
            "accent": "强调色",
            "entry_bg": "输入框背景",
            "entry_fg": "输入框文字",
            "log_bg": "日志背景",
            "log_fg": "日志文字",
            "title_fg": "标题文字",
            "status_fg": "状态文字",
        }

        for key, desc in color_descriptions.items():
            row = tk.Frame(right_lf)
            row.pack(fill="x", padx=8, pady=4)
            self.widget_groups["frames"].append(row)

            tk.Label(row, text=desc, width=16, anchor="w").pack(side="left")

            var = tk.StringVar(value=self.theme.get(key, default_theme().get(key, "#ffffff")))
            self.theme_vars[key] = var

            ent = self.make_entry(row, var, width=16)
            ent.pack(side="left", padx=3)

            preview = tk.Label(row, text="      ", bg=var.get(), relief="solid", bd=1)
            preview.pack(side="left", padx=4)

            def choose_color(k=key, v=var, p=preview):
                color = colorchooser.askcolor(color=v.get(), title=f"选择颜色：{k}")
                if color and color[1]:
                    v.set(color[1])
                    p.config(bg=color[1])

            self.make_button(row, "色盘选择", choose_color).pack(side="left", padx=3)

        action_lf = self.make_label_frame(right, "配色操作")
        action_lf.pack(fill="x", padx=4, pady=4)

        self.make_button(action_lf, "应用当前配色", self.apply_custom_theme_from_ui).pack(side="left", padx=6, pady=6)
        self.make_button(action_lf, "保存配色到配置", self.save_theme_config).pack(side="left", padx=6, pady=6)
        self.make_button(action_lf, "恢复默认蓝色", self.reset_theme_default_blue).pack(side="left", padx=6, pady=6)

        tip = tk.Label(
            action_lf,
            text="提示：自定义颜色输入格式为 #RRGGBB，例如 #2f80ed。",
            anchor="w"
        )
        tip.pack(side="left", padx=8)
        self.widget_groups["labels"].append(tip)

        self.refresh_custom_color_list()

    def validate_color(self, value):
        """
        检查颜色格式。
        """
        return bool(re.match(r"^#[0-9a-fA-F]{6}$", str(value).strip()))

    def apply_builtin_theme(self):
        """
        应用官方预设配色。
        """
        name = self.theme_preset_var.get()
        themes = builtin_themes()

        if name not in themes:
            return

        self.theme = dict(themes[name])

        if hasattr(self, "theme_vars"):
            for k, v in self.theme_vars.items():
                v.set(self.theme.get(k, v.get()))

        self.apply_theme()
        self.log_launcher(f"已应用官方预设配色：{name}")

    def apply_custom_theme_from_ui(self):
        """
        从界面读取并应用自定义配色。
        """
        for k, var in self.theme_vars.items():
            value = var.get().strip()

            if not self.validate_color(value):
                messagebox.showwarning("颜色格式错误", f"{k} 的颜色格式错误：{value}\n应为 #RRGGBB")
                return

            self.theme[k] = value

        self.apply_theme()
        self.log_launcher("已应用当前自定义配色。")

    def save_theme_config(self):
        """
        保存配色到配置。
        """
        self.apply_custom_theme_from_ui()
        self.config_data["theme"] = self.theme
        self.save_config(silent=True)
        messagebox.showinfo("保存成功", "配色已保存到配置。")

    def reset_theme_default_blue(self):
        """
        恢复默认蓝色。
        """
        self.theme = default_theme()

        if hasattr(self, "theme_vars"):
            for k, v in self.theme_vars.items():
                v.set(self.theme.get(k, "#ffffff"))

        self.apply_theme()
        self.log_launcher("配色已恢复默认蓝色。")

    def add_custom_color(self):
        """
        添加自定义颜色到颜色库。
        """
        color = colorchooser.askcolor(title="选择要保存到自定义颜色库的颜色")

        if not color or not color[1]:
            return

        value = color[1]

        colors = self.config_data.setdefault("custom_colors", [])

        if value not in colors:
            colors.append(value)

        self.refresh_custom_color_list()
        self.save_config(silent=True)

        self.log_launcher(f"已添加自定义颜色：{value}")

    def delete_custom_color(self):
        """
        删除自定义颜色。
        """
        if not hasattr(self, "custom_color_listbox"):
            return

        sel = self.custom_color_listbox.curselection()

        if not sel:
            messagebox.showwarning("未选择", "请先选择一个自定义颜色。")
            return

        color = self.custom_color_listbox.get(sel[0])

        colors = self.config_data.setdefault("custom_colors", [])

        if color in colors:
            colors.remove(color)

        self.refresh_custom_color_list()
        self.save_config(silent=True)

        self.log_launcher(f"已删除自定义颜色：{color}")

    def refresh_custom_color_list(self):
        """
        刷新自定义颜色库。
        """
        if not hasattr(self, "custom_color_listbox"):
            return

        self.custom_color_listbox.delete(0, "end")

        for color in self.config_data.get("custom_colors", []):
            self.custom_color_listbox.insert("end", color)

    def apply_theme(self):
        """
        应用启动器配色。
        尽量覆盖 Tk 控件外观。
        ttk 控件受系统主题影响，部分颜色可能无法完全改变。
        """
        theme = self.theme or default_theme()

        try:
            self.configure(bg=theme.get("main_bg", "#ffffff"))
        except Exception:
            pass

        # Frame
        for w in self.widget_groups.get("frames", []):
            try:
                w.configure(bg=theme.get("main_bg", "#ffffff"))
            except Exception:
                pass

        # LabelFrame
        for w in self.widget_groups.get("labelframes", []):
            try:
                w.configure(
                    bg=theme.get("panel_bg", "#ffffff"),
                    fg=theme.get("title_fg", "#000000"),
                    highlightbackground=theme.get("border", "#888888")
                )
            except Exception:
                pass

        # Label
        for w in self.widget_groups.get("labels", []):
            try:
                w.configure(
                    bg=theme.get("main_bg", "#ffffff"),
                    fg=theme.get("entry_fg", "#000000")
                )
            except Exception:
                pass

        try:
            self.top_frame.configure(bg=theme.get("top_bg", "#ffffff"))
            self.title_label.configure(
                bg=theme.get("top_bg", "#ffffff"),
                fg=theme.get("title_fg", "#000000")
            )
            self.status_label.configure(
                bg=theme.get("top_bg", "#ffffff"),
                fg=theme.get("status_fg", "#000000")
            )
        except Exception:
            pass

        # Button
        for w in self.widget_groups.get("buttons", []):
            try:
                w.configure(
                    bg=theme.get("button_bg", "#2f80ed"),
                    fg=theme.get("button_fg", "#ffffff"),
                    activebackground=theme.get("button_active", "#1c64c8"),
                    activeforeground=theme.get("button_fg", "#ffffff")
                )
            except Exception:
                pass

        # Entry
        for w in self.widget_groups.get("entries", []):
            try:
                w.configure(
                    bg=theme.get("entry_bg", "#ffffff"),
                    fg=theme.get("entry_fg", "#000000"),
                    insertbackground=theme.get("entry_fg", "#000000")
                )
            except Exception:
                pass

        # Text
        for w in self.widget_groups.get("text_logs", []):
            try:
                w.configure(
                    bg=theme.get("log_bg", "#111827"),
                    fg=theme.get("log_fg", "#ffffff"),
                    insertbackground=theme.get("log_fg", "#ffffff")
                )
            except Exception:
                pass

        # Listbox
        for child in self.winfo_children():
            self.apply_theme_recursive(child, theme)

        # ttk 样式
        try:
            style = ttk.Style()
            style.theme_use("default")
            style.configure(
                "TNotebook",
                background=theme.get("main_bg", "#ffffff"),
                borderwidth=0
            )
            style.configure(
                "TNotebook.Tab",
                padding=(12, 5),
                background=theme.get("panel_bg", "#eeeeee"),
                foreground=theme.get("entry_fg", "#000000")
            )
            style.map(
                "TNotebook.Tab",
                background=[("selected", theme.get("accent", "#2f80ed"))],
                foreground=[("selected", theme.get("button_fg", "#ffffff"))]
            )
            style.configure(
                "Treeview",
                background=theme.get("entry_bg", "#ffffff"),
                foreground=theme.get("entry_fg", "#000000"),
                fieldbackground=theme.get("entry_bg", "#ffffff"),
                rowheight=24
            )
            style.configure(
                "Treeview.Heading",
                background=theme.get("button_bg", "#2f80ed"),
                foreground=theme.get("button_fg", "#ffffff")
            )
            style.configure(
                "TCombobox",
                fieldbackground=theme.get("entry_bg", "#ffffff"),
                foreground=theme.get("entry_fg", "#000000")
            )
        except Exception:
            pass

    def apply_theme_recursive(self, widget, theme):
        """
        递归应用颜色到部分控件。
        """
        try:
            if isinstance(widget, tk.Frame):
                widget.configure(bg=theme.get("main_bg", "#ffffff"))

            elif isinstance(widget, tk.Canvas):
                widget.configure(bg=theme.get("main_bg", "#ffffff"))

            elif isinstance(widget, tk.Label):
                # 顶部标题栏单独处理，普通 Label 走这里
                current_text = str(widget.cget("text"))
                fg = theme.get("entry_fg", "#000000")

                if current_text == APP_NAME:
                    fg = theme.get("title_fg", "#000000")

                widget.configure(
                    bg=theme.get("main_bg", "#ffffff"),
                    fg=fg
                )

            elif isinstance(widget, tk.Button):
                widget.configure(
                    bg=theme.get("button_bg", "#2f80ed"),
                    fg=theme.get("button_fg", "#ffffff"),
                    activebackground=theme.get("button_active", "#1c64c8"),
                    activeforeground=theme.get("button_fg", "#ffffff")
                )

            elif isinstance(widget, tk.Entry):
                widget.configure(
                    bg=theme.get("entry_bg", "#ffffff"),
                    fg=theme.get("entry_fg", "#000000"),
                    insertbackground=theme.get("entry_fg", "#000000")
                )

            elif isinstance(widget, tk.Text):
                widget.configure(
                    bg=theme.get("log_bg", "#111827"),
                    fg=theme.get("log_fg", "#ffffff"),
                    insertbackground=theme.get("log_fg", "#ffffff")
                )

            elif isinstance(widget, tk.Listbox):
                widget.configure(
                    bg=theme.get("entry_bg", "#ffffff"),
                    fg=theme.get("entry_fg", "#000000"),
                    selectbackground=theme.get("accent", "#2f80ed"),
                    selectforeground=theme.get("button_fg", "#ffffff")
                )

            elif isinstance(widget, tk.Checkbutton):
                widget.configure(
                    bg=theme.get("main_bg", "#ffffff"),
                    fg=theme.get("entry_fg", "#000000"),
                    activebackground=theme.get("main_bg", "#ffffff"),
                    activeforeground=theme.get("entry_fg", "#000000"),
                    selectcolor=theme.get("entry_bg", "#ffffff")
                )

            elif isinstance(widget, tk.LabelFrame):
                widget.configure(
                    bg=theme.get("panel_bg", "#ffffff"),
                    fg=theme.get("title_fg", "#000000")
                )

        except Exception:
            pass

        try:
            for child in widget.winfo_children():
                self.apply_theme_recursive(child, theme)
        except Exception:
            pass

    # ------------------------------------------------------------
    # 新手教学选项卡区域
    # ------------------------------------------------------------

    def build_tutorial_tab(self):
        """
        构建新手教学页。
        """
        frame = tk.Frame(self.tab_tutorial)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.widget_groups["frames"].append(frame)

        top = tk.Frame(frame)
        top.pack(fill="x")
        self.widget_groups["frames"].append(top)

        title = tk.Label(
            top,
            text="Unturned 服务器启动器新手教学",
            font=("Microsoft YaHei UI", 16, "bold"),
            anchor="w"
        )
        title.pack(side="left", fill="x", expand=True)
        self.widget_groups["labels"].append(title)

        self.make_button(top, "跳转服务器页", lambda: self.notebook.select(self.tab_server)).pack(side="right", padx=4)
        self.make_button(top, "跳转创意工坊页", lambda: self.notebook.select(self.tab_workshop)).pack(side="right", padx=4)
        self.make_button(top, "跳转地图设置页", lambda: self.notebook.select(self.tab_map)).pack(side="right", padx=4)

        text = self.make_text(frame, height=30, wrap="word")
        text.pack(fill="both", expand=True, pady=8)

        tutorial = """
【一、这个启动器是做什么的？】

这个启动器用于帮助你启动和管理 Unturned 服务器的
它不会替代服务器本体，也不会接管服务器。
它的作用是把常用配置集中在一个图形界面里，方便新手开服。

======================================================================================
【二、第一步：定位 Unturned.exe】

你需要先定位服务器程序，地址类似于：

    SteamLibrary/steamapps/common/U3DS/Unturned.exe

查找方式：
1、打开steam
2、进入你的游戏库
3、在左侧目录的搜索栏中输入Unturned
4、选择下方工具栏中的》Unturned Dedicated Server《如果没有，请调整筛选项目为全部或工具
5、下载并安装，这是Unturned服务器的启动程序和服务器文件的保存地
6、安装后右键目录中的Unturned Dedicated Server，然后指针拖到管理》点击预览本地文件
7、在上方复制文件夹地址，或记住地址
8、回到启动器找到在服务器》服务器设置的最上方的Dedicated Server EXE
9、点击右侧的预览，在打开的文件夹上方输入地址，或手动找到对应文件夹，然后选中其中的Unturned.exe
最终的地址将会类似于

    SteamLibrary/steamapps/common/U3DS/Unturned.exe

======================================================================================
【三、服务器显示名称和服务器文件夹名】

服务器显示名称：
    玩家在服务器列表里看到的名字。

服务器文件夹名：
    本地服务器存档文件夹名。
    例如 MyServer，对应目录通常是：

    U3DS/Servers/MyServer

启动器会自动去除 Windows 文件夹不能使用的符号，例如：
    \\ / : * ? " < > |
并额外去除 . / * - 等容易造成问题的字符。

======================================================================================
【四、公网、非公网、局域网是什么意思？】

1. 安全公网服务器 - secureserver
    推荐正式服务器使用。
    需要网络、Steam 后端、防火墙和端口都正确。
    外网玩家可以加入。

2. 非安全公网服务器 - insecureserver
    适合测试。
    安全认证较弱，不建议长期正式使用。

3. 局域网服务器 - lanserver
    适合同一个路由器或同一局域网内玩家。
    外网玩家通常不能直接加入。

如果遇到自己或朋友无法进入服务器的情况时，可以先使用局域网服务器开服测试是网络问题还是服务器问题
或者直接使用加速器加速Unturned，然后等待片刻在尝试进入服务器
注：服务器进不去或不稳定与启动器无关，启动器只负责启动不会结果服务器本身

======================================================================================
【五、端口怎么设置？】

默认端口一般是 27015。

如果你要公网开服，通常建议放行 UDP：
    27015
    27016
    27017

也就是：
    端口
    端口 + 1
    端口 + 2

还需要：
1. Windows 防火墙允许 Unturned.exe。
2. 路由器设置端口映射。
3. 你的网络最好有公网 IP。
4. 云服务器需要在安全组中放行对应 UDP 端口。

所以，在不了解的情况下不要擅自修改端口，防止服务器不可进入等情况

======================================================================================
【六、地图选择与自定义地图名】

地图选择：
    选择你要开的地图，例如 PEI、Washington、Russia 等。

创意工坊地图：
    有时 Steam 创意工坊显示的名称和实际地图文件夹名称不一样。

例如：
    创意工坊名称：中南
    实际地图文件夹：中国南方

这时要在“地图自定义名称”中填写：
    中国南方

服务器真正读取的是地图文件夹名称，而不是网页显示名称。

======================================================================================
【七、创意工坊 Mod 怎么用？】

在创意工坊页输入 Mod ID。
Mod ID 是创意工坊网页地址最后面的数字。

例如网页：
    https://steamcommunity.com/sharedfiles/filedetails/?id=123456789

那么 Mod ID 就是：
    123456789

可以直接复制完整链接并粘贴到搜索框，点击搜索后会自动摘除无用信息只保留数字id

点击查询后，启动器会尝试从 Steam 网页读取：
1. Mod 名称
2. 作者
3. 类型
4. 网页地址
这个过程通常需要时间，且因为这个版本修改了大部分逻辑，导致无法定位到资源
但这并不影响你将其加入服务器
服务器载入mod需要在WorkshopDownloadConfig.json中写入id
而创意工坊做的事就是将id写入
所以是否查找到资料并不会影响写入

当没有找到资料时，你仍然可以打开网页确认是否找对mod。
加入右侧已选择后，点击保存配置或写入服务器即可。

======================================================================================
【八、WorkshopDownloadConfig.json 是什么？】

这是 Unturned Dedicated Server 用于自动下载创意工坊内容的配置文件。
启动器会把你选择的 Mod ID 写入：

    Servers/服务器文件夹/WorkshopDownloadConfig.json

服务器启动时会根据它下载对应内容。
启动器不做本地缓存，因为服务器本身已经有缓存机制。

======================================================================================
【九、服务器日志说明】

服务器页右侧日志分上下两半：

上方：
    启动器日志。
    例如地图刷新、保存配置、写入文件、自动保存提示。

下方：
    部分服务器指令展示，可选择复制并前往服务器后台发送。

启动器无法直接发送指令到服务器后台，且不能代理服务器，负责会导致指令无效
现在的处理方式已经是我能做到的最好的情况了

======================================================================================
【十、强制关闭服务器】

当点击后，启动器便会直接强制关闭服务器的后台
警告！强制关闭属于应急措施，请在使用前先在服务器后台使用save进行保存，负责可能会导致地图数据丢失

======================================================================================
【十一、自动保存提示】

这其实是一个没啥用的功能，原身是自动保存，用于每过一段时间发送一次save，但是因为启动器不能代理，发送的save并不能进入服务器后台，也就不能保存
这个功能无视即可

======================================================================================
【十二、地图设置】

地图设置页会写入服务器 Config.json。
这里包含许多服务器常见可修改属性，例如：
1. PVP
2. 队伍
3. 白天黑夜时间
4. 玩家倍率
5. 僵尸倍率
6. 动物倍率
7. 车辆衰减
8. 物品刷新
9. 空投设置

不建议新手一次性改太多。
如果服务器启动异常，可以恢复默认地图设置。

如果修改后无用，请确认是否点击了写入服务器，如果仍然无用，请自行查找如何修改服务器地图设置，然后前往文件中手动修改
启动器中部分功能仍然有些缺陷，深感抱歉

======================================================================================
【十三、综合预设】

综合预设可以保存当前所有设置：
1. EXE 路径
2. 服务器名称
3. 地图
4. 端口
5. 创意工坊 Mod
6. 地图设置
7. 配色

适合多个服务器快速切换，例如：
    PVP服
    PVE服
    测试服

======================================================================================
【十四、后台日志】

如果启动器崩溃或报错，会写入：

    launcher_data/backend.log

当你需要排查问题时，可以打开后台日志页查看。
也可以把 backend.log 复制出来给维护者分析。

但，绝大多数代码都是由AI书写，即使真的出现了问题，发给我，我可能也无能为力，只要这个错误不影响你正常游玩服务器，都问题不大（无奈）

我为启动器的不足与我自身实力的不足而道歉

======================================================================================
【十五、常见问题】

问题 1：服务器启动后别人进不来。
可能原因：
    1. 没有公网 IP
    2. 路由器没端口映射
    3. 防火墙没放行
    4. 端口被占用
    5. 启动模式选成了局域网
最重要的，是否启动了加速器加速游戏

问题 2：创意工坊地图找不到。
可能原因：
    1. mod资源并未正常读取到（这个问题在新版启动器中几乎无法解决，因为换了行为逻辑导致要么超时要么被steam掐断）
    2. 地图实际文件夹名和网页名不同
    3. 自定义地图名没有填写正确
    4. 服务器还没启动生成对应文件夹或服务器启动时下载出错文件不全

问题 3：地图设置写入后没效果。
可能原因：
    1. 没点写入服务器
    2. 服务器运行时部分设置需要重启
    3. Config.json 被服务器覆盖
    4. 改的是当前预设但没有保存
    5. 该设置对服务器无效或地图设置对服务器无效，如遇到无论如何都无法写入的情况，建议前往服务器文件中手动修改
    
"""

        text.insert("end", tutorial.strip())
        text.configure(state="disabled")

    # ------------------------------------------------------------
    # 创作者页面区域
    # ------------------------------------------------------------

    def build_creator_tab(self):
        """
        构建创作者页。
        """
        frame = tk.Frame(self.tab_creator)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.widget_groups["frames"].append(frame)

        title = tk.Label(
            frame,
            text="创作者页",
            font=("Microsoft YaHei UI", 16, "bold"),
            anchor="w"
        )
        title.pack(fill="x", pady=6)
        self.widget_groups["labels"].append(title)

        text = self.make_text(frame, height=30, wrap="word")
        text.pack(fill="both", expand=True)

        creator_text = f"""
软件名称：{APP_NAME}
版本：{APP_VERSION}

制作者详情：
    策划/作者：QQ麻瓜/B站来杯冰苶。
    代码创作：AI主导。
    各项说明:AI预设后人为修改与书写。

创作者信息：
    B站UID:353417445
    B站名称：来杯冰苶
    Staem名称：MAGA

教学视频：
    B站视屏码:BV1GrRFBoEGB
    为第三代启动器综合说明，分1p2p，1p为第五代新增和修改说明
    第五代2.0版本信息发布在动态中

软件注意事项：
    1. 本启动器用于辅助启动 Unturned 服务器。
    2. 本启动器不会接管、删除或替代服务器后台与日志。
    3. 本启动器会写入：
        - Commands.dat
        - Config.json
        - WorkshopDownloadConfig.json
        - 启动器自身 config.json
        - 综合预设 json
    4. 强制关闭服务器可能造成未保存数据丢失。
    5. 公网开服需要你自行处理端口映射、防火墙、公网 IP 或云服务器安全组。
    6. Steam 创意工坊网页结构可能变化，如果查询失败，可手动打开网页确认。
    7. 地图自定义名称用于修正创意工坊网页名称与实际地图文件夹名不一致的问题。

    
软件的代码绝大多数由AI完成，代码中可能存在大量无用或多余内容，为此我为我的无力而道歉。
我本人对代码的了解极低，主要通过调教AI完成，也就是说，如果你想，你也可以做到，甚至做的比我更好。
我希望我的软件为各位带来了帮助，让你们可以更好的与伙伴游玩un。
祝你们玩的开心。

声明：尽管大部分由ai完成，但也是我的心血，请勿随意修改代码，如因此出现服务器异常，数据丢失，无法启动等错误，后果自负。

以及：欢迎各位热爱编程或突发奇想的玩家们，创作更好的启动器。
我可以是第一个，但我不希望我是最后一个，不希望这款勉勉强强的软件是最终手段，当然如果有机会，我会尝试让他变的更好。

向玩家们致谢

给新手的建议：
    如果你第一次开服，建议先使用：
        地图：PEI
        端口：27015
        最大人数：8
        启动模式：局域网服务器

    确认能正常启动后，再尝试公网开服、创意工坊 Mod 和地图设置。

后台日志：
    如果启动器发生异常，请查看：
        {BACKEND_LOG_FILE}
"""
        text.insert("end", creator_text.strip())
        text.configure(state="disabled")

    # ------------------------------------------------------------
    # 后台日志页面区域
    # ------------------------------------------------------------

    def build_backend_tab(self):
        """
        启动器日志页。

        最终整理：
            1. 原“后台日志”改名为“启动器日志”。
            2. 移除“后台日志已合并到启动器日志区”等多余信息。
            3. 直接显示启动器日志文件内容。
        """
        try:
            self.notebook.tab(self.tab_backend, text="启动器日志")
        except Exception:
            pass

        frame = tk.Frame(self.tab_backend)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.widget_groups["frames"].append(frame)

        title = tk.Label(
            frame,
            text="启动器日志",
            font=("Microsoft YaHei UI", 16, "bold"),
            anchor="w"
        )
        title.pack(fill="x", pady=(0, 8))
        self.widget_groups["labels"].append(title)

        top = tk.Frame(frame)
        top.pack(fill="x", pady=(0, 8))
        self.widget_groups["frames"].append(top)

        path_label = tk.Label(
            top,
            text=f"日志文件：{BACKEND_LOG_FILE}",
            anchor="w"
        )
        path_label.pack(side="left", fill="x", expand=True)
        self.widget_groups["labels"].append(path_label)

        self.make_button(top, "刷新日志", self.refresh_backend_log).pack(side="right", padx=4)
        self.make_button(top, "打开日志文件夹", lambda: open_folder(DATA_DIR)).pack(side="right", padx=4)
        self.make_button(top, "清空日志", self.clear_backend_log).pack(side="right", padx=4)

        self.backend_log_text = self.make_text(frame, height=30, wrap="none")
        self.backend_log_text.pack(fill="both", expand=True)
        self.backend_log_text.configure(state="disabled")

        self.refresh_backend_log()

    def refresh_backend_log(self):
        """
        刷新启动器日志显示。

        同时刷新：
            1. 启动器日志页里的文本框。
            2. 服务器页右侧的启动器日志区。
        """
        try:
            text = read_text_file(BACKEND_LOG_FILE)

            if not text:
                text = "启动器日志为空。"

            if hasattr(self, "backend_log_text"):
                self.backend_log_text.configure(state="normal")
                self.backend_log_text.delete("1.0", "end")
                self.backend_log_text.insert("end", text)
                self.backend_log_text.configure(state="disabled")

            if hasattr(self, "launcher_log_text"):
                self.launcher_log_text.configure(state="normal")
                self.launcher_log_text.insert("end", "\n\n========== 启动器日志文件 ==========\n")
                self.launcher_log_text.insert("end", text)
                self.launcher_log_text.insert("end", "\n========== 启动器日志文件结束 ==========\n")
                self.launcher_log_text.see("end")
                self.launcher_log_text.configure(state="disabled")

        except Exception:
            write_backend_log(traceback.format_exc())

    def clear_backend_log(self):
        """
        清空启动器日志。
        """
        if not messagebox.askyesno("确认清空", "确定要清空启动器日志吗？"):
            return

        write_text_file(BACKEND_LOG_FILE, "")

        if hasattr(self, "backend_log_text"):
            self.backend_log_text.configure(state="normal")
            self.backend_log_text.delete("1.0", "end")
            self.backend_log_text.insert("end", "启动器日志已清空。")
            self.backend_log_text.configure(state="disabled")

        if hasattr(self, "launcher_log_text"):
            self.launcher_log_text.configure(state="normal")
            self.launcher_log_text.insert("end", "\n[启动器日志已清空]\n")
            self.launcher_log_text.see("end")
            self.launcher_log_text.configure(state="disabled")

        self.log_launcher("启动器日志已清空。")

    # ------------------------------------------------------------
    # 配置加载到界面区域
    # ------------------------------------------------------------

    def load_values_to_ui(self):
        """
        将配置值加载到界面控件。
        """
        cfg = self.config_data

        if hasattr(self, "exe_path_var"):
            self.exe_path_var.set(cfg.get("exe_path", ""))

        if hasattr(self, "steamcmd_path_var"):
            self.steamcmd_path_var.set(cfg.get("steamcmd_path", ""))

        if hasattr(self, "server_name_var"):
            self.server_name_var.set(cfg.get("server_display_name", "MyServer"))

        if hasattr(self, "server_folder_var"):
            self.server_folder_var.set(cfg.get("server_folder_name", "MyServer"))

        if hasattr(self, "launch_mode_var"):
            self.launch_mode_var.set(cfg.get("launch_mode", "安全公网服务器 - secureserver"))

        if hasattr(self, "map_var"):
            self.map_var.set(cfg.get("map", "PEI"))

        if hasattr(self, "custom_map_var"):
            self.custom_map_var.set(cfg.get("custom_map_name", ""))

        if hasattr(self, "port_var"):
            self.port_var.set(str(cfg.get("port", 27015)))

        if hasattr(self, "max_players_var"):
            self.max_players_var.set(str(cfg.get("max_players", 8)))

        if hasattr(self, "auto_save_enabled_var"):
            self.auto_save_enabled_var.set(bool(cfg.get("auto_save_enabled", True)))

        if hasattr(self, "auto_save_minutes_var"):
            self.auto_save_minutes_var.set(str(cfg.get("auto_save_minutes", 10)))

        if hasattr(self, "cheats_enabled_var"):
            self.cheats_enabled_var.set(bool(cfg.get("cheats_enabled", True)))

        if hasattr(self, "auto_download_workshop_var"):
            self.auto_download_workshop_var.set(bool(cfg.get("auto_download_workshop", False)))

        if hasattr(self, "theme_vars"):
            for k, var in self.theme_vars.items():
                var.set(self.theme.get(k, default_theme().get(k, "#ffffff")))

        self.refresh_selected_mod_tree()
        self.refresh_workshop_result_tree()

    # ------------------------------------------------------------
    # 窗口关闭区域
    # ------------------------------------------------------------

    def on_window_close(self):
        """
        窗口关闭事件。

        当前版本不接管服务器控制台。
        如果服务器仍在运行，只询问是否退出启动器。
        服务器需要在自己的真实控制台中输入：
            save
            shutdown
        """
        if self.server_running:
            choice = messagebox.askyesnocancel(
                "服务器仍在运行",
                "服务器当前仍在运行。\n\n"
                "启动器不会接管服务器控制台。\n"
                "如果要安全关闭服务器，请先到服务器自己的控制台输入：\n\n"
                "save\n"
                "shutdown\n\n"
                "是：直接退出启动器，服务器继续运行。\n"
                "否：返回启动器。\n"
                "取消：返回启动器。"
            )

            if choice is True:
                self.save_config(silent=True)
                self.log_launcher("启动器退出，服务器进程保持运行。")
                self.destroy()
                return

            return

        self.save_config(silent=True)
        self.destroy()

    # ------------------------------------------------------------
    # 额外辅助说明区域
    # ------------------------------------------------------------

    def show_port_help(self):
        """
        端口帮助。
        """
        messagebox.showinfo(
            "端口说明",
            "Unturned 常用默认端口是 27015。\n\n"
            "公网联机通常需要放行 UDP：\n"
            "端口、端口+1、端口+2。\n\n"
            "例如：\n"
            "27015、27016、27017。\n\n"
            "还要检查 Windows 防火墙、路由器端口映射、云服务器安全组。"
        )

    def open_workshop_page(self):
        """
        用系统默认浏览器打开创意工坊网页。
        启动器不负责判断网页能否打开。
        """
        search_var, var_name = self.get_workshop_search_var()

        if search_var is None:
            messagebox.showwarning("提示", "没有找到创意工坊输入框。")
            return

        raw = str(search_var.get() or "").strip()
        mod_id = self.extract_workshop_id(raw)

        if not mod_id:
            messagebox.showwarning("提示", "请先输入正确的创意工坊 ID 或链接。")
            return

        url = f"https://steamcommunity.com/sharedfiles/filedetails/?id={mod_id}"
        webbrowser.open(url)

        self.workshop_log(f"[创意工坊] 已交给浏览器打开：{url}")

    # ------------------------------------------------------------
    # 服务器文件预览区域
    # ------------------------------------------------------------

    def preview_commands_dat(self):
        """
        预览 Commands.dat。
        """
        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())
        path = get_commands_dat_path(exe, folder)

        if not path or not path.exists():
            messagebox.showwarning("文件不存在", "Commands.dat 还不存在，请先保存或启动一次服务器。")
            return

        self.show_text_window("Commands.dat 预览", read_text_file(path))

    def preview_config_json(self):
        """
        预览 Config.json。
        """
        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())
        path = get_config_json_path(exe, folder)

        if not path or not path.exists():
            messagebox.showwarning("文件不存在", "Config.json 还不存在，请先保存或启动一次服务器。")
            return

        self.show_text_window("Config.json 预览", read_text_file(path))

    def preview_workshop_config(self):
        """
        预览 WorkshopDownloadConfig.json。
        """
        exe = self.exe_path_var.get().strip()
        folder = normalize_server_folder_name(self.server_folder_var.get())
        path = get_workshop_download_config_path(exe, folder)

        if not path or not path.exists():
            messagebox.showwarning(
                "文件不存在",
                "WorkshopDownloadConfig.json 还不存在，请先写入创意工坊配置。"
            )
            return

        self.show_text_window("WorkshopDownloadConfig.json 预览", read_text_file(path))

    def show_text_window(self, title, content):
        """
        弹出文本预览窗口。
        """
        win = tk.Toplevel(self)
        win.title(title)
        win.geometry("800x600")

        txt = tk.Text(win, wrap="none")
        txt.pack(fill="both", expand=True)
        txt.insert("end", content)
        txt.configure(state="disabled")

        try:
            txt.configure(
                bg=self.theme.get("log_bg", "#111827"),
                fg=self.theme.get("log_fg", "#ffffff")
            )
        except Exception:
            pass

    # ------------------------------------------------------------
    # 服务器配置文件快捷按钮扩展区域
    # ------------------------------------------------------------

    def add_server_file_preview_buttons_if_needed(self):
        """
        预留方法：
        如果后续你想把 Commands.dat / Config.json / WorkshopDownloadConfig.json
        的预览按钮放到服务器页，可以在这里扩展。

        当前版本已经提供了文件预览方法：
            preview_commands_dat
            preview_config_json
            preview_workshop_config

        为了保持界面不过度拥挤，暂未强制插入到服务器页。
        """
        pass

    # ------------------------------------------------------------
    # 手动刷新与维护工具区域
    # ------------------------------------------------------------

    def reload_all_ui_data(self):
        """
        重新从配置刷新所有界面数据。
        """
        try:
            self.load_values_to_ui()
            self.refresh_selected_mod_tree()
            self.refresh_workshop_result_tree()
            self.refresh_map_list()
            self.refresh_preset_list()
            self.refresh_backend_log()
            self.apply_theme()
            self.log_launcher("界面数据已重新刷新。")
        except Exception:
            write_backend_log(traceback.format_exc())

    def repair_current_config(self):
        """
        修复当前配置中的常见问题。
        """
        try:
            cfg = self.config_data

            cfg["server_folder_name"] = normalize_server_folder_name(
                cfg.get("server_folder_name", "MyServer")
            )

            cfg["port"] = safe_int(cfg.get("port", 27015), 27015, 1, 65535)
            cfg["max_players"] = safe_int(cfg.get("max_players", 8), 8, 1, 128)
            cfg["auto_save_minutes"] = safe_int(
                cfg.get("auto_save_minutes", 10),
                10,
                1,
                1440
            )

            if not isinstance(cfg.get("selected_mods", []), list):
                cfg["selected_mods"] = []

            if not isinstance(cfg.get("workshop_search_results", []), list):
                cfg["workshop_search_results"] = []

            if not isinstance(cfg.get("map_settings", {}), dict):
                cfg["map_settings"] = default_map_settings()

            if not isinstance(cfg.get("theme", {}), dict):
                cfg["theme"] = default_theme()

            self.theme = cfg["theme"]
            self.load_values_to_ui()
            self.save_config(silent=True)

            self.log_launcher("当前配置已修复。")

        except Exception:
            write_backend_log(traceback.format_exc())

    # ------------------------------------------------------------
    # 服务器状态检测区域
    # ------------------------------------------------------------

    def check_server_process_alive(self):
        """
        检查服务器进程是否仍然存活。
        """
        try:
            if self.server_process:
                code = self.server_process.poll()

                if code is None:
                    return True

                self.server_running = False
                self.server_process = None
                self.stop_tail_server_log_file()
                self.cancel_auto_save()

                try:
                    self.status_label.config(text="未启动")
                except Exception:
                    pass

                self.log_launcher(f"服务器进程已退出，退出码：{code}")
                return False

            return False

        except Exception:
            write_backend_log(traceback.format_exc())
            return False

    # ------------------------------------------------------------
    # 网络与端口基础提示区域
    # ------------------------------------------------------------

    def show_network_mode_detail(self):
        """
        显示更完整的公网/非公网/局域网说明。
        """
        messagebox.showinfo(
            "网络模式详细说明",
            "一、安全公网服务器 - secureserver\n"
            "适合正式开服。\n"
            "优点：更适合公开服务器列表、正常 Steam 验证。\n"
            "要求：网络、Steam、端口、防火墙配置正确。\n\n"
            "二、非安全公网服务器 - insecureserver\n"
            "适合测试或特殊环境。\n"
            "优点：启动测试相对宽松。\n"
            "缺点：不建议长期正式使用。\n\n"
            "三、局域网服务器 - lanserver\n"
            "适合同一个网络下的朋友游玩。\n"
            "例如宿舍、家里同一个路由器。\n"
            "外网玩家通常无法直接加入。\n\n"
            "公网开服常见必要条件：\n"
            "1. 你有公网 IP，或使用云服务器。\n"
            "2. 路由器做 UDP 端口映射。\n"
            "3. Windows 防火墙放行 Unturned.exe。\n"
            "4. 云服务器安全组放行对应 UDP 端口。\n"
            "5. 默认端口 27015 时，建议放行 27015-27017 UDP。"
        )

    # ------------------------------------------------------------
    # 启动器安全退出补充区域
    # ------------------------------------------------------------

    def destroy(self):
        """
        重写 destroy，用于退出前清理定时器和日志线程。
        """
        try:
            self.cancel_auto_save()
        except Exception:
            pass

        try:
            self.stop_tail_server_log_file()
        except Exception:
            pass

        try:
            write_backend_log("启动器窗口关闭")
        except Exception:
            pass

        try:
            super().destroy()
        except Exception:
            os._exit(0)


# ============================================================
# 九、程序启动入口区域
# ============================================================

def run_app():
    """
    启动应用程序。
    """
    try:
        app = UnturnedLauncherApp()
        app.mainloop()

    except Exception:
        err = traceback.format_exc()
        write_backend_log("========== run_app 捕获异常 ==========")
        write_backend_log(err)

        try:
            messagebox.showerror(
                "启动器启动失败",
                "启动器启动失败，错误已写入后台日志。\n\n"
                f"日志位置：\n{BACKEND_LOG_FILE}"
            )
        except Exception:
            pass


if __name__ == "__main__":
    run_app()
