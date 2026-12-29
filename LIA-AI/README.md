# LIA AI para Discord

Bot de Discord en Python conectado a Gemini, con recuerdos globales explícitos y contexto reciente separado por canal.

## Requisitos

- Python 3.10 o superior.
- Una aplicación y un bot creados en Discord Developer Portal.
- Una clave de Gemini API de Google AI Studio.

## Instalación local

1. En Discord Developer Portal, crea una aplicación, añade un Bot y copia su token.
2. En **Bot > Privileged Gateway Intents**, activa **Message Content Intent**.
3. En **OAuth2 > URL Generator**, marca `bot` y `applications.commands`; concede permisos para ver canales, enviar mensajes, leer el historial y usar comandos slash.
4. Descarga esta carpeta y ejecuta:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

5. Copia `.env.example` como `.env` y añade tus claves.
6. Inicia el bot:

```bash
python main.py
```

## Comandos

- Menciona a LIA o usa `!lia tu pregunta`.
- `/lia`: conversación mediante slash command.
- `/recordar`: guarda un dato en la memoria global compartida (requiere permiso Gestionar servidor).
- `/memoria`: consulta los recuerdos compartidos.
- `/olvidar`: elimina un recuerdo usando su número (requiere permiso Gestionar servidor).
- `!ayuda`: muestra los comandos.

## Cómo funciona la memoria

- Los recuerdos guardados con `/recordar` son globales y pueden aparecer en las respuestas a cualquier usuario que hable con esta instancia de LIA.
- El contexto de conversación reciente se mantiene separado por canal.
- La base de datos SQLite debe estar en un disco persistente. Si el alojamiento elimina los archivos locales al reiniciar, los recuerdos se perderán. Para producción conviene migrar a PostgreSQL.

**Privacidad:** no guardes contraseñas, tokens, datos personales sensibles ni información privada de terceros en la memoria global. Los recuerdos compartidos pueden ser utilizados por otros miembros del servidor.

## Variables de entorno

| Variable | Uso |
|---|---|
| `DISCORD_TOKEN` | Token del bot de Discord |
| `GEMINI_API_KEY` | Clave de Google AI Studio |
| `GEMINI_MODEL` | Modelo Gemini (por defecto `gemini-3.5-flash-lite`) |
| `BOT_PREFIX` | Prefijo de comandos (por defecto `!`) |
| `DATABASE_PATH` | Ruta de la base SQLite |

No subas nunca el archivo `.env` a GitHub.
