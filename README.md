# L-a

Un pequeño universo para conversar, pensar y construir proyectos.

## IA conversacional local
- Usa **Qwen2.5-0.5B-Instruct** mediante Transformers.js y ONNX Runtime Web.
- No requiere clave API, tarjeta ni suscripción.
- El modelo se descarga la primera vez que envías un mensaje (la variante cuantizada ocupa aproximadamente 786 MB) y el navegador puede conservarlo en caché.
- La generación se ejecuta localmente en el dispositivo mediante WASM/CPU. Tus mensajes no se envían a un servidor de inferencia.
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
El modelo admite varios idiomas, incluido español, pero es pequeño y sus respuestas son menos capaces que las de modelos grandes. **4 GB de RAM es muy justo**: puede tardar bastante o fallar por falta de memoria. Cierra otras pestañas y programas pesados. La aplicación no tiene acceso automático a internet ni puede consultar información actualizada por sí sola.

La personalidad de L-a forma parte de su comportamiento y no es un ajuste del usuario.
