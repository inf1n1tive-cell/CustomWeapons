package de.customweapons.weapon;

import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerItemDamageEvent;
import org.bukkit.event.player.PlayerItemHeldEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;

/**
 * Haelt Custom Waffen in Schuss:
 *  - kein Haltbarkeitsverlust (zusaetzlich zu "unzerstoerbar")
 *  - alte Waffen werden beim Joinen und beim Auswaehlen automatisch aktualisiert
 */
public final class WeaponMaintenanceListener implements Listener {

    private final WeaponRegistry registry;

    public WeaponMaintenanceListener(WeaponRegistry registry) {
        this.registry = registry;
    }

    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onItemDamage(PlayerItemDamageEvent e) {
        if (registry.idOf(e.getItem()) != null) {
            e.setCancelled(true);
        }
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent e) {
        upgradeInventory(e.getPlayer());
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onHeld(PlayerItemHeldEvent e) {
        PlayerInventory inv = e.getPlayer().getInventory();
        ItemStack item = inv.getItem(e.getNewSlot());
        if (item != null && registry.upgrade(item)) {
            inv.setItem(e.getNewSlot(), item);
        }
    }

    private void upgradeInventory(Player p) {
        PlayerInventory inv = p.getInventory();
        for (int slot = 0; slot < inv.getSize(); slot++) {
            ItemStack item = inv.getItem(slot);
            if (item != null && registry.upgrade(item)) {
                inv.setItem(slot, item);
            }
        }
    }
}
