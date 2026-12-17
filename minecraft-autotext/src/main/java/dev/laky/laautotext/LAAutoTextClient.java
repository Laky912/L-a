package dev.laky.laautotext;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import org.lwjgl.glfw.GLFW;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import net.minecraft.client.MinecraftClient;

public class LAAutoTextClient implements ClientModInitializer {
    public static final Logger LOGGER = LoggerFactory.getLogger("L-A AutoText");
    public static AutoTextConfig CONFIG;
    private final boolean[] wasDown = new boolean[5];

    @Override public void onInitializeClient() {
        CONFIG = AutoTextConfig.load();
        MenuKey.register();
        ClientTickEvents.END_CLIENT_TICK.register(this::tick);
    }

    private void tick(MinecraftClient client) {
        if (client.player == null || client.getWindow() == null) return;
        long window = client.getWindow().getHandle();
        for (int i = 0; i < 5; i++) {
            int code = parseKey(CONFIG.slots[i].key);
            boolean down = code != GLFW.GLFW_KEY_UNKNOWN && GLFW.glfwGetKey(window, code) == GLFW.GLFW_PRESS;
            if (down && !wasDown[i] && client.currentScreen == null) {
                String command = CONFIG.slots[i].command == null ? "" : CONFIG.slots[i].command.trim();
                if (!command.isEmpty()) {
                    if (command.startsWith("/")) command = command.substring(1);
                    if (!command.isBlank()) client.player.networkHandler.sendChatCommand(command);
                }
            }
            wasDown[i] = down;
        }
    }

    public static int parseKey(String name) {
        if (name == null || name.trim().isEmpty()) return GLFW.GLFW_KEY_UNKNOWN;
        String key = name.trim().toUpperCase();
        if (key.length() == 1) {
            int code = key.charAt(0);
            return code >= 'A' && code <= 'Z' || code >= '0' && code <= '9' ? code : GLFW.GLFW_KEY_UNKNOWN;
        }
        try { return GLFW.class.getField("GLFW_KEY_" + key).getInt(null); }
        catch (Exception e) { return GLFW.GLFW_KEY_UNKNOWN; }
    }
}
