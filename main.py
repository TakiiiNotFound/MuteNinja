import customtkinter as ctk
from mute_manager import MuteManager
from overlay import MuteOverlay
from config_handler import load_config, save_config
import keyboard
import psutil
import threading
import pystray
from PIL import Image, ImageDraw
import sys
import os
import pythoncom
import win32com.client
import tkinter.messagebox as mb

# --------------------
# Load config and initialize managers
# --------------------
config = load_config()
mute_manager = MuteManager()
overlay = MuteOverlay()  # Thread-safe overlay

# --------------------
# Hotkey handling
# --------------------
def toggle_apps():
    """Toggle mute for all apps in config"""
    for app_name in config["apps"]:
        mute_manager.toggle_mute(app_name)

    if any(mute_manager.muted_apps.get(app_name, False) for app_name in config["apps"]):
        overlay.show()
    else:
        overlay.hide()

keyboard.add_hotkey(config["hotkey"], toggle_apps)

# --------------------
# Hotkey Recording
# --------------------
recording_hotkey = False
current_modifiers = set()
new_hotkey = None

def start_record_hotkey():
    global recording_hotkey, current_modifiers, new_hotkey
    recording_hotkey = True
    current_modifiers = set()
    new_hotkey = None
    hotkey_label.configure(text="Press new hotkey...")

    keyboard.on_press(on_key_press)
    keyboard.on_release(on_key_release)

def on_key_press(event):
    global current_modifiers, new_hotkey, recording_hotkey
    key = event.name

    if key in ("ctrl", "alt", "shift"):
        current_modifiers.add(key)
        return

    combo = list(current_modifiers) + [key]
    new_hotkey = "+".join(combo)

    config["hotkey"] = new_hotkey
    save_config(config)
    keyboard.clear_all_hotkeys()
    keyboard.add_hotkey(new_hotkey, toggle_apps)

    hotkey_label.configure(text=f"Current Hotkey: {new_hotkey}")
    stop_record_hotkey()

def on_key_release(event):
    key = event.name
    if key in current_modifiers:
        current_modifiers.remove(key)

def stop_record_hotkey():
    global recording_hotkey
    recording_hotkey = False
    keyboard.unhook_all()
    keyboard.add_hotkey(config["hotkey"], toggle_apps)

# --------------------
# Helper: Get running apps
# --------------------
def get_running_exes():
    apps = []
    for proc in psutil.process_iter(['name']):
        try:
            name = proc.info['name']
            if name and name.lower().endswith(".exe"):
                apps.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return sorted(set(apps))

# --------------------
# CTk UI Setup
# --------------------
app = ctk.CTk()
app.title("Mute Ninja")
app.geometry("400x700")
app.resizable(False, False)

if config.get("start_in_background", False):
    app.withdraw()

# Hotkey Frame
hotkey_frame = ctk.CTkFrame(app)
hotkey_frame.pack(pady=20, padx=20, fill="x")

hotkey_label = ctk.CTkLabel(hotkey_frame, text=f"Current Hotkey: {config['hotkey']}")
hotkey_label.pack(pady=5)
ctk.CTkButton(hotkey_frame, text="Change Hotkey", command=start_record_hotkey).pack(pady=5)

# App List Frame
list_frame = ctk.CTkFrame(app)
list_frame.pack(pady=20, padx=20, fill="both", expand=True)

app_list_label = ctk.CTkLabel(list_frame, text="Muted Apps:")
app_list_label.pack(pady=5)

app_listbox = ctk.CTkTextbox(list_frame, height=200, width=300)
app_listbox.pack(pady=5)
app_listbox.configure(state="normal")
app_listbox.delete("0.0", "end")
for a in config["apps"]:
    app_listbox.insert("end", a + "\n")
app_listbox.configure(state="disabled")

# Entry Frame
entry_frame = ctk.CTkFrame(app)
entry_frame.pack(pady=10)

new_app_entry = ctk.CTkEntry(entry_frame, placeholder_text="Enter app process name (must end with .exe)")
new_app_entry.pack(side="left", padx=5)

def refresh_listbox():
    app_listbox.configure(state="normal")
    app_listbox.delete("0.0", "end")
    for a in config["apps"]:
        app_listbox.insert("end", a + "\n")
    app_listbox.configure(state="disabled")

# Add/Remove functions
def add_app():
    app_name = new_app_entry.get().strip()
    if not app_name.lower().endswith(".exe"):
        mb.showerror("Invalid App Name", 'You must use a correct executable name: "app.exe"')
        return
    if app_name and app_name not in config["apps"]:
        config["apps"].append(app_name)
        save_config(config)
        refresh_listbox()
        new_app_entry.delete(0, "end")

def remove_app():
    app_name = new_app_entry.get().strip()
    if app_name in config["apps"]:
        config["apps"].remove(app_name)
        save_config(config)
        refresh_listbox()
        new_app_entry.delete(0, "end")

ctk.CTkButton(entry_frame, text="Add", command=add_app).pack(side="left", padx=5)
ctk.CTkButton(entry_frame, text="Remove", command=remove_app).pack(side="left", padx=5)

# --------------------
# Popup for Running Apps
# --------------------
def open_running_apps_popup():
    popup = ctk.CTkToplevel(app)
    popup.title("Add Running App")
    popup.geometry("350x150")
    popup.resizable(False, False)

    label = ctk.CTkLabel(popup, text="Select a Running App:")
    label.pack(pady=10)

    running_var = ctk.StringVar()
    running_combo = ctk.CTkComboBox(popup, values=get_running_exes(), variable=running_var, width=250)
    running_combo.pack(pady=10)

    def add_selected():
        selected = running_combo.get()
        if selected and selected not in config["apps"]:
            config["apps"].append(selected)
            save_config(config)
            refresh_listbox()
        popup.destroy()

    ctk.CTkButton(popup, text="Add Selected App", command=add_selected).pack(pady=10)

ctk.CTkButton(app, text="Add Running App...", command=open_running_apps_popup).pack(pady=10)

# --------------------
# Start in Background Toggle
# --------------------
def toggle_start_in_background():
    config["start_in_background"] = start_bg_var.get()
    save_config(config)

start_bg_var = ctk.BooleanVar(value=config.get("start_in_background", False))
ctk.CTkCheckBox(app, text="Start in Background", variable=start_bg_var,
                 command=toggle_start_in_background).pack(pady=10)

# --------------------
# Run on Startup Toggle
# --------------------
startup_folder = os.path.join(
    os.environ['APPDATA'],
    r"Microsoft\Windows\Start Menu\Programs\Startup"
)
shortcut_path = os.path.join(startup_folder, "MuteNinja.lnk")
current_exe = sys.executable  # path to current running exe

def set_run_on_startup(enabled: bool):
    pythoncom.CoInitialize()
    shell = win32com.client.Dispatch("WScript.Shell")
    
    if enabled:
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = current_exe
        shortcut.WorkingDirectory = os.path.dirname(current_exe)
        shortcut.IconLocation = current_exe
        shortcut.save()
    else:
        if os.path.exists(shortcut_path):
            os.remove(shortcut_path)

run_startup_var = ctk.BooleanVar(value=os.path.exists(shortcut_path))
def toggle_run_on_startup():
    set_run_on_startup(run_startup_var.get())

ctk.CTkCheckBox(app, text="Run on Startup", variable=run_startup_var,
                command=toggle_run_on_startup).pack(pady=10)

# --------------------
# Safe Quit Method (main thread safe)
# --------------------
def safe_quit():
    def _quit():
        overlay.hide()
        keyboard.unhook_all()
        if app.winfo_exists():
            app.destroy()
        sys.exit(0)
    app.after(0, _quit)

# --------------------
# System Tray Support
# --------------------
def create_image():
    image = Image.new('RGB', (64, 64), color='black')
    d = ImageDraw.Draw(image)
    d.text((18, 18), "M", fill='red')
    return image

def on_open(icon, item):
    app.after(0, app.deiconify)

def on_exit(icon, item):
    safe_quit()  # now safe from tray thread

def setup_tray():
    icon = pystray.Icon("MuteNinja", create_image(), "Mute Ninja",
                        menu=pystray.Menu(
                            pystray.MenuItem("Open Window", on_open),
                            pystray.MenuItem("Exit", on_exit)
                        ))
    icon.run()

# --------------------
# Override main window close
# --------------------
def on_closing():
    overlay.hide()
    app.withdraw()

app.protocol("WM_DELETE_WINDOW", on_closing)

# --------------------
# Quit Button
# --------------------
ctk.CTkButton(app, text="Quit", command=safe_quit).pack(pady=20)

# --------------------
# Start tray in daemon thread
# --------------------
threading.Thread(target=setup_tray, daemon=True).start()

# --------------------
# Start mainloop
# --------------------
app.mainloop()
