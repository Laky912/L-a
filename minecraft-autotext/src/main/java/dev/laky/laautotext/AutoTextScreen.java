package dev.laky.laautotext;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.client.gui.widget.TextFieldWidget;
import net.minecraft.text.Text;
import java.util.ArrayList;
import java.util.List;

public class AutoTextScreen extends Screen {
    private final Screen parent;
    private final List<TextFieldWidget> keyFields = new ArrayList<>();
    private final List<TextFieldWidget> commandFields = new ArrayList<>();
    private String status = "Edita hasta cinco atajos";
    public AutoTextScreen(Screen parent) { super(Text.literal("L-A AutoText")); this.parent = parent; }
    @Override protected void init() {
        keyFields.clear(); commandFields.clear();
        int left = width / 2 - 155;
        for (int i = 0; i < 5; i++) {
            int y = 54 + i * 42;
            AutoTextConfig.Slot slot = LAAutoTextClient.CONFIG.slots[i];
            TextFieldWidget key = new TextFieldWidget(textRenderer, left, y, 48, 20, Text.literal("Key"));
            key.setMaxLength(12); key.setText(slot.key == null ? "" : slot.key); key.setPlaceholder(Text.literal("H")); addDrawableChild(key); keyFields.add(key);
            TextFieldWidget command = new TextFieldWidget(textRenderer, left + 58, y, 252, 20, Text.literal("Command"));
            command.setMaxLength(256); command.setText(slot.command == null ? "" : slot.command); command.setPlaceholder(Text.literal("/spawn")); addDrawableChild(command); commandFields.add(command);
        }
        addDrawableChild(ButtonWidget.builder(Text.literal("Guardar"), b -> save()).dimensions(width / 2 - 155, height - 42, 98, 22).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Restablecer"), b -> reset()).dimensions(width / 2 - 51, height - 42, 98, 22).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Cerrar"), b -> close()).dimensions(width / 2 + 53, height - 42, 102, 22).build());
    }
    private void save() {
        for (int i = 0; i < 5; i++) {
            String key = keyFields.get(i).getText().trim().toUpperCase();
            String command = commandFields.get(i).getText().trim();
            if (!key.isEmpty() && LAAutoTextClient.parseKey(key) == org.lwjgl.glfw.GLFW.GLFW_KEY_UNKNOWN) { status = "Tecla no válida en la fila " + (i + 1); return; }
            LAAutoTextClient.CONFIG.slots[i].key = key;
            LAAutoTextClient.CONFIG.slots[i].command = command;
        }
        LAAutoTextClient.CONFIG.save(); status = "Configuración guardada";
    }
    private void reset() {
        AutoTextConfig.Slot[] defaults = AutoTextConfig.defaults();
        for (int i = 0; i < 5; i++) { keyFields.get(i).setText(defaults[i].key); commandFields.get(i).setText(defaults[i].command); }
        status = "Valores predeterminados cargados";
    }
    @Override public void close() { if (client != null) client.setScreen(parent); }
    @Override public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        renderBackground(context);
        context.drawCenteredTextWithShadow(textRenderer, title, width / 2, 18, 0xFFFFFF);
        context.drawTextWithShadow(textRenderer, "TECLA", width / 2 - 155, 40, 0xAFAFFF);
        context.drawTextWithShadow(textRenderer, "COMANDO", width / 2 - 97, 40, 0xAFAFFF);
        super.render(context, mouseX, mouseY, delta);
        context.drawCenteredTextWithShadow(textRenderer, status, width / 2, height - 57, 0xAAAAAA);
        context.drawCenteredTextWithShadow(textRenderer, "Pulsa H para abrir este menú (configurable en Opciones)", width / 2, height - 14, 0x777777);
    }
}
