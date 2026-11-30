# L-a

Un espacio para conversar, pensar y construir proyectos con una interfaz violeta de cristal translúcido.

## IA en línea
- La página ya no descarga ni ejecuta un modelo en tu PC.
- Las respuestas se generan en la nube con **Cloudflare Workers AI**, usando el modelo multilingüe **GLM-4.7-Flash**.
- El navegador envía los mensajes a una función de Cloudflare Pages; la función llama al modelo sin exponer claves privadas en el código público.
- Cloudflare ofrece una cuota gratuita diaria de Workers AI, sujeta a límites y disponibilidad. No es un servicio ilimitado.
- Para usarlo hay que publicar el sitio en Cloudflare Pages y activar la vinculación **Workers AI**. GitHub Pages por sí solo no ejecuta funciones de servidor.

## Publicación
1. Importa este repositorio en Cloudflare Pages: https://dash.cloudflare.com/
2. Selecciona **Workers & Pages → Create → Pages → Connect to Git** y el repositorio `Laky912/L-a`.
3. Deja el comando de compilación vacío y usa `.` como directorio de salida.
4. En la configuración del proyecto, abre **Settings → Functions → Workers AI** y añade el binding con el nombre exacto `AI`.
5. Guarda y vuelve a desplegar. La función está en `functions/api/chat.js` y el binding se declara también en `wrangler.toml`.

## Memoria y proyectos
- Charla general y conversaciones separadas por proyecto.
- L-a recibe el contexto del proyecto, notas, tareas y recuerdos coincidentes para responder.
- Buscador local de recuerdos.
- Respaldo JSON para exportar e importar los datos.
- Por ahora, la memoria y proyectos se guardan en el navegador de cada dispositivo. No se sincronizan automáticamente entre equipos ni se envían a la nube como memoria persistente.

## Privacidad y límites
Los mensajes que envías para generar respuestas se procesan en Cloudflare Workers AI. No se ejecuta inferencia en tu computadora. La memoria local no se comparte automáticamente con otros dispositivos. La cuota gratuita y los modelos disponibles pueden cambiar; si se agota la cuota, la IA dejará de responder hasta que se restablezca o se configure otro plan.

La personalidad de L-a forma parte de su comportamiento y no es un ajuste del usuario.
