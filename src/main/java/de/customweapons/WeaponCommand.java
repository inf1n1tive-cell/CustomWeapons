package de.customweapons;

import net.kyori.adventure.text.minimessage.tag.resolver.Placeholder;
import org.bukkit.Bukkit;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabCompleter;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.jetbrains.annotations.NotNull;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public final class WeaponCommand implements CommandExecutor, TabCompleter {

    private static final String ADMIN = "customweapons.admin";
    private static final String DEBUG = "customweapons.debug";

    private final CustomWeaponsPlugin plugin;

    public WeaponCommand(CustomWeaponsPlugin plugin) {
        this.plugin = plugin;
    }

    @Override
    public boolean onCommand(@NotNull CommandSender sender, @NotNull Command command,
                             @NotNull String label, @NotNull String[] args) {
        if (args.length == 0) {
            sender.sendMessage(CustomWeaponsPlugin.mm(
                    "<gray>/" + label + " give <spieler> [waffe]  <dark_gray>|</dark_gray>  /" + label
                            + " reload  <dark_gray>|</dark_gray>  /" + label + " debug"));
            return true;
        }

        switch (args[0].toLowerCase(Locale.ROOT)) {
            case "reload" -> {
                if (!checkPerm(sender, ADMIN)) return true;
                plugin.reloadAll();
                sender.sendMessage(plugin.prefixed("reloaded"));
            }
            case "debug" -> {
                if (!checkPerm(sender, DEBUG)) return true;
                if (!(sender instanceof Player p)) {
                    sender.sendMessage(CustomWeaponsPlugin.mm("<red>Nur im Spiel moeglich."));
                    return true;
                }
                boolean on = plugin.lunge().toggleDebug(p);
                sender.sendMessage(plugin.prefixed(on ? "debug-on" : "debug-off"));
            }
            case "give" -> {
                if (!checkPerm(sender, ADMIN)) return true;
                Player target;
                if (args.length >= 2) {
                    target = Bukkit.getPlayerExact(args[1]);
                } else if (sender instanceof Player p) {
                    target = p;
                } else {
                    target = null;
                }
                if (target == null) {
                    sender.sendMessage(plugin.prefixed("player-not-found"));
                    return true;
                }
                String id = args.length >= 3 ? args[2].toLowerCase(Locale.ROOT) : "netherite_spear";
                ItemStack item = plugin.weapons().create(id);
                if (item == null) {
                    sender.sendMessage(plugin.prefixed("unknown-weapon",
                            Placeholder.unparsed("list", String.join(", ", plugin.weapons().ids()))));
                    return true;
                }
                target.getInventory().addItem(item).values()
                        .forEach(rest -> target.getWorld().dropItemNaturally(target.getLocation(), rest));
                target.sendMessage(plugin.prefixed("received", Placeholder.component("weapon", item.effectiveName())));
                if (target != sender) {
                    sender.sendMessage(plugin.prefixed("given",
                            Placeholder.unparsed("player", target.getName()),
                            Placeholder.component("weapon", item.effectiveName())));
                }
            }
            default -> sender.sendMessage(CustomWeaponsPlugin.mm("<red>Unbekannter Unterbefehl."));
        }
        return true;
    }

    private boolean checkPerm(CommandSender sender, String perm) {
        if (sender.hasPermission(perm)) return true;
        sender.sendMessage(plugin.prefixed("no-permission"));
        return false;
    }

    @Override
    public List<String> onTabComplete(@NotNull CommandSender sender, @NotNull Command command,
                                      @NotNull String alias, @NotNull String[] args) {
        List<String> out = new ArrayList<>();
        if (args.length == 1) {
            if (sender.hasPermission(ADMIN)) {
                out.add("give");
                out.add("reload");
            }
            if (sender.hasPermission(DEBUG)) out.add("debug");
        } else if (args.length == 2 && args[0].equalsIgnoreCase("give") && sender.hasPermission(ADMIN)) {
            Bukkit.getOnlinePlayers().forEach(p -> out.add(p.getName()));
        } else if (args.length == 3 && args[0].equalsIgnoreCase("give") && sender.hasPermission(ADMIN)) {
            out.addAll(plugin.weapons().ids());
        }
        String last = args[args.length - 1].toLowerCase(Locale.ROOT);
        out.removeIf(s -> !s.toLowerCase(Locale.ROOT).startsWith(last));
        return out;
    }
}
