# L-a

Un pequeño universo para conversar, pensar y construir proyectos.

## IA conversacional local
- Usa **SmolLM2-360M-Instruct** mediante Transformers.js en el navegador.
- No requiere clave API, tarjeta ni suscripción.
- El modelo se descarga la primera vez que envías un mensaje y el navegador puede conservarlo en caché.
- La generación se ejecuta localmente en el dispositivo (WASM/CPU). Tus mensajes no se envían a un servidor de inferencia.
- La primera descarga requiere internet. El uso posterior puede funcionar sin conexión si el navegador conservó todos los archivos del modelo.

## Memoria y proyectos
- Charla general y conversaciones separadas por proyecto.
- Antes de responder, L-a recibe el contexto del proyecto, notas, tareas y coincidencias de recuerdos.
- Memoria consultable por palabras.
- Respaldo JSON para exportar e importar los datos.
- Persistencia local en el navegador; no hay sincronización entre dispositivos.

## Ejecutar
Publica el repositorio con GitHub Pages o sirve la carpeta desde un servidor web local. Se necesita conexión la primera vez para cargar Transformers.js y descargar el modelo desde Hugging Face.

## Requisitos y límites
El modelo es pequeño para intentar funcionar en equipos modestos, pero **4 GB de RAM es muy justo**: puede tardar bastante, fallar por falta de memoria o producir respuestas sencillas. Cierra pestañas y programas pesados. La calidad y el español son más limitados que en modelos grandes. No es un servicio en la nube ni tiene acceso automático a internet.

La personalidad de L-a forma parte de su comportamiento y no es un ajuste del usuario.
