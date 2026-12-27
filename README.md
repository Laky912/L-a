# KitsPlaks

Plugin de kits para Paper 26.2 (Java 25), creado para VantaMC.

## Comandos

- `/kits` — abre el selector visual.
- `/kit <nombre>` — reclama la shulker completa del kit.
- `/setkit <nombre>` — guarda la shulker que tienes en la mano principal.
- `/kits reload` — recarga config.yml y kits.yml (administración).

## Configuración inicial

Los kits SPARK, VOLTEX, ELITE, VOLTEX+, GHOST, HYPER y PRIME vienen precargados en config.yml. Sostén la shulker y ejecuta, por ejemplo, `/setkit SPARK`. El objeto completo se serializa en plugins/KitsPlaks/kits.yml y se entrega intacto al reclamar.

Permiso administrativo: `kitsplaks.admin`. Los permisos individuales se configuran en config.yml.

## Compilación

Requiere JDK 25 y Gradle 9. Ejecuta `gradle clean build`. El archivo queda en `build/libs/KitsPlaks-1.0.0.jar`.
