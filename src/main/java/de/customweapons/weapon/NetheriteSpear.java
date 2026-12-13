package de.customweapons.weapon;

import de.customweapons.CustomWeaponsPlugin;
import io.papermc.paper.registry.RegistryAccess;
import io.papermc.paper.registry.RegistryKey;
import net.kyori.adventure.text.Component;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.enchantments.Enchantment;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.ArrayList;
import java.util.List;

/** Schattenspeer: Netherite-Speer mit Lunge V, unzerstoerbar, mit eigenem Modell. */
public final class NetheriteSpear {

    public static final String ID = "netherite_spear";

    private final CustomWeaponsPlugin plugin;
    private final WeaponRegistry registry;
    private final NamespacedKey model = new NamespacedKey(CustomWeaponsPlugin.NAMESPACE, ID);

    NetheriteSpear(CustomWeaponsPlugin plugin, WeaponRegistry registry) {
        this.plugin = plugin;
        this.registry = registry;
    }

    public ItemStack create() {
        Material mat = Material.matchMaterial("minecraft:netherite_spear");
        if (mat == null) {
            plugin.getLogger().severe("minecraft:netherite_spear existiert auf diesem Server nicht!");
            mat = Material.NETHERITE_SWORD;
        }
        ItemStack item = new ItemStack(mat);
        var cfg = plugin.getConfig();

        item.editMeta(meta -> {
            meta.displayName(CustomWeaponsPlugin.mm(cfg.getString("netherite-spear.name", "Schattenspeer")));

            List<Component> lore = new ArrayList<>();
            for (String line : cfg.getStringList("netherite-spear.lore")) {
                lore.add(CustomWeaponsPlugin.mm(line));
            }
            meta.lore(lore);

            Enchantment lunge = RegistryAccess.registryAccess()
                    .getRegistry(RegistryKey.ENCHANTMENT)
                    .get(NamespacedKey.minecraft("lunge"));
            if (lunge != null) {
                meta.addEnchant(lunge, cfg.getInt("netherite-spear.lunge-level", 5), true);
            } else {
                plugin.getLogger().warning("Verzauberung minecraft:lunge nicht gefunden.");
            }

            // Unendliche Haltbarkeit
            meta.setUnbreakable(true);
            // Verweist auf assets/customweapons/items/netherite_spear.json im Resource Pack
            meta.setItemModel(model);
            meta.getPersistentDataContainer().set(registry.weaponKey(), PersistentDataType.STRING, ID);
        });
        return item;
    }

    /**
     * Bringt einen schon vorhandenen Speer auf den neuesten Stand
     * (z.B. Speere von vor dem Update: unzerstoerbar machen, Haltbarkeit reparieren).
     * Name, Lore und Verzauberungen bleiben unangetastet.
     *
     * @return true, wenn das Item veraendert wurde
     */
    public boolean upgrade(ItemStack item) {
        ItemMeta meta = item.getItemMeta();
        if (meta == null) return false;
        boolean changed = false;
        if (!meta.isUnbreakable()) {
            meta.setUnbreakable(true);
            changed = true;
        }
        if (meta instanceof org.bukkit.inventory.meta.Damageable dmg && dmg.hasDamage()) {
            dmg.setDamage(0);
            changed = true;
        }
        if (!meta.hasItemModel() || !model.equals(meta.getItemModel())) {
            meta.setItemModel(model);
            changed = true;
        }
        if (changed) item.setItemMeta(meta);
        return changed;
    }
}
