import cv2
import numpy as np
import mss
import pyautogui
import threading
import time
import tkinter as tk
from PIL import Image, ImageTk

# ==============================
# CONFIG AREA DETEKSI
# ==============================
monitor = {"top": 370, "left": 820, "width": 300, "height": 110}
fish_bar_area = {"top": 100, "left": 550, "width": 820, "height": 70}
progress_bar_area = {"top": 185, "left": 1180, "width": 40, "height": 40}

lower_green = np.array([40, 120, 120])
upper_green = np.array([90, 255, 255])

# Global Variables
running = False
is_minigame_active = False  
show_monitor = False  
cooldown = 0.5
last_press = 0

# ==============================
# HELPER: CONVERT CV2 TO TKINTER
# ==============================
def convert_to_imgtk(cv_img, max_width=280):
    """Mengubah gambar OpenCV menjadi format yang bisa ditampilkan Tkinter"""
    h, w = cv_img.shape[:2]
    # Resize gambar agar muat di dalam floating window (lebar max 280px)
    scale = max_width / w
    new_w, new_h = int(w * scale), int(h * scale)
    resized = cv2.resize(cv_img, (new_w, new_h))
    
    # Convert BGR (OpenCV) ke RGB (Pillow/Tkinter)
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(rgb)
    return ImageTk.PhotoImage(image=img)

# ==============================
# DETECTION LOOP
# ==============================
def detection_loop():
    global last_press, is_minigame_active

    with mss.mss() as sct:
        while True:
            # ---------------------------------------------------------
            # 1. TAMPILKAN MONITOR DI DALAM UI (Jika tombol ditekan)
            # ---------------------------------------------------------
            if show_monitor:
                strike_img = np.array(sct.grab(monitor))
                fish_img = np.array(sct.grab(fish_bar_area))
                prog_img = np.array(sct.grab(progress_bar_area))

                # Beri kotak warna agar jelas
                cv2.rectangle(strike_img, (0,0), (monitor["width"], monitor["height"]), (0,255,0), 2)
                cv2.rectangle(fish_img, (0,0), (fish_bar_area["width"], fish_bar_area["height"]), (255,0,0), 2)
                cv2.rectangle(prog_img, (0,0), (progress_bar_area["width"], progress_bar_area["height"]), (0,0,255), 2)

                # Convert ke format Tkinter PhotoImage
                strike_tk = convert_to_imgtk(strike_img)
                fish_tk = convert_to_imgtk(fish_img)
                prog_tk = convert_to_imgtk(prog_img)

                # Lempar gambar ke thread utama (UI) untuk di-update
                root.after(0, update_monitors_ui, strike_tk, fish_tk, prog_tk)

            # Istirahatkan CPU jika bot tidak jalan dan monitor mati
            if not running and not show_monitor:
                time.sleep(0.1)
                continue

            # ---------------------------------------------------------
            # 2. LOGIKA BOT UTAMA
            # ---------------------------------------------------------
            if running:
                if not is_minigame_active:
                    # STATE: NUNGGU STRIKE
                    screenshot = sct.grab(monitor)
                    frame = np.array(screenshot)

                    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                    mask = cv2.inRange(hsv, lower_green, upper_green)
                    green_pixels = cv2.countNonZero(mask)

                    if green_pixels > 120:
                        root.after(0, update_strike_label, "STRIKE DETECTED!", "green")
                        if time.time() - last_press > cooldown:
                            pyautogui.press("space")
                            last_press = time.time()
                            
                            is_minigame_active = True 
                            root.after(0, update_strike_label, "PLAYING MINIGAME...", "blue")
                            time.sleep(1) # Jeda sebelum bar minigame muncul
                    else:
                        root.after(0, update_strike_label, "WAITING STRIKE...", "orange")

                else:
                    # STATE: MAIN MINIGAME
                    # fish_bar = np.array(sct.grab(fish_bar_area))
                    # progress_bar = np.array(sct.grab(progress_bar_area))
                    
                    # --- LOGIKA TARIK IKAN DITULIS DI SINI ---
                    time.sleep(5) 
                    is_minigame_active = False 

            time.sleep(0.03)

# ==============================
# UI CONTROL & UPDATE
# ==============================
def update_strike_label(text, color):
    strike_label.config(text=text, fg=color)

def update_monitors_ui(strike_tk, fish_tk, prog_tk):
    """Fungsi untuk mengganti gambar di dalam floating window"""
    lbl_strike_mon.imgtk = strike_tk
    lbl_strike_mon.configure(image=strike_tk)
    
    lbl_fish_mon.imgtk = fish_tk
    lbl_fish_mon.configure(image=fish_tk)
    
    lbl_prog_mon.imgtk = prog_tk
    lbl_prog_mon.configure(image=prog_tk)

def start_bot():
    global running
    running = True
    status_label.config(text="Status: RUNNING", fg="green")

def pause_bot():
    global running
    running = False
    status_label.config(text="Status: PAUSED", fg="red")

def toggle_monitor():
    """Fungsi untuk memunculkan/menyembunyikan frame monitor"""
    global show_monitor
    show_monitor = not show_monitor
    
    if show_monitor:
        # Tampilkan Frame Monitor & Perbesar Window
        root.geometry("320x650")
        monitor_frame.pack(pady=10, fill="both", expand=True)
        btn_monitor.config(text="SEMBUNYIKAN MONITOR", bg="#ffcfba")
    else:
        # Sembunyikan Frame Monitor & Perkecil Window
        monitor_frame.pack_forget()
        root.geometry("320x250")
        btn_monitor.config(text="TAMPILKAN MONITOR", bg="#9cdbff")

# ==============================
# FLOATING WINDOW (GUI)
# ==============================
root = tk.Tk()
root.title("Fishing Bot")
root.geometry("320x250") # Ukuran default saat monitor disembunyikan
root.attributes("-topmost", True)

# --- PANEL ATAS (KONTROL) ---
control_frame = tk.Frame(root)
control_frame.pack(pady=5)

status_label = tk.Label(control_frame, text="Status: PAUSED", fg="red", font=("Helvetica", 12, "bold"))
status_label.pack()

strike_label = tk.Label(control_frame, text="WAITING STRIKE", fg="orange", font=("Helvetica", 10))
strike_label.pack(pady=2)

btn_frame = tk.Frame(control_frame)
btn_frame.pack(pady=5)

play_button = tk.Button(btn_frame, text="PLAY", command=start_bot, width=10, bg="#a8e6cf")
play_button.pack(side="left", padx=5)

pause_button = tk.Button(btn_frame, text="PAUSE", command=pause_bot, width=10, bg="#ff8b94")
pause_button.pack(side="left", padx=5)

btn_monitor = tk.Button(control_frame, text="TAMPILKAN MONITOR", command=toggle_monitor, width=25, bg="#9cdbff", font=("Helvetica", 9, "bold"))
btn_monitor.pack(pady=10)

# --- PANEL BAWAH (MONITOR KAMERA) ---
# Frame ini awalnya disembunyikan (pack_forget)
monitor_frame = tk.Frame(root, bg="#2e2e2e")

tk.Label(monitor_frame, text="Area Strike", fg="white", bg="#2e2e2e").pack()
lbl_strike_mon = tk.Label(monitor_frame, bg="black")
lbl_strike_mon.pack(pady=2)

tk.Label(monitor_frame, text="Fish Bar", fg="white", bg="#2e2e2e").pack()
lbl_fish_mon = tk.Label(monitor_frame, bg="black")
lbl_fish_mon.pack(pady=2)

tk.Label(monitor_frame, text="Progress Bar", fg="white", bg="#2e2e2e").pack()
lbl_prog_mon = tk.Label(monitor_frame, bg="black")
lbl_prog_mon.pack(pady=2)

# ==============================
# THREAD START
# ==============================
thread = threading.Thread(target=detection_loop, daemon=True)
thread.start()

root.mainloop()