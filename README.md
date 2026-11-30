# L-a

Un pequeño universo para conversar, pensar y construir proyectos.

## Incluye
- **Charla general y por proyecto:** las conversaciones se guardan separadas para no mezclar contextos.
- **Memoria consultable:** busca palabras y recupera coincidencias entre notas, tareas, recuerdos y mensajes anteriores.
- **Continuidad del proyecto:** vista de actividad reciente, notas, tareas y botón para volver a hablar del proyecto.
- **Respaldo:** exporta e importa los datos como JSON desde Trabajo.
- **Persistencia local:** todo se guarda en localStorage del navegador.

## Limitaciones importantes
Esta versión todavía **no tiene conectado un modelo de IA**. El buscador de memoria recupera coincidencias por palabras; no comprende semánticamente ni genera respuestas. La memoria no se sincroniza entre dispositivos. Exporta respaldos periódicos desde Trabajo.

La personalidad del personaje debe permanecer integrada en su comportamiento, no convertirse en un ajuste del usuario.

## Ejecutar
Abre index.html o publica el repositorio con GitHub Pages. Google Fonts requiere conexión; hay fuentes de respaldo.

## Próximas piezas
1. Conectar un motor conversacional compatible con el entorno elegido.
2. Entregar al modelo el resumen y recuerdos relevantes del proyecto antes de cada respuesta.
3. Crear resúmenes automáticos de continuidad y gestión de archivos por proyecto.
4. Añadir cifrado/sincronización si se decide incorporar almacenamiento remoto.
