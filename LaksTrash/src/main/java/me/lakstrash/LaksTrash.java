package me.lakstrash;

import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Arrow;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ExperienceOrb;
import org.bukkit.entity.Item;
import org.bukkit.event.Listener;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

import java.util.List;

public final class LaksTrash extends JavaPlugin implements Listener {
    private BukkitTask timerTask;
    private int secondsUntilCleanup;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        secondsUntilCleanup = getConfig().getInt("cleanup.interval-seconds", 300);
        startTimer();
        getLogger().info("LaksTrash activado. Prefijo: BASURERO");
    }

    @Override
    public void onDisable() {
        if (timerTask != null) timerTask.cancel();
    }

    private void startTimer() {
        if (timerTask != null) timerTask.cancel();
        secondsUntilCleanup = Math.max(10, getConfig().getInt("cleanup.interval-seconds", 300));
        timerTask = Bukkit.getScheduler().runTaskTimer(this, () -> {
            if (!getConfig().getBoolean("cleanup.enabled", true)) return;
            secondsUntilCleanup--;
            List<Integer> warnings = getConfig().getIntegerList("cleanup.warning-seconds");
            if (warnings.contains(secondsUntilCleanup)) {
                broadcast(message("warning").replace("{time}", String.valueOf(secondsUntilCleanup)));
            }
            if (secondsUntilCleanup <= 0) {
                clearEntities(Bukkit.getConsoleSender());
                secondsUntilCleanup = Math.max(10, getConfig().getInt("cleanup.interval-seconds", 300));
            }
        }, 20L, 20L);
    }

    private int clearEntities(CommandSender sender) {
        int removed = 0;
        for (World world : Bukkit.getWorlds()) {
            for (Entity entity : world.getEntities()) {
                boolean remove = false;
                if (entity instanceof Item && getConfig().getBoolean("cleanup.remove-dropped-items", true)) {
                    Item item = (Item) entity;
                    if (!item.getItemStack().hasItemMeta() || !item.getItemStack().getItemMeta().hasDisplayName()) {
                        remove = true;
                    }
                } else if (entity instanceof ExperienceOrb && getConfig().getBoolean("cleanup.remove-xp-orbs", false)) {
                    remove = true;
                } else if (entity instanceof Arrow && getConfig().getBoolean("cleanup.remove-arrows", false)) {
                    remove = true;
                }
                if (remove) {
                    entity.remove();
                    removed++;
                }
            }
        }
        String result = removed > 0
                ? message("cleaned").replace("{items}", String.valueOf(removed))
                : message("nothing");
        if (sender != Bukkit.getConsoleSender()) sender.sendMessage(color(getConfig().getString("prefix", "") + result));
        if (removed > 0) broadcast(message("cleaned").replace("{items}", String.valueOf(removed)));
        return removed;
    }

    private void broadcast(String text) {
        String prefix = getConfig().getString("prefix", "&8[&cBASURERO&8] &7");
        Bukkit.getOnlinePlayers().stream()
                .filter(player -> player.hasPermission("lakstrash.notify"))
                .forEach(player -> player.sendMessage(color(prefix + text)));
    }

    private String message(String path) {
        return getConfig().getString("messages." + path, "");
    }

    private String color(String text) {
        return ChatColor.translateAlternateColorCodes('&', text == null ? "" : text);
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!sender.hasPermission("lakstrash.admin")) {
            sender.sendMessage(color(getConfig().getString("prefix", "") + message("no-permission")));
            return true;
        }
        if (args.length == 0) {
            sender.sendMessage(color(getConfig().getString("prefix", "") + message("usage")));
            return true;
        }
        switch (args[0].toLowerCase()) {
            case "clear" -> clearEntities(sender);
            case "reload" -> {
                reloadConfig();
                startTimer();
                sender.sendMessage(color(getConfig().getString("prefix", "") + message("reloaded")));
            }
            case "status" -> sender.sendMessage(color(getConfig().getString("prefix", "") +
                    message("status")
                            .replace("{enabled}", String.valueOf(getConfig().getBoolean("cleanup.enabled", true)))
                            .replace("{time}", String.valueOf(secondsUntilCleanup))));
            default -> sender.sendMessage(color(getConfig().getString("prefix", "") + message("usage")));
        }
        return true;
    }
}