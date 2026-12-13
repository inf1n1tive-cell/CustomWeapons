package de.customweapons.pack;

import com.sun.net.httpserver.HttpServer;
import de.customweapons.CustomWeaponsPlugin;
import net.kyori.adventure.resource.ResourcePackInfo;
import net.kyori.adventure.resource.ResourcePackRequest;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.URI;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.UUID;
import java.util.concurrent.Executors;

/** Schickt Java-Spielern das Resource Pack mit den Waffen-Texturen. */
public final class ResourcePackService implements Listener {

    private static final String FILE = "CustomWeapons-JavaPack.zip";

    private final CustomWeaponsPlugin plugin;
    private byte[] pack;
    private String sha1;
    private UUID packId;
    private String url;
    private HttpServer server;

    public ResourcePackService(CustomWeaponsPlugin plugin) {
        this.plugin = plugin;
    }

    public void start() {
        url = null;
        try (InputStream in = plugin.getResource("packs/" + FILE)) {
            if (in == null) {
                plugin.getLogger().warning("Java-Pack fehlt in der Jar.");
                return;
            }
            pack = in.readAllBytes();
            sha1 = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-1").digest(pack));
            packId = UUID.nameUUIDFromBytes(("customweapons-" + sha1).getBytes());
        } catch (Exception e) {
            plugin.getLogger().warning("Java-Pack konnte nicht gelesen werden: " + e.getMessage());
            return;
        }

        var cfg = plugin.getConfig();
        String mode = cfg.getString("resource-pack.mode", "url");
        switch (mode) {
            case "url" -> url = cfg.getString("resource-pack.url", "");
            case "self-host" -> startServer(cfg.getInt("resource-pack.self-host.port", 8123),
                    cfg.getString("resource-pack.self-host.public-address", ""));
            default -> { /* none */ }
        }
        if (url != null && !url.isBlank()) {
            plugin.getLogger().info("Java-Pack: " + url + " (sha1 " + sha1 + ")");
            for (Player p : Bukkit.getOnlinePlayers()) send(p);
        }
    }

    private void startServer(int port, String address) {
        if (address == null || address.isBlank()) {
            address = Bukkit.getIp();
        }
        if (address == null || address.isBlank()) {
            plugin.getLogger().warning("self-host: Bitte resource-pack.self-host.public-address in der Config setzen.");
            return;
        }
        try {
            server = HttpServer.create(new InetSocketAddress(port), 0);
            server.createContext("/" + FILE, ex -> {
                ex.getResponseHeaders().add("Content-Type", "application/zip");
                ex.sendResponseHeaders(200, pack.length);
                try (OutputStream os = ex.getResponseBody()) {
                    os.write(pack);
                }
            });
            server.setExecutor(Executors.newFixedThreadPool(2));
            server.start();
            url = "http://" + address + ":" + port + "/" + FILE;
        } catch (IOException e) {
            plugin.getLogger().warning("self-host: Port " + port + " konnte nicht geoeffnet werden: " + e.getMessage());
        }
    }

    public void shutdown() {
        if (server != null) {
            server.stop(0);
            server = null;
        }
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        Bukkit.getScheduler().runTaskLater(plugin, () -> {
            if (p.isOnline()) send(p);
        }, 20L);
    }

    private void send(Player p) {
        if (url == null || url.isBlank() || sha1 == null) return;
        // Bedrock-Spieler (Floodgate) bekommen ihr Pack ueber Geyser
        if (p.getUniqueId().getMostSignificantBits() == 0L) return;
        try {
            ResourcePackInfo info = ResourcePackInfo.resourcePackInfo(packId, URI.create(url), sha1);
            ResourcePackRequest req = ResourcePackRequest.resourcePackRequest()
                    .packs(info)
                    .replace(false)
                    .required(plugin.getConfig().getBoolean("resource-pack.required", false))
                    .prompt(CustomWeaponsPlugin.mm(plugin.getConfig().getString("resource-pack.prompt", "")))
                    .build();
            p.sendResourcePacks(req);
        } catch (IllegalArgumentException ex) {
            plugin.getLogger().warning("Ungueltige Pack-URL: " + url);
        }
    }
}
