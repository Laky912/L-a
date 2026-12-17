package dev.laky.laautotext;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import net.fabricmc.loader.api.FabricLoader;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

public class AutoTextConfig {
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
    private static final Path FILE = FabricLoader.getInstance().getConfigDir().resolve("la-autotext.json");
    public Slot[] slots = defaults();

    public static class Slot {
        public String key;
        public String command;
        public Slot(String key, String command) { this.key = key; this.command = command; }
    }
    public static Slot[] defaults() {
        return new Slot[] { new Slot("H", "/spawn"), new Slot("J", ""), new Slot("K", ""), new Slot("L", ""), new Slot("U", "") };
    }
    public static AutoTextConfig load() {
        try {
            if (Files.exists(FILE)) {
                AutoTextConfig loaded = GSON.fromJson(Files.readString(FILE), AutoTextConfig.class);
                if (loaded != null) {
                    if (loaded.slots == null) loaded.slots = defaults();
                    Slot[] fixed = defaults();
                    for (int i = 0; i < Math.min(5, loaded.slots.length); i++) if (loaded.slots[i] != null) fixed[i] = loaded.slots[i];
                    loaded.slots = fixed;
                    return loaded;
                }
            }
        } catch (Exception ignored) { }
        return new AutoTextConfig();
    }
    public void save() {
        try { Files.createDirectories(FILE.getParent()); Files.writeString(FILE, GSON.toJson(this)); }
        catch (IOException e) { LAAutoTextClient.LOGGER.error("Could not save AutoText config", e); }
    }
}
