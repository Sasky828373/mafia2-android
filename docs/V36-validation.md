# Mafia II Android V36

Die Quelländerungen für den APK-Build liegen auf `performance/v20-final-aio`. Der Ausgangspunkt ist V35 `6d992d58`, der V36-Stand mit der Texturkorrektur ist `b75c5719`. Der Build mit dem Shader-Fix verwendet `ef10be1b`. [Änderungen von V35 zu V36](https://github.com/Sasky828373/mafia2-android/compare/6d992d58a50161fc99511849e6b050dfeda0266f...ef10be1ba3e21d67b277130dde0c846a608bbb0d)

## Bewertung der bisherigen Optimierungen

Die Renderer-Pipeline entpackt den V18-Quellstand und wendet die Transformationsskripte in Workflow-Reihenfolge an. Die Host-Pipeline verarbeitet den nativen D3D9- und Win32-Code und übernimmt die passenden Objekte aus dem privaten Cache für neun Gastmodule. V36 wurde auf den daraus erzeugten V35-Quelldateien geprüft.

| Stand | Geprüfter Bereich und Befund |
| --- | --- |
| V18 | Ausgangsarchiv des Vulkan-Renderers. Die Tests für gestreamte Geometrie, Renderpass-Arbeit und anzeigebezogenes Frame-Timing wurden als Basis übernommen. |
| V19 | SPIR-V-Optimierer, CPU-Uniformkopien und Erkennung überschriebener Backbuffer-Kopien. Der Android-Renderer wird mit dem gepinnten Optimierer gebaut. |
| V20 | ABI-Prüfung, Host-Brücke, APK-Zusammenbau und Cache für recompilererzeugte Module. Grafikcode und bereitgestellte Treiber werden mit der ARM64-Engine verknüpft. |
| V21 | Abgleich der Funktionsabdeckung aller neun Module mit den Referenztabellen. Er deckt die bekannten Einsprungadressen ab. Instruktionsfallen werden separat ausgewiesen. |
| V22 | Query-Zustände, Shader-Modul- und Uniform-Wiederverwendung. Die Query-Zustände brauchten eine Bindung an die Gastobjekt-Lebensdauer. |
| V23 | Pipeline-Lookup und Vergleich unveränderter Geometrie. Der alte Bridge-Test erwartete eine Geometriekopie nach einer byte-identischen Änderung und wurde an den geprüften Pfad angepasst. |
| V24 | Gemeinsame Geometriespeicher, begrenzte Textur-Lock-Kopien und opt-in Telemetrie. Änderungen am Rasterzustand und an scissor bleiben Teil der Pixeltests. |
| V25 | Strikte Shader-, Draw- und Attachment-Semantik als Standard. Der frühere Schnellpfad bleibt ein Diagnosevergleich. |
| V26 | Lebensdauer persistenter Uniform-Slots, Geometrie-Schatten und stabile Shaderidentität. Slot-Generationen bleiben vor Wiederverwendung maßgeblich. |
| V27 | Aufeinanderfolgende identische Clears werden immer entfernt. Der Vulkan-Test hatte das noch an die Batching-Option geknüpft. Der Test prüft die tatsächliche Semantik in beiden Modi. |
| V28 | Exakte Uniform-Snapshots und Skalar-Vergleiche. Layout und Dateninhalt werden getrennt geprüft. |
| V29 | Kompakter Gast-Dispatch und direkt aufgelöste D3D-Handler. Der häufige kompakte Pfad ließ den sekundären Cache leer, obwohl er ihn abfragte. V36 befüllt ihn. |
| V30 | Delta-Transfers gepackter Uniformdaten und konservative Fragmentauslassung. V36 nutzt feinere Transfers im bestehenden Delta-Pfad mit derselben Slot-Lebensdauer. |
| V31 | ADPF-Zielzeit und flexiblere Worker-Zuordnung, Marker für Kompressionsdiagnose. Die Treibervorgabe verwendet die verlustfreie Standardpolitik. |
| V32 | Mutex- und Wait-Pfade sowie begrenzte Geometrie-Wiederverwendung. Die bestehenden Synchronisationsannahmen des Gastcodes blieben Grundlage für den ARM64-Build. |
| V33 | Store- und Load-Vermeidung bei erhaltenen Attachment-Inhalten. Pixeltests decken Farb-, Tiefen- und Stencil-Aspekte ab. |
| V34 | Pass-, Shader- und CPU-Stichproben nur bei Diagnose. Die Einzelpass-Timings können sich überlappen und addieren sich daher nicht zur GPU-Framezeit. |
| V35 | Geometrie-Slot-Trimmen, größerer Uniform-Schatten, erneute Query-Abfragen und ein deaktivierter DEFLATE-Versuch. V36 lässt den Schattenbereich reservieren und beschreibt die genutzten Seiten beim Packen. |

## Baseline vom Galaxy S26 Ultra

Die beiden Logs enthalten verschiedene Szenen und Diagnoseaufwand. Mit der einheitlichen Auswahl von mindestens 500 Draws je Frame ergeben sich 101,22 FPS für V34 und 97,21 FPS für V35. Die V35-Stichprobe umfasst 5.694 Frames bei 13,16 ms P95-Framezeit, 6,60 ms mittlerer Render-CPU-Zeit, 1,153 MiB Geometrie und 1,174 MiB Uniformdaten je Frame. In den aktiven V35-Abschnitten liegt der protokollierte KGSL-Busy-Wert überwiegend zwischen 82 und 84 Prozent. Die Treiberabfrage meldet 24 Bilder mit verlustfreier Standardkompression und acht kleine Bilder mit deaktivierter Kompression. [Methodik und Gegenüberstellung](https://github.com/Sasky828373/mafia2-android/blob/b75c57197864ffd6515276ca0aed0cb6a3c42168/native-v36/README.md)

Die folgenden Adressen sind Funktionsanfänge relativ zur geladenen `libmain.so`. Die Tabellen stammen aus den jeweiligen erfolgreichen Actions-Artefakten. Ein Profiler-Bucket umfasst 64 Byte. Ein mit `via` markierter Wert wird über den Aufrufer in `libmain` zugerechnet. [V34-Build](https://github.com/Sasky828373/mafia2-android/actions/runs/47077271295) · [V35-Build](https://github.com/Sasky828373/mafia2-android/actions/runs/47085295452)

| Funktion | V34-Offset | V35-Offset | V35-Stichprobe |
| --- | ---: | ---: | --- |
| `f_00616960` | `0x20f7b40` | `0x20f87e0` | 400 von 4.002 Samples im ersten Bericht, 8 von 15.975 danach |
| `f_101180f0` | `0x86aba80` | `0x86acce0` | 219 von 15.975 Samples in den späteren Berichten |
| `DispatchImport` | `0x16436e0` | `0x16438a0` | 83 direkte Samples insgesamt |
| `RecompDispatchSlowIC` | `0x1646ce0` | `0x1646ea0` | 107 direkte und 61 zugerechnete Samples insgesamt |
| `NativeMemmove` | `0x16bc980` | `0x16bcba0` | 94 zugerechnete Samples insgesamt |
| `SetStreamSource` | `0x1690030` | `0x1690250` | 49 direkte Samples insgesamt |

Die disassemblierte V35-Routine `f_00616960` verwendet die erwarteten 32-Bit-Zeiger des Gast-Streams und die Offsets für Bitpuffer und Huffman-Tabellen. Ein separater Test hat die ausgelieferte ARM64-Routine mit 216 festen und dynamischen Huffman-Fällen ausgeführt. Er verglich Ausgabebytes, verbleibende Ein- und Ausgabe, Bitpuffer und Modus am Rücksprung. Für 72 gültige Wörterbuch- und Ringfensterfälle stimmte auch die Rückgabe an die Originalroutine mit der vollständigen Referenzausführung überein. Dieser isolierte Test verwendet die bekannte NativeMemmove-Semantik als Abhängigkeit. V36 startet mit dem bisherigen, geprüften Gastpfad. Der experimentelle Schalter ist standardmäßig aus. [zlib 1.2.3](https://github.com/madler/zlib/tree/v1.2.3)

Der ARM64-Code von `f_101180f0` lädt den x87-Stack und schaltet abhängig vom Gast-Kontrollwort zwischen einfacher und doppelter Rundung. Das belegt einen konkreten Ansatz für weniger Registerarbeit. Ein Ersatz muss physikalische Ergebnisse, Rundung und Gastzustand über reale Kollisionsdaten abgleichen. Auch die Acquire-/Release-Operationen für gemeinsam genutzten Gastspeicher bleiben bei diesem Build erhalten.

Die Differenzprüfung ist mit dem V35-Artefakt, Unicorn 2.1, Python ab 3.11, C/C++ und dem Quellarchiv von zlib 1.2.3 wiederholbar.

```bash
python3 tools/difftest/check_v35_inflate.py Mafia2-V35-StreamingWork.apk /pfad/zu/zlib-1.2.3
```

## V36-Regressionstests

Der V36-Shader-Fix beseitigt zwei vom Sanitizer reproduzierte Fehler in MojoShader. Die an SPIR-V angehängte Patchtabelle konnte nur auf vier Bytes ausgerichtet sein, obwohl sie native Zeiger enthielt. Die Attributlisten wurden beim Freigeben eines Shader-Parse-Ergebnisses nicht mit freigegeben. Die Korrektur liest die Tabelle in ausgerichteten Speicher, hält pro Attribut eine gemeinsam wachsende Liste und gibt diese bei Erfolg und Parsefehler über den zugehörigen Besitzer frei.

- Der Allokationstest benötigt für dieselbe Shader-Kombination 90 statt 210 Allokationen. Nach der Freigabe bleiben 0 statt 4 Allokationen übrig. Der ausgerichtete Link-Pfad erzeugt für die Testkombination dieselben SPIR-V-Bytes wie V35.
- Die vollständigen Vulkan- und D3D9-Tests bestehen mit Khronos-Validierung sowie mit AddressSanitizer und UndefinedBehaviorSanitizer. Der Leak-Sanitizer ist in der lokalen Laufzeit deaktiviert. Die Freigabe der Shader-Listen prüft der Allokationstest direkt.

- Das Query-Ergebnis existiert schon vor `Present`, sobald der Fence der jeweiligen Submission signalisiert. Der Softwaretreiber liefert für automatisches und manuelles frühes Submit dieselbe Sample-Zahl und dieselben Frame-Pixel. Ein noch ungesendeter Slot liefert kein Ergebnis. Der spätere Frame-Fence zählt früh eingelesene Ergebnisse genau einmal.
- Der Texturtest kopiert eine passende kürzere Mip-Kette durch den D3D9-Einstieg. Ein identisches Folgeupdate lädt 0 Byte hoch. Danach werden bei Änderung des 4×2-Mips genau 32 Byte geladen. Die Tests lesen die Pixel nach beiden Updates über Vulkan zurück.
- Im isolierten Register-Transfer wurden 524.160 Byte in V35 und 131.040 Byte in V36 geschrieben. Im Vulkan-Wiederholungstest über je acht Frames liegen fünf V35-Durchläufe bei 70.912 bis 78.592 Byte und fünf V36-Durchläufe bei 70.144 bis 80.896 Byte. Die Mediane liegen bei 73.984 und 71.680 Byte. Alle verglichenen Bilder stimmen überein. Die Bereiche überlappen.
- Der native Recompiler-SIMD-Test besteht 200.000 Iterationen mit je 61 Operationen. Die bestehenden CPU-Tests für Geometrie, Store-Vermeidung und DEFLATE-Rückgabe bestehen ebenfalls. Der separate Legacy-Cull-Vergleich benötigt die originale Spiel-EXE und die 32-Bit-Testumgebung, die lokal fehlen.
- Der maximale Workload des Galaxy S26 Ultra, GPU-Busy unter 70 Prozent, RAM, Thermik und die sichtbaren Kästchen brauchen reproduzierbare Geräteaufnahmen. Die Shader-, Attachment- und Geometrietests auf dem Softwaretreiber liefern Pixelvergleiche für die geprüften Szenen.

## Externe Implementierungen

| Quelle | Geprüfter Code und Bezug |
| --- | --- |
| Khronos und DXVK | Die Fence-Spezifikation und DXVKs D3D9-Query zeigen, wie verzögertes Lesen und ein bei Bedarf ausgelöster Flush zusammenwirken. V36 liest erst nach dem zugehörigen Signal und verwendet keine wartende Vulkan-Query-Abfrage. [Khronos Synchronisation](https://github.khronos.org/Vulkan-Site/spec/latest/chapters/synchronization.html) · [DXVK Query](https://github.com/doitsujin/dxvk/blob/736e80bedeb48a74c882fef0f96745eacd694b4e/src/d3d9/d3d9_query.cpp) |
| Qualcomm, Arm und Mesa Turnip | Die Entwicklerdokumentation erläutert den Preis von Tile-Loads/Stores. Mesa trennt Verfügbarkeitslesung und den expliziten Wartepfad. Die V36-Änderung übernimmt die fence-gebundene Verfügbarkeit und belässt GMEM, Sysmem und Kompression beim Treiber. [Qualcomm Graphics Guide](https://docs.qualcomm.com/bundle/publicresource/topics/80-80020-19) · [Arm Render Passes](https://documentation-service.arm.com/static/6560a5942c8b3557fee70a16) · [Turnip Query Pools](https://github.com/chaotic-cx/mesa-mirror/blob/3305d8e9d516556f7278a362b8340dcf4a980e1d/src/freedreno/vulkan/tu_query_pool.cc) |
| PPSSPP, Dolphin, Vita3K und Xenia | Geprüft wurden kohärente Upload-Seiten, Fence-zugeordnete Rückgewinnung und die Zuordnung zu Submission-IDs. V36 macht die Teil-Submission-Grenze beim Query-Pool explizit und behält die vorhandenen Frame- und Upload-Ringe. [PPSSPP Upload-Pool](https://github.com/hrydgard/ppsspp/blob/af92105e81d29c7dc50c82caa33008ab0926fc2c/Common/GPU/Vulkan/VulkanMemory.cpp) · [Dolphin StreamBuffer](https://github.com/dolphin-emu/dolphin/blob/44f6a703cbf2c49cbb31264126afc28a0debd827/Source/Core/VideoBackends/Vulkan/VKStreamBuffer.cpp) · [Vita3K Ring](https://github.com/Vita3K/Vita3K/blob/78a93bb5665a28941f63f1a8ec1392be74053b26/vita3k/vkutil/src/objects.cpp) · [Xenia Upload-Pool](https://github.com/xenia-project/xenia/blob/95a5c3ee250f80c3b9d139658649d9ffb6db3eec/src/xenia/ui/vulkan/vulkan_upload_buffer_pool.cc) |
| NFS Underground 2 und Most Wanted | Der Android-Commit reduziert Per-Frame-Logging. Der MW-Bridge-Code reduziert wiederholte Prüfungen für `SetTexture` und `SetStreamSource`. Mafia II hatte bereits direkten Geräte-Dispatch. V36 entfernt die zweite Prüfung des Importbereichs und die Statistik-Atomics im normalen Query-Pfad. [Underground 2 Android-Commit](https://github.com/codepdbh/nfsu2-recompiled/commit/6a5d21bcab67a2c59f78275d232d5d7068f9dabc) · [Most Wanted Bridge](https://github.com/codepdbh/nfsmwpc-recompiled/blob/09a0e9d5ce376d6eec45df12d2237bf3232d0edc/android/app/src/main/cpp/d3d9_bridge.cpp) |
| LibertyRecompAndroid und reVC Android | Liberty ordnet Fences und Freigaben einer Submission zu. reVC bündelt asynchrone Archiv-Lesearbeit über Kanäle. Für Mafia II sind zuerst die Query-Submissions und die nachgewiesenen Texturkopien adressiert. Die Archiv-Strategie braucht einen Lauf mit identischem Streaming-Abschnitt und I/O-Messung. [Liberty Submission Tracker](https://github.com/Sasky828373/LibertyRecompAndroid/blob/4f6ce516eb1cf606dadacaa63c5f63f00f751a55/glue/rexglue-sdk-main/src/ui/vulkan/vulkan_submission_tracker.cpp) · [reVC Streaming](https://github.com/Kawandograu/reVC-Android/blob/be436f68f19a6cfc338c8ac8700dcbca649cd919/src/core/Streaming.cpp) |
| MarathonRecomp Android und Skate 3 Mobile | Marathon ersetzt einen bekannten Havok-Pfad mit einem ARM64-Verfahren, das Gast-Stack- und Rundungsarbeit vermeidet. Die Skate-3-Release-Notizen dokumentieren shaderabhängige Aufwärmzeit und Unterschiede zwischen Adreno-Treibern. Skate 3 Mobile trennt reproduzierbare Regressionstests für Shader-Layouts und I/O von der tatsächlichen Geräteprüfung. Das ist auch die Prüfgrenze für V36. [Marathon Havok-Code](https://github.com/SansNope/MarathonRecomp-Android/blob/323ed5f2857fda3a08c8606f7ee7dc9aef231f12/MarathonRecomp/os/android/native_havok_mopp_android.cpp) · [Skate 3 Android Release Notes](https://github.com/andrewnakas/skate3-android/blob/af641a6b0abeacc482b27a00a2a0c0b2248a4858/release/NOTES.md) · [Skate 3 Mobile Regressionstests](https://github.com/Buku313/Skate3-Mobile/commit/e180decd961d4921dd9078f236a44c76921c94f0) |


## APK und Diagnose

Der Build enthält ARM64 und den nativen D3D9/Vulkan-Pfad. Der Actions-Lauf stellt die APK und die passende Symboltabelle bereit. [V36 mit Shader-Fix](https://github.com/Sasky828373/mafia2-android/actions/runs/47100634003)

Die Vollmessung lässt sich im App-Dateiverzeichnis aktivieren. Nach Setzen des Markers das Spiel neu starten.

```bash
adb shell 'touch /sdcard/Android/data/com.mafia2re.game/files/mafia2-vulkan-diagnostic-full.enable'
```

Der Performance-Lauf verwendet keine Diagnosemarker. Bei einem vorhandenen `cpu_profile=1` muss der INI-Wert für diesen Lauf auf `0` gesetzt werden. Bestehende Marker für Vollmessung, Frame-CSV, Pass-Timing und Kompressionsprotokoll können einzeln entfernt werden.
