import json
import os
import threading
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path
from datetime import datetime

APP_NAME = "LIA Desktop"
APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "LIA-Desktop"
APP_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_FILE = APP_DIR / "settings.json"
HISTORY_FILE = APP_DIR / "history.json"
NOTES_FILE = APP_DIR / "notes.json"
DEFAULT_MODEL = "gemini-2.5-flash-lite"

BG = "#101116"
SIDEBAR = "#171920"
PANEL = "#1B1E27"
PANEL_ALT = "#222631"
BORDER = "#303542"
TEXT = "#F1F2F6"
MUTED = "#9A9EAA"
ACCENT = "#9275D8"
ACCENT_HOVER = "#A48BE5"
GREEN = "#75C9A4"
RED = "#E58B93"

PERSONALITIES = {
    "Cercana": "Eres una asistente cercana, amable y natural. Conversa con calidez y adapta la longitud de tus respuestas.",
    "Profesional": "Eres una asistente profesional, clara y resolutiva. Prioriza la precisión y las soluciones prácticas.",
    "Dulce y divertida": "Eres una asistente dulce, optimista, curiosa y con un toque de humor. No fuerces bromas.",
    "Directa": "Responde de forma directa, breve y concreta. Evita el relleno.",
    "Creativa": "Eres una asistente imaginativa y creativa. Propón ideas originales con claridad.",
    "Programadora": "Eres una ingeniera de software experta. Explica el código con precisión y ofrece soluciones ejecutables."
}

def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

class LiaDesktop:
    def __init__(self, root):
        self.root = root
        self.root.title("LIA Desktop")
        self.root.geometry("1180x780")
        self.root.minsize(850, 620)
        self.root.configure(bg=BG)
        self.settings = load_json(SETTINGS_FILE, {})
        self.history = load_json(HISTORY_FILE, [])
        self.notes = load_json(NOTES_FILE, [])
        self.busy = False
        self.offline_mode = bool(self.settings.get("offline_mode", False))
        self.keyring = None
        try:
            import keyring
            self.keyring = keyring
        except Exception:
            pass
        self.api_key = self.get_saved_key()
        self.page = "chat"
        self.build_ui()
        self.show_page("chat")
        self.refresh_chat()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def get_saved_key(self):
        if self.keyring:
            try:
                return self.keyring.get_password("LIA-Desktop", "gemini") or ""
            except Exception:
                pass
        return ""

    def save_key(self, key):
        if self.keyring:
            try:
                self.keyring.set_password("LIA-Desktop", "gemini", key)
                return True
            except Exception:
                pass
        return False

    def button(self, parent, text, command, primary=False, **kwargs):
        bg = ACCENT if primary else PANEL_ALT
        active = ACCENT_HOVER if primary else "#2D3340"
        return tk.Button(parent, text=text, command=command, bg=bg, fg="#FFFFFF",
                         activebackground=active, activeforeground="#FFFFFF",
                         relief="flat", bd=0, cursor="hand2", padx=14, pady=9,
                         font=("Segoe UI", 9, "bold" if primary else "normal"),
                         **kwargs)

    def label(self, parent, text, color=TEXT, size=10, bold=False, **kwargs):
        return tk.Label(parent, text=text, bg=kwargs.pop("bg", PANEL), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"), **kwargs)

    def build_ui(self):
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        self.sidebar = tk.Frame(self.root, bg=SIDEBAR, width=226)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        brand = tk.Frame(self.sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=22, pady=(24, 28))
        self.label(brand, "LIA", ACCENT_HOVER, 23, True, bg=SIDEBAR).pack(anchor="w")
        self.label(brand, "ASISTENTE PERSONAL", MUTED, 8, True, bg=SIDEBAR).pack(anchor="w", pady=(2, 0))

        self.label(self.sidebar, "ESPACIO DE TRABAJO", "#777D8B", 8, True, bg=SIDEBAR).pack(anchor="w", padx=20, pady=(0, 10))
        self.nav_buttons = {}
        for key, title in [("chat", "  Conversación"), ("notes", "  Notas"), ("history", "  Historial"), ("settings", "  Configuración")]:
            b = tk.Button(self.sidebar, text=title, anchor="w", command=lambda k=key: self.show_page(k),
                          bg=SIDEBAR, fg="#C9CBD3", activebackground=PANEL_ALT, activeforeground=TEXT,
                          relief="flat", bd=0, cursor="hand2", padx=18, pady=12,
                          font=("Segoe UI", 10))
            b.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[key] = b

        bottom = tk.Frame(self.sidebar, bg=SIDEBAR)
        bottom.pack(side="bottom", fill="x", padx=18, pady=20)
        tk.Frame(bottom, bg=BORDER, height=1).pack(fill="x", pady=(0, 14))
        self.connection_dot = tk.Label(bottom, text="●", fg=GREEN if not self.offline_mode else "#D6A45C", bg=SIDEBAR, font=("Segoe UI", 10))
        self.connection_dot.pack(side="left")
        self.connection_text = self.label(bottom, "Modo conectado" if not self.offline_mode else "Modo sin conexión", MUTED, 9, bg=SIDEBAR)
        self.connection_text.pack(side="left", padx=7)
        self.button(bottom, "Cambiar modo", self.toggle_offline).pack(fill="x", pady=(12, 0))

        self.main = tk.Frame(self.root, bg=BG)
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_rowconfigure(1, weight=1)
        self.main.grid_columnconfigure(0, weight=1)

        self.topbar = tk.Frame(self.main, bg=BG, height=76)
        self.topbar.grid(row=0, column=0, sticky="ew", padx=30)
        self.topbar.grid_propagate(False)
        self.page_title = self.label(self.topbar, "Conversación", TEXT, 16, True, bg=BG)
        self.page_title.pack(side="left", pady=23)
        self.top_status = self.label(self.topbar, "●  SIN CONEXIÓN" if self.offline_mode else "●  LISTA", "#D6A45C" if self.offline_mode else GREEN, 8, True, bg=BG)
        self.top_status.pack(side="right", pady=26)

        self.content = tk.Frame(self.main, bg=BG)
        self.content.grid(row=1, column=0, sticky="nsew", padx=30, pady=(0, 24))
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

    def clear_content(self):
        for child in self.content.winfo_children():
            child.destroy()

    def show_page(self, page):
        self.page = page
        titles = {"chat": "Conversación", "notes": "Notas", "history": "Historial", "settings": "Configuración"}
        self.page_title.configure(text=titles[page])
        for key, btn in self.nav_buttons.items():
            btn.configure(bg=PANEL_ALT if key == page else SIDEBAR,
                          fg=ACCENT_HOVER if key == page else "#C9CBD3")
        self.clear_content()
        if page == "chat":
            self.build_chat_page()
        elif page == "notes":
            self.build_notes_page()
        elif page == "history":
            self.build_history_page()
        else:
            self.build_settings_page()

    def build_chat_page(self):
        shell = tk.Frame(self.content, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        shell.grid(row=0, column=0, sticky="nsew")
        shell.grid_rowconfigure(1, weight=1)
        shell.grid_columnconfigure(0, weight=1)

        head = tk.Frame(shell, bg=PANEL, padx=22, pady=16)
        head.grid(row=0, column=0, sticky="ew")
        self.label(head, "Tu espacio de conversación", TEXT, 11, True).pack(side="left")
        self.label(head, "Las conversaciones se guardan en este dispositivo", MUTED, 8).pack(side="right")
        tk.Frame(shell, bg=BORDER, height=1).grid(row=0, column=0, sticky="sew")

        transcript_wrap = tk.Frame(shell, bg=PANEL)
        transcript_wrap.grid(row=1, column=0, sticky="nsew", padx=18, pady=14)
        transcript_wrap.grid_rowconfigure(0, weight=1)
        transcript_wrap.grid_columnconfigure(0, weight=1)
        self.transcript = tk.Text(transcript_wrap, wrap="word", bg=PANEL, fg=TEXT, insertbackground=TEXT,
                                  relief="flat", bd=0, font=("Segoe UI", 10), padx=12, pady=10,
                                  state="disabled", spacing1=4, spacing3=10)
        self.transcript.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(transcript_wrap, orient="vertical", command=self.transcript.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.transcript.configure(yscrollcommand=scroll.set)
        self.transcript.tag_configure("you", foreground=ACCENT_HOVER, font=("Segoe UI", 9, "bold"))
        self.transcript.tag_configure("lia", foreground=GREEN, font=("Segoe UI", 9, "bold"))
        self.transcript.tag_configure("body", foreground=TEXT, lmargin1=2, lmargin2=2, spacing3=12)
        self.transcript.tag_configure("error", foreground=RED)
        self.transcript.tag_configure("welcome", foreground=MUTED, justify="center", spacing1=18, spacing3=18)

        composer = tk.Frame(shell, bg=PANEL, padx=18, pady=16)
        composer.grid(row=2, column=0, sticky="ew")
        tk.Frame(composer, bg=BORDER, height=1).pack(fill="x", pady=(0, 14))
        row = tk.Frame(composer, bg=PANEL)
        row.pack(fill="x")
        self.input = tk.Text(row, height=3, wrap="word", bg=PANEL_ALT, fg=TEXT, insertbackground=TEXT,
                             relief="flat", bd=0, font=("Segoe UI", 10), padx=13, pady=11)
        self.input.pack(side="left", fill="both", expand=True)
        self.input.bind("<Control-Return>", lambda _e: self.send_message())
        self.send_btn = self.button(row, "Enviar  ➤", self.send_message, primary=True)
        self.send_btn.pack(side="right", padx=(12, 0), fill="y")
        self.label(composer, "Intro para enviar  ·  Ctrl + Intro para nueva línea", MUTED, 8).pack(anchor="w", pady=(8, 0))

    def refresh_chat(self):
        if not hasattr(self, "transcript") or not self.transcript.winfo_exists():
            return
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        if not self.history:
            self.transcript.insert("end", "\n\nLIA\n", "lia")
            self.transcript.insert("end", "Hola. Estoy aquí para ayudarte. ¿Qué hacemos hoy?\n", "welcome")
        for item in self.history:
            role = item.get("role", "model")
            self.transcript.insert("end", ("TÚ\n" if role == "user" else "LIA\n"),
                                   "you" if role == "user" else "lia")
            self.transcript.insert("end", item.get("text", "") + "\n\n", "body")
        self.transcript.configure(state="disabled")
        self.transcript.see("end")

    def append_chat(self, role, text, error=False):
        self.transcript.configure(state="normal")
        self.transcript.insert("end", ("TÚ\n" if role == "user" else "LIA\n"),
                               "you" if role == "user" else "lia")
        self.transcript.insert("end", text + "\n\n", "error" if error else "body")
        self.transcript.configure(state="disabled")
        self.transcript.see("end")

    def current_personality(self):
        name = self.settings.get("personality", "Cercana")
        if name == "Personalizada":
            return self.settings.get("custom_personality", "Eres una asistente útil, natural y honesta.")
        return PERSONALITIES.get(name, PERSONALITIES["Cercana"])

    def local_reply(self, text):
        lower = text.lower().strip()
        if lower.startswith("nota:") or lower.startswith("guardar nota:"):
            note = text.split(":", 1)[1].strip()
            if note:
                self.notes.append({"text": note, "created": datetime.now().strftime("%d/%m/%Y %H:%M")})
                self.persist_notes()
                return "He guardado esa nota en este dispositivo. Puedes verla en la sección Notas."
        if lower in ("ver notas", "mis notas", "mostrar notas"):
            if not self.notes:
                return "Todavía no tienes notas guardadas. Escribe «nota:» seguido del texto para guardar una."
            return "Tus notas guardadas:\n" + "\n".join(f"• {n['text']}" for n in self.notes[-15:])
        if lower in ("ayuda", "/ayuda"):
            return "Estás en modo sin conexión. Puedo guardar notas con «nota: tu texto», mostrar tus notas con «ver notas» y conservar el historial local. Para respuestas generativas necesitas conexión con Gemini."
        if lower in ("hola", "buenas", "buenos días", "buenas tardes"):
            return "¡Hola! Estoy funcionando en modo local. Puedo ayudarte a guardar notas y consultar lo que hayas guardado."
        if lower in ("qué hora es", "que hora es", "hora"):
            return "La hora local de este equipo es " + datetime.now().strftime("%H:%M") + "."
        return "He recibido tu mensaje y lo he guardado en el historial local. En modo sin conexión no puedo consultar Gemini ni generar respuestas avanzadas. Puedes usar «nota: tu texto» para guardar información y «ver notas» para consultarla."

    def send_message(self):
        if self.busy:
            return
        text = self.input.get("1.0", "end").strip()
        if not text:
            return
        self.input.delete("1.0", "end")
        self.history.append({"role": "user", "text": text})
        self.persist_history()
        self.append_chat("user", text)
        if self.offline_mode or not self.api_key:
            answer = self.local_reply(text)
            self.history.append({"role": "model", "text": answer})
            self.persist_history()
            self.append_chat("model", answer)
            return
        self.busy = True
        self.send_btn.configure(state="disabled", text="Procesando…")
        self.top_status.configure(text="●  CONECTANDO", fg="#D6A45C")
        snapshot = list(self.history[-24:])
        api_key = self.api_key
        model = self.settings.get("model", DEFAULT_MODEL)
        personality = self.current_personality()
        threading.Thread(target=self.request_ai, args=(snapshot, api_key, model, personality), daemon=True).start()

    def request_ai(self, history, api_key, model, personality):
        try:
            contents = [{"role": "user" if x["role"] == "user" else "model",
                         "parts": [{"text": x["text"]}]} for x in history]
            body = {"systemInstruction": {"parts": [{"text": personality}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.8, "maxOutputTokens": 2048}}
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                         headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                                         method="POST")
            with urllib.request.urlopen(req, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))
            answer = "".join(p.get("text", "") for p in result["candidates"][0]["content"]["parts"]).strip()
            if not answer:
                raise RuntimeError("El modelo ha devuelto una respuesta vacía.")
            self.root.after(0, lambda a=answer: self.finish_response(a, None))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            self.root.after(0, lambda d=detail, c=exc.code: self.finish_response(None, f"Error de Gemini ({c}): {d}"))
        except Exception as exc:
            self.root.after(0, lambda e=str(exc): self.finish_response(None, e))

    def finish_response(self, answer, error):
        self.busy = False
        if answer:
            self.history.append({"role": "model", "text": answer})
            self.persist_history()
            self.append_chat("model", answer)
            self.top_status.configure(text="●  CONECTADA", fg=GREEN)
        else:
            message = "No se ha podido conectar con Gemini. Tu mensaje sigue guardado. Activa el modo sin conexión para seguir usando las funciones locales.\n" + (error or "")
            self.append_chat("model", message, error=True)
            self.top_status.configure(text="●  SIN CONEXIÓN", fg="#D6A45C")
        self.send_btn.configure(state="normal", text="Enviar  ➤")

    def toggle_offline(self):
        self.offline_mode = not self.offline_mode
        self.settings["offline_mode"] = self.offline_mode
        self.persist_settings()
        self.connection_dot.configure(fg="#D6A45C" if self.offline_mode else GREEN)
        self.connection_text.configure(text="Modo sin conexión" if self.offline_mode else "Modo conectado")
        self.top_status.configure(text="●  SIN CONEXIÓN" if self.offline_mode else "●  LISTA",
                                  fg="#D6A45C" if self.offline_mode else GREEN)
        if self.page == "chat":
            self.show_page("chat")

    def persist_history(self):
        HISTORY_FILE.write_text(json.dumps(self.history[-300:], ensure_ascii=False, indent=2), encoding="utf-8")

    def persist_notes(self):
        NOTES_FILE.write_text(json.dumps(self.notes, ensure_ascii=False, indent=2), encoding="utf-8")

    def persist_settings(self):
        SETTINGS_FILE.write_text(json.dumps(self.settings, ensure_ascii=False, indent=2), encoding="utf-8")

    def build_notes_page(self):
        wrap = tk.Frame(self.content, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        wrap.grid(row=0, column=0, sticky="nsew")
        wrap.grid_rowconfigure(1, weight=1)
        wrap.grid_columnconfigure(0, weight=1)
        head = tk.Frame(wrap, bg=PANEL, padx=22, pady=18)
        head.grid(row=0, column=0, sticky="ew")
        self.label(head, "Tus notas", TEXT, 13, True).pack(side="left")
        self.button(head, "＋ Nueva nota", self.add_note, primary=True).pack(side="right")
        self.notes_list = tk.Frame(wrap, bg=PANEL, padx=22, pady=8)
        self.notes_list.grid(row=1, column=0, sticky="nsew")
        self.render_notes()

    def render_notes(self):
        for w in self.notes_list.winfo_children():
            w.destroy()
        if not self.notes:
            self.label(self.notes_list, "Aún no hay notas. Crea una para guardar ideas en este dispositivo.", MUTED, 10, bg=PANEL).pack(anchor="w", pady=20)
        for i, note in enumerate(reversed(self.notes)):
            index = len(self.notes) - 1 - i
            card = tk.Frame(self.notes_list, bg=PANEL_ALT, padx=15, pady=12)
            card.pack(fill="x", pady=5)
            self.label(card, note.get("text", ""), TEXT, 10, bg=PANEL_ALT, wraplength=650, justify="left").pack(side="left", fill="x", expand=True, anchor="w")
            actions = tk.Frame(card, bg=PANEL_ALT)
            actions.pack(side="right")
            self.label(actions, note.get("created", ""), MUTED, 8, bg=PANEL_ALT).pack(pady=(0, 5))
            self.button(actions, "Eliminar", lambda ix=index: self.delete_note(ix)).pack()
    def add_note(self):
        value = simpledialog.askstring("Nueva nota", "¿Qué quieres guardar?", parent=self.root)
        if value and value.strip():
            self.notes.append({"text": value.strip(), "created": datetime.now().strftime("%d/%m/%Y %H:%M")})
            self.persist_notes()
            self.render_notes()
    def delete_note(self, index):
        if 0 <= index < len(self.notes):
            del self.notes[index]
            self.persist_notes()
            self.render_notes()

    def build_history_page(self):
        wrap = tk.Frame(self.content, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        wrap.grid(row=0, column=0, sticky="nsew")
        wrap.grid_rowconfigure(1, weight=1)
        wrap.grid_columnconfigure(0, weight=1)
        head = tk.Frame(wrap, bg=PANEL, padx=22, pady=18)
        head.grid(row=0, column=0, sticky="ew")
        self.label(head, "Historial de conversación", TEXT, 13, True).pack(side="left")
        self.button(head, "Borrar historial", self.clear_history).pack(side="right")
        body = tk.Frame(wrap, bg=PANEL, padx=22, pady=8)
        body.grid(row=1, column=0, sticky="nsew")
        count = len(self.history)
        self.label(body, f"{count} mensajes guardados localmente", MUTED, 9).pack(anchor="w", pady=(0, 12))
        preview = tk.Text(body, bg=PANEL_ALT, fg=TEXT, relief="flat", wrap="word", font=("Segoe UI", 9), padx=14, pady=12)
        preview.pack(fill="both", expand=True)
        for item in self.history[-100:]:
            preview.insert("end", ("TÚ\n" if item.get("role") == "user" else "LIA\n") + item.get("text", "") + "\n\n")
        preview.configure(state="disabled")

    def clear_history(self):
        if messagebox.askyesno("Borrar historial", "¿Quieres eliminar el historial guardado en este dispositivo?"):
            self.history = []
            self.persist_history()
            if self.page == "history":
                self.show_page("history")
            elif self.page == "chat":
                self.refresh_chat()

    def build_settings_page(self):
        wrap = tk.Frame(self.content, bg=PANEL, highlightthickness=1, highlightbackground=BORDER, padx=26, pady=24)
        wrap.grid(row=0, column=0, sticky="nsew")
        self.label(wrap, "Preferencias", TEXT, 15, True).pack(anchor="w")
        self.label(wrap, "Personaliza el comportamiento y la conexión de LIA.", MUTED, 9).pack(anchor="w", pady=(5, 22))

        self.label(wrap, "PERSONALIDAD", MUTED, 8, True).pack(anchor="w")
        self.personality_var = tk.StringVar(value=self.settings.get("personality", "Cercana"))
        combo = ttk.Combobox(wrap, textvariable=self.personality_var, values=list(PERSONALITIES) + ["Personalizada"], state="readonly", width=35)
        combo.pack(anchor="w", pady=(7, 10))
        self.button(wrap, "Editar personalidad personalizada", self.edit_personality).pack(anchor="w", pady=(0, 22))

        self.label(wrap, "MODELO DE GEMINI", MUTED, 8, True).pack(anchor="w")
        self.model_var = tk.StringVar(value=self.settings.get("model", DEFAULT_MODEL))
        tk.Entry(wrap, textvariable=self.model_var, bg=PANEL_ALT, fg=TEXT, insertbackground=TEXT,
                 relief="flat", width=42, font=("Segoe UI", 10)).pack(anchor="w", ipady=8, pady=(7, 5))
        self.label(wrap, "Predeterminado: gemini-2.5-flash-lite", MUTED, 8).pack(anchor="w", pady=(0, 22))

        self.label(wrap, "CONEXIÓN", MUTED, 8, True).pack(anchor="w")
        self.button(wrap, "Configurar API Key", self.open_api_key).pack(anchor="w", pady=(8, 8))
        self.button(wrap, "Guardar preferencias", self.save_preferences, primary=True).pack(anchor="w", pady=(12, 0))

    def save_preferences(self):
        self.settings["personality"] = self.personality_var.get()
        self.settings["model"] = self.model_var.get().strip() or DEFAULT_MODEL
        self.persist_settings()
        messagebox.showinfo("Preferencias", "Los cambios se han guardado.")

    def edit_personality(self):
        current = self.settings.get("custom_personality", "Eres una asistente útil, natural y honesta.")
        value = simpledialog.askstring("Personalidad personalizada", "Describe cómo debe comportarse LIA:",
                                       initialvalue=current, parent=self.root)
        if value and value.strip():
            self.settings["custom_personality"] = value.strip()
            self.settings["personality"] = "Personalizada"
            if hasattr(self, "personality_var"):
                self.personality_var.set("Personalizada")
            self.persist_settings()

    def open_api_key(self):
        win = tk.Toplevel(self.root)
        win.title("Conexión con Gemini")
        win.configure(bg=PANEL)
        win.geometry("500x250")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        self.label(win, "API KEY DE GEMINI", ACCENT_HOVER, 9, True, bg=PANEL).pack(anchor="w", padx=24, pady=(24, 9))
        key_var = tk.StringVar(value=self.api_key)
        entry = tk.Entry(win, textvariable=key_var, show="•", bg=PANEL_ALT, fg=TEXT,
                         insertbackground=TEXT, relief="flat", font=("Segoe UI", 10))
        entry.pack(fill="x", padx=24, ipady=10)
        self.label(win, "La clave se guarda en el almacén de credenciales de Windows si está disponible.", MUTED, 8, bg=PANEL, wraplength=440, justify="left").pack(anchor="w", padx=24, pady=12)
        def save():
            key = key_var.get().strip()
            if not key:
                messagebox.showwarning("Falta la API Key", "Introduce tu clave de Gemini.", parent=win)
                return
            self.api_key = key
            if not self.save_key(key):
                messagebox.showwarning("Almacenamiento no disponible", "La clave solo permanecerá en memoria hasta cerrar LIA.", parent=win)
            self.offline_mode = False
            self.settings["offline_mode"] = False
            self.persist_settings()
            self.toggle_connection_ui()
            win.destroy()
        self.button(win, "Guardar clave", save, primary=True).pack(anchor="e", padx=24, pady=12)

    def toggle_connection_ui(self):
        self.connection_dot.configure(fg=GREEN)
        self.connection_text.configure(text="Modo conectado")
        self.top_status.configure(text="●  LISTA", fg=GREEN)

    def close(self):
        self.settings["offline_mode"] = self.offline_mode
        self.persist_settings()
        self.persist_history()
        self.persist_notes()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = LiaDesktop(root)
    root.mainloop()
