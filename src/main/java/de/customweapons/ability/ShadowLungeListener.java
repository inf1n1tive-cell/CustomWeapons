package de.customweapons.ability;

import de.customweapons.CustomWeaponsPlugin;
import de.customweapons.weapon.NetheriteSpear;
import net.kyori.adventure.text.minimessage.tag.resolver.Placeholder;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.World;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerAnimationEvent;
import org.bukkit.event.player.PlayerAnimationType;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.scheduler.BukkitRunnable;
import org.bukkit.util.Vector;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Schleichen + Lunge mit dem Schattenspeer:
 *  -> echte Unsichtbarkeit
 *  -> Lagerfeuer-Rauchwolken fliegen in Dash-Richtung
 */
public final class ShadowLungeListener implements Listener {

    private final CustomWeaponsPlugin plugin;
    private final Map<UUID, Long> cooldownUntil = new HashMap<>();
    private final Map<UUID, Integer> pending = new HashMap<>();

    public ShadowLungeListener(CustomWeaponsPlugin plugin) {
        this.plugin = plugin;
    }

    private ConfigurationSection ability() {
        return plugin.getConfig().getConfigurationSection("netherite-spear.ability");
    }

    @EventHandler
    public void onSwing(PlayerAnimationEvent e) {
        if (e.getAnimationType() != PlayerAnimationType.ARM_SWING) return;
        Player p = e.getPlayer();
        ConfigurationSection a = ability();
        if (a == null) return;

        if (a.getBoolean("require-sneak", true) && !p.isSneaking()) return;
        ItemStack hand = p.getInventory().getItemInMainHand();
        if (!plugin.weapons().is(hand, NetheriteSpear.ID)) return;
        if (!p.hasPermission("customweapons.use")) return;
        if (plugin.invisibility().isInvisible(p)) return;

        long now = System.currentTimeMillis();
        long until = cooldownUntil.getOrDefault(p.getUniqueId(), 0L);
        if (now < until) {
            long secs = (until - now + 999) / 1000;
            p.sendActionBar(plugin.msg("cooldown", Placeholder.unparsed("seconds", String.valueOf(secs))));
            return;
        }
        // Doppelte Ausloesung im selben Moment verhindern
        int tick = Bukkit.getCurrentTick();
        Integer last = pending.get(p.getUniqueId());
        if (last != null && tick - last < 5) return;
        pending.put(p.getUniqueId(), tick);

        Vector look = p.getLocation().getDirection();

        // Vanilla-Lunge braucht 1-2 Ticks, bis die Bewegung da ist -> danach pruefen
        Bukkit.getScheduler().runTaskLater(plugin, () -> {
            if (!p.isOnline()) return;
            Vector vel = p.getVelocity();
            Vector horizontal = new Vector(vel.getX(), 0, vel.getZ());
            Vector dir;

            if (horizontal.length() >= a.getDouble("detect-speed", 0.35)) {
                dir = vel.clone().normalize();                    // echter Lunge erkannt
            } else if (a.getBoolean("fallback-dash", true)) {
                double strength = a.getDouble("fallback-strength", 1.6);
                Vector dash = look.clone().multiply(strength);
                dash.setY(Math.max(dash.getY(), 0.15));
                p.setVelocity(dash);                              // eigener Dash
                dir = look.clone().normalize();
            } else {
                return;                                           // kein Lunge -> nichts passiert
            }

            activate(p, dir);
            cooldownUntil.put(p.getUniqueId(),
                    System.currentTimeMillis() + (long) (a.getDouble("cooldown-seconds", 12) * 1000));
        }, 2L);
    }

    private void activate(Player p, Vector dir) {
        int ticks = (int) Math.round(ability().getDouble("invisibility-seconds", 6) * 20);
        plugin.invisibility().begin(p, ticks);

        World w = p.getWorld();
        w.playSound(p.getLocation(), Sound.ENTITY_BREEZE_WIND_BURST, 0.8f, 0.6f);
        w.playSound(p.getLocation(), Sound.BLOCK_FIRE_EXTINGUISH, 0.5f, 0.7f);
        smokeTrail(p, dir);
    }

    private void smokeTrail(Player p, Vector dir) {
        ConfigurationSection c = plugin.getConfig().getConfigurationSection("netherite-spear.particles");
        int trailTicks = c == null ? 14 : c.getInt("trail-ticks", 14);
        int perTick = c == null ? 7 : c.getInt("per-tick", 7);
        double speed = c == null ? 0.18 : c.getDouble("speed", 0.18);
        double spread = c == null ? 0.3 : c.getDouble("spread", 0.3);
        int burst = c == null ? 25 : c.getInt("burst", 25);

        // Wolke am Startpunkt
        Location start = p.getLocation().add(0, 0.9, 0);
        p.getWorld().spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, start, burst, 0.4, 0.5, 0.4, 0.02, null, true);

        Vector d = dir.clone().normalize();
        new BukkitRunnable() {
            int t = 0;

            @Override
            public void run() {
                if (!p.isOnline() || t++ >= trailTicks) {
                    cancel();
                    return;
                }
                ThreadLocalRandom r = ThreadLocalRandom.current();
                Location base = p.getLocation().add(0, 0.9, 0);
                for (int i = 0; i < perTick; i++) {
                    Location at = base.clone().add(
                            r.nextGaussian() * spread, r.nextGaussian() * spread * 1.2, r.nextGaussian() * spread);
                    // count = 0 -> offset ist die Flugrichtung, extra = Geschwindigkeit
                    p.getWorld().spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, at, 0,
                            d.getX() + r.nextGaussian() * 0.08,
                            d.getY() + r.nextGaussian() * 0.08,
                            d.getZ() + r.nextGaussian() * 0.08,
                            speed * (0.7 + r.nextDouble() * 0.6), null, true);
                }
            }
        }.runTaskTimer(plugin, 0L, 1L);
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        pending.remove(e.getPlayer().getUniqueId());
    }
}
