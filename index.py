import tkinter as tk
from tkinter import messagebox
import subprocess
import os
import sys

# ==============================
# FUNGSI UNTUK MENJALANKAN BOT
# ==============================
def launch_bot(folder_name, file_name):
    """
    Fungsi ini akan mencari path file secara otomatis dan 
    menjalankannya di window Python yang baru, lalu menutup menu utama.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    target_path = os.path.join(base_dir, folder_name, file_name)
    
    if os.path.exists(target_path):
        try:
            # Buka bot di window baru
            subprocess.Popen([sys.executable, target_path])
            
            # Tutup menu utama (index.py)
            root.destroy() 
            
        except Exception as e:
            messagebox.showerror("Error", f"Gagal menjalankan bot:\n{e}")
    else:
        messagebox.showerror(
            "File Tidak Ditemukan!", 
            f"Pastikan file berada di:\n{target_path}"
        )

def open_fishing_bot():
    launch_bot("PWCatcher", "Catchfish.py")

def open_farming_bot():
    launch_bot("PWbreaker", "Breakblock.py")

# ==============================
# UI LAYOUT MENU UTAMA
# ==============================
root = tk.Tk()
root.title("PW Bot Hub")
root.geometry("300x260")
root.attributes("-topmost", True) # Menjaga agar selalu di atas (sama seperti bot)

control_frame = tk.Frame(root)
control_frame.pack(pady=10)

title_label = tk.Label(control_frame, text="ANJAY NGECHEAT", font=("Helvetica", 14, "bold"))
title_label.pack(pady=5)

subtitle_label = tk.Label(control_frame, text="ANJAY PILIH : ", font=("Helvetica", 10))
subtitle_label.pack(pady=5)

btn_frame = tk.Frame(control_frame)
btn_frame.pack(pady=10)

# Tombol Auto Fishing
btn_fishing = tk.Button(
    btn_frame, 
    text="🎣 AUTO FISHING", 
    command=open_fishing_bot, 
    width=22, 
    height=2,
    bg="#9cdbff", 
    font=("Helvetica", 10, "bold")
)
btn_fishing.pack(pady=5)

# Tombol Auto Farming
btn_farming = tk.Button(
    btn_frame, 
    text="⛏️ AUTO BREAK BLOCK", 
    command=open_farming_bot, 
    width=22, 
    height=2,
    bg="#a8e6cf", 
    font=("Helvetica", 10, "bold")
)
btn_farming.pack(pady=5)

# Footer
footer_label = tk.Label(root, text="Selalu gunakan view ke-2 dari bawah", font=("Helvetica", 8, "italic"), fg="gray")
footer_label.pack(side="bottom", pady=10)

root.mainloop()