package me.lakyk.clansklaKs;

import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.*;
import java.util.stream.Collectors;

public final class ClansKLAKs extends JavaPlugin implements Listener, CommandExecutor, TabCompleter {
    private File dataFile;
    private YamlConfiguration data;
    private final Map<UUID, String> pending = new HashMap<>();
    private final Set<UUID> clanChat = new HashSet<>();
    private final Map<UUID, Long> homeCooldown = new HashMap<>();
    private final Map<UUID, Location> pendingHomes = new HashMap<>();

    @Override public void onEnable() {
        saveDefaultConfig();
        if (!new File(getDataFolder(), "messages.yml").exists()) saveResource("messages.yml", false);
        dataFile = new File(getDataFolder(), "clans.yml");
        loadData();
        Objects.requireNonNull(getCommand("clan")).setExecutor(this);
        Objects.requireNonNull(getCommand("clan")).setTabCompleter(this);
        Bukkit.getPluginManager().registerEvents(this, this);
        getLogger().info("ClansKLAKs activado.");
    }
    @Override public void onDisable() { saveData(); }

    private void loadData() { data = YamlConfiguration.loadConfiguration(dataFile); if (!data.isConfigurationSection("clans")) data.createSection("clans"); }
    private void saveData() { try { data.save(dataFile); } catch (IOException e) { getLogger().severe("No se pudieron guardar los clanes: " + e.getMessage()); } }
    private String c(String s) { return ChatColor.translateAlternateColorCodes('&', s == null ? "" : s); }
    private String prefix() { return c(getConfig().getString("prefix", "&8[&6CLANES&8] &7")); }
    private String msg(String key) { return prefix() + c(YamlConfiguration.loadConfiguration(new File(getDataFolder(),"messages.yml")).getString("messages."+key, "&c"+key)); }
    private void tell(CommandSender p, String key) { p.sendMessage(msg(key)); }
    private void tell(CommandSender p, String key, String token, String value) { p.sendMessage(msg(key).replace(token, value)); }
    private String path(String clan, String key) { return "clans." + clan.toLowerCase(Locale.ROOT) + "." + key; }
    private boolean exists(String clan) { return clan != null && data.isConfigurationSection("clans."+clan.toLowerCase(Locale.ROOT)); }
    private String clanOf(UUID id) {
        ConfigurationSection sec=data.getConfigurationSection("clans");
        if(sec==null) return null;
        for(String name:sec.getKeys(false)) if(data.getStringList(path(name,"members")).contains(id.toString())) return name;
        return null;
    }
    private List<String> members(String clan) { return data.getStringList(path(clan,"members")); }
    private String rank(String clan, UUID id) {
        if(Objects.equals(data.getString(path(clan,"owner")),id.toString())) return "Líder";
        if(data.getStringList(path(clan,"officers")).contains(id.toString())) return "Oficial";
        return "Miembro";
    }
    private boolean staff(String clan, UUID id) { return !rank(clan,id).equals("Miembro"); }
    private boolean leader(String clan, UUID id) { return Objects.equals(data.getString(path(clan,"owner")),id.toString()); }
    private void broadcast(String clan, String text) {
        for(String id:members(clan)) try { Player p=Bukkit.getPlayer(UUID.fromString(id)); if(p!=null) p.sendMessage(prefix()+text); } catch(Exception ignored) {}
    }
    private ItemStack item(Material mat, String name, String... lore) {
        ItemStack it=new ItemStack(mat); ItemMeta im=it.getItemMeta(); im.setDisplayName(c(name));
        im.setLore(Arrays.stream(lore).map(this::c).toList()); it.setItemMeta(im); return it;
    }
    private void openMenu(Player p) {
        String clan=clanOf(p.getUniqueId());
        Inventory inv=Bukkit.createInventory(null,54,c(getConfig().getString("gui.title","&8Clan &8» &6Menú principal")));
        Material filler=Material.matchMaterial(getConfig().getString("gui.filler","BLACK_STAINED_GLASS_PANE"));
        if(filler==null) filler=Material.BLACK_STAINED_GLASS_PANE;
        ItemStack pane=item(filler," ");
        for(int i=0;i<54;i++) inv.setItem(i,pane);
        if(clan==null) {
            inv.setItem(20,item(Material.EMERALD,"&aCrear clan","&7Crea tu propio clan.","&e/clan create <nombre>"));
            inv.setItem(24,item(Material.BOOK,"&eInvitaciones","&7Acepta una invitación pendiente.","&e/clan accept <clan>"));
        } else {
            inv.setItem(10,item(Material.SHIELD,"&6Información del clan","&7Clan: &f"+clan,"&7Descripción: &f"+data.getString(path(clan,"description"),"Sin descripción"),"&7Nivel de puntos: &e"+data.getInt(path(clan,"points"))));
            inv.setItem(12,item(Material.PLAYER_HEAD,"&eMiembros","&7Miembros: &f"+members(clan).size()+"/"+getConfig().getInt("clan.max-members",20),"&e/clan members"));
            inv.setItem(14,item(Material.DIAMOND_SWORD,"&cRelaciones","&7Aliados y enemigos","&e/clan ally|enemy <clan>"));
            inv.setItem(16,item(Material.COMPASS,"&bHogar del clan","&7Teletransporte al hogar","&e/clan home"));
            inv.setItem(29,item(Material.PAPER,"&aChat del clan","&7Activa o desactiva el chat privado","&e/clan chat"));
            inv.setItem(31,item(Material.REDSTONE_TORCH,"&cFuego amigo","&7Estado: "+(getConfig().getBoolean("clan.friendly-fire")?"&aActivado":"&cDesactivado"),"&e/clan ff"));
            inv.setItem(33,item(Material.NAME_TAG,"&dPersonalizar clan","&7Nombre, descripción y color","&e/clan rename/description/color"));
            inv.setItem(40,item(Material.BARRIER,"&cAbandonar clan","&7Sal del clan","&e/clan leave"));
            if(staff(clan,p.getUniqueId())) inv.setItem(43,item(Material.ANVIL,"&6Administración","&7Invitar, expulsar y gestionar","&e/clan invite/kick/promote"));
        }
        p.openInventory(inv);
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] a) {
        if(!(sender instanceof Player p)) { sender.sendMessage("Solo jugadores."); return true; }
        UUID id=p.getUniqueId();
        if(a.length==0 || a[0].equalsIgnoreCase("menu")) { openMenu(p); return true; }
        String sub=a[0].toLowerCase(Locale.ROOT), clan=clanOf(id);
        switch(sub) {
            case "help" -> {
                p.sendMessage(prefix()+c("&6Comandos de clanes"));
                for(String line:List.of("&e/clan menu &7- Abrir menú","&e/clan create <nombre> &7- Crear clan","&e/clan invite <jugador> &7- Invitar","&e/clan accept <clan> &7- Aceptar invitación","&e/clan leave|disband &7- Salir/eliminar","&e/clan info [clan] &7- Información","&e/clan members &7- Miembros","&e/clan kick|promote|demote <jugador>","&e/clan chat &7- Chat privado","&e/clan ally|enemy <clan> &7- Relaciones","&e/clan home|sethome &7- Hogar","&e/clan ff &7- Fuego amigo","&e/clan rename|description|color <valor>","&e/clan top &7- Clasificación")) p.sendMessage(c(line));
            }
            case "create" -> {
                if(clan!=null){tell(p,"already-clan");break;}
                if(a.length<2){tell(p,"usage");break;}
                String name=a[1];
                int min=getConfig().getInt("clan.min-name-length",3), max=getConfig().getInt("clan.max-name-length",16);
                if(!name.matches("[A-Za-z0-9_]+")||name.length()<min||name.length()>max||exists(name)){p.sendMessage(prefix()+c("&cNombre inválido, demasiado largo o ya utilizado."));break;}
                data.set(path(name,"owner"),id.toString()); data.set(path(name,"members"),List.of(id.toString()));
                data.set(path(name,"officers"),new ArrayList<>()); data.set(path(name,"points"),0);
                data.set(path(name,"kills"),0); data.set(path(name,"deaths"),0); data.set(path(name,"description"),"Sin descripción");
                data.set(path(name,"color"),"&6"); data.set(path(name,"allies"),new ArrayList<>()); data.set(path(name,"enemies"),new ArrayList<>());
                saveData(); tell(p,"created","{clan}",name);
            }
            case "invite" -> {
                if(clan==null){tell(p,"no-clan");break;} if(!staff(clan,id)){tell(p,"no-rank");break;}
                if(a.length<2){tell(p,"usage");break;} Player target=Bukkit.getPlayerExact(a[1]);
                if(target==null||clanOf(target.getUniqueId())!=null){tell(p,"not-found");break;}
                pending.put(target.getUniqueId(),clan); tell(p,"invite-sent","{player}",target.getName());
                tell(target,"invite-received","{player}",p.getName()); target.sendMessage(prefix()+c("Invitación al clan: &6"+clan));
            }
            case "accept" -> {
                String wanted=a.length>1?a[1]:pending.get(id);
                if(clan!=null){tell(p,"already-clan");break;}
                if(wanted==null||!exists(wanted)||!Objects.equals(pending.get(id),wanted)){tell(p,"invite-expired");break;}
                List<String> m=members(wanted); if(m.size()>=getConfig().getInt("clan.max-members",20)){tell(p,"full");break;}
                m.add(id.toString()); data.set(path(wanted,"members"),m); pending.remove(id); saveData();
                tell(p,"joined","{clan}",wanted); broadcast(wanted,c("&a"+p.getName()+" se ha unido al clan."));
            }
            case "leave" -> {
                if(clan==null){tell(p,"no-clan");break;} if(leader(clan,id)){p.sendMessage(prefix()+c("&cEres líder. Usa /clan disband o transfiere el liderazgo."));break;}
                removeMember(clan,id); tell(p,"left"); broadcast(clan,c("&e"+p.getName()+" ha abandonado el clan."));
            }
            case "disband" -> {
                if(clan==null){tell(p,"no-clan");break;} if(!leader(clan,id)){tell(p,"no-rank");break;}
                data.set("clans."+clan,null); saveData(); tell(p,"disbanded");
            }
            case "kick","promote","demote" -> {
                if(clan==null){tell(p,"no-clan");break;} if(!staff(clan,id)){tell(p,"no-rank");break;}
                if(a.length<2){tell(p,"usage");break;} OfflinePlayer target=Bukkit.getOfflinePlayer(a[1]); String tid=target.getUniqueId().toString();
                if(!members(clan).contains(tid)||tid.equals(data.getString(path(clan,"owner")))){tell(p,"not-found");break;}
                if(sub.equals("kick")) {removeMember(clan,target.getUniqueId()); tell(p,"kicked","{player}",a[1]);}
                else {
                    List<String> officers=data.getStringList(path(clan,"officers"));
                    if(sub.equals("promote")) {if(!leader(clan,id)){tell(p,"no-rank");break;} if(!officers.contains(tid)) officers.add(tid);}
                    else {if(!leader(clan,id)){tell(p,"no-rank");break;} officers.remove(tid);}
                    data.set(path(clan,"officers"),officers); saveData(); tell(p,"promoted","{player}",a[1]);
                }
            }
            case "info" -> {
                String target=a.length>1?a[1]:clan;
                if(target==null||!exists(target)){tell(p,"not-found");break;}
                p.sendMessage(prefix()+c("&6Clan: &f"+target+" &7| &6Puntos: &e"+data.getInt(path(target,"points"))));
                p.sendMessage(c("&7Líder: &f"+Bukkit.getOfflinePlayer(UUID.fromString(data.getString(path(target,"owner")))).getName()));
                p.sendMessage(c("&7Miembros: &f"+members(target).size()+" &7| Kills: &a"+data.getInt(path(target,"kills"))+" &7| Muertes: &c"+data.getInt(path(target,"deaths"))));
                p.sendMessage(c("&7Descripción: &f"+data.getString(path(target,"description"),"Sin descripción")));
            }
            case "members" -> {
                if(clan==null){tell(p,"no-clan");break;}
                p.sendMessage(prefix()+c("&6Miembros de "+clan+":"));
                for(String m:members(clan)) try { UUID u=UUID.fromString(m); p.sendMessage(c("&7- &f"+Optional.ofNullable(Bukkit.getOfflinePlayer(u).getName()).orElse(m)+" &8("+rank(clan,u)+")")); } catch(Exception ignored) {}
            }
            case "chat" -> {
                if(clan==null){tell(p,"no-clan");break;}
                if(!clanChat.remove(id)){clanChat.add(id);tell(p,"chat-enabled");}else tell(p,"chat-disabled");
            }
            case "ally","enemy" -> {
                if(clan==null){tell(p,"no-clan");break;} if(!leader(clan,id)){tell(p,"no-rank");break;}
                if(a.length<2||!exists(a[1])||a[1].equalsIgnoreCase(clan)){tell(p,"not-found");break;}
                String key=sub.equals("ally")?"allies":"enemies"; List<String> rel=data.getStringList(path(clan,key));
                if(rel.contains(a[1])) rel.remove(a[1]); else rel.add(a[1]);
                data.set(path(clan,key),rel); saveData(); p.sendMessage(prefix()+c("&aRelación actualizada con "+a[1]+"."));
            }
            case "sethome" -> {
                if(clan==null){tell(p,"no-clan");break;} if(!staff(clan,id)){tell(p,"no-rank");break;}
                Location l=p.getLocation(); data.set(path(clan,"home.world"),l.getWorld().getName()); data.set(path(clan,"home.x"),l.getX()); data.set(path(clan,"home.y"),l.getY()); data.set(path(clan,"home.z"),l.getZ()); data.set(path(clan,"home.yaw"),l.getYaw()); data.set(path(clan,"home.pitch"),l.getPitch()); saveData(); tell(p,"home-set");
            }
            case "home" -> {
                if(clan==null){tell(p,"no-clan");break;} if(!getConfig().getBoolean("home.enabled",true)){p.sendMessage(prefix()+c("&cLos hogares están desactivados."));break;}
                long now=System.currentTimeMillis(), until=homeCooldown.getOrDefault(id,0L);
                if(until>now){p.sendMessage(prefix()+c("&cEspera "+((until-now+999)/1000)+"s para volver a usar el hogar."));break;}
                String w=data.getString(path(clan,"home.world")); World world=w==null?null:Bukkit.getWorld(w);
                if(world==null){tell(p,"home-missing");break;}
                Location dest=new Location(world,data.getDouble(path(clan,"home.x")),data.getDouble(path(clan,"home.y")),data.getDouble(path(clan,"home.z")), (float)data.getDouble(path(clan,"home.yaw")), (float)data.getDouble(path(clan,"home.pitch")));
                int delay=getConfig().getInt("home.teleport-delay-seconds",0); if(delay<=0){p.teleport(dest);tell(p,"home-teleport");}
                else {pendingHomes.put(id,p.getLocation().clone()); p.sendMessage(prefix()+c("&eNo te muevas. Teletransporte en "+delay+" segundos.")); Bukkit.getScheduler().runTaskLater(this,()->{if(!p.isOnline())return; if(getConfig().getBoolean("home.warmup-cancel-on-move",true)&&pendingHomes.remove(id)!=null&&!p.getLocation().getBlock().equals(dest.getBlock())){p.sendMessage(prefix()+c("&cTeletransporte cancelado."));return;} p.teleport(dest);tell(p,"home-teleport");},delay*20L);}
                homeCooldown.put(id,now+getConfig().getInt("home.cooldown-seconds",30)*1000L);
            }
            case "ff" -> {
                if(clan==null){tell(p,"no-clan");break;} if(!leader(clan,id)){tell(p,"no-rank");break;}
                boolean next=!getConfig().getBoolean("clan.friendly-fire",false); getConfig().set("clan.friendly-fire",next); saveConfig(); p.sendMessage(prefix()+c("&7Fuego amigo: "+(next?"&aactivado":"&cdesactivado")));
            }
            case "rename" -> {
                if(clan==null||!leader(clan,id)){tell(p,"no-rank");break;} if(a.length<2||exists(a[1])){tell(p,"usage");break;}
                String n=a[1]; if(!n.matches("[A-Za-z0-9_]{3,16}")){tell(p,"usage");break;}
                ConfigurationSection old=data.getConfigurationSection("clans."+clan); Map<String,Object> values=old.getValues(true); data.set("clans."+clan,null); data.createSection("clans."+n,values); saveData(); p.sendMessage(prefix()+c("&aClan renombrado a "+n+"."));
            }
            case "description" -> {
                if(clan==null||!staff(clan,id)){tell(p,"no-rank");break;} String d=String.join(" ",Arrays.copyOfRange(a,1,a.length)); if(d.isBlank()){tell(p,"usage");break;}
                data.set(path(clan,"description"),d); saveData(); p.sendMessage(prefix()+c("&aDescripción actualizada."));
            }
            case "color" -> {
                if(clan==null||!staff(clan,id)){tell(p,"no-rank");break;} if(a.length<2){tell(p,"usage");break;}
                String col=a[1]; if(!col.matches("&[0-9a-fk-or]")){p.sendMessage(prefix()+c("&cUsa un código clásico, por ejemplo &6."));break;}
                data.set(path(clan,"color"),col); saveData(); p.sendMessage(prefix()+c("&aColor actualizado."));
            }
            case "top" -> {
                List<String> names=new ArrayList<>(Objects.requireNonNull(data.getConfigurationSection("clans")).getKeys(false));
                names.sort(Comparator.comparingInt((String n)->data.getInt(path(n,"points"))).reversed());
                p.sendMessage(prefix()+c("&6Top clanes por puntos:"));
                for(int i=0;i<Math.min(10,names.size());i++){String n=names.get(i);p.sendMessage(c("&e#"+(i+1)+" &f"+n+" &8- &6"+data.getInt(path(n,"points"))+" puntos"));}
            }
            case "reload" -> { if(!p.hasPermission("clansklaks.admin")){tell(p,"no-permission");break;} reloadConfig(); tell(p,"reloaded"); }
            default -> tell(p,"usage");
        }
        return true;
    }
    private void removeMember(String clan, UUID id) {
        List<String> m=members(clan); m.remove(id.toString()); data.set(path(clan,"members"),m);
        List<String> o=data.getStringList(path(clan,"officers")); o.remove(id.toString()); data.set(path(clan,"officers"),o); clanChat.remove(id); saveData();
    }

    @EventHandler public void onChat(AsyncPlayerChatEvent e) {
        Player p=e.getPlayer(); if(!clanChat.contains(p.getUniqueId())) return;
        String clan=clanOf(p.getUniqueId()); if(clan==null){clanChat.remove(p.getUniqueId());return;}
        e.setCancelled(true); String format=c(getConfig().getString("chat.format","&8[&6{clan}&8] &e{player}&7: &f{message}"))
                .replace("{clan}",clan).replace("{player}",p.getName()).replace("{message}",e.getMessage());
        broadcast(clan,format);
    }
    private Player attacker(Entity e) { if(e instanceof Player p)return p; if(e instanceof Projectile pr && pr.getShooter() instanceof Player p)return p; return null; }
    @EventHandler public void onDamage(EntityDamageByEntityEvent e) {
        if(!(e.getEntity() instanceof Player victim))return; Player damager=attacker(e.getDamager()); if(damager==null)return;
        String a=clanOf(damager.getUniqueId()), v=clanOf(victim.getUniqueId()); if(a==null||v==null)return;
        if(a.equalsIgnoreCase(v)&&!getConfig().getBoolean("clan.friendly-fire",false)&&getConfig().getBoolean("settings.prevent-friendly-damage",true)) {
            e.setCancelled(true); damager.sendMessage(msg("friendly-fire")); return;
        }
        if(!a.equalsIgnoreCase(v)&&data.getStringList(path(a,"allies")).contains(v)&&!getConfig().getBoolean("settings.allow-ally-fire",false)) {
            e.setCancelled(true); damager.sendMessage(msg("ally-fire"));
        }
    }
    @EventHandler public void onDeath(PlayerDeathEvent e) {
        Player victim=e.getEntity(); String vc=clanOf(victim.getUniqueId()); if(vc!=null)data.set(path(vc,"deaths"),data.getInt(path(vc,"deaths"))+1);
        Player killer=victim.getKiller(); if(killer!=null) {
            String kc=clanOf(killer.getUniqueId());
            if(kc!=null && (vc==null||!kc.equalsIgnoreCase(vc)||getConfig().getBoolean("points.kill-own-clan",false))) {
                int gain=getConfig().getInt("points.kill",5); data.set(path(kc,"points"),Math.max(0,data.getInt(path(kc,"points"))+gain));
                data.set(path(kc,"kills"),data.getInt(path(kc,"kills"))+1); killer.sendMessage(msg("kill").replace("{points}",String.valueOf(gain)).replace("{victim}",victim.getName()));
            }
        }
        if(vc!=null){int loss=getConfig().getInt("points.death-loss",2); data.set(path(vc,"points"),Math.max(0,data.getInt(path(vc,"points"))-loss)); tell(victim,"death","{points}",String.valueOf(loss));}
        saveData();
    }
    @EventHandler public void onQuit(PlayerQuitEvent e) { clanChat.remove(e.getPlayer().getUniqueId()); pendingHomes.remove(e.getPlayer().getUniqueId()); }
    @EventHandler public void onInventoryClick(InventoryClickEvent e) {
        if(!(e.getWhoClicked() instanceof Player p))return;
        if(!ChatColor.stripColor(e.getView().getTitle()).equals(ChatColor.stripColor(c(getConfig().getString("gui.title","&8Clan &8» &6Menú principal")))))return;
        e.setCancelled(true); if(e.getCurrentItem()==null)return; int slot=e.getRawSlot();
        if(slot>=54)return;
        switch(slot){case 10-> {String cl=clanOf(p.getUniqueId());if(cl!=null){p.closeInventory();p.performCommand("clan info");}}
            case 12->{p.closeInventory();p.performCommand("clan members");}
            case 14->{p.closeInventory();p.performCommand("clan help");}
            case 16->{p.closeInventory();p.performCommand("clan home");}
            case 29->{p.closeInventory();p.performCommand("clan chat");}
            case 31->{p.closeInventory();p.performCommand("clan ff");}
            case 33->{p.closeInventory();p.performCommand("clan help");}
            case 40->{p.closeInventory();p.performCommand("clan leave");}
            case 43->{p.closeInventory();p.performCommand("clan help");}
            case 20->{p.closeInventory();p.sendMessage(prefix()+c("&eEscribe /clan create <nombre> para crear tu clan."));}
            case 24->{p.closeInventory();p.sendMessage(prefix()+c("&eUsa /clan accept <clan> para aceptar una invitación."));}
        }
    }
    @EventHandler public void onInventoryDrag(InventoryDragEvent e) {
        if(ChatColor.stripColor(e.getView().getTitle()).equals(ChatColor.stripColor(c(getConfig().getString("gui.title","&8Clan &8» &6Menú principal")))))e.setCancelled(true);
    }
    @Override public List<String> onTabComplete(CommandSender s, Command cmd, String alias, String[] a) {
        if(a.length==1)return Arrays.asList("menu","help","create","invite","accept","leave","disband","kick","promote","demote","info","members","chat","ally","enemy","sethome","home","ff","rename","description","color","top","reload").stream().filter(x->x.startsWith(a[0].toLowerCase())).toList();
        if(a.length==2&&List.of("invite","kick","promote","demote").contains(a[0].toLowerCase()))return Bukkit.getOnlinePlayers().stream().map(Player::getName).filter(n->n.toLowerCase().startsWith(a[1].toLowerCase())).toList();
        return Collections.emptyList();
    }
}