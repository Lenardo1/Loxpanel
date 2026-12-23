# Sicherheit

## Sicherheitslücke melden

Bitte **nicht** als öffentliches Issue, sondern privat über GitHub:

1. Im Repository auf **Security → Report a vulnerability** gehen
   (<https://github.com/Lenardo1/Loxpanel/security/advisories/new>).
2. Beschreiben, was betroffen ist, wie es sich auslösen lässt und welche
   Version du geprüft hast.

Die Meldung sehen nur du und der Betreuer des Projekts. Ich antworte in der
Regel innerhalb weniger Tage, bespreche die Korrektur mit dir und veröffentliche
die Meldung erst zusammen mit einem Update. Wenn du möchtest, wirst du darin mit
deinem GitHub-Namen als Finder genannt.

Bitte teste nur an deiner eigenen Anlage und nicht an fremden.

## Unterstützte Versionen

Korrekturen gibt es für die jeweils neueste Version (LoxBerry-Plugin,
Docker-Image, Android-App). Bitte vor einer Meldung prüfen, ob die Lücke dort
noch besteht.

## Was LoxPanel voraussetzt

LoxPanel ist für ein vertrautes Heimnetz gebaut. Die Visu auf den Displays und
die Schnittstellen für Loxone brauchen absichtlich kein Kennwort; der
Konfigurator und alle Einstellungen sind durch ein Kennwort geschützt. Bitte
LoxPanel nicht per Portfreigabe ins Internet stellen, für unterwegs ein VPN
nutzen. Mehr dazu im [README](README.md#sicherheit).
