import json
import os
import threading
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path

APP_NAME = "LIA Desktop"
APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "LIA-Desktop"
APP_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_FILE = APP_DIR / "settings.json"
HISTORY_FILE = APP_DIR / "history.json"
DEFAULT_MODEL = "gemini-2.5-flash"

PERSONALITIES = {
    "Cercana": "Eres una asistente cercana, amable y natural. Conversa con calidez, escucha y adapta la longitud de tus respuestas.",
    "Profesional": "Eres una asistente profesional, clara y resolutiva. Prioriza la precisión, la estructura y las soluciones prácticas.",
    "Dulce y divertida": "Eres una asistente dulce, optimista, curiosa y con un toque de humor. No fuerces bromas y mantén la utilidad.",
    "Directa": "Responde de forma directa, breve y concreta. Evita relleno y ve al grano.",
    "Creativa": "Eres una asistente imaginativa y creativa. Propón ideas originales y desarrolla conceptos con claridad.",
    "Programadora": "Eres una ingeniera de software experta. Explica el código con precisión, detecta errores y ofrece soluciones ejecutables."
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
        self.root.geometry("1050x720")
        self.root.minsize(760, 560)
        self.root.configure(bg="#11101a")
        self.settings = load_json(SETTINGS_FILE, {})
        self.history = load_json(HISTORY_FILE, [])
        self.busy = False
        self.keyring = None
        try:
            import keyring
            self.keyring = keyring
        except Exception:
            pass
        self.api_key = self.get_saved_key()
        self.build_ui()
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
                return False
        return False

    def build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground="#242236", background="#242236", foreground="#f5f2ff")
        outer = tk.Frame(self.root, bg="#11101a")
        outer.pack(fill="both", expand=True, padx=18, pady=16)
        header = tk.Frame(outer, bg="#171525", padx=18, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="LIA", fg="#c8a7ff", bg="#171525", font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(header, text="DESKTOP  ·  TU ASISTENTE PERSONAL", fg="#aaa4bd", bg="#171525", font=("Segoe UI", 9)).pack(side="left", padx=14, pady=(8,0))
        tk.Button(header, text="⚙ Configuración", command=self.open_settings, bg="#302746", fg="white", activebackground="#493667", relief="flat", padx=14, pady=8).pack(side="right")
        body = tk.Frame(outer, bg="#11101a")
        body.pack(fill="both", expand=True, pady=(14,0))
        sidebar = tk.Frame(body, bg="#171525", width=225, padx=14, pady=14)
        sidebar.pack(side="left", fill="y", padx=(0,12))
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="PERSONALIDAD", fg="#c8a7ff", bg="#171525", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.personality_var = tk.StringVar(value=self.settings.get("personality", "Cercana"))
        self.personality_box = ttk.Combobox(sidebar, textvariable=self.personality_var, values=list(PERSONALITIES)+["Personalizada"], state="readonly")
        self.personality_box.pack(fill="x", pady=(8,10))
        self.personality_box.bind("<<ComboboxSelected>>", lambda _e: self.save_settings())
        tk.Button(sidebar, text="Editar personalidad", command=self.edit_personality, bg="#302746", fg="white", relief="flat", pady=8).pack(fill="x")
        tk.Frame(sidebar, bg="#39324b", height=1).pack(fill="x", pady=18)
        tk.Label(sidebar, text="MODELO", fg="#aaa4bd", bg="#171525", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.model_var = tk.StringVar(value=self.settings.get("model", DEFAULT_MODEL))
        tk.Entry(sidebar, textvariable=self.model_var, bg="#242236", fg="white", insertbackground="white", relief="flat").pack(fill="x", pady=(8,5), ipady=7)
        tk.Label(sidebar, text="Ej.: gemini-2.5-flash", fg="#817b91", bg="#171525", font=("Segoe UI", 8)).pack(anchor="w")
        tk.Frame(sidebar, bg="#39324b", height=1).pack(fill="x", pady=18)
        tk.Button(sidebar, text="＋ Nueva conversación", command=self.new_chat, bg="#7450a8", fg="white", activebackground="#8a62c2", relief="flat", pady=9).pack(fill="x")
        tk.Button(sidebar, text="Borrar historial", command=self.clear_history, bg="#302746", fg="#f1d9e5", relief="flat", pady=8).pack(fill="x", pady=(8,0))
        tk.Label(sidebar, text="La API Key se guarda en el almacén de credenciales de Windows cuando está disponible.", wraplength=190, justify="left", fg="#817b91", bg="#171525", font=("Segoe UI", 8)).pack(side="bottom", anchor="w")
        chat = tk.Frame(body, bg="#171525", padx=14, pady=14)
        chat.pack(side="left", fill="both", expand=True)
        self.transcript = tk.Text(chat, wrap="word", bg="#171525", fg="#eeeaf7", insertbackground="white", relief="flat", font=("Segoe UI", 10), padx=10, pady=10, state="disabled")
        self.transcript.pack(fill="both", expand=True)
        self.transcript.tag_configure("you", foreground="#d4b5ff", font=("Segoe UI", 10, "bold"))
        self.transcript.tag_configure("lia", foreground="#8ee0c1", font=("Segoe UI", 10, "bold"))
        self.transcript.tag_configure("body", foreground="#eeeaf7", spacing3=10)
        self.transcript.tag_configure("error", foreground="#ff9caa")
        bottom = tk.Frame(chat, bg="#171525")
        bottom.pack(fill="x", pady=(10,0))
        self.input = tk.Text(bottom, height=3, wrap="word", bg="#242236", fg="white", insertbackground="white", relief="flat", font=("Segoe UI", 10), padx=10, pady=9)
        self.input.pack(side="left", fill="both", expand=True)
        self.input.bind("<Control-Return>", lambda _e: self.send_message())
        self.send_btn = tk.Button(bottom, text="Enviar  ➤", command=self.send_message, bg="#7450a8", fg="white", activebackground="#8a62c2", relief="flat", padx=18, pady=10)
        self.send_btn.pack(side="right", padx=(10,0), fill="y")
        self.status = tk.StringVar(value="Configura tu API Key para empezar.")
        tk.Label(outer, textvariable=self.status, bg="#11101a", fg="#8f89a0", anchor="w", font=("Segoe UI", 8)).pack(fill="x", pady=(8,0))

    def current_personality(self):
        name = self.personality_var.get()
        if name == "Personalizada":
            return self.settings.get("custom_personality", "Eres una asistente útil, natural y honesta.")
        return PERSONALITIES.get(name, PERSONALITIES["Cercana"])

    def edit_personality(self):
        current = self.settings.get("custom_personality", "Eres una asistente útil, natural y honesta.")
        value = simpledialog.askstring("Personalidad personalizada", "Describe cómo debe comportarse la IA:", initialvalue=current, parent=self.root)
        if value:
            self.settings["custom_personality"] = value.strip()
            self.personality_var.set("Personalizada")
            self.save_settings()
            self.status.set("Personalidad personalizada guardada.")

    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Configuración de LIA")
        win.configure(bg="#171525")
        win.geometry("490x260")
        win.transient(self.root)
        tk.Label(win, text="API KEY DE GEMINI", bg="#171525", fg="#c8a7ff", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=20, pady=(20,8))
        key_var = tk.StringVar(value=self.api_key)
        entry = tk.Entry(win, textvariable=key_var, show="•", bg="#242236", fg="white", insertbackground="white", relief="flat")
        entry.pack(fill="x", padx=20, ipady=9)
        tk.Label(win, text="Consigue tu clave en aistudio.google.com. No la compartas.", bg="#171525", fg="#aaa4bd").pack(anchor="w", padx=20, pady=8)
        def save():
            key = key_var.get().strip()
            if not key:
                messagebox.showwarning("Falta la API Key", "Introduce tu API Key.", parent=win)
                return
            self.api_key = key
            if not self.save_key(key):
                messagebox.showwarning("No se pudo guardar de forma segura", "La clave queda en memoria hasta cerrar la aplicación. Comprueba que el almacén de credenciales de Windows esté disponible.", parent=win)
            self.save_settings()
            self.status.set("API Key configurada.")
            win.destroy()
        tk.Button(win, text="Guardar API Key", command=save, bg="#7450a8", fg="white", relief="flat", padx=18, pady=9).pack(anchor="e", padx=20, pady=18)

    def save_settings(self):
        self.settings["personality"] = self.personality_var.get()
        self.settings["model"] = self.model_var.get().strip() or DEFAULT_MODEL
        SETTINGS_FILE.write_text(json.dumps(self.settings, ensure_ascii=False, indent=2), encoding="utf-8")

    def persist_history(self):
        HISTORY_FILE.write_text(json.dumps(self.history[-100:], ensure_ascii=False, indent=2), encoding="utf-8")

    def refresh_chat(self):
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        for item in self.history:
            self.transcript.insert("end", ("TÚ\n" if item["role"] == "user" else "LIA\n"), "you" if item["role"] == "user" else "lia")
            self.transcript.insert("end", item["text"] + "\n\n", "body")
        self.transcript.configure(state="disabled")
        self.transcript.see("end")

    def append_chat(self, role, text):
        self.transcript.configure(state="normal")
        self.transcript.insert("end", ("TÚ\n" if role == "user" else "LIA\n"), "you" if role == "user" else "lia")
        self.transcript.insert("end", text + "\n\n", "body")
        self.transcript.configure(state="disabled")
        self.transcript.see("end")

    def new_chat(self):
        if self.busy:
            return
        self.history = []
        self.persist_history()
        self.refresh_chat()
        self.status.set("Nueva conversación.")

    def clear_history(self):
        if messagebox.askyesno("Borrar historial", "¿Quieres eliminar todo el historial guardado?"):
            self.new_chat()

    def send_message(self):
        if self.busy:
            return
        text = self.input.get("1.0", "end").strip()
        if not text:
            return
        if not self.api_key:
            messagebox.showinfo("Configura la API Key", "Abre Configuración e introduce tu API Key de Gemini.")
            self.open_settings()
            return
        self.input.delete("1.0", "end")
        self.history.append({"role": "user", "text": text})
        self.append_chat("user", text)
        self.persist_history()
        self.busy = True
        self.send_btn.configure(state="disabled", text="Pensando…")
        self.status.set("LIA está pensando…")
        threading.Thread(target=self.request_ai, daemon=True).start()

    def request_ai(self):
        try:
            contents = []
            for item in self.history[-24:]:
                contents.append({"role": "user" if item["role"] == "user" else "model", "parts": [{"text": item["text"]}]})
            body = {
                "systemInstruction": {"parts": [{"text": self.current_personality()}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.8, "maxOutputTokens": 2048}
            }
            model = self.model_var.get().strip() or DEFAULT_MODEL
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            data = json.dumps(body).encode("utf-8")
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key}, method="POST")
            with urllib.request.urlopen(req, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))
            answer = "".join(p.get("text", "") for p in result["candidates"][0]["content"]["parts"]).strip()
            if not answer:
                raise RuntimeError("El modelo ha devuelto una respuesta vacía.")
            self.history.append({"role": "model", "text": answer})
            self.persist_history()
            self.root.after(0, lambda: self.finish_response(answer, None))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:700]
            status_code = exc.code
            self.root.after(0, lambda d=detail, code=status_code: self.finish_response(None, f"Error de Gemini ({code}): {d}"))
        except Exception as exc:
            self.root.after(0, lambda e=str(exc): self.finish_response(None, e))

    def finish_response(self, answer, error):
        self.busy = False
        self.send_btn.configure(state="normal", text="Enviar  ➤")
        if error:
            self.status.set("No se ha podido obtener respuesta.")
            self.append_chat("model", "Error: " + error)
        else:
            self.append_chat("model", answer)
            self.status.set("Conectada · " + (self.model_var.get().strip() or DEFAULT_MODEL))

    def close(self):
        self.save_settings()
        self.persist_history()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = LiaDesktop(root)
    root.mainloop()
