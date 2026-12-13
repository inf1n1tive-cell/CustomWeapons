package de.customweapons;

import de.customweapons.ability.InvisibilityManager;
import de.customweapons.ability.ShadowLungeListener;
import de.customweapons.pack.GeyserInstaller;
import de.customweapons.pack.ResourcePackService;
import de.customweapons.weapon.WeaponMaintenanceListener;
import de.customweapons.weapon.WeaponRegistry;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.minimessage.MiniMessage;
import net.kyori.adventure.text.minimessage.tag.resolver.TagResolver;
import org.bukkit.command.PluginCommand;
import org.bukkit.configuration.file.FileConfiguration;
import org.bukkit.plugin.java.JavaPlugin;

public final class CustomWeaponsPlugin extends JavaPlugin {

    public static final String NAMESPACE = "customweapons";
    private static final int CONFIG_VERSION = 2;

    private static final MiniMessage MM = MiniMessage.miniMessage();

    private WeaponRegistry weapons;
    private InvisibilityManager invisibility;
    private ShadowLungeListener lunge;
    private ResourcePackService resourcePacks;

    @Override
    public void onLoad() {
        // Laeuft VOR Geyser.onEnable -> Pack + Mapping sind beim ersten Start schon da.
        saveDefaultConfig();
        reloadConfig();
        migrateConfig();
        if (getConfig().getBoolean("geyser.auto-install", true)) {
            new GeyserInstaller(this).install();
        }
    }

    /** Ergaenzt neue Config-Eintraege, ohne eigene Einstellungen zu ueberschreiben. */
    private void migrateConfig() {
        FileConfiguration c = getConfig();
        if (c.getInt("config-version", 1) < CONFIG_VERSION) {
            // Partikel-Werte von Version 1 durch die neuen (sichtbareren) Standardwerte ersetzen
            c.set("netherite-spear.particles", null);
            c.set("config-version", CONFIG_VERSION);
        }
        c.options().copyDefaults(true);
        saveConfig();
    }

    @Override
    public void onEnable() {
        weapons = new WeaponRegistry(this);
        invisibility = new InvisibilityManager(this);
        lunge = new ShadowLungeListener(this);
        resourcePacks = new ResourcePackService(this);

        getServer().getPluginManager().registerEvents(invisibility, this);
        getServer().getPluginManager().registerEvents(lunge, this);
        getServer().getPluginManager().registerEvents(new WeaponMaintenanceListener(weapons), this);
        getServer().getPluginManager().registerEvents(resourcePacks, this);

        WeaponCommand cmd = new WeaponCommand(this);
        PluginCommand pc = getCommand("customweapons");
        if (pc != null) {
            pc.setExecutor(cmd);
            pc.setTabCompleter(cmd);
        }

        invisibility.start();
        resourcePacks.start();
        getLogger().info("CustomWeapons aktiviert. Waffen: " + String.join(", ", weapons.ids()));
    }

    @Override
    public void onDisable() {
        if (invisibility != null) invisibility.shutdown();
        if (resourcePacks != null) resourcePacks.shutdown();
    }

    public void reloadAll() {
        reloadConfig();
        resourcePacks.shutdown();
        resourcePacks.start();
    }

    public WeaponRegistry weapons() { return weapons; }
    public InvisibilityManager invisibility() { return invisibility; }
    public ShadowLungeListener lunge() { return lunge; }

    private String raw(String key) {
        // getString ohne eigenen Standardwert -> nutzt die Standardwerte aus der Jar (neue Keys)
        String s = getConfig().getString("messages." + key);
        return s == null ? key : s;
    }

    public Component msg(String key, TagResolver... resolvers) {
        return MM.deserialize(raw(key), resolvers);
    }

    public Component prefixed(String key, TagResolver... resolvers) {
        String prefix = getConfig().getString("messages.prefix");
        return MM.deserialize((prefix == null ? "" : prefix) + raw(key), resolvers);
    }

    public static Component mm(String raw) {
        return MM.deserialize(raw == null ? "" : raw);
    }
}
