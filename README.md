# CustomWeapons

Custom Waffen fuer Paper 26.3 mit eigenen Texturen fuer **Java und Bedrock** (Geyser + Floodgate).

## Download

Neueste Version: **[CustomWeapons.jar](../../releases/latest/download/CustomWeapons.jar)**
(Alle Builds unter *Releases*.)

## Installation

1. `CustomWeapons.jar` in den `plugins`-Ordner legen.
2. Server neu starten. Fertig.

Das Plugin erledigt beim Start automatisch:
- Bedrock-Pack -> `plugins/Geyser-Spigot/packs/`
- Item-Mapping -> `plugins/Geyser-Spigot/custom_mappings/`
- setzt `enable-custom-content: true` in der Geyser-Config
- schickt Java-Spielern das Texturen-Pack beim Joinen

## Waffen

### Schattenspeer (`netherite_spear`)
- Netherite-Speer mit **Lunge V**
- **3D-Modell** in der Hand (Java und Bedrock), im Inventar als Pixel-Icon
- **Schleichen + Lunge** -> echte Unsichtbarkeit (auch Ruestung und Items unsichtbar)
  und Lagerfeuer-Rauchwolken fliegen in Dash-Richtung
- Cooldown, Dauer und Partikel in `config.yml` einstellbar

## Befehle

| Befehl | Beschreibung |
|---|---|
| `/cw give <spieler> [waffe]` | Waffe geben |
| `/cw reload` | Config neu laden |

Permission: `customweapons.admin` (OP), `customweapons.use` (alle).

## Java-Texturen

Java-Spieler laden das Pack ueber die URL in `config.yml` (`resource-pack.url`).
Standard ist das neueste GitHub-Release - dafuer muss dieses Repository **oeffentlich** sein.
Alternative: `mode: self-host` mit freiem Port.

## Selbst bauen

JDK 25 + Gradle 9.1: `gradle build` -> `build/libs/CustomWeapons.jar`
Texturen neu erzeugen: `python3 tools/make_textures.py`
3D-Modell (Java + Bedrock) neu erzeugen: `python3 tools/make_3d_model.py`
Vorschau rendern: `python3 tools/preview_3d.py vorschau.png`
