package de.customweapons.weapon;

import de.customweapons.CustomWeaponsPlugin;
import org.bukkit.NamespacedKey;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Predicate;
import java.util.function.Supplier;

/**
 * Zentrale Liste aller Custom Waffen.
 * Neue Waffe hinzufuegen = im Konstruktor eine Zeile register(...) ergaenzen.
 */
public final class WeaponRegistry {

    private record Entry(Supplier<ItemStack> factory, Predicate<ItemStack> upgrader) {}

    private final NamespacedKey weaponKey;
    private final Map<String, Entry> weapons = new LinkedHashMap<>();

    public WeaponRegistry(CustomWeaponsPlugin plugin) {
        this.weaponKey = new NamespacedKey(plugin, "weapon");
        NetheriteSpear spear = new NetheriteSpear(plugin, this);
        register(NetheriteSpear.ID, spear::create, spear::upgrade);
    }

    private void register(String id, Supplier<ItemStack> factory, Predicate<ItemStack> upgrader) {
        weapons.put(id, new Entry(factory, upgrader));
    }

    public NamespacedKey weaponKey() {
        return weaponKey;
    }

    public List<String> ids() {
        return List.copyOf(weapons.keySet());
    }

    public ItemStack create(String id) {
        Entry e = weapons.get(id);
        return e == null ? null : e.factory().get();
    }

    /** Aktualisiert eine vorhandene Custom Waffe. @return true, wenn sich das Item geaendert hat */
    public boolean upgrade(ItemStack item) {
        String id = idOf(item);
        Entry e = id == null ? null : weapons.get(id);
        return e != null && e.upgrader().test(item);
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
