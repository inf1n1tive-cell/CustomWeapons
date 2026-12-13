package de.customweapons;

import de.customweapons.ability.InvisibilityManager;
import de.customweapons.ability.ShadowLungeListener;
import de.customweapons.pack.GeyserInstaller;
import de.customweapons.pack.ResourcePackService;
import de.customweapons.weapon.WeaponRegistry;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.minimessage.MiniMessage;
import net.kyori.adventure.text.minimessage.tag.resolver.TagResolver;
import org.bukkit.command.PluginCommand;
import org.bukkit.plugin.java.JavaPlugin;

public final class CustomWeaponsPlugin extends JavaPlugin {

    public static final String NAMESPACE = "customweapons";

    private static final MiniMessage MM = MiniMessage.miniMessage();

    private WeaponRegistry weapons;
    private InvisibilityManager invisibility;
    private ResourcePackService resourcePacks;

    @Override
    public void onLoad() {
        // Laeuft VOR Geyser.onEnable -> Pack + Mapping sind beim ersten Start schon da.
        saveDefaultConfig();
        reloadConfig();
        if (getConfig().getBoolean("geyser.auto-install", true)) {
            new GeyserInstaller(this).install();
        }
    }

    @Override
    public void onEnable() {
        weapons = new WeaponRegistry(this);
        invisibility = new InvisibilityManager(this);
        resourcePacks = new ResourcePackService(this);

        getServer().getPluginManager().registerEvents(invisibility, this);
        getServer().getPluginManager().registerEvents(new ShadowLungeListener(this), this);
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

    public Component msg(String key, TagResolver... resolvers) {
        String raw = getConfig().getString("messages." + key, key);
        return MM.deserialize(raw, resolvers);
    }

    public Component prefixed(String key, TagResolver... resolvers) {
        String prefix = getConfig().getString("messages.prefix", "");
        String raw = getConfig().getString("messages." + key, key);
        return MM.deserialize(prefix + raw, resolvers);
    }

    public static Component mm(String raw) {
        return MM.deserialize(raw == null ? "" : raw);
    }
}
