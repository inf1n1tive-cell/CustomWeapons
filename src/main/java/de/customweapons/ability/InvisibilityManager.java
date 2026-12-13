package de.customweapons.ability;

import de.customweapons.CustomWeaponsPlugin;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.scheduler.BukkitTask;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.UUID;

/**
 * "Echte" Unsichtbarkeit: Unsichtbarkeits-Effekt + Ruestung, Hand- und Offhand-Item
 * werden fuer alle anderen Spieler als leer angezeigt (nur Pakete, Inventar bleibt unveraendert).
 */
public final class InvisibilityManager implements Listener {

    private static final EquipmentSlot[] SLOTS = {
            EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS,
            EquipmentSlot.FEET, EquipmentSlot.HAND, EquipmentSlot.OFF_HAND
    };

    private final CustomWeaponsPlugin plugin;
    private final Map<UUID, Integer> endTick = new HashMap<>();
    private final Map<EquipmentSlot, ItemStack> empty = new EnumMap<>(EquipmentSlot.class);
    private BukkitTask task;

    public InvisibilityManager(CustomWeaponsPlugin plugin) {
        this.plugin = plugin;
        for (EquipmentSlot s : SLOTS) empty.put(s, new ItemStack(Material.AIR));
    }

    public void start() {
        // Jeden Tick neu verstecken: der Server sendet die echte Ausruestung
        // z.B. bei Treffern oder Itemwechsel erneut.
        task = Bukkit.getScheduler().runTaskTimer(plugin, this::tick, 1L, 1L);
    }

    public void shutdown() {
        if (task != null) task.cancel();
        for (UUID id : Map.copyOf(endTick).keySet()) {
            Player p = Bukkit.getPlayer(id);
            if (p != null) end(p, false);
        }
        endTick.clear();
    }

    public boolean isInvisible(Player p) {
        return endTick.containsKey(p.getUniqueId());
    }

    public void begin(Player p, int ticks) {
        endTick.put(p.getUniqueId(), Bukkit.getCurrentTick() + ticks);
        p.addPotionEffect(new PotionEffect(PotionEffectType.INVISIBILITY, ticks, 0, false, false, true));
        hideFromAll(p);
        p.sendActionBar(plugin.msg("activated"));
    }

    public void end(Player p, boolean message) {
        if (endTick.remove(p.getUniqueId()) == null) return;
        PotionEffect eff = p.getPotionEffect(PotionEffectType.INVISIBILITY);
        if (eff != null && !eff.hasParticles()) {
            p.removePotionEffect(PotionEffectType.INVISIBILITY);
        }
        restoreForAll(p);
        if (message) p.sendActionBar(plugin.msg("ended"));
    }

    private void tick() {
        int now = Bukkit.getCurrentTick();
        List<Player> expired = new ArrayList<>();
        Iterator<Map.Entry<UUID, Integer>> it = endTick.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<UUID, Integer> e = it.next();
            Player p = Bukkit.getPlayer(e.getKey());
            if (p == null || !p.isOnline()) {
                it.remove();
            } else if (now >= e.getValue()) {
                expired.add(p);
            } else {
                hideFromAll(p);
            }
        }
        for (Player p : expired) end(p, true);
    }

    private void hideFromAll(Player p) {
        for (Player viewer : p.getWorld().getPlayers()) {
            if (viewer != p) viewer.sendEquipmentChange(p, empty);
        }
    }

    private void restoreForAll(Player p) {
        Map<EquipmentSlot, ItemStack> real = new EnumMap<>(EquipmentSlot.class);
        for (EquipmentSlot s : SLOTS) real.put(s, p.getEquipment().getItem(s));
        for (Player viewer : p.getWorld().getPlayers()) {
            if (viewer != p) viewer.sendEquipmentChange(p, real);
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        endTick.remove(e.getPlayer().getUniqueId());
    }

    @EventHandler
    public void onDeath(PlayerDeathEvent e) {
        end(e.getPlayer(), false);
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onAttack(EntityDamageByEntityEvent e) {
        if (!(e.getDamager() instanceof Player p) || !isInvisible(p)) return;
        if (plugin.getConfig().getBoolean("netherite-spear.ability.break-on-attack", false)) {
            end(p, true);
        }
    }
}
