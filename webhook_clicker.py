import json
import threading
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox

APP_TITLE = "Webhook Clicker"

class WebhookClicker(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("620x540")
        self.minsize(560, 500)
        self.configure(bg="#111318")
        self.busy = False
        self.show_url = False
        self._style()
        self._ui()

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TFrame", background="#111318")
        s.configure("TLabel", background="#111318", foreground="#e8eaf0", font=("Segoe UI", 10))
        s.configure("Muted.TLabel", foreground="#9ba3b4", font=("Segoe UI", 9))
        s.configure("TEntry", fieldbackground="#20242e", foreground="#f4f5f8", insertcolor="white", bordercolor="#343a49", padding=10)
        s.configure("TButton", font=("Segoe UI Semibold", 10), padding=10)
        s.configure("Send.TButton", background="#5865f2", foreground="white", borderwidth=0)
        s.map("Send.TButton", background=[("active", "#4752c4"), ("disabled", "#353b62")])

    def _ui(self):
        root = ttk.Frame(self, padding=26)
        root.pack(fill="both", expand=True)
        ttk.Label(root, text="DISCORD WEBHOOK", foreground="#9ba8ff", font=("Segoe UI Semibold", 9)).pack(anchor="w")
        ttk.Label(root, text="Webhook Clicker", font=("Segoe UI Semibold", 25)).pack(anchor="w", pady=(4, 3))
        ttk.Label(root, text="Envía un mensaje cada vez que pulses el botón.", style="Muted.TLabel").pack(anchor="w", pady=(0, 24))
        ttk.Label(root, text="URL de la webhook").pack(anchor="w", pady=(0, 7))
        urlrow = ttk.Frame(root)
        urlrow.pack(fill="x", pady=(0, 18))
        self.url = tk.StringVar()
        self.url_entry = ttk.Entry(urlrow, textvariable=self.url, show="•")
        self.url_entry.pack(side="left", fill="x", expand=True)
        self.toggle = ttk.Button(urlrow, text="Mostrar", command=self.toggle_url)
        self.toggle.pack(side="left", padx=(8, 0))
        ttk.Label(root, text="Mensaje que se enviará en cada click").pack(anchor="w", pady=(0, 7))
        self.message = tk.Text(root, height=7, wrap="word", bg="#20242e", fg="#f4f5f8", insertbackground="white", relief="flat", padx=12, pady=10, font=("Segoe UI", 10), highlightthickness=1, highlightbackground="#343a49", highlightcolor="#5865f2")
        self.message.pack(fill="both", expand=True)
        self.message.insert("1.0", "Hola desde Webhook Clicker!")
        self.send_btn = ttk.Button(root, text="ENVIAR MENSAJE", style="Send.TButton", command=self.send_click)
        self.send_btn.pack(fill="x", pady=(20, 10))
        self.status = ttk.Label(root, text="Listo. Cada click enviará un mensaje.", style="Muted.TLabel")
        self.status.pack(anchor="center")
        ttk.Label(root, text="Trata la URL de tu webhook como una contraseña. No la compartas.", style="Muted.TLabel").pack(anchor="center", pady=(17, 0))

    def toggle_url(self):
        self.show_url = not self.show_url
        self.url_entry.configure(show="" if self.show_url else "•")
        self.toggle.configure(text="Ocultar" if self.show_url else "Mostrar")

    def send_click(self):
        if self.busy:
            return
        url = self.url.get().strip()
        msg = self.message.get("1.0", "end-1c").strip()
        if not url.startswith(("https://discord.com/api/webhooks/", "https://discordapp.com/api/webhooks/")):
            messagebox.showerror("Webhook no válida", "Pega una URL válida de webhook de Discord.")
            return
        if not msg:
            messagebox.showerror("Mensaje vacío", "Escribe el mensaje que quieres enviar.")
            return
        if len(msg) > 2000:
            messagebox.showerror("Mensaje demasiado largo", "Discord permite hasta 2000 caracteres por mensaje.")
            return
        self.busy = True
        self.send_btn.configure(state="disabled")
        self.status.configure(text="Enviando…")
        threading.Thread(target=self._post, args=(url, msg), daemon=True).start()

    def _post(self, url, msg):
        try:
            payload = json.dumps({"content": msg}, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "User-Agent": "WebhookClicker/1.0"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as response:
                code = response.status
            self.after(0, self._done, True, f"✓ Mensaje enviado correctamente (HTTP {code}).")
        except urllib.error.HTTPError as e:
            self.after(0, self._done, False, f"Discord respondió HTTP {e.code}. Revisa la URL o los permisos.")
        except Exception as e:
            self.after(0, self._done, False, f"No se pudo enviar: {e}")

    def _done(self, ok, text):
        self.busy = False
        self.send_btn.configure(state="normal")
        self.status.configure(text=text, foreground="#79d69a" if ok else "#ff8585")

if __name__ == "__main__":
    WebhookClicker().mainloop()
