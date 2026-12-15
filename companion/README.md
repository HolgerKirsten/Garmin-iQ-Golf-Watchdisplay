# PrayForPar Golf Companion – erster Teststand

Die Android-App importiert eine vorbereitete abgeschlossene Runde und sendet die Kennzahlen an das aktive Watchface für die Approach S70 (42 mm). Einzelschläge bleiben in der lokalen Snapshot-Datei; das Watchface empfängt nur die benötigten Kennzahlen. Kein Garmin-Konto-Login in der Android-App und kein dauerhafter Backend-Dienst.

## Golfdaten aus dem Activity KI Coach verwenden

Der Coach nutzt `garminconnect` und die nicht offiziell dokumentierten Golf-Community-Endpunkte für Scorecards und GPS-Einzelschläge. Der Adapter verwendet dieselbe Datenquelle über die Golf-Methoden von `garminconnect` 0.3.22. Das ist ein privater Testweg, keine offizielle Golf-Premium-Freigabe und unabhängig von ROUVY.

Auf dem PC oder NUK in einer virtuellen Python-Umgebung aus dem Projektordner:

```text
python -m pip install garminconnect==0.3.22
python -B companion/coach_sync.py live --list
python -B companion/coach_sync.py live --card SCORECARD_ID --include-shots > snapshot.json
```

`SCORECARD_ID` durch die numerische ID einer abgeschlossenen Runde ersetzen. Das Token-Verzeichnis ist standardmäßig `~/.garminconnect`, alternativ `--tokenstore PFAD`. Bei fehlender kompatibler Sitzung `live --list --login` im eigenen interaktiven PC-/NUK-Terminal starten. Die Drittbibliothek führt die Anmeldung aus. Passwort, MFA-Code und Sitzungstoken gehören nicht in den Chat, in die Android-App oder ins Projekt. Wenn nur der Schlagabruf scheitert, den Scorecard-Test ohne `--include-shots` wiederholen. Leere Schlagdaten sind kein Nachweis für GPS-Zugriff.

Alternativ vorhandene Golf-JSON-Dateien aus dem Coach offline verarbeiten (Detailantwort mit `scorecardDetails`, optionale Schlagantwort mit `holeShots`, beide aus derselben Runde):

```text
python -B companion/coach_sync.py files scorecard-detail.json --shots hole-shots.json > snapshot.json
```

Unter Windows PowerShell 5 die Umleitung in `cmd.exe` ausführen, damit die Datei nicht als UTF-16 geschrieben wird. Danach `snapshot.json` wie unten beschrieben mit der Android-App öffnen. Die Tests belegen die Konvertierung mit künstlichen Testdaten, nicht den Livezugriff auf ein Garmin-Konto.

## Am PC testen

1. Aus dem Projektordner mit Python 3 ausführen: `python -B companion/round_sync.py companion/example-round.json > snapshot.json`. Unter Windows PowerShell 5 stattdessen in `cmd.exe` umleiten (PowerShell 5 schreibt sonst UTF-16).
2. Watchface mit Garmin Connect IQ SDK für `approachs7042mm` bauen, auf der Uhr installieren und als aktives Watchface auswählen. Die Anwendungs-ID aus `manifest.xml` beim Build nicht ändern.
3. `companion/android` in Android Studio öffnen: JDK 17, Android SDK 35 und Gradle 8.11.1 verwenden. Debug-App auf dem mit der Uhr gekoppelten Android-Telefon installieren. Garmin Connect muss auf dem Telefon verfügbar sein.
4. `snapshot.json` aufs Telefon kopieren. In der App „Runden-Snapshot öffnen“, dann „An Garmin-Uhr senden“ und die Uhr auswählen. Im Data-Profil Sollwerte mit der JSON-Ausgabe vergleichen: Score 36, +1 zu Par, 18 Putts, 89 % GIR, 50 % Fairways. Die SDK-Sendemeldung allein bestätigt noch nicht, dass das Watchface den Wert gespeichert hat.
5. Zweiten Snapshot ohne Handicap/Putts/Netto-Wert senden und auf der Uhr prüfen, dass dort kein alter Wert stehen bleibt. Danach mit Neustart der Uhr die Persistenz testen.

## Eingabe und Grenzen

`example-round.json` zeigt das interne Format: eine komplette 9- oder 18-Loch-Runde mit Loch, Par, Brutto-Schlägen und optional Putts, Fairway-Treffer, GIR und Einzelschlägen. Optional sind Handicap und Netto-Score vorzugeben, nicht zu berechnen. GIR wird ohne explizites Feld aus Schlägen und Putts abgeleitet; fehlende Beobachtungen zählen nicht als Fehlversuche. Der Brutto-Score zu Par wird unabhängig vom Netto-Score berechnet.

Ein Rohimport aus Garmin-Kontoexporten ist noch nicht implementiert. Dafür wird eine anonymisierte Beispieldatei mit Scorecard und, sofern exportiert, Einzelschlägen benötigt. Garmin-Kontoexport: https://www.garmin.com/de-DE/account/datamanagement/ . Keine Zugangsdaten, kein komplettes Kontoarchiv weitergeben.

Python-Tests: `python -B -m unittest discover -s companion -v`. Der Gradle-Build und der physische Uhrentest sind separat erforderlich.
