import cv2
import numpy as np
import mss
import pyautogui
import threading
import time
import tkinter as tk
import ctypes 
import keyboard  # <-- Library baru untuk hotkey
from PIL import Image, ImageTk
import os
import sys
import subprocess

# ==============================
# SETTING INSTAN PYAUTOGUI
# ==============================
pyautogui.PAUSE = 0  

# ==============================
# GLOBAL VARIABLES & KOORDINAT
# ==============================
running = False
show_monitor = False
last_ui_update = 0

# KOORDINAT TETAP (FIXED)
FIXED_START_X = 755
FIXED_START_Y = 349
FIXED_SPACING_X = 97
FIXED_SPACING_Y = 92

equip_delay = 0.5       # Jeda waktu memuat item (saat tekan C atau Z)

# ==============================
# HELPER FUNCTIONS
# ==============================
def convert_to_imgtk(cv_img, max_width=350):
    h, w = cv_img.shape[:2]
    scale = max_width / w
    new_w, new_h = int(w * scale), int(h * scale)
    resized = cv2.resize(cv_img, (new_w, new_h))
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(rgb)
    return ImageTk.PhotoImage(image=img)

def hardware_click(x, y, button="left"):
    ctypes.windll.user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    if button == "left":
        ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
        time.sleep(0.05) 
        ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)

# ==============================
# PREVIEW LOOP (MONITOR)
# ==============================
def preview_loop():
    global last_ui_update
    with mss.mss() as sct:
        while True:
            if show_monitor:
                sx = FIXED_START_X
                sy = FIXED_START_Y
                spx = FIXED_SPACING_X
                spy = FIXED_SPACING_Y

                padding = 80
                monitor_area = {
                    "top": max(0, sy - padding),
                    "left": max(0, sx - padding),
                    "width": (spx * 4) + (padding * 2), 
                    "height": (spy * 1) + (padding * 2) 
                }
                
                try:
                    frame = np.array(sct.grab(monitor_area))
                    
                    for row in range(2): 
                        for col in range(5):
                            abs_x = sx + (col * spx)
                            abs_y = sy + (row * spy)
                            
                            rel_x = abs_x - monitor_area["left"]
                            rel_y = abs_y - monitor_area["top"]
                            
                            cv2.rectangle(frame, (rel_x - 15, rel_y - 15), (rel_x + 15, rel_y + 15), (0, 255, 0), 2)
                            cv2.circle(frame, (rel_x, rel_y), 3, (0, 0, 255), -1)

                    if time.time() - last_ui_update > 0.05:
                        img_tk = convert_to_imgtk(frame)
                        root.after(0, update_monitor_ui, img_tk)
                        last_ui_update = time.time()
                except Exception as e:
                    pass 

            time.sleep(0.05)

# ==============================
# FARMING LOOP MAIN LOGIC
# ==============================
def get_block_positions():
    positions = []
    for row in range(2):
        for col in range(5):
            positions.append((FIXED_START_X + (col * FIXED_SPACING_X), FIXED_START_Y + (row * FIXED_SPACING_Y)))
    return positions

def farming_loop():
    global running
    
    while True:
        if not running:
            time.sleep(0.1)
            continue

        try:
            positions = get_block_positions()
            
            current_hits = hits_var.get() 
            current_place_delay = place_delay_var.get()
            current_hit_delay = hit_delay_var.get()

            # --- FASE 1: EQUIP BLOCK & PLACE ---
            root.after(0, update_status, "Status: EQUIP BLOCK (C)", "blue")
            pyautogui.press('c')
            time.sleep(equip_delay) 

            root.after(0, update_status, f"Status: PLACING (Delay: {current_place_delay}s)", "magenta")
            for x, y in positions:
                if not running: break 
                hardware_click(x, y, button="left")
                time.sleep(current_place_delay)

            if not running: continue 

            # --- FASE 2: EQUIP ALAT PUKUL & BREAK ---
            root.after(0, update_status, "Status: EQUIP PICKAXE (Z)", "blue")
            pyautogui.press('z')
            time.sleep(equip_delay)

            root.after(0, update_status, f"Status: BREAKING ({current_hits} Hits)", "orange")
            for x, y in positions:
                if not running: break 
                
                for _ in range(current_hits):
                    if not running: break
                    hardware_click(x, y, button="left")
                    time.sleep(current_hit_delay)
            
            root.after(0, update_status, "Status: WAITING NEXT CYCLE", "grey")
            time.sleep(1)
            
        except Exception as e:
            print(f"Error dalam loop: {e}")
            time.sleep(1)

# ==============================
# UI & HOTKEY FUNCTIONS
# ==============================
def update_status(text, color):
    status_label.config(text=text, fg=color)

def update_monitor_ui(img_tk):
    lbl_monitor.config(image=img_tk)
    lbl_monitor.image = img_tk

def start_bot():
    global running
    running = True
    update_status("Status: RUNNING", "green")

def pause_bot():
    global running
    running = False
    update_status("Status: PAUSED", "red")

def toggle_play_pause():
    """Fungsi ini akan dipanggil setiap kali tombol P ditekan"""
    if running:
        root.after(0, pause_bot)
    else:
        root.after(0, start_bot)

def toggle_monitor():
    global show_monitor
    show_monitor = not show_monitor
    if show_monitor:
        root.geometry("350x580") # Layar sedikit dibesarkan
        monitor_frame.pack(pady=5, fill="both", expand=True)
        btn_monitor.config(text="SEMBUNYIKAN MONITOR", bg="#ffcfba")
    else:
        monitor_frame.pack_forget()
        root.geometry("300x370") # Kembali ke ukuran semula
        btn_monitor.config(text="TAMPILKAN MONITOR", bg="#9cdbff")

def return_to_menu():
    """Fungsi untuk kembali ke Menu Utama dan menutup bot ini"""
    global running
    running = False # Pastikan bot mati terlebih dahulu
    
    # Hapus hotkey agar tidak bentrok jika menu dibuka lagi nanti
    keyboard.unhook_all()
    
    # Cari path index.py (naik satu folder dari folder PWbreaker)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    menu_path = os.path.abspath(os.path.join(base_dir, "..", "index.py"))
    
    # Jalankan index.py jika file ada
    if os.path.exists(menu_path):
        subprocess.Popen([sys.executable, menu_path])
    
    # Tutup window bot Breakblock
    root.destroy()

# ==============================
# UI LAYOUT
# ==============================
root = tk.Tk()
root.title("PW Auto Farm")
root.geometry("300x370") # Ukuran awal disesuaikan untuk tombol baru
root.attributes("-topmost", True)

control_frame = tk.Frame(root)
control_frame.pack(pady=5)

status_label = tk.Label(control_frame, text="Status: PAUSED", fg="red", font=("Helvetica", 12, "bold"))
status_label.pack(pady=5)

# Teks instruksi Hotkey
tk.Label(control_frame, text="(Tekan 'P' untuk Play/Pause)", font=("Helvetica", 8, "italic"), fg="gray").pack()

# --- SETTING PENGATURAN BOT ---
setting_frame = tk.LabelFrame(control_frame, text="Pengaturan Bot", font=("Helvetica", 9, "bold"))
setting_frame.pack(pady=5, fill="x", padx=10)

tk.Label(setting_frame, text="Hit per Block:", font=("Helvetica", 9)).grid(row=0, column=0, padx=5, pady=2, sticky="w")
hits_var = tk.IntVar(value=3) 
tk.Spinbox(setting_frame, from_=1, to=20, textvariable=hits_var, width=6, font=("Helvetica", 9, "bold"), justify="center").grid(row=0, column=1, padx=5, pady=2)

tk.Label(setting_frame, text="Delay Pasang (detik):", font=("Helvetica", 9)).grid(row=1, column=0, padx=5, pady=2, sticky="w")
place_delay_var = tk.DoubleVar(value=0.5) 
tk.Spinbox(setting_frame, from_=0.1, to=5.0, increment=0.1, textvariable=place_delay_var, width=6, font=("Helvetica", 9, "bold"), justify="center").grid(row=1, column=1, padx=5, pady=2)

tk.Label(setting_frame, text="Delay Pukul (detik):", font=("Helvetica", 9)).grid(row=2, column=0, padx=5, pady=2, sticky="w")
hit_delay_var = tk.DoubleVar(value=0.5) 
tk.Spinbox(setting_frame, from_=0.1, to=5.0, increment=0.1, textvariable=hit_delay_var, width=6, font=("Helvetica", 9, "bold"), justify="center").grid(row=2, column=1, padx=5, pady=2)

# --- TOMBOL KONTROL ---
btn_frame = tk.Frame(control_frame)
btn_frame.pack(pady=10)

tk.Button(btn_frame, text="PLAY", command=start_bot, width=10, bg="#a8e6cf", font=("Helvetica", 10, "bold")).pack(side="left", padx=10)
tk.Button(btn_frame, text="PAUSE", command=pause_bot, width=10, bg="#ff8b94", font=("Helvetica", 10, "bold")).pack(side="left", padx=10)

# --- TOMBOL MONITOR & MENU ---
btn_monitor = tk.Button(control_frame, text="TAMPILKAN MONITOR", command=toggle_monitor, width=25, bg="#9cdbff", font=("Helvetica", 9, "bold"))
btn_monitor.pack(pady=5)

btn_menu = tk.Button(control_frame, text="🔙 KEMBALI KE MENU", command=return_to_menu, width=25, bg="#ffd166", font=("Helvetica", 9, "bold"))
btn_menu.pack(pady=5)

# --- MONITOR FRAME ---
monitor_frame = tk.Frame(root, bg="#2e2e2e")
tk.Label(monitor_frame, text="Live Grid Preview (10 Blocks)", fg="white", bg="#2e2e2e").pack()
lbl_monitor = tk.Label(monitor_frame, bg="black")
lbl_monitor.pack(pady=5)

# --- BINDING HOTKEY ---
# Mendaftarkan tombol 'p' ke fungsi toggle
keyboard.add_hotkey('p', toggle_play_pause)

# Jalankan Thread
threading.Thread(target=preview_loop, daemon=True).start()
threading.Thread(target=farming_loop, daemon=True).start()

root.mainloop()