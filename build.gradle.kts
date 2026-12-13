plugins {
    java
}

group = "de.customweapons"
version = "1.2.0"

repositories {
    mavenCentral()
    maven("https://repo.papermc.io/repository/maven-public/")
}

dependencies {
    // Gegen die stabile 26.1-API gebaut; laeuft auch auf Paper 26.3.
    compileOnly("io.papermc.paper:paper-api:26.1.2.build.+")
}

java {
    toolchain.languageVersion.set(JavaLanguageVersion.of(25))
}

tasks.withType<JavaCompile> {
    options.encoding = "UTF-8"
}

// --- Resource Packs zippen und in die Plugin-Jar packen ---------------------
val javaPackZip by tasks.registering(Zip::class) {
    from("packs/java")
    archiveFileName.set("CustomWeapons-JavaPack.zip")
    destinationDirectory.set(layout.buildDirectory.dir("packs"))
    isPreserveFileTimestamps = false
    isReproducibleFileOrder = true
}

val bedrockPackZip by tasks.registering(Zip::class) {
    from("packs/bedrock")
    archiveFileName.set("CustomWeapons-Bedrock.mcpack")
    destinationDirectory.set(layout.buildDirectory.dir("packs"))
    isPreserveFileTimestamps = false
    isReproducibleFileOrder = true
}

tasks.processResources {
    inputs.property("version", project.version)
    filesMatching("plugin.yml") {
        expand("version" to project.version)
    }
    from(javaPackZip) { into("packs") }
    from(bedrockPackZip) { into("packs") }
    from("packs/geyser_mappings.json") { into("packs") }
}

tasks.jar {
    archiveFileName.set("CustomWeapons.jar")
}
