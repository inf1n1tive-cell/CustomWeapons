package de.customweapons.pack;

import de.customweapons.CustomWeaponsPlugin;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

/**
 * Kopiert das Bedrock-Pack und das Item-Mapping in den Geyser-Ordner.
 * Laeuft in onLoad(), also bevor Geyser startet.
 */
public final class GeyserInstaller {

    private final CustomWeaponsPlugin plugin;

    public GeyserInstaller(CustomWeaponsPlugin plugin) {
        this.plugin = plugin;
    }

    public void install() {
        Path pluginsDir = plugin.getDataFolder().toPath().getParent();
        String folder = plugin.getConfig().getString("geyser.folder", "Geyser-Spigot");
        Path geyser = pluginsDir.resolve(folder);

        if (!Files.isDirectory(geyser)) {
            // Manche Hoster nennen den Ordner anders -> suchen
            try (var stream = Files.list(pluginsDir)) {
                geyser = stream.filter(Files::isDirectory)
                        .filter(p -> p.getFileName().toString().toLowerCase().startsWith("geyser"))
                        .findFirst().orElse(null);
            } catch (IOException e) {
                geyser = null;
            }
        }
        if (geyser == null) {
            plugin.getLogger().warning("Geyser-Ordner nicht gefunden - Bedrock-Texturen werden nicht installiert. "
                    + "Starte den Server einmal mit Geyser und danach neu.");
            return;
        }

        boolean changed = false;
        changed |= copy("packs/CustomWeapons-Bedrock.mcpack", geyser.resolve("packs/CustomWeapons-Bedrock.mcpack"));
        changed |= copy("packs/geyser_mappings.json", geyser.resolve("custom_mappings/customweapons.json"));
        enableCustomContent(geyser.resolve("config.yml"));

        if (changed) {
            plugin.getLogger().info("Bedrock-Pack und Geyser-Mapping installiert/aktualisiert in " + geyser);
        }
    }

    private boolean copy(String resource, Path target) {
        try (InputStream in = plugin.getResource(resource)) {
            if (in == null) {
                plugin.getLogger().warning("Ressource fehlt in der Jar: " + resource);
                return false;
            }
            byte[] data = in.readAllBytes();
            if (Files.exists(target) && Arrays.equals(Files.readAllBytes(target), data)) return false;
            Files.createDirectories(target.getParent());
            Files.write(target, data);
            return true;
        } catch (IOException e) {
            plugin.getLogger().warning("Konnte " + target + " nicht schreiben: " + e.getMessage());
            return false;
        }
    }

    /** Custom Items funktionieren nur mit enable-custom-content: true in Geysers config.yml. */
    private void enableCustomContent(Path config) {
        try {
            if (!Files.exists(config)) return;
            String text = Files.readString(config, StandardCharsets.UTF_8);
            String fixed = text.replaceAll("(?m)^(\\s*)enable-custom-content:\\s*false", "$1enable-custom-content: true");
            if (!fixed.equals(text)) {
                Files.writeString(config, fixed, StandardCharsets.UTF_8);
                plugin.getLogger().info("Geyser: enable-custom-content auf true gesetzt.");
            }
        } catch (IOException e) {
            plugin.getLogger().warning("Konnte Geyser-Config nicht pruefen: " + e.getMessage());
        }
    }
}
