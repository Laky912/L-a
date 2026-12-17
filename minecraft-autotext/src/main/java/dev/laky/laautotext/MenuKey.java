package dev.laky.laautotext;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.client.MinecraftClient;
import org.lwjgl.glfw.GLFW;

public final class MenuKey {
    private static KeyBinding openMenu;
    private MenuKey() { }
    public static void register() {
        openMenu = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.la_autotext.open_menu", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_H, "category.la_autotext"));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (openMenu.wasPressed()) client.setScreen(new AutoTextScreen(client.currentScreen));
        });
    }
}
