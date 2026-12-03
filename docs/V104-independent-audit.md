# V104: unabhängiges Audit (Issue #2) und Reparatur der Host-Kette

Branch `dev/copilot-independent-audit-v104`, Basis `performance/v20-final-aio` (Kopf `76b4251`).
Verfasser: GitHub Copilot als zweiter, unabhängiger Entwickler, zur Überprüfung durch ChatGPT. Bezug: Issue #2.

Beleg-Kennzeichen in diesem Dokument:

| Kennzeichen | Bedeutung |
|---|---|
| [Q] | Im Quelltext oder CI-Log gelesen (`Datei:Zeile` im Branch `performance/v20-final-aio`, sofern nicht anders genannt) |
| [T] | Von mir ausgeführt (Werkzeug, Tests) |
| [M] | Repo-Messwert aus READMEs/`docs/`, nicht von mir gemessen; Szene, Build und Metrik unterscheiden sich |
| [H] | Hypothese, nicht gemessen |
| [E] | Externe Quelle, nur als Suchausschnitt gesehen, nicht verifiziert |

## 1. Kurzfassung

1. Dieser PR enthält **keine Leistungsoptimierung und keine neuen Messwerte**. Er erreicht die 120-FPS-Vorgabe nicht und behauptet es nicht. Ohne Build, Gerät und CI lässt sich weder ein Gewinn noch Qualitätsgleichheit belegen. Der Auftrag verbietet erfundene Werte sowie Abstriche bei Qualität und Auflösung.
2. **F0 (Build-Blocker):** `native-v104/apply.py` passt nicht zu dem, was `native-v36/host.patch` im selben Schritt vorher erzeugt. Der kumulative Host-Schritt bricht nach Lektüre bei V104 mit `V104 expected 1, found 0` ab. Die Reparatur steht in einem eigenen Commit (`058f826`, revertierbar). Sie wurde nicht gebaut.
3. Neu: `tools/screen_host_chain.py` mit 43 Tests. Es prüft statisch, ob die Anker der 44 Host-Skripte zu den Quellen und zu früheren Edits passen, ohne zu bauen. Es findet F0 und liefert auf dem reparierten Branch 0 STALE und 0 UNRESOLVED [T].
4. Die übrigen Befunde sind Hypothesen oder Prüfaufträge. Abschnitt 7 enthält einen A/B-Plan mit den exakten Marker-Namen aus dem Quelltext.

| ID | Befund | Beleg | Status |
|---|---|---|---|
| F0 | V104-Host-Skript passt nicht zu V36, Kette baut nicht | [Q] `native-v104/apply.py:13`, `native-v36/host.patch:73` | repariert, ungebaut |
| F1 | V20 entfernt `sysmem,noubwc`; UBWC/GMEM-Pfad nicht isoliert geprüft | [Q] `native-v20/optimize-host.py:14` | A/B-Plan |
| F2 | Default-on-Optimierungen (V33, Texture-Shadow-Familie) nie einzeln bisected | [Q] `native-v33/tile_work.py:31` | A/B-Plan |
| F3 | Keine Surface-Pre-Rotation | [Q] `renderer.cpp:1469` (V18-Basis) | Prüfauftrag |
| F4 | Tail-Latenz: `shader_prewarm`, `big_cores`, Pipeline-Cache-Snapshot | [Q] `native-v20/optimize-host.py:6,9` | A/B-Plan |
| F5 | TSO, `-march`, PGO ungemessen; CI baut mit `cortex-a76` | [Q] `src/native/Makefile:33`, CI-Log #86 | A/B-Plan |
| F6 | V97/V98: kein Lost-Wakeup gefunden, Restrisiken | [Q] V97/V98-Quellen | Restrisiko |
| F7 | Host-Kette fragil, kein frühes Gate | [Q] `v20-engine.yml:834` | Werkzeug (dieser PR) |
| F8 | V90/V91 sind Qualitäts-Trade-offs | [Q] `native-v90`, `native-v91` | nicht für Abnahme |
| F9 | Renderer-Kleinigkeiten (`makeImage`-Fallback, Descriptor-Free) | [Q] `renderer.cpp:1296` (V18-Basis) | Prüfauftrag |
| F10 | Basis-Renderer: keine redundanten Submits, Barriers, Binds, Transfers gefunden | [Q] V18-Basis | kein Handlungsbedarf |
| F11 | Java-Quelltext fordert 60 Hz (90 Hz bei 45-FPS-Limit), nicht 120 Hz | [Q] `GameActivity.java:74` | P1-Prüfung |

### Änderungen in diesem PR

| Commit | Datei | Änderung |
|---|---|---|
| `058f826` | `native-v104/apply.py` | +2/−59 Zeilen (88 → 31): behält Include und Expired-Trace-Fix, entfernt die ImportOffset-Umschreibung |
| `058f826` | `native-v104/README.md` | +3/−1: Satz zu ImportOffset als zurückgezogen markiert, Reparaturhinweis ergänzt |
| zweiter Commit | `docs/V104-independent-audit.md` | neu (dieses Dokument) |
| zweiter Commit | `tools/screen_host_chain.py`, `tools/test_screen_host_chain.py` | neu |

Unverändert: `native-v104/work.hpp`, `native-v104/test.cpp`, alle Workflows, `master`, der Performance-Branch selbst.

## 2. Umfang, Methode, Grenzen

- Nur der Branch `performance/v20-final-aio` (Kopf `76b42519b31a78ab0ba78c325a8b500fa750cef6`). Zugriff ausschließlich lesend über die GitHub-API, einzelne Dateien. Ein Klon war in dieser Sitzung nicht erlaubt. Es gab keinen Build, kein NDK, kein Gerät und keinen CI-Lauf.
- Issue #2: Nur der Text des Issues war lesbar. Kommentare konnte ich nicht lesen. Vorgaben oder Vorarbeiten von ChatGPT dort sind nicht berücksichtigt.
- Renderer: Gelesen wurde nur die Basis aus `native-v18/Mafia2-Vulkan-ProUBWC-V18-Ultra120-Quellcode.zip`. V19–V104 verändern sie im Build per Patch. Das Patch-Ergebnis habe ich auf Renderer-Quelltextebene nicht gelesen. Aussagen zum Renderer gelten für die V18-Basis.
- Prüftiefe V78–V104: Abschnitt 6.
- Referenzimplementierungen: Gelesen habe ich nur PPSSPP (`Common/GPU/Vulkan/VulkanContext.cpp`, Pre-Rotation, Abschnitt F3). Weitere Ports habe ich nicht untersucht. Der Abschnitt „Externe Implementierungen“ in `docs/V36-validation.md:68-77` stammt nicht von mir, seine Quellen habe ich nicht geprüft.
- Lokal waren g++, make, python3 und java verfügbar. Es fehlten cmake, clang, ninja, NDK, aarch64-g++, glslang und spirv-tools. Die Repo-Tests (`native-vNN/test.cpp`, `tools/difftest`) habe ich deshalb nicht ausgeführt.

## 3. CI-Lage

- Es gibt fünf Workflows: `runner-diagnostic.yml`, `v17-sustained120.yml`, `v18-ultra120.yml`, `v19-shader-work.yml`, `v20-engine.yml`. Jeder hat `workflow_dispatch` und `push` auf genau einen Branch. Keiner hat `pull_request` [Q]. Push dieses Branches und Öffnen des PR starten daher nichts. Nach dem Push gab es 0 Workflow-Läufe auf dem Dev-Branch [T].
- `v20-engine.yml` (Name „V104 DispatchCPU Native ARM64 Vulkan“) filtert `push` zusätzlich nach Pfaden (`native-vNN/**`, Workflow-Datei). `docs/` und `tools/` liegen außerhalb. Ein späterer Merge des V104-Reparaturcommits in den Performance-Branch würde den Workflow deshalb starten. Alle Commit-Nachrichten und der PR-Titel enthalten `[skip ci]`. Laut GitHub-Dokumentation unterdrückt das Push-Läufe, wenn der Kopf-Commit den Text enthält. Beim Merge sollte die Merge-Nachricht ihn behalten. Getestet habe ich das nicht, weil ein Test einen Lauf auslösen könnte.
- Lauf-Statistik des Branches (meine Abfrage): 92 Läufe, 63 Erfolg, 29 Fehlschlag. Der letzte vollständige Erfolg ist #86 (V77, 46 Schritte, rund 1984 s). Lauf #91 (ID 47208364468, Commit `9ac97d2`) scheiterte in Schritt 39 an `native-v83/apply.py` („V83 compact cache fill anchor“). Die Läufe #90 und 47166192899–47168413386 endeten nach 0 bis wenigen Schritten, was auf ein Runner- oder Abrechnungsproblem hindeutet [H].
- Der Fix `76b4251` („Fix V83 compact dispatch integration in cumulative V104 build“) trägt `[skip ci]` und wurde von keinem Lauf bestätigt.
- Der frühe Preflight („Early C++ regression preflight (V78–V104)“, `v20-engine.yml:105`) und der aarch64-Compile (`:739`) übersetzen nur `native-vNN/test.cpp` gegen `work.hpp`. Sie prüfen die Hilfsfunktionen, nicht die Einbindung in die Engine. F0 und der V83-Fehler liegen genau in dieser Einbindung.

## 4. Befunde

### F0: V104-Host-Skript passt nicht zu V36

Der Schritt „Link optimized ARM64 engine and physics“ (`v20-engine.yml:834`, `set -euo pipefail` in Zeile 836) führt 44 Host-Skripte nacheinander aus. `native-v36/apply.py host .` (Zeile 849, wendet `host.patch` per `git apply` an) läuft vor `native-v104/apply.py host .` (Zeile 880). Das CI-Log von Lauf #91 zeigt „V36 host applied to the patched V35 source“, V36 hat also vor V83 funktioniert.

| V104 (Original) | V36 `host.patch` |
|---|---|
| `apply.py:13-22`: Anker beginnt mit `bool InImportArea(uint32_t target) {` und umfasst `DispatchImport` bis `const auto index = …` | `:73-76` löscht die Definition von `InImportArea`; `:77-88` schiebt `tl_ctx`-Guard und `ActiveContext` in `DispatchImport` |
| `apply.py:44-49`: Anker `static inline void CallImport(…)` | `:21-26` löscht `CallImport` |
| `apply.py:55-58` (n=2): `if (native::InImportArea(target)) { CallImport(ctx, target); return; }` | `:28-32` und `:40-44` ersetzen beide Stellen durch `if (native::DispatchImport(ctx, target)) return;` |
| `apply.py:69-74`: `guest.h`-Anker `bool DispatchImport(Ctx* ctx, uint32_t target);` | `:98` entfernt die Deklaration von `InImportArea` (der Anker selbst bleibt vorhanden) |

Der erste Edit in `host()` (`apply.py:13`) findet seinen Anker nicht mehr. `edit()` wirft dann `RuntimeError("V104 expected 1, found 0: bool InImportArea…")`, und `set -e` beendet den Schritt. `InImportArea` und `CallImport` entstehen in `native-v27/measured.py:81-176` und `native-v27/profile.py:55`. Kein Skript nach V36 fügt sie wieder ein (Textsuche über `native-*`; erst zur Laufzeit zusammengesetzter Code bliebe dabei unsichtbar). V104 wurde also gegen den V27-Stand geschrieben. Der Fehler ist nach Textlogik praktisch sicher, formal bewiesen wäre er erst durch einen Lauf.

Folgen:

- V104 wurde nie in CI ausgeführt. Die Schritte V85, V86, V90, V91 und V95–V104 sind es ebenfalls nie. Weitere Fehler dahinter sind möglich.
- Der README-Satz zur ImportOffset-Einsparung (`native-v104/README.md:5`) beschreibt den Stand vor V36. Seit V36 klassifiziert `DispatchImport` jeden Import genau einmal. Die Einsparung ist überholt. Gültig bleibt nur der Expired-Trace-Fix (`README.md:3`). Er wirkt nur nach dem Debug-Befehl `trace`. Der Standardpfad ändert sich nicht.
- **Die Reparatur ist ein Build-Entsperrer, kein Leistungsgewinn.**

Reparatur (`058f826`): `apply.py` behält den Include von `v104_work.hpp` (Zeile 12 des Originals) und den Trace-Edit (Zeilen 39-41), beide byte-identisch. `renderer()` und `__main__` sind unverändert. Entfernt sind `optimize_runtime`, die `guest.h`-Deklarationen und die ImportOffset-Umschreibung. `work.hpp` und `test.cpp` bleiben, `importOffset` wird weiter getestet, aber nicht genutzt. Der Preflight bleibt dadurch unberührt. Ein Aufruf von `DispatchImportAtOffset` aus `runtime.cpp` wäre keine gute Alternative: Er würde den `ActiveContext`-Guard umgehen, den V36 in `DispatchImport` verlegt hat (Semantik von `tl_ctx`).

Prüfung [T]: Vor der Reparatur meldet das Werkzeug 3 STALE-Anker (`native-v104/apply.py:13/44/55`), danach 0 (Anhang A). Ein synthetischer In-Memory-Test des reparierten `host()` (Erfolg mit beiden Ankern, Fehler bei fehlendem Include, fehlendem Trace-Anker und doppeltem Anker) lief einmalig und ist nicht eingecheckt. **Nicht geprüft:** Kompilierung mit der Engine, jeder Build, jedes Gerät.

### F1: V20 entfernt `sysmem,noubwc`

- Basis [Q]: `src/native/vulkan_driver.cpp:272-283`. Die Kommentare nennen GMEM in Community-Turnip-Builds auf Adreno 825/810 als defekt („draw in system memory (slower, but correct)“, 276-278) und Mesa 26.2/26.3 auf Adreno 8xx als jung mit Berichten über kaputte Grafik auf einer Adreno 830 (279). Für `Adreno8…` setzt der Code `TU_DEBUG=sysmem,noubwc` (280-283, Begründung: „full-screen noise on an Adreno 830 with compression on“).
- V20 [Q]: `native-v20/optimize-host.py:13-14` entfernt diese Zeile („Preserve the base APK driver configuration; no forced sysmem/noubwc“). Seitdem entscheidet der Treiber über UBWC/GMEM. V31 (`thermal_ubwc.py:45-48`) protokolliert nur noch `TU_DEBUG`. V49 liefert die Marker `mafia2-gfx-sysmem` und `mafia2-gfx-noubwc` samt `GraphicsDebug.sh` (`native-v49/README.md:9`: wirksame Flags prüfen).
- Repo-Messwert [M]: `docs/V36-validation.md:32` nennt für das V35-Gerätelog 24 Bilder mit verlustfreier Kompression und 8 kleine Bilder ohne Kompression.
- [E] Suchausschnitte nennen Flackern und Artefakte bei Adreno 830 mit Turnip (DroidDeck #1924, #2768), die mit `noubwc` bzw. `sysmem,flushall` abnahmen. Ich habe die Seiten nicht geöffnet.
- Bewertung: Kein Lauf im Repo vergleicht V20+ mit `sysmem,noubwc` auf dem Zielgerät. UBWC ist verlustfrei, `noubwc` senkt also die Bildqualität nicht, kann aber Bandbreite kosten. Der A/B-Test ist qualitätsneutral und beantwortet, ob Flackern und GPU-Zeit am Treiberpfad hängen. [H]
- `fps_limit` steht seit V20 auf 120 (`optimize-host.py:11`). Das ist ein Pacing-Ziel gleich dem Ziel dieser Arbeit und keine Optimierung. Lastvergleiche gelten deshalb nur bei gleicher gelieferter FPS.

### F2: Default-on-Optimierungen ohne Einzel-Bisect

- `native-v33/tile_work.py`: `exactTileStores` ist standardmäßig an (Zeile 31), `omitUnusedColorLoads = true` (33), `storeFreePass` (18-20), `STORE_OP_NONE` für Depth/Stencil (35-43), `skipColorStoreMask |= 1u` (45-59). Der Kommentar „the bridge's existing reopen checks enforce this contract“ ist von mir nicht gegen den gepatchten Quelltext geprüft.
- Die Familie der Texture-Shadow- und Skip-Upload-Pfade (V54–V57, V65, V70–V76, V81, V88) ist standardmäßig an und hat jeweils einen `*-reference-*`-Marker (Abschnitt 7). V64 behob bereits einen Fehler mit veralteten Texturen. Die READMEs V39, V50 und V52 sagen, das Flackern sei nicht isoliert worden.
- Bewertung: Ob eine dieser Optimierungen das Flackern verursacht, ist offen [H]. Der Bisect über die Marker ist billig und der richtige Weg. V33 ist der erste Kandidat, weil er Attachment-Operationen verändert.

### F3: Keine Surface-Pre-Rotation

- V18-Basis [Q], `renderer.cpp:1455-1480`: `ci.preTransform = caps.currentTransform;` (1469), dann `IDENTITY`, falls unterstützt (1470-1471). Wirksam gibt es also keine Pre-Rotation. `presentMode = FIFO` (1474), `minImageCount = caps.minImageCount + 1` (1459). `finishFrame` (4907-4979) rendert direkt ins Swapchain-Image ohne Blit und nutzt `VkPresentTimesInfoGOOGLE`, wenn vorhanden. Kein Patch berührt `preTransform`, `currentTransform` oder `supportedTransforms`.
- `main.cpp:379` erlaubt `LandscapeLeft LandscapeRight`.
- Referenz [Q, öffentlich]: PPSSPP `Common/GPU/Vulkan/VulkanContext.cpp` im Commit `5ad6770e309237cb4ac4fce6d098746edb3a2dd6`. Zeile 1632 verweist auf den Arm-Best-Practice-Beitrag zur Surface-Rotation. Die Auswahl steht in 1634-1669 (IDENTITY/INHERIT → IDENTITY, ROTATE_* → `preTransform = currentTransform`). Zeilen 1672-1674 protokollieren unterstützte, aktuelle und gewählte Transformation.
- Bewertung [H]: Ob die IDENTITY-Wahl auf dem Zielgerät Kompositionskosten verursacht, ist unbekannt. Zuerst billige Prüfungen: `currentTransform` und `supportedTransforms` loggen, `dumpsys SurfaceFlinger` auf Kompositionstyp der Game-Layer prüfen. Erst bei Hinweis auf Client-Komposition lohnt der Umbau. Er berührt Projektion, Viewport, Scissor, Blits und Readbacks und ist ohne Gerät nicht verantwortbar. Es wurde nichts geändert.

### F4: Tail-Latenz

- Seit V20: `shader_prewarm` 6 → 1 (`optimize-host.py:9`; Budget in ms pro Frame, 0 = aus, `d3d9.cpp:1800,1840`), `big_cores` 1 → 0 (`optimize-host.py:6`). V31 lockert die Affinität gewöhnlicher Worker (`AvoidLittleCores` nur noch bei `prio >= 15` oder `efficiency_scheduler=0`, `thermal_ubwc.py:18-22`).
- `savePipelineCache` (V18-Basis, `renderer.cpp:1108-1129`) erzeugt einen Snapshot nur, wenn `needsVersion(counters.pipelines)` gilt, begrenzt auf 16 MiB. `GetPipelineCacheData` läuft auf dem Renderthread, das Schreiben asynchron. Die Zeit steht in `counters.cacheSnapshotNs`. V21 ändert `serial % 600` auf `% 1800` (`complete.py:245-247`). Das Risiko ist niedrig und messbar.
- Repo-Messwerte [M]: p95 liegt bei 11,97 ms (V34) und 13,16 ms (V35, `native-v36/README.md:27-30`), bei 12,375 ms in V37 und V38. V38: 511 von 1120 Intervallen über 8,83 ms bei 109,5 FPS (`native-v38/README.md:3`). Bei einem 8,33-ms-Budget bestimmen die langen Frames das Bild, nicht der Mittelwert.
- Die Anzeige verstärkt das: Bei FIFO auf einem 120-Hz-Panel zeigt jeder Frame, der das Budget verfehlt, zwei Refreshes lang (16,7 ms). Der Quelltext beschreibt dasselbe für 90 Hz (`GameActivity.java:69-73`: 2 oder 3 Refreshes im Wechsel „judders even at a fair frame rate“). Man sollte daher Frame-Zeit-Verteilung und `displayed_intervals` auswerten, nicht nur mittlere FPS. [H]
- SM8850 hat laut Hersteller 2 Prime- und 6 Performance-Kerne ohne Efficiency-Kerne [E, nicht verifiziert]. Die Wirkung von `big_cores` ist daher gerätespezifisch zu messen.

### F5: TSO, Compiler-Flags, PGO

- `RECOMP_TSO` ist standardmäßig an (LDAPR/STLR; `third_party/x86recomp/runtime/runtime.h` 100-148, 343-351). `src/native/Makefile:33-41`: `-march=armv8.2-a+rcpc`, `-mtune=cortex-a76`, `TSO ?= 1` („tso=0 to measure“, Zeile 39).
- Der Workflow probiert `-mtune=oryon-1`, dann `oryon`, sonst `cortex-a76` (`v20-engine.yml:349-368`). Das CI-Log von Lauf #86 (V77) zeigt „Oryon-specific tuning unavailable in this pinned compiler“ und „Selected CPU tuning: cortex-a76“ [Q]. Das gepinnte NDK 28.2.13676358 kennt `-mtune=oryon*` also nicht.
- Ideen, alle ungemessen [H]: höheres `-march` (ISA-Wirkung auf Guest-Semantik vorher prüfen), PGO oder BOLT, `TSO=0` nur als Obergrenzen-Sonde. `TSO=0` ist keine auslieferbare Variante, weil Guest-Code TSO-Semantik erwarten kann.

### F6: Synchronisation (V97/V98)

- Basis [Q]: `WaitKernel` (`src/native/kernel32.cpp` 285-310) ist benachrichtigungsgetrieben. `AlertableWait` (1020-1033) pollt in 10-ms-Scheiben. `QueueUserAPC` (1689) hält `g_kernel_mutex`.
- V97 (standardmäßig an, `event_apc_wait=0` stellt das Polling wieder her) und V98 (WakeGate): Ich habe keine Lost-Wakeup-Verschränkung gefunden [Q].
- Restrisiken [H]: V97 entfernt das 10-ms-Polling, das verpasste Benachrichtigungen verdeckt hätte. Die Eindeutigkeit der Guest-tid, die Semantik des `SleepEx`-Ergebnisses, und V98 hängt in seinen Ankern von V97 ab.

### F7: Host-Kette ist fragil

44 Skripte, rund 270 wörtliche Anker, jeder Anker ein stiller Vertrag mit allen früheren Edits. Ein Fehler stoppt den ganzen Schritt, der erst nach den teuren Recompile-Schritten kommt. F0 und der V83-Fehler (#91) sind beide Ankerfehler. Der Preflight sieht sie nicht (Abschnitt 3).

`tools/screen_host_chain.py` (Anhang A) liest Skripte und Quellen als Text und meldet Anker, die es nicht erklären kann. Es wendet nichts an und simuliert die Kette nicht. Vorschlag, nicht umgesetzt (Workflow-Änderung, nicht Teil dieses PR): Das Werkzeug als frühen Schritt vor den teuren Schritten laufen lassen (`python3 tools/screen_host_chain.py --root . --strict`, Sekunden, ohne Build).

### F8: V90 und V91 sind Qualitäts-Trade-offs

`shadow_render=0` und niedrigste Schattenqualität senken die Grafikqualität. Sie sind unter den Regeln dieser Arbeit keine Optimierung und dürfen in Abnahmemessungen nicht aktiv sein. Beide sind standardmäßig aus.

### F9: Renderer-Kleinigkeiten (V18-Basis)

- `makeImage` (`renderer.cpp:1296-1307`): Der Fallback setzt `ci.pNext = nullptr` (verwirft die Formatliste) und versucht es erneut. Bleibt `MUTABLE_FORMAT` gesetzt, geht UBWC auf diesem Pfad möglicherweise verloren. Ungeprüft, wie oft der Fallback läuft [H].
- `FreeDescriptorSets` wird pro Set aufgerufen. Kleiner Aufwand, nur bei vielen Sets relevant [H].

### F10: Struktur des Basis-Renderers, keine Redundanz gefunden

Das war ein Schwerpunkt von Issue #2 (redundante Submits, Barriers, Descriptor-Binds, Uniform- und Geometrie-Transfers). Gelesen: V18-Basis, nicht die gepatchte Variante.

- Submit: Genau eine `QueueSubmit2`-Stelle (`renderer.cpp:1770`) in `submitCommands` (1747-1775). Teil-Submits laufen über `frame.part`/`SubmitParts`. `ResetCommandPool` einmal pro Frame (1724).
- State-Caches (`boundSets`, `boundUniforms`, `boundVertexBuffers`, `boundIndex`, `boundProgram`, `boundPipeline`, `viewportStateKnown`) werden in `beginRecording` zurückgesetzt (1700-1720) und überspringen redundante Binds.
- Barriers: Image-Barriers lassen sich bündeln (1927-1930). Framebuffer-lokale tragen `VK_DEPENDENCY_BY_REGION_BIT` (1936-1947). `bufferBarrier` (1954-1968) ist eine Einzelbarriere, wird aber in der Produktion nur bei Readback und Capture aufgerufen (4893, 4931). Der Aufruf pro Mesh in `uploadMesh` (3866) liegt in einer Funktion, die nur `tests/smoke.cpp` nutzt (484, 1339), nicht `bridge.cpp`. Einen Barrier-Hotpath pro Mesh gibt es in der Produktion nicht.
- Descriptors: Uniform-Sets sind pro Frame nach (Page, Bytes) gecacht, mit dynamischen Offsets (2937-2975, `UpdateDescriptorSets` nur bei Miss, 2967). `flushDrawDescriptors` (2978-2995) fasst benachbarte Sets zu einem `CmdBindDescriptorSets` zusammen (2989).
- Geometrie: `stageGeometry` (3160-3185) kopiert in den Upload-Ring pro Frame, mit revisionsbasierter Wiederverwendung (`geometryUploadReuses`, `geometryBytesReused`). Transiente Geometrie braucht weder GPU-Kopie noch Barrier.
- Zähler existieren bereits: `descriptorBindCalls`, `descriptorBindsCombined`, `descriptorHits`, `uniformOffsetFastPaths`, `imageBarrierCalls`, `framebufferLocalBarriers`, `imageLayoutChanges`, `geometryCopies`, `geometryUploadReuses`, `commandPoolResets`, `cacheSnapshotNs`. Die periodische Logzeile des Bridges (`bridge.cpp:1855-1905`, Format in 1886) gibt FPS, `thermal_status`, `cpu_ms`, `gpu_ms`, `fence_ms`, `acquire_ms`, `present_ms`, Geometrie- und Uniform-KiB pro Frame, Descriptor-Binds pro Frame und mehr aus. Das ist die Messbasis des A/B-Plans. Neue Instrumentierung ist dafür nicht nötig.

### F11: Anforderung des Anzeigemodus

- `android/java/com/mafia2re/game/GameActivity.java:74-90` (`pickRefreshRate`, aufgerufen in Zeile 105): `want = limitIndex == 2 ? 90f : 60f`, dann `preferredDisplayModeId` des nächstliegenden Modus. Es gibt keine 120-Hz-Anforderung. Der Quelltext-Kommentar (69-73) begründet das mit Judder bei FIFO.
- Das Basis-APK (V15-FrameTiming-Serie) kommt per Secret. `build-v17-apk.sh` im V18-Archiv ersetzt nur `lib/arm64-v8a/libm2d3d9.so` und prüft, dass alle anderen APK-Dateien byte-identisch bleiben. `native-v20/package-engine.py:23-31` ersetzt danach nur `lib/arm64-v8a/libmain.so` und prüft dasselbe. `native-v49/package_debug.py` (nicht gelesen) fügt Validation-Layer hinzu und erhält laut `native-v49/README.md` das Manifest. Die ausgelieferte Java-Schicht (DEX) ist also die des Basis-APK, nicht unbedingt dieser Quelltext.
- Widerspruch: Bei FIFO und präsentierten Frames sind die Repo-Messwerte von 97 bis 109 FPS [M] mit einem 60-Hz-Modus nicht vereinbar. Ich habe nicht geprüft, ob `skipped` in diesen Läufen 0 war. Entweder weicht das DEX vom Quelltext ab, oder das System übersteuert die Anforderung. Es wurde nichts geändert. Prüfauftrag P1: aktiven Modus mit `dumpsys display` während des Spiels lesen. Wäre es 60 Hz, wäre 120 FPS physikalisch ausgeschlossen, unabhängig von jeder Renderer-Optimierung.

## 5. Zuordnung zu Issue #2

| Forderung in Issue #2 | Abschnitt |
|---|---|
| Nur dieser Branch, exakte Datei- und Zeilenbelege | alle Befunde; Abschnitt 2 |
| Priorisierte CPU-/GPU-Engpässe | Abschnitt 7.3 (nach Informationsgewinn, nicht nach gemessener Wirkung) |
| Korrektheitsrisiken der kumulativen Patches V78–V104 | F0, F2, F6, Abschnitt 6 |
| Messbare A/B-Vorschläge | Abschnitt 7 |
| Redundante Submits, Barriers, Descriptor-Binds, Uniform-/Geometrie-Transfers | F10 |
| Native Dispatch und Threading | F0, F5, F6 |

Issue #2 nennt „analysis only / no PR against master / do not trigger CI“. Der neuere Auftrag verlangt Optimierung und einen PR gegen den Performance-Branch. Ich habe ihn so umgesetzt: PR gegen `performance/v20-final-aio`, kein Master, kein Merge, kein Workflow-Lauf.

## 6. V78–V104: Standard, Prüftiefe, Risiko

Alle READMEs sagen „no measured gain“. Die Tests laufen nur lokal auf x86-64 mit g++ (ASan/UBSan) an isolierten Hilfsfunktionen. Mehrere READMEs vermerken „CI intentionally skipped due to quota“.

| Version | Inhalt | Standard | Prüftiefe | Bemerkung |
|---|---|---|---|---|
| V78–V82 | CPU-Dirty-Range-Scans (V80 NEON-Maske, V81 History-Promotion, V82 Edge-Probe) | an | README | Fehlklassifikation könnte Updates verpassen (Flackern) [H] |
| V83 | CPU-Compact-Dispatch-Fill; GPU-Large-Geometry (`mafia2-vulkan-v83-large-geometry`) | CPU an, GPU aus | Quelltext (Integration) | scheiterte in #91; Fix `76b4251` ungeprüft |
| V84 | Performance-Shader (`mafia2-vulkan-v84-performance-shaders`) | aus | README | |
| V85 | Handle-Scan | an | Quelltext | fail-safe |
| V86 | Large-Direct (`mafia2-vulkan-v86-large-direct`) | aus | README | |
| V87 | Large-Texture-Locks (`mafia2-vulkan-v87-large-texture-locks`) | aus | README | |
| V88 | Large-Mips (`mafia2-vulkan-v88-large-mips`) | aus | README | |
| V89 | Small-Geometry-Shadow-Admission (Opt-out `mafia2-vulkan-v89-reference-small-geometry`); Depth-Vertex und Readonly-Depth | Admission an, Rest aus | README | Flacker-Kandidat |
| V90, V91 | `shadow_render=0`, niedrigste Schattenqualität | aus | README | Qualitäts-Trade-off (F8) |
| V92 | Dense-Uniform-Range-Upload | an | Quelltext | ok |
| V93 | Performance-Passes (`mafia2-vulkan-v93-performance-passes`) | aus | README | |
| V94 | `batch512`, `batch1024`, `demand-submit` | aus | README | |
| V95 | Thread-lokaler Chunk-Cache | an | Quelltext | Audit verlangt genau ein `chunks_[..].store(`, kein `delete`/`free(` und eine einzige permanente `HostTable`; dann ok |
| V96 | `g_free`-First-Fit-Baum, `zeroRegisters` (`kPage = 0x10000`, Arena `0x02200000`–`0x80000000`) | an | Quelltext | ok |
| V97 | Event-/APC-Wait ohne 10-ms-Polling | an | Quelltext | F6 |
| V98 | WakeGate | an | Quelltext | hängt von V97 ab |
| V99 | `cpu_early_cull` | aus (Default 0); V40-Compare-Helper an | README | |
| V100, V101 | Audio-CPU; `cpu_neon_synth=1` | aus | README | V100-Mixer-Spezialisierung ungeprüft |
| V102 | 2-Wege-Lock-Cache | an | README | Waiter-Entfernung nicht auf Quelltextebene geprüft |
| V103 | Pfad-Normalisierung, ReadFile-Diagnose (gated) | an | README | |
| V104 | Expired-Trace-Fix (und zurückgezogenes ImportOffset) | an | Quelltext | F0 |

Auf Quelltextebene geprüft: die V83-Integration, V85, V92, V95, V96, V97, V98 und V104. Die übrigen nur anhand der READMEs.

## 7. A/B-Messplan

Alle Angaben sind Vorschläge. Es gibt keine Erwartungswerte, weil keine Messungen vorliegen. Annahmeschwellen sollte das Review vor den Läufen festlegen. Dieses Dokument nennt bewusst keine.

### 7.1 Regeln

- Gleiche Route: `tools/autoplay/*.txt` (z. B. `builtin_bench.txt`, `pc_bench.txt`), mindestens 5 abwechselnde Läufe (ABAB…) je Variante, Median und Streuung berichten, keine Einzelläufe.
- Thermalstatus 0 (`thermal_status` in der Logzeile). Keine Diagnose-Marker (`mafia2-gfx-validation`, `-gpuav`, `-trace`, `-sync`, `*-diagnostic*`, `*-profile`, `*-pass-profile`), `cpu_profile=0`. V90/V91 aus.
- Zuerst visuelle Korrektheit (Screenshots an festen Routenpunkten, ggf. Video), danach Frame-Zeiten.
- Lastvergleiche (`cpu_ms`, `gpu_ms`, KGSL busy) nur bei gleicher gelieferter FPS. `fps_limit` ist keine Optimierung.
- Erfassen: aktiver Anzeigemodus (`dumpsys display`), Kompositionstyp (`dumpsys SurfaceFlinger`), FPS, p50/p95/p99 der Frame-Zeit, Anteil der Frames über 12,5 ms (1,5 × 8,33 ms), längste Frames, `cpu_ms`, `gpu_ms`, `fence_ms`, `acquire_ms`, `present_ms`, `displayed_intervals` (wenn `VK_GOOGLE_display_timing` angeboten wird), `cacheSnapshotNs`. Auswertung mit `tools/prof_report.py`, bei Bedarf Perfetto und Simpleperf.
- Marker sind Dateien `<Name>.enable` (z. B. `mafia2-gfx-noubwc.enable`), die der Code mit `access()` bzw. `gameMarker()` prüft (`native-v49/apply.py:16-19,112-118`). Das Skript `GraphicsDebug.sh` und die Abläufe stehen in `native-v49/README.md:7-9`. Das README mahnt, die wirksamen `TU_DEBUG`-Flags und das Treiberlog zu prüfen, weil die Basis sie womöglich schon nutzt.
- Referenzszene für Flackern: die problematische Save-/Kameraposition, auf die `native-v49/README.md:7` verweist (gleicher Ort, gleicher Treiber, gleiche Einstellungen, `capture` an der schlechten Stelle, getrennt Screenshot oder Video).

### 7.2 Varianten

| ID | Frage | Variante | Marker / Einstellung | Beobachten |
|---|---|---|---|---|
| P1-a | CPU- oder GPU-gebunden? | Baseline | keine | `cpu_ms` gegen `gpu_ms`/`fence_ms` |
| P1-b | Läuft ein 120-Hz-Modus? (F11) | Baseline | keine | aktiver Modus, `displayed_intervals` |
| P1-c | UBWC/GMEM (F1) | A0 Standard; A1 nur `noubwc`; A2 `sysmem` + `noubwc` (Zustand vor V20); A3 Referenz | A1 `mafia2-gfx-noubwc`; A2 `mafia2-gfx-sysmem` + `mafia2-gfx-noubwc`; A3 `mafia2-gfx-reference` | Flackern, GPU-Zeit, KGSL busy |
| P2-a | Flackern (F2) | A0 gegen je einen Referenz-Marker, mit V33 beginnend, danach halbierend | Präfix `mafia2-vulkan-`: `v33-reference-stores`, `v38-reference-fragment`, `v38-reference-geometry`, `v48-reference-clears`, `v48-reference-depth`, `v53-reference-aspects`, `v53-reference-textures`, `v54-reference-copies`, `v55-reference-mips`, `v56-reference-rect`, `v57-reference-blocks`, `v58-reference-blend`, `v59-reference-write-depth`, `v65-reference-subcopy`, `v70-reference-admission`, `v72-reference-recovery`, `v75-reference-regions`, `v76-reference-clear-regions`, `v81-reference-promotion`, `v89-reference-small-geometry`, `reference-uniforms` (`native-v25/precision.py:80`, schaltet `reuseUniformsAcrossFrames` ab) | Flacker-Zählung, Mehrkosten des Referenzpfads |
| P2-b | Altes V24-Verhalten | `mafia2-vulkan-v24-fast` wählt das ältere V24-Verhalten (`native-v25/precision.py:68`) | siehe links | Flackern, Frame-Zeit |
| P2-c | Pre-Rotation (F3) | nur Log und `dumpsys` | keine | `currentTransform`, `supportedTransforms`, Kompositionstyp |
| P3-a | Tail-Latenz (F4) | `shader_prewarm` 0 / 1 / 6; `big_cores` 0 / 1 | Einstellungen | p99, längste Frames, `cacheSnapshotNs` |
| P3-b | Synchronisation (F6) | Standard gegen `event_apc_wait=0` | Einstellung | p99, Hänger bei Audio/Streaming |
| P3-c | Dispatch/CPU (F5) | `TSO=0`-Build nur als Obergrenze; `-march`; PGO | Build | `cpu_ms` bei gleicher FPS |
| P3-d | Streaming (CPU) | Standard gegen nativen Inflate-Pfad aus | `mafia2-v39-reference-inflate` oder `v39_native_inflate=0`, Neustart nötig (`native-v39/apply.py:49-52`, `README.md:7`) | `cpu_ms` und Ladehänger beim Streaming |

Opt-in-Pfade (V83 Large-Geometry, V84, V86–V89, V93, V94) sind standardmäßig aus. Sie werden nur gemessen, wenn P1 zeigt, dass der betroffene Pfad dominiert.

### 7.3 Prioritäten

Sortiert nach erwartetem Informationsgewinn, nicht nach gemessener Wirkung.

| Prio | Inhalt | Voraussetzung |
|---|---|---|
| P0 | Buildbare kumulative Kette: F0-Reparatur und V83-Fix per Lauf prüfen | Freigabe für einen CI-Lauf |
| P1 | Baseline (P1-a), Anzeigemodus (P1-b), UBWC-Matrix (P1-c) | Gerät |
| P2 | Flacker-Bisect, Pre-Rotation-Check | Gerät |
| P3 | Tail-Latenz, Synchronisation, Compiler-Flags | Gerät, teils Build |

## 8. Geprüft und verworfen

Hypothesen, die ich beim Lesen ausschließen konnte:

- **CPU-Pacer verdoppelt das Warten bei 120:** V21 überspringt den Sleep bei `limit >= 120` („FIFO already provides pacing at the refresh rate“, `native-v21/complete.py:181-193`). Der Pacer wirkt nur noch bei niedrigeren Limits.
- **Barrier pro Mesh im Produktionspfad:** Der Aufruf liegt in `uploadMesh`, das nur der Smoke-Test nutzt (F10).
- **Lost-Wakeup in V97/V98:** keine Verschränkung gefunden (F6).
- **V104 spart zusätzliche Klassifikationen:** seit V36 ohnehin einmal pro Import (F0).

## 9. Verifiziert und nicht verifiziert

| Verifiziert [T] | Nicht verifiziert |
|---|---|
| 43 Werkzeug-Tests laufen (`python3 -m unittest tools/test_screen_host_chain.py`), mutationsgeprüft | Kompilierung des reparierten V104 mit der Engine; jeder Build |
| Werkzeug gegen die echten Branches: Basis 3 STALE, Dev-Branch 0 STALE und 0 UNRESOLVED, Exit-Code 0 mit `--strict` | Geräteläufe, FPS, Flackern, GPU-/CPU-Last |
| Der Dev-Branch unterscheidet sich vom Performance-Branch in genau zwei Dateien (vor dem zweiten Commit) | Der V83-Fix `76b4251`; die Host-Schritte V85, V86, V90, V91, V95–V104 |
| 0 Workflow-Läufe auf dem Dev-Branch | Renderer-Quelltext nach V19–V104; Issue-#2-Kommentare; die [E]-Quellen |
| | Repo-Tests `native-vNN/test.cpp`, `tools/difftest` (kein Checkout, kein NDK) |

## 10. Offene Freigaben

1. Ein CI-Lauf der kumulativen Kette (`workflow_dispatch` auf diesem Branch) nach Review der Reparatur. Er kostet Laufzeit und Kontingent, ich habe ihn nicht ausgelöst.
2. Geräte-A/B nach Abschnitt 7, zuerst P1.
3. Eine Entscheidung zur Pre-Rotation nach den billigen Prüfungen aus F3.
4. Optional: das Werkzeug als frühen Workflow-Schritt (F7). Das erfordert eine Workflow-Änderung, die ich nicht vorgenommen habe.

## Anhang A: Prüfwerkzeug

`tools/screen_host_chain.py` liest die Host-Skripte des Workflows (Reihenfolge aus `v20-engine.yml`), verfolgt mit einem kleinen AST-Leser Strings, Pfade und Variablen und macht aus jedem wörtlichen `edit(target, old, new[, n])` einen Anker. Pro Zieldatei vergleicht es jeden Anker in Kettenreihenfolge mit der unveränderten Basisdatei und den Ersetzungstexten früherer Edits. `host.patch`-Hunks zählen mit. Status: `ok`, `COMPOSED` (Warnung), `UNVERIFIABLE` (Warnung), `UNRESOLVED`, `COUNT`, `TARGET-NOT-IN-BASE`, `STALE`, `OVERLAP` (Warnung). `--strict` beendet mit Exit-Code 1 bei UNRESOLVED, STALE, COUNT und TARGET-NOT-IN-BASE.

Aufruf:

```
python3 tools/screen_host_chain.py --ref performance/v20-final-aio --strict   # liest über `gh api`
python3 tools/screen_host_chain.py --root CHECKOUT --strict                   # liest einen Checkout
python3 -m unittest tools/test_screen_host_chain.py                           # 43 Tests
```

Ergebnisse [T]:

| Stand | wörtliche Anker | COMPOSED | UNVERIFIABLE | UNRESOLVED | STALE | OVERLAP |
|---|---|---|---|---|---|---|
| Performance-Branch (`76b4251`) | 267 | 14 | 1 | 0 | 3 (`native-v104/apply.py:13`, `:44`, `:55`) | 2 |
| Dev-Branch nach `058f826` | 263 | 14 | 1 | 0 | 0 | 2 |

Auf beiden Ständen: 44 Skripte; 25 Regex-Operationen und 20 nicht-wörtliche Edits bleiben ungeprüft. Die drei STALE-Anker des Performance-Branches sind die in F0 genannten.

Die übrigen Warnungen:

- UNVERIFIABLE: `native-v83/apply.py:28`. Der Text `hot[hi] = secondary;` fehlt in Basis und früheren Ersetzungen. Ein früherer Regex-Edit (`native-v38/apply.py:64`) könnte ihn erzeugen. Das ist kein Beweis für einen Fehler, und das Werkzeug hätte den V83-Fehler aus #91 nicht sicher gefunden.
- COMPOSED (14): V23:25; V24:55, 93, 121; V35:133; V36 `host.patch` 17, 36, 122, 151, 168, 195; V61:12, 22; V91:29. Der Anker liegt über einen früheren Edit verteilt. Nach Lektüre unauffällig, beweisbar nur durch Anwenden.
- OVERLAP (2): `native-v22/optimize.py:45` und `:60` teilen mit `:34` die Zeile `std::lock_guard<std::mutex> lock(g_query_mutex);`. Unauffällig: V22 lief im Erfolgslauf #86 durch.

Grenzen: Es wendet nichts an und simuliert die Kette nicht. Generierte Quellen (`build/recomp/**`) kann es nicht lesen. STALE vergleicht Zeilen, nicht Positionen. Es ersetzt keinen echten Lauf. Die 43 Tests nutzen synthetische Fixtures und wurden durch Mutationen der Implementierung geprüft.

## Anhang B: Quellen

- Repo, Branch `performance/v20-final-aio`: `native-v104/*`, `native-v36/host.patch`, `native-v27/measured.py`, `native-v27/profile.py`, `native-v20/optimize-host.py`, `native-v21/complete.py`, `native-v31/thermal_ubwc.py`, `native-v33/tile_work.py`, `src/native/{vulkan_driver,imports,d3d9,main}.cpp`, `android/java/com/mafia2re/game/GameActivity.java`, `.github/workflows/v20-engine.yml`, `docs/V36-validation.md`, `native-v18/…-Quellcode.zip` (`src/renderer.cpp`, `bridge.cpp`, `build-v17-apk.sh`).
- CI: Lauf #86 (ID 47165712424, V77, Erfolg), Lauf #91 (ID 47208364468, V83-Fehler).
- Extern: PPSSPP `Common/GPU/Vulkan/VulkanContext.cpp`, Commit `5ad6770e309237cb4ac4fce6d098746edb3a2dd6`, Zeilen 1632-1704 [Q]. DroidDeck #1924 und #2768 [E, nur Suchausschnitte].
