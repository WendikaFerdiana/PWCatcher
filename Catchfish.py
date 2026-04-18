import cv2
import numpy as np
import mss
import pyautogui
import threading
import time
import tkinter as tk
import ctypes 
from PIL import Image, ImageTk

# ==============================
# SETTING INSTAN PYAUTOGUI
# ==============================
pyautogui.PAUSE = 0  

# ==============================
# CONFIG AREA DETEKSI
# ==============================
monitor = {"top": 370, "left": 820, "width": 300, "height": 110}
fish_bar_area = {"top": 100, "left": 550, "width": 820, "height": 70}
progress_bar_area = {"top": 185, "left": 1190, "width": 40, "height": 40}
popup_area = {"top": 680, "left": 800, "width": 320, "height": 100}

# KOORDINAT KLIK LURE
lure_x = 850
lure_y = 600

# Warna Deteksi
lower_green = np.array([40, 120, 120])
upper_green = np.array([90, 255, 255])
lower_btn_green = np.array([35, 150, 150])
upper_btn_green = np.array([55, 255, 255])

# WARNA BARU: Orange untuk teks "FISH LOST!"
lower_orange = np.array([5, 150, 150])
upper_orange = np.array([25, 255, 255])

# Global Variables
running = False
show_monitor = False
is_minigame_active = False
last_ui_update = 0
holding_a = False
holding_d = False
last_press = 0

needs_to_throw_lure = False
last_active_time = 0 

# ==============================
# HELPER FUNCTIONS
# ==============================
def release_all_keys():
    global holding_a, holding_d
    if holding_a:
        pyautogui.keyUp('a')
        holding_a = False
    if holding_d:
        pyautogui.keyUp('d')
        holding_d = False

def convert_to_imgtk(cv_img, max_width=280):
    h, w = cv_img.shape[:2]
    scale = max_width / w
    new_w, new_h = int(w * scale), int(h * scale)
    resized = cv2.resize(cv_img, (new_w, new_h))
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(rgb)
    return ImageTk.PhotoImage(image=img)

def hardware_click(x, y):
    """Fungsi klik hardware-level yang 100% terbaca oleh game"""
    ctypes.windll.user32.SetCursorPos(x, y)
    time.sleep(0.1)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0) 
    time.sleep(0.1) 
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0) 

# ==============================
# DETECTION LOOP
# ==============================
def detection_loop():
    global last_press, is_minigame_active
    global holding_a, holding_d, last_ui_update, needs_to_throw_lure, last_active_time

    with mss.mss() as sct:
        while True:
            if not running:
                release_all_keys()
                time.sleep(0.1)
                continue

            frame_strike = np.array(sct.grab(monitor))
            frame_fish = np.array(sct.grab(fish_bar_area))
            frame_prog = np.array(sct.grab(progress_bar_area))
            frame_popup = np.array(sct.grab(popup_area))

            bracket_x = -1
            fish_x = -1

            # --- FASE 3: CEK POP-UP TAKE FISH / ITEM ---
            if not is_minigame_active and not needs_to_throw_lure:
                popup_hsv = cv2.cvtColor(frame_popup, cv2.COLOR_BGR2HSV)
                popup_mask = cv2.inRange(popup_hsv, lower_btn_green, upper_btn_green)
                
                if cv2.countNonZero(popup_mask) > 100:
                    M_btn = cv2.moments(popup_mask)
                    if M_btn["m00"] > 0:
                        btn_x = int(M_btn["m10"] / M_btn["m00"]) + popup_area["left"]
                        btn_y = int(M_btn["m01"] / M_btn["m00"]) + popup_area["top"]
                        
                        root.after(0, update_strike_label, "CLAIMING REWARD...", "green")
                        hardware_click(btn_x, btn_y) 
                        time.sleep(1.0) 
                        needs_to_throw_lure = True 
                        continue

            # --- FASE 0: LEMPAR UMPAN ---
            if needs_to_throw_lure and running:
                root.after(0, update_strike_label, "THROWING LURE...", "magenta")
                
                hardware_click(lure_x, lure_y)
                time.sleep(0.3)
                hardware_click(lure_x, lure_y)
                
                time.sleep(1.5) 
                needs_to_throw_lure = False
                last_press = time.time()
                continue

            if not is_minigame_active:
                # --- FASE 1: NUNGGU STRIKE ---
                hsv = cv2.cvtColor(frame_strike, cv2.COLOR_BGR2HSV)
                mask = cv2.inRange(hsv, lower_green, upper_green)
                if cv2.countNonZero(mask) > 120:
                    if time.time() - last_press > 0.5:
                        pyautogui.press("space")
                        last_press = time.time()
                        is_minigame_active = True
                        last_active_time = time.time()
                        
                        root.after(0, update_strike_label, "PLAYING MINIGAME...", "blue")
                        time.sleep(1)
                else:
                    root.after(0, update_strike_label, "WAITING STRIKE...", "orange")
            else:
                # --- FASE 2: MINIGAME (FISH BAR) ---
                hsv_fish = cv2.cvtColor(frame_fish, cv2.COLOR_BGR2HSV)
                
                # 1. CEK FISH LOST (Deteksi teks Orange)
                mask_orange = cv2.inRange(hsv_fish, lower_orange, upper_orange)
                if cv2.countNonZero(mask_orange) > 50:
                    release_all_keys()
                    is_minigame_active = False
                    needs_to_throw_lure = True # Langsung siap lempar lure
                    root.after(0, update_strike_label, "FISH LOST! RETRYING...", "red")
                    time.sleep(2) # Tunggu animasi teks hilang agar tidak klik dobel
                    continue

                # 2. CEK PROGRESS BAR (Kondisi Menang)
                prog_hsv = cv2.cvtColor(frame_prog, cv2.COLOR_BGR2HSV)
                prog_mask = cv2.inRange(prog_hsv, lower_green, upper_green)
                
                if cv2.countNonZero(prog_mask) > 15: 
                    release_all_keys()
                    pyautogui.press("space") 
                    is_minigame_active = False
                    root.after(0, update_strike_label, "WAITING POP-UP...", "magenta")
                    time.sleep(1.5) 
                    continue

                # 3. LOGIKA GERAKAN (Menjaga ikan di tengah)
                mask_bracket = cv2.inRange(hsv_fish, lower_green, upper_green)
                M_bracket = cv2.moments(mask_bracket)
                if M_bracket["m00"] > 0:
                    bracket_x = int(M_bracket["m10"] / M_bracket["m00"])
                    last_active_time = time.time()

                # TIMEOUT FAILSAFE (Jaga-jaga jika teks Fish Lost tidak terbaca / glitch)
                if time.time() - last_active_time > 3.5:
                    release_all_keys()
                    is_minigame_active = False
                    needs_to_throw_lure = True 
                    root.after(0, update_strike_label, "TIMEOUT! RETRYING...", "red")
                    time.sleep(1)
                    continue

                gray_fish = cv2.cvtColor(frame_fish, cv2.COLOR_BGR2GRAY)
                mask_dark = cv2.inRange(gray_fish, 0, 55) 
                mask_fish_combined = cv2.bitwise_or(mask_dark, mask_bracket)
                mask_fish_combined[0:15, :] = 0 
                mask_fish_combined[55:70, :] = 0

                contours, _ = cv2.findContours(mask_fish_combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if contours:
                    contours = sorted(contours, key=cv2.contourArea, reverse=True)
                    for cnt in contours:
                        area = cv2.contourArea(cnt)
                        if 40 < area < 5000: 
                            M_f = cv2.moments(cnt)
                            if M_f["m00"] > 0:
                                fish_x = int(M_f["m10"] / M_f["m00"])
                                break

                if bracket_x != -1 and fish_x != -1:
                    diff = fish_x - bracket_x
                    if diff > 8: 
                        if holding_a: pyautogui.keyUp('a'); holding_a = False
                        if not holding_d: pyautogui.keyDown('d'); holding_d = True
                    elif diff < -8: 
                        if holding_d: pyautogui.keyUp('d'); holding_d = False
                        if not holding_a: pyautogui.keyDown('a'); holding_a = True
                    else:
                        release_all_keys()

            if show_monitor and time.time() - last_ui_update > 0.05:
                if fish_x != -1:
                    cv2.drawMarker(frame_fish, (fish_x, 35), (0, 0, 255), cv2.MARKER_CROSS, 20, 3)
                if bracket_x != -1:
                    cv2.line(frame_fish, (bracket_x, 0), (bracket_x, 70), (0, 255, 0), 2)
                
                preview_strike = frame_strike.copy()
                cv2.rectangle(preview_strike, (0, 0), (monitor["width"], monitor["height"]), (0, 255, 0), 2)

                cv2.rectangle(preview_strike, 
                              (popup_area["left"] - monitor["left"], popup_area["top"] - monitor["top"]), 
                              (popup_area["left"] - monitor["left"] + popup_area["width"], popup_area["top"] - monitor["top"] + popup_area["height"]), 
                              (255, 255, 0), 1)

                root.after(0, update_monitors_ui, 
                           convert_to_imgtk(preview_strike), 
                           convert_to_imgtk(frame_fish), 
                           convert_to_imgtk(frame_prog))
                
                last_ui_update = time.time()

            time.sleep(0.01 if is_minigame_active else 0.03)

# ==============================
# UI FUNCTIONS
# ==============================
def update_strike_label(text, color):
    strike_label.config(text=text, fg=color)

def update_monitors_ui(s_tk, f_tk, p_tk):
    lbl_strike_mon.config(image=s_tk); lbl_strike_mon.image = s_tk
    lbl_fish_mon.config(image=f_tk); lbl_fish_mon.image = f_tk
    lbl_prog_mon.config(image=p_tk); lbl_prog_mon.image = p_tk

def start_bot():
    global running, needs_to_throw_lure
    running = True
    needs_to_throw_lure = True 
    status_label.config(text="Status: RUNNING", fg="green")

def pause_bot():
    global running
    running = False
    release_all_keys()
    status_label.config(text="Status: PAUSED", fg="red")

def toggle_monitor():
    global show_monitor
    show_monitor = not show_monitor
    if show_monitor:
        root.geometry("320x680")
        monitor_frame.pack(pady=10, fill="both", expand=True)
        btn_monitor.config(text="SEMBUNYIKAN MONITOR", bg="#ffcfba")
    else:
        monitor_frame.pack_forget()
        root.geometry("320x250")
        btn_monitor.config(text="TAMPILKAN MONITOR", bg="#9cdbff")

# ==============================
# UI LAYOUT
# ==============================
root = tk.Tk()
root.title("PW Fishing Bot")
root.geometry("320x250")
root.attributes("-topmost", True)

control_frame = tk.Frame(root)
control_frame.pack(pady=5)

status_label = tk.Label(control_frame, text="Status: PAUSED", fg="red", font=("Helvetica", 12, "bold"))
status_label.pack()

strike_label = tk.Label(control_frame, text="WAITING STRIKE...", fg="orange", font=("Helvetica", 10))
strike_label.pack(pady=2)

btn_frame = tk.Frame(control_frame)
btn_frame.pack(pady=5)

tk.Button(btn_frame, text="PLAY", command=start_bot, width=10, bg="#a8e6cf").pack(side="left", padx=5)
tk.Button(btn_frame, text="PAUSE", command=pause_bot, width=10, bg="#ff8b94").pack(side="left", padx=5)

btn_monitor = tk.Button(control_frame, text="TAMPILKAN MONITOR", command=toggle_monitor, width=25, bg="#9cdbff", font=("Helvetica", 9, "bold"))
btn_monitor.pack(pady=10)

monitor_frame = tk.Frame(root, bg="#2e2e2e")

tk.Label(monitor_frame, text="Area Strike", fg="white", bg="#2e2e2e").pack()
lbl_strike_mon = tk.Label(monitor_frame, bg="black"); lbl_strike_mon.pack(pady=2)

tk.Label(monitor_frame, text="Fish Bar", fg="white", bg="#2e2e2e").pack()
lbl_fish_mon = tk.Label(monitor_frame, bg="black"); lbl_fish_mon.pack(pady=2)

tk.Label(monitor_frame, text="Progress Bar", fg="white", bg="#2e2e2e").pack()
lbl_prog_mon = tk.Label(monitor_frame, bg="black"); lbl_prog_mon.pack(pady=2)

threading.Thread(target=detection_loop, daemon=True).start()
root.mainloop()