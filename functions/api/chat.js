export async function onRequestPost({ request, env }) {
  const json = (body, status = 200) => new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }
  });
  if (!env.AI) return json({ error: "Falta activar el binding Workers AI con el nombre AI en Cloudflare Pages." }, 503);
  let body;
  try { body = await request.json(); } catch { return json({ error: "Solicitud no válida." }, 400); }
  if (!Array.isArray(body.messages) || body.messages.length < 1 || body.messages.length > 16) {
    return json({ error: "El historial de conversación no es válido." }, 400);
  }
  const allowed = new Set(["system", "user", "assistant"]);
  const messages = body.messages.map(m => ({
    role: allowed.has(m?.role) ? m.role : "user",
    content: String(m?.content || "").slice(0, 6000)
  }));
  if (messages.some(m => !m.content.trim())) return json({ error: "Hay un mensaje vacío." }, 400);
  try {
    const result = await env.AI.run("@cf/zai-org/glm-4.7-flash", {
      messages,
      max_tokens: 700,
      temperature: 0.75
    });
    const reply = result?.response || result?.result?.response || "";
    if (!reply) return json({ error: "El modelo no devolvió texto. Inténtalo de nuevo." }, 502);
    return json({ reply });
  } catch (error) {
    return json({ error: "El servicio de IA no está disponible ahora. Puede que se haya alcanzado el límite gratuito." }, 503);
  }
}
