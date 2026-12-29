# LIA Desktop

Aplicación de escritorio para Windows con chat de IA conectado a Google Gemini mediante tu propia API Key.

## Características
- Chat de escritorio con interfaz oscura violeta.
- API Key propia de Gemini.
- Selector de personalidad: Cercana, Profesional, Dulce y divertida, Directa, Creativa y Programadora.
- Personalidad personalizada editable.
- Modelo configurable.
- Historial local de conversaciones.
- Guarda la API Key en el almacén de credenciales del sistema mediante keyring cuando está disponible.
- No necesita servidor propio.

## Crear el EXE
En Windows instala Python 3.12 y ejecuta `build.bat`. El ejecutable aparece en `dist/LIA-Desktop.exe`.

También puedes ejecutar el workflow **Build Windows EXE** en GitHub Actions y descargar el artefacto `LIA-Desktop-Windows`.

## Primer inicio
1. Abre LIA-Desktop.exe.
2. Pulsa Configuración e introduce tu API Key de Gemini.
3. Elige una personalidad y modelo.
4. Escribe y pulsa Enviar. Ctrl+Enter también envía.

Obtén la API Key en https://aistudio.google.com/apikey.

La API Key nunca debe publicarse en GitHub ni compartirse. El historial y los ajustes se guardan localmente en `%APPDATA%\LIA-Desktop`.

## Privacidad
Las conversaciones se envían a Google Gemini para generar respuestas. El historial se conserva localmente. La clave se guarda mediante el almacén de credenciales del sistema si está disponible; si no, se mantiene solo en memoria durante esa sesión.
