package de.customweapons.ability;

import de.customweapons.CustomWeaponsPlugin;
import de.customweapons.weapon.NetheriteSpear;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.minimessage.tag.resolver.Placeholder;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.World;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.player.PlayerAnimationEvent;
import org.bukkit.event.player.PlayerAnimationType;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerItemHeldEvent;
import org.bukkit.event.player.PlayerMoveEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerVelocityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.scheduler.BukkitRunnable;
import org.bukkit.scheduler.BukkitTask;
import org.bukkit.util.Vector;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;
import java.util.logging.Level;

/**
 * Schleichen + Lunge mit dem Schattenspeer:
 *  -> echte Unsichtbarkeit
 *  -> Lagerfeuer-Rauchwolken fliegen in Dash-Richtung
 *
 * Erkennung in zwei Schritten:
 *  1. Speer-Angriff: Schwung, Linksklick oder Treffer, waehrend der Speer in der Hand ist
 *     ODER gerade eben ausgewaehlt war (Attribute Swapping: Slot-Wechsel im selben Tick).
 *  2. Lunge: Vorwaerts-Stoss (Velocity vom Server oder schnelle Bewegung) kurz danach.
 *     Kommt kein Lunge, dasht das Plugin selbst (fallback-dash).
 */
public final class ShadowLungeListener implements Listener {

    private static final class Pending {
        final Vector look;
        BukkitTask timeout;

        Pending(Vector look) {
            this.look = look;
        }
    }

    private final CustomWeaponsPlugin plugin;
    private final Map<UUID, Long> cooldownUntil = new HashMap<>();
    private final Map<UUID, Integer> spearSeenTick = new HashMap<>();
    private final Map<UUID, Pending> pending = new HashMap<>();
    private final Set<UUID> debug = new HashSet<>();

    public ShadowLungeListener(CustomWeaponsPlugin plugin) {
        this.plugin = plugin;
    }

    // ------------------------------------------------------------------ Config
    private ConfigurationSection ability() {
        return plugin.getConfig().getConfigurationSection("netherite-spear.ability");
    }

    private double num(String key, double def) {
        ConfigurationSection a = ability();
        return a == null ? def : a.getDouble(key, def);
    }

    private int integer(String key, int def) {
        ConfigurationSection a = ability();
        return a == null ? def : a.getInt(key, def);
    }

    private boolean flag(String key, boolean def) {
        ConfigurationSection a = ability();
        return a == null ? def : a.getBoolean(key, def);
    }

    // ------------------------------------------------------------------ Debug
    /** @return true, wenn Debug jetzt an ist */
    public boolean toggleDebug(Player p) {
        if (debug.remove(p.getUniqueId())) return false;
        debug.add(p.getUniqueId());
        return true;
    }

    private void debug(Player p, String msg) {
        if (debug.contains(p.getUniqueId())) {
            p.sendMessage(Component.text("[CW-Debug] ", NamedTextColor.DARK_GRAY)
                    .append(Component.text(msg, NamedTextColor.GRAY)));
        }
    }

    // ------------------------------------------------------------------ Speer beteiligt?
    private boolean isSpear(ItemStack item) {
        return plugin.weapons().is(item, NetheriteSpear.ID);
    }

    private void markSpear(Player p) {
        spearSeenTick.put(p.getUniqueId(), Bukkit.getCurrentTick());
    }

    /** Speer in der Hand - oder gerade eben ausgewaehlt/abgewaehlt (Attribute Swapping). */
    private boolean spearInvolved(Player p) {
        if (isSpear(p.getInventory().getItemInMainHand())) {
            markSpear(p);
            return true;
        }
        Integer t = spearSeenTick.get(p.getUniqueId());
        return t != null && Bukkit.getCurrentTick() - t <= integer("swap-window-ticks", 3);
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onHeld(PlayerItemHeldEvent e) {
        Player p = e.getPlayer();
        if (isSpear(p.getInventory().getItem(e.getNewSlot()))
                || isSpear(p.getInventory().getItem(e.getPreviousSlot()))) {
            markSpear(p);
        }
    }

    // ------------------------------------------------------------------ 1. Speer-Angriff
    @EventHandler(priority = EventPriority.MONITOR)
    public void onSwing(PlayerAnimationEvent e) {
        if (e.getAnimationType() == PlayerAnimationType.ARM_SWING) {
            attackSignal(e.getPlayer(), "Schwung");
        }
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onLeftClick(PlayerInteractEvent e) {
        if (e.getAction().isLeftClick() && e.getHand() == EquipmentSlot.HAND) {
            attackSignal(e.getPlayer(), "Linksklick");
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onHit(EntityDamageByEntityEvent e) {
        if (e.getDamager() instanceof Player p) {
            attackSignal(p, "Treffer");
        }
    }

    private void attackSignal(Player p, String source) {
        if (!spearInvolved(p)) return;
        UUID id = p.getUniqueId();
        if (pending.containsKey(id) || plugin.invisibility().isInvisible(p)) return;
        if (flag("require-sneak", true) && !p.isSneaking()) {
            debug(p, "Speer-Angriff (" + source + "), aber du schleichst nicht");
            return;
        }
        if (!p.hasPermission("customweapons.use")) return;
        if (onCooldown(p, true)) return;

        Pending pd = new Pending(p.getLocation().getDirection());
        pending.put(id, pd);
        pd.timeout = Bukkit.getScheduler().runTaskLater(plugin, () -> timeout(p, pd),
                Math.max(1, integer("lunge-window-ticks", 4)));
        debug(p, "Speer-Angriff erkannt (" + source + "), warte auf Lunge ...");
    }

    private boolean onCooldown(Player p, boolean notify) {
        long until = cooldownUntil.getOrDefault(p.getUniqueId(), 0L);
        long now = System.currentTimeMillis();
        if (now >= until) return false;
        if (notify) {
            long secs = (until - now + 999) / 1000;
            p.sendActionBar(plugin.msg("cooldown", Placeholder.unparsed("seconds", String.valueOf(secs))));
        }
        return true;
    }

    // ------------------------------------------------------------------ 2. Lunge erkennen
    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onVelocity(PlayerVelocityEvent e) {
        burst(e.getPlayer(), e.getVelocity(), "Velocity");
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onMove(PlayerMoveEvent e) {
        if (!pending.containsKey(e.getPlayer().getUniqueId())) return;
        Location f = e.getFrom();
        Location t = e.getTo();
        burst(e.getPlayer(), new Vector(t.getX() - f.getX(), t.getY() - f.getY(), t.getZ() - f.getZ()), "Bewegung");
    }

    private void burst(Player p, Vector motion, String source) {
        UUID id = p.getUniqueId();
        Pending pd = pending.get(id);
        Vector horizontal = new Vector(motion.getX(), 0, motion.getZ());
        double speed = horizontal.length();

        if (pd == null) {
            // Kein Angriffs-Signal vorher (z.B. andere Paket-Reihenfolge beim Swapping):
            // nur ein deutlicher Stoss vom Server direkt nach Speer-Benutzung zaehlt.
            if (!source.equals("Velocity") || speed < num("detect-speed-without-signal", 0.7)) return;
            if (!spearInvolved(p) || plugin.invisibility().isInvisible(p)) return;
            if (flag("require-sneak", true) && !p.isSneaking()) return;
            if (!p.hasPermission("customweapons.use") || onCooldown(p, false)) return;
        } else if (speed < num("detect-speed", 0.35)) {
            return;
        }

        Vector look = pd != null ? pd.look : p.getLocation().getDirection();
        Vector lookH = new Vector(look.getX(), 0, look.getZ());
        if (lookH.lengthSquared() > 1.0E-6
                && horizontal.clone().normalize().dot(lookH.clone().normalize()) < 0.3) {
            debug(p, "Stoss in andere Richtung ignoriert (" + source + ")");
            return;
        }
        if (pd != null) {
            pd.timeout.cancel();
            pending.remove(id);
        }
        debug(p, String.format(Locale.ROOT, "Lunge erkannt (%s, %.2f Bloecke/Tick)", source, speed));

        double ly = Math.max(-0.5, Math.min(0.5, look.getY()));
        Vector dir = horizontal.clone().normalize().multiply(Math.sqrt(1 - ly * ly)).setY(ly);
        activate(p, dir);
    }

    private void timeout(Player p, Pending pd) {
        if (pending.get(p.getUniqueId()) != pd) return;
        pending.remove(p.getUniqueId());
        if (!p.isOnline() || plugin.invisibility().isInvisible(p)) return;
        if (!flag("fallback-dash", true)) {
            debug(p, "Kein Lunge erkannt (fallback-dash ist aus)");
            return;
        }
        debug(p, "Kein Vanilla-Lunge erkannt -> eigener Dash");
        Vector look = pd.look.clone().normalize();
        activate(p, look);
        Vector dash = look.clone().multiply(num("fallback-strength", 1.6));
        dash.setY(Math.max(dash.getY(), 0.15));
        p.setVelocity(dash);
    }

    // ------------------------------------------------------------------ Faehigkeit
    private void activate(Player p, Vector dir) {
        cooldownUntil.put(p.getUniqueId(),
                System.currentTimeMillis() + (long) (num("cooldown-seconds", 12) * 1000));
        try {
            int ticks = (int) Math.round(num("invisibility-seconds", 6) * 20);
            plugin.invisibility().begin(p, ticks);
        } catch (RuntimeException ex) {
            plugin.getLogger().log(Level.WARNING, "Unsichtbarkeit fehlgeschlagen", ex);
        }
        try {
            World w = p.getWorld();
            w.playSound(p.getLocation(), Sound.ENTITY_BREEZE_WIND_BURST, 0.8f, 0.6f);
            w.playSound(p.getLocation(), Sound.BLOCK_FIRE_EXTINGUISH, 0.5f, 0.7f);
        } catch (RuntimeException ex) {
            plugin.getLogger().log(Level.WARNING, "Sound fehlgeschlagen", ex);
        }
        try {
            smokeTrail(p, dir);
        } catch (RuntimeException ex) {
            plugin.getLogger().log(Level.WARNING, "Partikel fehlgeschlagen", ex);
        }
        debug(p, "Schattensprung aktiviert");
    }

    private void smokeTrail(Player p, Vector dir) {
        ConfigurationSection c = plugin.getConfig().getConfigurationSection("netherite-spear.particles");
        int trailTicks = c == null ? 16 : c.getInt("trail-ticks", 16);
        int perTick = c == null ? 8 : c.getInt("per-tick", 8);
        double speed = c == null ? 0.3 : c.getDouble("speed", 0.3);
        double spread = c == null ? 0.35 : c.getDouble("spread", 0.35);
        int burst = c == null ? 30 : c.getInt("burst", 30);

        Vector d = dir.clone();
        if (d.lengthSquared() < 1.0E-6) d = p.getLocation().getDirection();
        d.normalize();
        final Vector flight = d;

        // Rauchwolke am Startpunkt (force = auch bei "Partikel: minimal" sichtbar)
        Location start = p.getLocation().add(0, 1.0, 0);
        p.getWorld().spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, start, burst, 0.45, 0.6, 0.45, 0.03, null, true);

        new BukkitRunnable() {
            int t = 0;

            @Override
            public void run() {
                if (!p.isOnline() || t++ >= trailTicks) {
                    cancel();
                    return;
                }
                ThreadLocalRandom r = ThreadLocalRandom.current();
                Location base = p.getLocation().add(0, 1.0, 0);
                for (int i = 0; i < perTick; i++) {
                    Location at = base.clone().add(
                            r.nextGaussian() * spread, r.nextGaussian() * spread * 1.3, r.nextGaussian() * spread);
                    // count = 0 -> offset ist die Flugrichtung, extra = Geschwindigkeit
                    p.getWorld().spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, at, 0,
                            flight.getX() + r.nextGaussian() * 0.1,
                            flight.getY() + 0.05 + r.nextGaussian() * 0.1,
                            flight.getZ() + r.nextGaussian() * 0.1,
                            speed * (0.6 + r.nextDouble() * 0.8), null, true);
                }
            }
        }.runTaskTimer(plugin, 0L, 1L);
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        UUID id = e.getPlayer().getUniqueId();
        Pending pd = pending.remove(id);
        if (pd != null && pd.timeout != null) pd.timeout.cancel();
        spearSeenTick.remove(id);
    }
}
