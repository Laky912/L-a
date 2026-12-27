package me.kitsplaks;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.BlockStateMeta;
import org.bukkit.block.ShulkerBox;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public final class KitsPlaks extends JavaPlugin implements Listener {
    private static final LegacyComponentSerializer LEGACY = LegacyComponentSerializer.legacySection();
    private static final Pattern HEX = Pattern.compile("&#([A-Fa-f0-9]{6})");
    private final Map<UUID, Map<String, Long>> cooldowns = new HashMap<>();
    private final Map<Integer, String> menuSlots = new HashMap<>();
    private NamespacedKey kitKey;
    private File kitsFile;
    private YamlConfiguration kits;
    private File cooldownsFile;
    private YamlConfiguration cooldownData;

    @Override public void onEnable() {
        saveDefaultConfig();
        kitKey = new NamespacedKey(this, "menu_kit");
        kitsFile = new File(getDataFolder(), "kits.yml");
        if (!kitsFile.exists()) try { getDataFolder().mkdirs(); kitsFile.createNewFile(); } catch (Exception ex) { getLogger().severe("No se pudo crear kits.yml: " + ex.getMessage()); }
        kits = YamlConfiguration.loadConfiguration(kitsFile);
        cooldownsFile = new File(getDataFolder(), "cooldowns.yml");
        cooldownData = YamlConfiguration.loadConfiguration(cooldownsFile);
        loadCooldowns();
        getServer().getPluginManager().registerEvents(this, this);
        getLogger().info("KitsPlaks habilitado: 8 kits precargados.");
    }

    @Override public void onDisable() { saveKits(); saveCooldowns(); }

    private void saveKits() { try { kits.save(kitsFile); } catch (Exception ex) { getLogger().severe("No se pudo guardar kits.yml: " + ex.getMessage()); } }
    private void loadCooldowns() {
        for (String uuidText : cooldownData.getKeys(false)) {
            try {
                UUID uuid = UUID.fromString(uuidText);
                ConfigurationSection section = cooldownData.getConfigurationSection(uuidText);
                if (section == null) continue;
                Map<String, Long> values = new HashMap<>();
                for (String id : section.getKeys(false)) values.put(id, section.getLong(id));
                cooldowns.put(uuid, values);
            } catch (IllegalArgumentException ignored) { getLogger().warning("UUID inválido en cooldowns.yml: " + uuidText); }
        }
    }
    private void saveCooldowns() {
        for (Map.Entry<UUID, Map<String, Long>> player : cooldowns.entrySet())
            for (Map.Entry<String, Long> entry : player.getValue().entrySet())
                cooldownData.set(player.getKey() + "." + entry.getKey(), entry.getValue());
        try { cooldownData.save(cooldownsFile); }
        catch (Exception ex) { getLogger().severe("No se pudo guardar cooldowns.yml: " + ex.getMessage()); }
    }
    private String color(String input) {
        Matcher m = HEX.matcher(input); StringBuffer out = new StringBuffer();
        while (m.find()) m.appendReplacement(out, "§x§" + m.group(1).chars().mapToObj(c -> String.valueOf((char)c)).reduce((a,b) -> a + "§" + b).orElse(""));
        m.appendTail(out); return out.toString().replace('&', '§');
    }
    private Component component(String s) { return LEGACY.deserialize(color(s)); }
    private String msg(String key) { return getConfig().getString("messages." + key, "&c" + key); }
    private void send(CommandSender sender, String key) { sender.sendMessage(component(msg("prefix") + msg(key))); }
    private String normalize(String s) { return s.toUpperCase(Locale.ROOT); }
    private boolean known(String id) { return getConfig().isConfigurationSection("kits." + id); }

    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        String cmd = command.getName().toLowerCase(Locale.ROOT);
        if (cmd.equals("kits")) {
            if (!(sender instanceof Player p)) { send(sender, "player-only"); return true; }
            if (args.length > 0 && args[0].equalsIgnoreCase("reload")) {
                if (!sender.hasPermission("kitsplaks.admin")) { send(sender, "no-permission"); return true; }
                reloadConfig(); kits = YamlConfiguration.loadConfiguration(kitsFile); sender.sendMessage(component("&#B78AFFKitsPlaks &8» &aConfiguración recargada.")); return true;
            }
            openMenu(p); return true;
        }
        if (cmd.equals("setkit")) {
            if (!sender.hasPermission("kitsplaks.admin")) { send(sender, "no-permission"); return true; }
            if (!(sender instanceof Player p)) { send(sender, "player-only"); return true; }
            if (args.length != 1) { send(sender, "usage-setkit"); return true; }
            String id = normalize(args[0]);
            if (!known(id)) { send(sender, "unknown-kit"); return true; }
            ItemStack held = p.getInventory().getItemInMainHand();
            if (held.getType().isAir() || !(held.getItemMeta() instanceof BlockStateMeta meta) || !(meta.getBlockState() instanceof ShulkerBox)) {
                p.sendMessage(component("&#B78AFFKitsPlaks &8» &cDebes tener una shulker en la mano principal.")); return true;
            }
            kits.set("kits." + id + ".shulker", held.clone()); saveKits();
            p.sendMessage(component(msg("prefix") + msg("saved").replace("%kit%", id))); return true;
        }
        if (cmd.equals("kit")) {
            if (!(sender instanceof Player p)) { send(sender, "player-only"); return true; }
            if (args.length != 1) { send(sender, "usage-kit"); return true; }
            claim(p, normalize(args[0])); return true;
        }
        return false;
    }

    private void openMenu(Player p) {
        int rows = Math.max(1, Math.min(6, getConfig().getInt("menu.rows", 6)));
        int size = rows * 9;
        Inventory inv = Bukkit.createInventory(null, size, component(getConfig().getString("menu.title", "&5Kits")));
        Material filler = material(getConfig().getString("menu.filler", "BLACK_STAINED_GLASS_PANE"), Material.BLACK_STAINED_GLASS_PANE);
        ItemStack pane = named(filler, getConfig().getString("menu.filler-name", " "), List.of());
        for (int i = 0; i < size; i++) inv.setItem(i, pane);
        ItemStack info = named(material(getConfig().getString("menu.info-material"), Material.NETHER_STAR), getConfig().getString("menu.info-name"), getConfig().getStringList("menu.info-lore"));
        inv.setItem(getConfig().getInt("menu.info-slot", 4), info);
        inv.setItem(getConfig().getInt("menu.footer-slot", 49), named(material(getConfig().getString("menu.footer-material"), Material.AMETHYST_SHARD), getConfig().getString("menu.footer-name"), List.of("&7Sistema de kits de VantaMC")));
        menuSlots.clear();
        ConfigurationSection slots = getConfig().getConfigurationSection("menu.kit-slots");
        if (slots != null) for (String id : slots.getKeys(false)) {
            int slot = slots.getInt(id);
            if (slot < 0 || slot >= size || !known(id)) continue;
            menuSlots.put(slot, id);
            inv.setItem(slot, kitIcon(id, p));
        }
        p.openInventory(inv);
    }

    private ItemStack kitIcon(String id, Player p) {
        String path = "kits." + id + ".";
        Material mat = material(getConfig().getString(path + "material"), Material.NAME_TAG);
        String name = getConfig().getString(path + "name", "&b" + id);
        String desc = getConfig().getString(path + "description", "&7Kit de combate.");
        boolean configured = kits.isItemStack("kits." + id + ".shulker");
        String permission = getConfig().getString(path + "permission", "");
        boolean allowed = p.isOp() || permission.isBlank() || p.hasPermission(permission) || p.hasPermission("kitsplaks.admin");
        long remaining = p.isOp() ? 0 : remaining(p.getUniqueId(), id);
        List<String> lore = new ArrayList<>(); lore.add(""); lore.add("&8&m━━━━━━━━━━━━━━━━━━"); lore.add(desc); lore.add("");
        lore.add("&8◆ &fEstado: " + (!configured ? "&cSin configurar" : !allowed ? "&cBloqueado" : remaining > 0 ? "&eEn recarga" : "&aDisponible"));
        lore.add("&8◆ &fCooldown: &b" + format(getConfig().getLong(path + "cooldown-seconds", 3600)));
        if (remaining > 0) { lore.add(""); lore.add("&e⌛ &fDisponible en: &e" + format(remaining)); }
        lore.add(""); lore.add("&8&m━━━━━━━━━━━━━━━━━━"); lore.add(allowed && configured && remaining == 0 ? "&a➜ CLIC PARA RECLAMAR" : "&7➜ Selecciona para más información");
        return named(mat, name, lore);
    }

    private ItemStack named(Material mat, String name, List<String> lore) {
        ItemStack item = new ItemStack(mat); ItemMeta meta = item.getItemMeta();
        meta.displayName(component(name == null ? " " : name));
        if (lore != null && !lore.isEmpty()) meta.lore(lore.stream().map(this::component).toList());
        item.setItemMeta(meta); return item;
    }

    private Material material(String name, Material fallback) { if (name == null) return fallback; Material m = Material.matchMaterial(name); return m == null ? fallback : m; }

    @EventHandler public void onMenuClick(InventoryClickEvent e) {
        if (!(e.getWhoClicked() instanceof Player p)) return;
        if (!e.getView().title().equals(component(getConfig().getString("menu.title", "&5Kits")))) return;
        e.setCancelled(true);
        if (e.getClickedInventory() == null || e.getClickedInventory() != e.getView().getTopInventory()) return;
        String id = menuSlots.get(e.getRawSlot()); if (id != null) claim(p, id);
    }

    private void claim(Player p, String id) {
        if (!known(id)) { send(p, "unknown-kit"); return; }
        String path = "kits." + id + ".";
        if (!kits.isItemStack("kits." + id + ".shulker")) { send(p, "not-configured"); return; }
        String permission = getConfig().getString(path + "permission", "");
        if (!p.isOp() && !permission.isBlank() && !p.hasPermission(permission) && !p.hasPermission("kitsplaks.admin")) { send(p, "no-permission"); return; }
        long remaining = p.isOp() ? 0 : remaining(p.getUniqueId(), id);
        if (remaining > 0) { p.sendMessage(component(msg("prefix") + msg("cooldown").replace("%time%", format(remaining)))); return; }
        if (p.getInventory().firstEmpty() == -1) { send(p, "inventory-full"); return; }
        ItemStack shulker = kits.getItemStack("kits." + id + ".shulker");
        if (shulker == null || shulker.getType().isAir()) { send(p, "not-configured"); return; }
        p.getInventory().addItem(shulker.clone());
        long seconds = Math.max(0, Math.min(172800, getConfig().getLong(path + "cooldown-seconds", 86400)));
        if (!p.isOp()) {
            cooldowns.computeIfAbsent(p.getUniqueId(), k -> new HashMap<>()).put(id, System.currentTimeMillis() + seconds * 1000L);
            saveCooldowns();
        }
        p.sendMessage(component(msg("prefix") + msg("claimed").replace("%kit%", id)));
        if (p.getOpenInventory().getTopInventory().getHolder() == null) Bukkit.getScheduler().runTask(this, () -> { if (p.isOnline()) openMenu(p); });
    }

    private long remaining(UUID uuid, String id) { return Math.max(0, (cooldowns.getOrDefault(uuid, Map.of()).getOrDefault(id, 0L) - System.currentTimeMillis() + 999) / 1000); }
    private String format(long sec) { long h=sec/3600, m=(sec%3600)/60, s=sec%60; return h>0?h+"h "+m+"m":m>0?m+"m "+s+"s":s+"s"; }
}
