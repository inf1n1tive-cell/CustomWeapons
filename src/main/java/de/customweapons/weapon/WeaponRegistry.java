package de.customweapons.weapon;

import de.customweapons.CustomWeaponsPlugin;
import org.bukkit.NamespacedKey;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;

/**
 * Zentrale Liste aller Custom Waffen.
 * Neue Waffe hinzufuegen = hier eine Zeile in register(...) ergaenzen.
 */
public final class WeaponRegistry {

    private final NamespacedKey weaponKey;
    private final Map<String, Supplier<ItemStack>> factories = new LinkedHashMap<>();

    public WeaponRegistry(CustomWeaponsPlugin plugin) {
        this.weaponKey = new NamespacedKey(plugin, "weapon");
        NetheriteSpear spear = new NetheriteSpear(plugin, this);
        factories.put(NetheriteSpear.ID, spear::create);
    }

    public NamespacedKey weaponKey() {
        return weaponKey;
    }

    public List<String> ids() {
        return List.copyOf(factories.keySet());
    }

    public ItemStack create(String id) {
        Supplier<ItemStack> f = factories.get(id);
        return f == null ? null : f.get();
    }

    /** Liefert die Waffen-ID eines Items oder null. */
    public String idOf(ItemStack item) {
        if (item == null || item.isEmpty() || !item.hasItemMeta()) return null;
        return item.getItemMeta().getPersistentDataContainer().get(weaponKey, PersistentDataType.STRING);
    }

    public boolean is(ItemStack item, String id) {
        return id.equals(idOf(item));
    }
}
