# V36 QueryWork

Grundlage ist V35 auf `performance/v20-final-aio` (`6d992d58a50161fc99511849e6b050dfeda0266f`). Die Workflow-Schritte wenden die V36-Patches auf den bereits durch V19 bis V35 transformierten V18-Renderer und den bereits gepatchten nativen Host an. Beide Patchdateien werden vor der Anwendung gegen diesen Quellstand geprüft.

## Implementierung

- Der Renderer sammelt exakte Occlusion-Ergebnisse früher Vulkan-Submissions nach deren Fence ein. Der Slot bleibt bis zum Frame-Ende reserviert, auch wenn sein Ergebnis bereits gelesen wurde. Ein Flush oder wiederholtes Polling kann höchstens eine zusätzliche Offscreen-Submission pro Recording anstoßen. Ausstehende GPU-Arbeit wird asynchron abgefragt. Für den Ausnahmefall, in dem das Spiel den Frame blockiert und ein Ergebnis weiterhin aussteht, bleibt die bestehende begrenzte Ausweichantwort erhalten.
- Der Host räumt Query-Zustände beim letzten Release auf und setzt sie nach erfolgreichem Issue zurück. Statistik-Atomics laufen nur bei aktiver Messung. Importaufrufe prüfen den Thunk-Bereich einmal und stellen nach dem Handler den Gastkontext wieder her. Der kompakte Dispatch-Pfad befüllt beide bereits vorhandenen Cache-Ebenen.
- Bei erneuerten persistenten Uniform-Slots vergleicht der Renderer schmutzige 64-Byte-Bereiche registerweise. Er schreibt zusammenhängende geänderte 16-Byte-Register zurück und wechselt bei dichten Änderungen zum vollständigen Transfer. Vergleich und Tests arbeiten mit dem gepackten Layout einschließlich Integer-, Bool- und Padding-Bits. Der temporäre Vergleichsspeicher wird erst bei tatsächlicher Nutzung beschrieben.

- Die D3D9-Bridge kopiert passende niedrigere Mip-Level, auch wenn Quell- und Zieltextur unterschiedlich lange Mip-Ketten haben. Nicht kompatible Formate, Layouts und Lock-Zustände werden vor der Kopie abgefangen. Ein gleiches GPU-residentes Mip verursacht keinen neuen Transfer. Ein Vulkan-Pixeltest prüft 0 Byte Transfer beim identischen Update und 32 Byte Transfer beim einzelnen geänderten 4×2-Mip.

- MojoShader liest die an SPIR-V angehängten Patchtabellen über ausgerichtete Kopien. Die Attributkorrekturen wachsen in einer gemeinsamen Liste und werden nach dem Link oder einem Parsefehler freigegeben. Der Hosttest für einen Shader mit wiederholten Attributzugriffen misst 90 statt 210 Allokationen. Nach der Freigabe bleiben 0 statt 4 Shader-Fixup-Allokationen übrig.

## Diagnose und Vergleich

Der Performance-Build startet ohne Frame-CSV und CPU-Sampling, sofern die vorhandenen Diagnosemarker und INI-Schalter aus sind. Für CPU-Sampling, Frame- und Pass-Daten die Datei `mafia2-vulkan-diagnostic-full.enable` im App-Dateiverzeichnis anlegen und das Spiel neu starten. Für den nächsten Performance-Lauf den Marker entfernen und bei separat aktiviertem `cpu_profile` den Wert auf `0` setzen.

Mit der Symboltabelle aus demselben Actions-Artefakt lassen sich die CPU-Berichte offline auswerten. Die Prozentsätze beziehen sich auf alle Samples im Bericht. Die Liste enthält nur die vom Profiler ausgegebenen Buckets.

```bash
python3 tools/prof_report.py --log mafia2-native.log --symbols V36-engine-symbols.txt
```

Die V34- und V35-Logs wurden jeweils mit der Symboltabelle ihres erfolgreichen Builds ausgewertet. Für die folgende Stichprobe wurden CSV-Frames ab 500 Draws ausgewählt. Szenen und Messdauer unterscheiden sich.

| Build | Frames | FPS | Framezeit p95 | Render-CPU | Geometrie pro Frame | Uniforms pro Frame |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V34 | 4.960 | 101,22 | 11,97 ms | 6,24 ms | 1,115 MiB | 1,049 MiB |
| V35 | 5.694 | 97,21 | 13,16 ms | 6,60 ms | 1,153 MiB | 1,174 MiB |

V35 meldet zwischen Frame 2.144 und 6.720 in den folgenden Messfenstern rund 140 bis 200 Aufrufe von Query-GetData je Frame und etwa einen Vulkan-Fence-Poll je Frame. Die fünf ausgegebenen Fallback-Zeilen sind durch das Loglimit gedeckelt. Sie liefern keine Gesamthäufigkeit.

Im ersten V35-CPU-Bericht fallen 400 der 4.002 Samples auf `f_00616960`. In den beiden späteren Berichten entfallen 219 von 15.975 Samples auf `f_101180f0` und acht auf `f_00616960`. Der ARM64-Code von `f_00616960` bestätigt das Lesen von `z_stream.state` an Offset 28 und der Bitpufferfelder an den erwarteten Offsets. Der Vergleich mit zlib 1.2.3 stützt die Zuordnung zu `inflate_fast`. Der V35-Schalter bleibt standardmäßig aus, bis eine Differenzprüfung gegen das Spiel für dynamische Tabellen, Ringfenster und Fehlerpfade vorliegt. Das beobachtete x87-Stack- und Rundungsverhalten in `f_101180f0` erfordert einen eigenen PhysX-Vergleich vor einem nativen Ersatz.

## Tests

- Der vollständige Vulkan- und D3D9-Bridge-Test läuft auf Lavapipe mit Validierung. Er prüft automatische und vom Querystatus ausgelöste Offscreen-Submissions, Pixel-Readback und die einmalige Aufsummierung exakter Sample-Zahlen.
- Der CPU-Test prüft nicht signalisierte und verspätete Fences, Wiederverwendung einer Frame-Aufzeichnung und 4.096 zufällige Bytefolgen für den Uniform-Transfer. In der synthetischen Stichprobe mit zwei geänderten Registern je Update sinken die geschriebenen Nutzdaten von 524.160 auf 131.040 Byte. Daraus lässt sich keine Geräte-FPS ableiten.
- Für den Gerätevergleich dieselbe Route, Kamera, Auflösung und Treiberversion mit gleicher Starttemperatur verwenden. Die 8,33-ms-Grenze, P95/P99, GPU-Last, RAM und Temperatur im vergleichbaren Abschnitt erfassen. Für die Bildfehler sind vergleichbare Aufnahmen und ein Validierungslog nötig.

Technische Referenzen für die Abfrage- und Speicherpfade sind die Khronos-Spezifikation zur Query-Verfügbarkeit und der D3D9-Abfragepfad von DXVK. Der Renderer bleibt natives Vulkan. [Khronos Query Results](https://docs.vulkan.org/refpages/latest/refpages/source/vkGetQueryPoolResults.html) · [DXVK D3D9 Query](https://github.com/doitsujin/dxvk/blob/master/src/d3d9/d3d9_query.cpp) · [zlib 1.2.3 inflate_fast](https://github.com/madler/zlib/blob/v1.2.3/inffast.c)
