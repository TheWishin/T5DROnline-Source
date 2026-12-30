"""German texts for the launcher and the Online tab (t5lobby/i18n.py).

English text -> German text. The English text is the key, exactly as written in t("...") / N_("..."); the
German one keeps the same {placeholders}. Written in plain du-form German, like docs/README.de.md; names
players know from the game and the lobby (Quick Match, Ranked, BUILD GAME, Rematch, Lobby, Input-Delay,
Ping) stay as they are. A text whose German is the English word (Start, Online, Tab, ...) is listed too:
tests/test_i18n.py wants an entry for every text, so a missing one cannot hide.

Grouped by the file that uses the text. python tools/i18n_extract.py --skeleton prints entries for new
texts to paste into the right group.
"""

MESSAGES = {
    "This is not a defect of T5DR Online.":
        "Das ist kein Fehler von T5DR Online.",
    "This is a connection problem on this PC or its network.":
        "Das ist ein Verbindungsproblem auf diesem PC oder in seinem Netzwerk.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; the package is missing.":
        "BUILD GAME braucht Paket (.pkg) und Lizenz (.rap) deiner eigenen Kopie; das Paket fehlt.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; the license is missing.":
        "BUILD GAME braucht Paket (.pkg) und Lizenz (.rap) deiner eigenen Kopie; die Lizenz fehlt.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; both are missing.":
        "BUILD GAME braucht Paket (.pkg) und Lizenz (.rap) deiner eigenen Kopie; beide fehlen.",
    "T5DR Online does not include these files and the developer cannot send them.":
        "T5DR Online enthält diese Dateien nicht und der Entwickler kann sie dir nicht schicken.",
    "Choose both files on the Build tab; a report is not needed for this.":
        "Wähle beide Dateien im Reiter Bauen; dafür ist kein Bericht nötig.",
    "The chosen .rap is not a valid 16-byte license file.":
        "Die gewählte .rap ist keine gültige Lizenzdatei mit 16 Bytes.",
    "Choose the license (.rap) from your own copy on the Build tab.":
        "Wähle die Lizenz (.rap) deiner eigenen Kopie im Reiter Bauen.",
    "The chosen game version or edition cannot be built by this port.":
        "Diese Spielversion oder Ausgabe kann der Port nicht bauen.",
    "Check the supported editions on the Build tab and choose a supported copy you own.":
        "Sieh im Reiter Bauen nach den unterstützten Ausgaben. Wähle eine unterstützte Kopie, die du besitzt.",
    "The build could not download key data from raw.githubusercontent.com.":
        "Beim Bauen konnten die Schlüsseldaten nicht von raw.githubusercontent.com geladen werden.",
    "Some networks block this host; try again later or on another network.":
        "Manche Netzwerke sperren diesen Host. Versuche es später oder in einem anderen Netzwerk noch einmal.",
    "What happened?": "Was ist passiert?",
    "Please describe what happened before sending this report.":
        "Bitte beschreibe, was passiert ist, bevor du den Bericht sendest.",
    "Please write one sentence about what happened, in any language. Press Send again to send it without.":
        "Bitte schreibe einen Satz dazu, was passiert ist. Jede Sprache ist willkommen. Klicke erneut auf Senden, um den Bericht ohne Text zu senden.",
    "Press Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 to {folder}. "
    "Includes game sound only. Disabled while power saving is on. Windows only.":
        "Drücke Strg+F10 oder halte SELECT + R3 eine Sekunde, um eine MP4 in {folder} zu speichern. Nur mit Spielton. Bei aktivem Energiesparen deaktiviert. Nur unter Windows.",
    "RecompLauncher updates this copy":
        "RecompLauncher aktualisiert diese Kopie",
    "Use the login saved on this PC for {name} on {server} in this copy?":
        "Gespeicherte Anmeldung für {name} auf {server} von diesem PC auch in dieser Kopie verwenden?",
    "Save report in the reports folder":
        "Bericht im Ordner reports speichern",
    "The zip with your logs and settings will be saved in {folder}.":
        "Die ZIP-Datei mit deinen Protokollen und Einstellungen wird in {folder} gespeichert.",
    "Arcade Mode with the Tekken 5 stages":
        "Arcade-Modus mit den Tekken-5-Stages",
    "Auto": 'Auto',
    'Auto: as the game does it (the European version vibrates, the US version does not). Xbox controllers only.':
        'Auto: wie im Spiel vorgesehen (die europäische Version vibriert, die US-Version nicht). Nur Xbox-Controller.',
    "Controller vibration": "Controller-Vibration",
    "Weak": "Schwach",
    "Normal": "Normal",
    "OpenRecomp-FGC is open: you can be online in one launcher at a time.":
        "OpenRecomp-FGC ist geöffnet: Du kannst jeweils in einem Launcher online sein.",
    "Search stopped because the game is running in another launcher. You are still logged in.":
        "Suche beendet, weil das Spiel in einem anderen Launcher läuft. Du bist weiterhin angemeldet.",
    "{count} other player(s) are searching with a different build":
        "{count} andere Spieler suchen mit einem anderen Build",
    'T5DR Online {latest} is out. Update the launcher (it offers the update when it starts, or press "Check for updates").':
        'T5DR Online {latest} ist da. Aktualisiere den Launcher (er bietet das Update beim Start an, oder klicke auf „Nach Updates suchen“).',
    "{gpu}: graphics device lost": "{gpu}: Grafikgerät verloren",
    "Game log: {gpu} was selected and the graphics device was lost.":
        "Spiel-Log: {gpu} war ausgewählt und das Grafikgerät ging verloren.",
    "{gpu} lost the graphics device (exit code 12). Close GPU-heavy programs and overlays, and choose Lowest (0.5x) Internal resolution. If this PC has another GPU, select it for t5dr.exe in Windows Graphics settings. A newer Intel driver does not help: since 2021 Intel's drivers switch DirectX 12 off for this chip. These steps may not fix it. If it still fails, click Report a problem and send the report to the maintainer.":
        "{gpu} hat das Grafikgerät verloren (Exit-Code 12). Schließe grafikintensive Programme und Overlays und wähle die niedrigste interne Auflösung (0,5x). Hat dein PC eine weitere GPU, wähle sie für t5dr.exe in den Windows-Grafikeinstellungen. Ein neuerer Intel-Treiber hilft nicht: Seit 2021 schalten Intels Treiber DirectX 12 für diesen Chip ab. Diese Schritte lösen das Problem vielleicht nicht. Falls es weiter auftritt, klicke auf Problem melden und sende den Bericht an den Maintainer.",
    "private messages are unavailable": "Private Nachrichten sind nicht verfügbar",
    "private messages: slow down": "Private Nachrichten: bitte langsamer",
    "write a private message first": "Schreibe zuerst eine private Nachricht",
    "muted is a boolean": "muted muss ein Wahrheitswert sein",
    "the private mute list is full": "Die Stummschaltliste für private Nachrichten ist voll",
    "private reports: slow down": "Private Berichte: bitte langsamer",
    "choose between 1 and 5 private message lines": "Wähle zwischen 1 und 5 private Nachrichtenzeilen",
    "these private message lines cannot be verified; reconnect and try new lines":
        "Diese privaten Nachrichtenzeilen lassen sich nicht prüfen; verbinde dich neu und versuche es mit neuen Zeilen",
    # Private chat: relayed live; only explicitly selected report lines leave the conversation.
    "Private messages": "Private Nachrichten",
    "Private messages ({count})": "Private Nachrichten ({count})",
    "Message player": "Nachricht senden",
    "Private messages are relayed, not saved by the server. Only lines you select are sent with a report.":
        "Der Server leitet private Nachrichten weiter und speichert sie nicht. Ein Bericht enthält nur die von dir ausgewählten Zeilen.",
    "Message {name}": "Nachricht an {name}",
    "Report selected lines": "Ausgewählte Zeilen melden",
    "Select up to {count} lines to report.": "Wähle bis zu {count} Zeilen für den Bericht aus.",
    "Send selected lines to moderators?": "Ausgewählte Zeilen an die Moderatoren senden?",
    "Report sent to moderators.": "Bericht an die Moderatoren gesendet.",
    "Private chat is unavailable on this server.": "Private Nachrichten sind auf diesem Server nicht verfügbar.",
    "Private messages are kept only until you log out or close the launcher.":
        "Private Nachrichten bleiben nur bis zum Abmelden oder Schließen des Launchers erhalten.",
    "Block {name}? This also leaves any running match against them.":
        "{name} blockieren? Damit verlässt du auch einen laufenden Kampf gegen diese Person.",
    "DEV": "DEV",
    "Mention a player with @name; press Tab to complete.": "Erwähne einen Spieler mit @name; ergänze den Namen mit Tab.",
    # ---- lobby/t5lobby/tk_ranked_chars.py and its profile column headings (1.2.0)
    "Ranked by character": "Ranked nach Charakter",
    "No ranked games played.": "Noch keine Ranked-Spiele gespielt.",
    "Games": "Spiele",
    "Losses": "Niederlagen",
    "Draws": "Unentschieden",
    # Simultaneous room tables (1.2.0)
    "mode is line or tables": "Der Modus ist line oder tables",
    "table is 1 to {count}": "Der Tisch ist 1 bis {count}",
    "simultaneous room tables need a newer launcher; update it": "Gleichzeitige Raumtische brauchen einen neueren Launcher; aktualisiere ihn",
    "simultaneous room tables are casual and cannot be training rooms": "Gleichzeitige Raumtische sind Casual und können keine Trainingsräume sein",
    "this room does not have simultaneous tables": "Dieser Raum hat keine gleichzeitigen Tische",
    "choose two different players for the table": "Wähle zwei verschiedene Spieler für den Tisch",
    "choose available players and an idle table": "Wähle verfügbare Spieler und einen freien Tisch",
    "you cannot pair these players": "Du kannst diese Spieler nicht einander zuweisen",
    "One match, taking turns": "Ein Match, abwechselnd",
    "Several matches at once": "Mehrere Matches gleichzeitig",
    "Room format:": "Raumformat:",
    "Tables...": "Tische...",
    "Room tables": "Tische im Raum",
    "Table {table}: {players}": "Tisch {table}: {players}",
    "Empty table": "Freier Tisch",
    "Available: {names}": "Verfügbar: {names}",
    "Away: {names}": "Abwesend: {names}",
    "Table:": "Tisch:",
    "Player 1:": "Spieler 1:",
    "Player 2:": "Spieler 2:",
    "Set pair": "Paarung festlegen",
    "Watch table": "Am Tisch zuschauen",
    "Select two different available players.": "Wähle zwei verschiedene verfügbare Spieler.",
    "Select a table.": "Wähle einen Tisch.",
    "Available to play": "Bereit zum Spielen",
    "You are away until you press Available to play.": "Du setzt aus, bis du Bereit zum Spielen drückst.",
    "You are available for a free table.": "Du bist für einen freien Tisch verfügbar.",
    "this server has no simultaneous room tables": "Dieser Server unterstützt keine gleichzeitigen Raumtische",
    # Casual first-to sets (1.2.0)
    "the casual set goes on by itself": "Das Casual-Set geht von selbst weiter",
    "FT{wins}": "FT{wins}",
    "Casual sets:": "Casual-Sets:",
    "First to:": "Siege zum Setgewinn:",
    "Older launchers play single games.": "Ältere Launcher spielen einzelne Matches.",
    "Casual set": "Casual-Set",
    "Casual set vs {name}": "Casual-Set gegen {name}",
    "CASUAL SET · FT{wins}": "CASUAL-SET · FT{wins}",
    "Leave set": "Set verlassen",
    "Leave the casual set": "Das Casual-Set verlassen",
    "Leave this casual set?\n\nCompleted games keep their results. No set penalty or rating change.": "Dieses Casual-Set verlassen?\n\nDie Ergebnisse abgeschlossener Matches bleiben. Keine Set-Strafe oder Rating-Änderung.",
    "The casual set ended {mine}-{theirs}. Completed games keep their results; no rating change.": "Das Casual-Set endete {mine}-{theirs}. Die Ergebnisse abgeschlossener Matches bleiben; keine Rating-Änderung.",
    "first_to: 1, 2, 3, 5 or 10": "first_to: 1, 2, 3, 5 oder 10",
    # ---- launcher/controls_edit.py
    "Removed {sources} from your buttons: that is L2 / R2 at rest on a PlayStation pad, so the game held them all the time. Save to keep this.":
        "{sources} aus deinen Tasten entfernt: Das ist L2 / R2 in Ruhe auf einem PlayStation-Pad, deshalb hat das Spiel sie die ganze Zeit gedrückt gehalten. Speichere, um das zu behalten.",
    "Attack buttons": "Angriffstasten",
    "Several buttons with one press (macros)": "Mehrere Tasten mit einem Druck (Makros)",
    "Start, Select and the other buttons": "Start, Select und die anderen Tasten",
    "Directions": "Richtungen",
    "1 (Left Punch)": "1 (Linker Schlag)",
    "2 (Right Punch)": "2 (Rechter Schlag)",
    "3 (Left Kick)": "3 (Linker Tritt)",
    "4 (Right Kick)": "4 (Rechter Tritt)",
    "Select": "Select",
    "Start / pause": "Start / Pause",
    "Down": "Runter",
    "Left": "Links",
    "Up": "Hoch",
    "Right": "Rechts",
    "PlayStation pad, default": "PlayStation-Pad, Standard",
    "Xbox pad, default": "Xbox-Pad, Standard",
    "X Y A B are 1 2 3 4; bumpers and triggers are L1 R1 L2 R2.":
        "X Y A B sind 1 2 3 4; Schultertasten und Trigger sind L1 R1 L2 R2.",
    "Square Triangle Cross Circle are 1 2 3 4 (DualShock 4, DualSense and most "
    "PS3/PS4-mode sticks).":
        "Quadrat Dreieck Kreuz Kreis sind 1 2 3 4 (DualShock 4, DualSense und die meisten "
        "Sticks im PS3/PS4-Modus).",
    "Switch pad, default": "Switch-Pad, Standard",
    "Y X B A are 1 2 3 4 (Switch Pro controller, sticks in Switch mode).":
        "Y X B A sind 1 2 3 4 (Switch-Pro-Controller, Sticks im Switch-Modus).",
    "Xbox-style pad (generic)": "Xbox-ähnliches Pad (allgemein)",
    "A B X Y buttons and LB RB, for Xbox-like pads that Windows does not give to XInput.":
        "A-B-X-Y-Tasten und LB RB, für Xbox-ähnliche Pads, die Windows nicht an XInput gibt.",
    "8-button stick (Vewlix layout)": "8-Tasten-Stick (Vewlix-Layout)",
    "Top row 1 2 [1+2] [1+3], bottom row 3 4 [3+4] [2+4]: X Y RB LB over A B RT LT.":
        "Obere Reihe 1 2 [1+2] [1+3], untere Reihe 3 4 [3+4] [2+4]: X Y RB LB über A B RT "
        "LT.",
    "Top row 1 2 [1+2] [1+3], bottom row 3 4 [3+4] [2+4]: B1 B4 B6 B5 over B2 B3 B8 B7.":
        "Obere Reihe 1 2 [1+2] [1+3], untere Reihe 3 4 [3+4] [2+4]: B1 B4 B6 B5 über B2 B3 "
        "B8 B7.",
    "6-button stick (Noir / Sega Astro)": "6-Tasten-Stick (Noir / Sega Astro)",
    "Top row 1 2 [1+2], bottom row 3 4 [3+4]: X Y RB over A B RT. LB and LT stay L1 and "
    "L2.":
        "Obere Reihe 1 2 [1+2], untere Reihe 3 4 [3+4]: X Y RB über A B RT. LB und LT "
        "bleiben L1 und L2.",
    "Top row 1 2 [1+2], bottom row 3 4 [3+4]: B1 B4 B6 over B2 B3 B8. B5 and B7 stay L1 "
    "and L2.":
        "Obere Reihe 1 2 [1+2], untere Reihe 3 4 [3+4]: B1 B4 B6 über B2 B3 B8. B5 und B7 "
        "bleiben L1 und L2.",
    "Hitbox": "Hitbox",
    "The 8-button layout above. Directions come from the d-pad or the left stick, which "
    "is read as 8-way d-pad presses; left+right (up+down) at once cancel.":
        "Das 8-Tasten-Layout von oben. Die Richtungen kommen vom Steuerkreuz oder vom linken "
        "Stick, der als 8-Wege-Steuerkreuz gelesen wird; links+rechts (hoch+runter) zugleich "
        "heben sich auf.",
    "The 8-button layout above. Directions come from the hat or the left stick, which is "
    "read as 8-way d-pad presses; left+right (up+down) at once cancel.":
        "Das 8-Tasten-Layout von oben. Die Richtungen kommen vom Hat oder vom linken Stick, "
        "der als 8-Wege-Steuerkreuz gelesen wird; links+rechts (hoch+runter) zugleich heben "
        "sich auf.",
    "The file has {n} settings; the game reads at most {max}.":
        "Die Datei hat {n} Einstellungen; das Spiel liest höchstens {max}.",
    "The file has {n} sections; the game reads at most {max}.":
        "Die Datei hat {n} Abschnitte; das Spiel liest höchstens {max}.",
    "Changed lines of {sections} that would have overridden this ({what}).":
        "Geänderte Zeilen aus {sections}, die das überschrieben hätten ({what}).",
    "Lines of your file in other sections still change some buttons.":
        "Zeilen deiner Datei in anderen Abschnitten ändern weiterhin einige Tasten.",
    "Other lines in your file ({sections}) still change this layout.":
        "Andere Zeilen deiner Datei ({sections}) ändern dieses Layout weiterhin.",
    "{n} lines removed.": "{n} Zeilen entfernt.",
    # ---- launcher/controls_ui.py
    "DirectInput controller": "DirectInput-Controller",
    "Xbox pad (XInput)": "Xbox-Pad (XInput)",
    "PlayStation pad, read directly": "PlayStation-Pad, direkt gelesen",
    "Arrows move; A S on top are 1 2, Z X below are 3 4. Q W are L1 R1, 1 2 are L2 R2, Enter is Start, Tab is Select.": "Pfeiltasten bewegen; A S oben sind 1 2, Z X darunter 3 4. Q W sind L1 R1, 1 2 sind L2 R2, Enter ist Start, Tab ist Select.",
    "Arrows move; number pad 4 5 are 1 2, 1 2 are 3 4, 6 is 1+2, 3 is 3+4 (Num Lock on).": "Pfeiltasten bewegen; Ziffernblock 4 5 sind 1 2, 1 2 sind 3 4, 6 ist 1+2, 3 ist 3+4 (Num-Taste an).",
    "Esc (leaves the game)": "Esc (verlässt das Spiel)",
    "F11 (fullscreen)": "F11 (Vollbild)",
    "F2 (training overlay)": "F2 (Trainingsanzeige)",
    "Keyboard, second player": "Tastatur, zweiter Spieler",
    "Keyboard: WASD and U I J K": "Tastatur: WASD und U I J K",
    "Keyboard: arrows and A S Z X": "Tastatur: Pfeiltasten und A S Z X",
    "Keyboard: arrows and number pad": "Tastatur: Pfeiltasten und Ziffernblock",
    'Keyboard: pick a game button, then Set selected (or double-click it) and press the key. Esc stops. The game reads the keyboard while its window has the focus.': 'Tastatur: wähle eine Spieltaste, dann "Ausgewählte einstellen" (oder Doppelklick) und drücke die Taste. Esc bricht ab. Das Spiel liest die Tastatur, solange sein Fenster den Fokus hat.',
    "Press only that one key. Esc stops.": "Drücke nur diese eine Taste. Esc bricht ab.",
    "Press the key for {button}...": "Drücke die Taste für {button}...",
    "W A S D move; U I are 1 2, J K are 3 4, O is 1+2, L is 3+4. Y P are L1 R1, H and ; are L2 R2, Enter is Start, Backspace is Select.": "W A S D bewegen; U I sind 1 2, J K sind 3 4, O ist 1+2, L ist 3+4. Y P sind L1 R1, H und ; sind L2 R2, Enter ist Start, Rücktaste ist Select.",
    "{key} is the game's own key; press another one.": '{key} ist eine Taste des Spiels selbst; drücke eine andere.',
    "{source} is also {other} for the second keyboard player.": "{source} ist für den zweiten Tastatur-Spieler auch {other}.",
    "Controls - T5DR Online": "Steuerung - T5DR Online",
    "Press a button on a controller to pick it, then set its buttons. The game reads the "
    "file when it starts.":
        "Drücke eine Taste an einem Controller, um ihn auszuwählen, und stelle dann seine "
        "Tasten ein. Das Spiel liest die Datei beim Start.",
    "Controllers": "Controller",
    "Player": "Spieler",
    "Controller": "Controller",
    "Pressed now": "Gerade gedrückt",
    "Move through this window with the controller": "Dieses Fenster mit dem Controller bedienen",
    "Buttons": "Tasten",
    "Game button": "Spieltaste",
    "Controller button": "Controller-Taste",
    "Set up all buttons": "Alle Tasten einstellen",
    "Set up directions": "Richtungen einstellen",
    "Set selected": "Ausgewählte einstellen",
    "Clear": "Löschen",
    "Layout": "Layout",
    "Use this layout": "Dieses Layout benutzen",
    "Reset to defaults": "Auf Standard zurücksetzen",
    "Your changes apply to": "Deine Änderungen gelten für",
    "Player and directions": "Spieler und Richtungen",
    "Automatic": "Automatisch",
    "Player 1": "Spieler 1",
    "Player 2": "Spieler 2",
    "8-way d-pad": "8-Wege-Steuerkreuz",
    "Analog stick": "Analogstick",
    "Both cancel (neutral)": "Beide heben sich auf (neutral)",
    "Up wins (Up+Down is Up)": "Hoch gewinnt (Hoch+Runter = Hoch)",
    "Last direction wins": "Die letzte Richtung gewinnt",
    "Pass both through": "Beide durchlassen",
    "This controller is": "Dieser Controller ist",
    "Left stick": "Linker Stick",
    "Opposite directions": "Gegenrichtungen",
    "Skip": "Überspringen",
    "Stop": "Stopp",
    "Save": "Speichern",
    "Revert": "Verwerfen",
    "Close": "Schließen",
    "no controller": "kein Controller",
    "Controllers cannot be read on this PC.": "Controller lassen sich auf diesem PC nicht lesen.",
    "No controller found. Plug one in; it shows up here by itself.":
        "Kein Controller gefunden. Stecke einen an; er erscheint hier von selbst.",
    "No controller chosen": "Kein Controller ausgewählt",
    "This controller model ({vid}:{pid})": "Dieses Controller-Modell ({vid}:{pid})",
    "This controller model (no USB ID)": "Dieses Controller-Modell (ohne USB-ID)",
    "All DirectInput controllers": "Alle DirectInput-Controller",
    "All Xbox pads (XInput)": "Alle Xbox-Pads (XInput)",
    "no player": "kein Spieler",
    "player {n}": "Spieler {n}",
    "yours": "deins",
    "Your own layout": "Dein eigenes Layout",
    "Player {n}": "Spieler {n}",
    "Buttons you set yourself, or a mix. Pick a layout to start from it.":
        "Tasten, die du selbst eingestellt hast, oder eine Mischung. Wähle ein Layout, um "
        "davon auszugehen.",
    "On the controller: {up} / {down} choose a button, {accept} sets it, {clear} clears "
    "it, {save} saves, {back} closes. The game reads the file when it starts.":
        "Am Controller: {up} / {down} wählt eine Taste, {accept} stellt sie ein, {clear} "
        "löscht sie, {save} speichert, {back} schließt. Das Spiel liest die Datei beim "
        "Start.",
    "(no game button)": "(keine Spieltaste)",
    "Press a button on a controller first, or pick one in the list.":
        "Drücke zuerst eine Taste an einem Controller, oder wähle einen in der Liste.",
    "Press the button for {button}...": "Drücke die Taste für {button}...",
    "Press only that one button on the controller.": "Drücke am Controller nur diese eine Taste.",
    "{n} of {total}.": "{n} von {total}.",
    "Wait a few seconds to skip it.": "Warte ein paar Sekunden, um sie zu überspringen.",
    "That was several buttons at once ({sources}). Press one button only.":
        "Das waren mehrere Tasten auf einmal ({sources}). Drücke nur eine Taste.",
    "{button}: skipped.": "{button}: übersprungen.",
    "{button} = {source}.": "{button} = {source}.",
    "{source} was {other}; that one has no button now.": "{source} war {other}; das hat jetzt keine Taste mehr.",
    "Stopped.": "Gestoppt.",
    "{button}: cleared.": "{button}: gelöscht.",
    "Layout: {name}.": "Layout: {name}.",
    "Pick a layout in the list first.": "Wähle zuerst ein Layout in der Liste.",
    "Put {name} back to the default buttons? Your comments and other settings in "
    "controls.ini stay.":
        "{name} auf die Standardtasten zurücksetzen? Deine Kommentare und anderen "
        "Einstellungen in controls.ini bleiben.",
    "The part of the file that is for all {kind} controllers has button lines too. Reset "
    "those as well?":
        "Der Teil der Datei für alle Controller vom Typ {kind} hat auch Tastenzeilen. Diese "
        "ebenfalls zurücksetzen?",
    "Reset to the defaults. Save to keep it.": "Auf Standard zurückgesetzt. Speichere, um es zu behalten.",
    "{name} is {player}. Save to keep it.": "{name} ist {player}. Speichere, um es zu behalten.",
    "controls.ini changed": "controls.ini geändert",
    "controls.ini was changed by something else since this screen opened. Overwrite it "
    "with your settings? (The old file is kept as controls.ini.bak.)":
        "controls.ini wurde seit dem Öffnen dieses Fensters von etwas anderem geändert. Mit "
        "deinen Einstellungen überschreiben? (Die alte Datei bleibt als controls.ini.bak "
        "erhalten.)",
    "Could not save: {error}": "Speichern nicht möglich: {error}",
    "Saved {path}. The game reads it when it starts.": "{path} gespeichert. Das Spiel liest sie beim Start.",
    "The game that is running keeps its old buttons until you start it again.":
        "Das laufende Spiel behält seine alten Tasten, bis du es neu startest.",
    "Changes undone.": "Änderungen verworfen.",
    "There are unsaved changes. Save them first, or close with the mouse.":
        "Es gibt ungespeicherte Änderungen. Speichere sie zuerst, oder schließe mit der "
        "Maus.",
    "Controls": "Steuerung",
    "Save the changes to controls.ini?": "Die Änderungen in controls.ini speichern?",
    # ---- launcher/core.py
    "Auto (laptops, handhelds, integrated graphics)": "Auto (Laptops, Handhelds, integrierte Grafik)",
    "On": "An",
    "a mobile processor": "ein Laptop-Prozessor",
    "battery saver is on": "der Stromsparmodus von Windows ist an",
    "the Power saver power plan is on": "der Energiesparplan \"Energiesparmodus\" ist aktiv",
    "this PC has a battery (laptop or handheld)": "dieser PC hat einen Akku (Laptop oder Handheld)",
    "Inputs": "Eingaben",
    "Inputs + frame data": "Eingaben + Framedaten",
    "Auto (Windows language)": "Auto (Sprache von Windows)",
    "No package chosen.": "Kein Paket gewählt.",
    "File not found.": "Datei nicht gefunden.",
    "Cannot read the file: {error}": "Die Datei lässt sich nicht lesen: {error}",
    "This is not a PS3 package (.pkg).": "Das ist kein PS3-Paket (.pkg).",
    "{id}  ({size} bytes) -- the supported version": "{id}  ({size} Bytes) -- die unterstützte Version",
    '{id}  ({size} bytes) -- the European version 01.00: it plays offline only and cannot go online (the European Online edition, version 02.00 or 02.01, can).':
        '{id}  ({size} Bytes) -- die europäische Version 01.00: Sie spielt nur offline und kann nicht online gehen (die europäische Online-Ausgabe, Version 02.00 oder 02.01, kann es).',
    "checking the game version inside the package…": "die Spielversion im Paket wird geprüft…",
    "{id}  ({size} bytes) -- Tekken 5 DR, but not the supported package ({supported}). "
    "The build will most likely refuse it.":
        "{id}  ({size} Bytes) -- Tekken 5 DR, aber nicht das unterstützte Paket "
        "({supported}). Das Bauen wird es wahrscheinlich ablehnen.",
    "{id}  ({size} bytes) -- not Tekken 5 DR Online ({title_id}).":
        "{id}  ({size} Bytes) -- nicht Tekken 5 DR Online ({title_id}).",
    "No license chosen. The .rap is the PSN license of your own purchase (UP0700-NPUB30009_00-...rap): from your PS3's exdata folder or the tool you used to back up your own purchase. The game cannot be built without your own license.":
        'Keine Lizenz gewählt. Die .rap ist die PSN-Lizenz deines eigenen Kaufs (UP0700-NPUB30009_00-...rap): aus dem exdata-Ordner deiner PS3 oder von dem Programm, mit dem du deinen Kauf gesichert hast. Ohne deine eigene Lizenz lässt sich das Spiel nicht bauen.',
    "Not a PS3 license: a .rap file is exactly 16 bytes.":
        "Das ist keine PS3-Lizenz: Eine .rap-Datei ist genau 16 Bytes groß.",
    "{name} -- matches the supported package": "{name} -- passt zum unterstützten Paket",
    "{name} -- matches the package": "{name} -- passt zum Paket",
    "{name} -- the name does not match the package's content ID; it may be the wrong "
    "license.":
        "{name} -- der Name passt nicht zur Content-ID des Pakets. Vielleicht ist das die "
        "falsche Lizenz.",
    "The output folder": "Der Ausgabeordner",
    "This folder": "Dieser Ordner",
    "{label} has a long path ({bytes} bytes). Windows allows only {max} characters for a "
    "file path, and the build writes files about {room} characters deeper. Move the "
    "folder to a short path, for example {example}.":
        "{label} hat einen langen Pfad ({bytes} Bytes). Windows erlaubt für einen Dateipfad "
        "nur {max} Zeichen, und beim Bauen entstehen Dateien etwa {room} Zeichen tiefer. "
        "Verschiebe den Ordner an einen kurzen Pfad, zum Beispiel {example}.",
    "This folder is inside OneDrive. OneDrive would upload about 1 GB of game data and "
    "can lock files while the game is built. Move the folder out of OneDrive, for "
    "example to {example}.":
        "Dieser Ordner liegt in OneDrive. OneDrive würde etwa 1 GB Spieldaten hochladen und "
        "kann Dateien sperren, während das Spiel gebaut wird. Verschiebe den Ordner aus "
        "OneDrive heraus, zum Beispiel nach {example}.",
    "This folder is in Program Files, where Windows does not let programs write. Move it "
    "to a folder of your own, for example {example}.":
        "Dieser Ordner liegt in Programme (Program Files), wo Windows keine Programme "
        "schreiben lässt. Verschiebe ihn in einen eigenen Ordner, zum Beispiel {example}.",
    "Windows does not let the launcher write into this folder. Move it to a folder of "
    "your own, for example {example}.":
        "Windows lässt den Launcher in diesen Ordner nicht schreiben. Verschiebe ihn in "
        "einen eigenen Ordner, zum Beispiel {example}.",
    "This folder is on a network share. Building and playing from there is slow and was "
    "not tested; copy it to a local drive.":
        "Dieser Ordner liegt auf einer Netzwerkfreigabe. Bauen und Spielen von dort ist "
        "langsam und wurde nicht getestet. Kopiere ihn auf ein lokales Laufwerk.",
    "The last build was not finished. Click BUILD GAME: it continues with what is already there.":
        "Der letzte Build wurde nicht fertig. Klicke auf BUILD GAME: Er macht mit dem weiter, was schon da ist.",
    "The game is not built yet. Open the Build tab, choose your .pkg and .rap, press "
    "BUILD GAME.":
        "Das Spiel ist noch nicht gebaut. Öffne den Reiter Bauen, wähle deine .pkg und .rap "
        "und klicke auf BUILD GAME.",
    "t5dr.exe is there but the game data is missing. Build again.":
        "t5dr.exe ist da, aber die Spieldaten fehlen. Baue noch einmal.",
    "The decrypted program has SHA-1 {sha}..., not the supported version. Build again "
    "from the supported package.":
        "Das entschlüsselte Programm hat die SHA-1 {sha}... und ist nicht die unterstützte "
        "Version. Baue noch einmal mit dem unterstützten Paket.",
    "Build the game once (about 2 minutes): this version of the launcher changes the "
    "game code. Click BUILD GAME. Your unpacked game and saves are kept; only the code "
    "is translated and compiled again.":
        "Baue das Spiel einmal (etwa 2 Minuten): Diese Version des Launchers ändert den "
        "Spielcode. Klicke auf BUILD GAME. Dein entpacktes Spiel und deine Spielstände "
        "bleiben erhalten; nur der Code wird neu übersetzt und kompiliert.",
    "Ready: {title_id} v{version}, program SHA-1 {sha}... verified, built {when}.":
        "Bereit: {title_id} v{version}, Programm-SHA-1 {sha}... geprüft, gebaut {when}.",
    "Check & decrypt": "Prüfen & entschlüsseln",
    "Key data": "Schlüsseldaten",
    "Recompiler": "Recompiler",
    "Unpack": "Entpacken",
    "Compile": "Kompilieren",
    "Game files": "Spieldateien",
    "Sound core": "Soundkern",
    "Shaders": "Shader",
    "Translate code": "Code übersetzen",
    "The translation step has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
    "working. If nothing changes, close other programs, press Cancel and then BUILD GAME again; build.log "
    "has the details.":
        "Der Schritt „Code übersetzen“ hat seit {minutes} Minuten nichts ausgegeben. Auf einem langsamen oder "
        "ausgelasteten PC kann er noch arbeiten. Wenn sich nichts tut, schließe andere Programme, klicke auf "
        "Abbrechen und dann wieder auf BUILD GAME; build.log hat die Details.",
    "The graphics card stopped working for the game (the driver crashed, was reset or "
    "updated). Start the game again. If it happens again, update the graphics driver.":
        "Die Grafikkarte hat für das Spiel nicht mehr funktioniert (der Treiber ist "
        "abgestürzt, wurde zurückgesetzt oder aktualisiert). Starte das Spiel noch einmal. "
        "Passiert es wieder, aktualisiere den Grafiktreiber.",
    "This PC's graphics card or driver cannot run Direct3D 12. Install the newest "
    "graphics driver from AMD, Intel or NVIDIA.":
        "Die Grafikkarte oder der Treiber dieses PCs kann Direct3D 12 nicht. Installiere den "
        "neuesten Grafiktreiber von AMD, Intel oder NVIDIA.",
    "This processor is too old for the game: it lacks the SSE4.1 instructions "
    "(processors from about 2008 on have them).":
        "Dieser Prozessor ist zu alt für das Spiel: Ihm fehlen die SSE4.1-Befehle "
        "(Prozessoren ab etwa 2008 haben sie).",
    "The game was built on a PC with a newer processor (AVX2). Press BUILD GAME to build "
    "it again for this PC; your saves are kept.":
        "Das Spiel wurde auf einem PC mit einem neueren Prozessor (AVX2) gebaut. Klicke auf "
        "BUILD GAME, um es für diesen PC neu zu bauen. Deine Spielstände bleiben erhalten.",
    "t5dr_game.dll could not be loaded (missing or blocked). Press BUILD GAME again, and "
    "look in the antivirus quarantine.":
        "t5dr_game.dll konnte nicht geladen werden (fehlt oder ist blockiert). Klicke noch "
        "einmal auf BUILD GAME und sieh in der Quarantäne deines Virenscanners nach.",
    "The game could not get back to character select after the last match and closed "
    "itself. It starts again for your next match.":
        "Das Spiel kam nach dem letzten Match nicht zurück zur Charakterwahl und hat sich "
        "selbst beendet. Es startet für dein nächstes Match wieder.",
    "The game stopped after a crash (exit code {code}). The game log has the details.":
        "Das Spiel wurde nach einem Absturz beendet (Exit-Code {code}). Das Spiel-Log hat "
        "die Details.",
    "The game stopped (exit code {code}). The game log has the details.":
        "Das Spiel wurde beendet (Exit-Code {code}). Das Spiel-Log hat die Details.",
    "t5dr.exe is not built yet": "t5dr.exe ist noch nicht gebaut",
    "Lowest (0.5x)": "Am niedrigsten (0,5x)",
    "Lower (0.75x)": "Niedriger (0,75x)",
    "Native (720p)": "Nativ (720p)",
    "1080p (1.5x)": "1080p (1,5x)",
    "1440p (2x)": "1440p (2x)",
    "4K (3x)": "4K (3x)",
    "The 3D scene at half size (a quarter of its pixels); HUD and text stay sharp. "
    "For integrated graphics and old laptops.":
        "Die 3D-Szene in halber Größe (ein Viertel ihrer Pixel); HUD und Text bleiben scharf. "
        "Für integrierte Grafik und alte Laptops.",
    "The 3D scene at 3/4 size (about half of its pixels); HUD and text stay sharp. "
    "For weak graphics cards.":
        "Die 3D-Szene in 3/4 Größe (etwa die Hälfte ihrer Pixel); HUD und Text bleiben scharf. "
        "Für schwache Grafikkarten.",
    "The PS3's 1280 x 720. Light on any graphics card; the picture is scaled to your window.":
        "Die 1280 x 720 der PS3. Leicht für jede Grafikkarte; das Bild wird auf dein Fenster skaliert.",
    "1920 x 1080: 2.25x the pixels of Native. Sharp on Full HD screens. "
    "If fights drop below 60 fps, go one step down.":
        "1920 x 1080: 2,25-mal die Pixel von Nativ. Scharf auf Full-HD-Bildschirmen. "
        "Fallen Kämpfe unter 60 fps, geh eine Stufe zurück.",
    "2560 x 1440: 4x the pixels of Native. For strong graphics cards. "
    "If fights drop below 60 fps, go one step down.":
        "2560 x 1440: 4-mal die Pixel von Nativ. Für starke Grafikkarten. "
        "Fallen Kämpfe unter 60 fps, geh eine Stufe zurück.",
    "3840 x 2160: 9x the pixels of Native. For very strong graphics cards "
    "(an RTX 3090 needs 1-2 ms of a 16.7 ms frame). If fights drop below 60 fps, go one step down.":
        "3840 x 2160: 9-mal die Pixel von Nativ. Für sehr starke Grafikkarten "
        "(eine RTX 3090 braucht 1-2 ms von 16,7 ms pro Bild). Fallen Kämpfe unter 60 fps, "
        "geh eine Stufe zurück.",
    "Auto (by ping)": "Auto (nach Ping)",
    "Window, 1280 x 720 (native; larger with Windows display scaling)":
        "Fenster, 1280 x 720 (nativ; größer mit der Windows-Skalierung)",
    "Window, 1920 x 1080": "Fenster, 1920 x 1080",
    "Window, 2560 x 1440": "Fenster, 2560 x 1440",
    "Maximized window": "Maximiertes Fenster",
    "Borderless fullscreen (Alt+Enter or F11 switches in the game)":
        "Randloses Vollbild (Alt+Enter oder F11 schaltet im Spiel um)",
    # Display: own window size, Picture format (ps3recomp patch 0107)
    'pixels': 'Pixel',
    'Window, my own size:':
        'Fenster, eigene Größe:',
    'Width {wmin}-{wmax} and height {hmin}-{hmax}, whole numbers. Until then the game uses {w} x {h}.':
        'Breite {wmin}-{wmax} und Höhe {hmin}-{hmax}, ganze Zahlen. Bis dahin nutzt das Spiel {w} x {h}.',
    'Picture format':
        'Bildformat',
    'Whole picture (16:9, black bars on other screens; default)':
        'Ganzes Bild (16:9, schwarze Balken auf anderen Bildschirmen; Standard)',
    'Fill the screen (no bars; cuts the left and right edges)':
        'Bildschirm füllen (keine Balken; schneidet links und rechts ab)',
    'Stretch to the screen (no bars; fighters look wider)':
        'Auf den Bildschirm ziehen (keine Balken; Kämpfer wirken breiter)',
    '4:3 (the middle of the picture; the sides are cut off)':
        '4:3 (die Mitte des Bildes; die Seiten sind abgeschnitten)',
    'Arcade 4:3 (like the arcade machine: a 4:3 picture, life bars at its edges)':
        'Arcade 4:3 (wie am Spielautomaten: 4:3-Bild, Lebensbalken an den Rändern)',
    'Arcade 4:3 shows the game like the arcade machine did: a 4:3 picture with larger life bars at its edges, offline and online.':
        'Arcade 4:3 zeigt das Spiel wie am Spielautomaten: ein 4:3-Bild mit größeren Lebensbalken an den Rändern, offline und online.',
    'Sides of the screen':
        'Seiten des Bildschirms',
    'Blurred picture':
        'Unscharfes Bild',
    'Black':
        'Schwarz',
    'What is shown beside a 4:3 picture on a wider screen.':
        'Was ein breiterer Bildschirm neben einem 4:3-Bild zeigt.',
    'For screens that are not 16:9, such as 16:10 and 3:2 laptops. The game draws 16:9, so Fill cuts a little off the sides and Stretch widens everything. Only your picture changes: online, both players can choose differently.':
        'Für Bildschirme, die nicht 16:9 sind, etwa 16:10- und 3:2-Laptops. Das Spiel zeichnet 16:9, darum schneidet Füllen an den Seiten etwas ab und Ziehen macht alles breiter. Nur dein Bild ändert sich: Online können beide Spieler verschieden wählen.',
    # ---- launcher/online.py
    "Online play": "Online spielen",
    "The lobby files (lobby/t5lobby) are missing from this copy of the launcher, so "
    "online play is not available.\n\n({reason})":
        "Die Lobby-Dateien (lobby/t5lobby) fehlen in dieser Kopie des Launchers, darum ist "
        "Online-Spiel nicht möglich.\n\n({reason})",
    # ---- launcher/problem_report_ui.py
    # Report a problem: Send to the developer (problem_report_ui.py, report_send.py); one Discord server
    'New launcher':
        'Neuer Launcher',
    'Optional launcher with Tekken 5 DR and Tekken 4 in one window; this launcher keeps working.':
        'Optionaler Launcher mit Tekken 5 DR und Tekken 4 in einem Fenster; dieser Launcher funktioniert weiter.',
    'Contact (optional, e.g. your Discord name):':
        'Kontakt (optional, z. B. dein Discord-Name):',
    'Enough reports from this PC for today. Save the zip and send it yourself.':
        'Für heute sind genug Berichte von diesem PC gekommen. Speichere die Zip-Datei und schick sie selbst.',
    'Making the report and sending it...':
        'Bericht wird erstellt und gesendet ...',
    'OpenRecomp-FGC Discord':
        'OpenRecomp-FGC Discord',
    'Press Send: your logs and settings go straight to the developer. Or save the zip and send it yourself.':
        'Klicke auf Senden: Deine Protokolle und Einstellungen gehen direkt an den Entwickler. Oder speichere die Zip-Datei und schick sie selbst.',
    'Questions? Ask the players in the OpenRecomp-FGC Discord: {url}':
        'Fragen? Frag die Spieler im OpenRecomp-FGC Discord: {url}',
    'Save on the Desktop instead':
        'Stattdessen auf dem Desktop speichern',
    'Send to the developer':
        'An den Entwickler senden',
    'Sending... {done} of {total}':
        'Wird gesendet ... {done} von {total}',
    'Sends your logs to the developer with your lobby name. No game files, no keys, no passwords.':
        'Sendet deine Protokolle mit deinem Lobby-Namen an den Entwickler. Keine Spieldateien, keine Schlüssel, keine Passwörter.',
    'Sent, thanks (report #{id})':
        'Gesendet, danke (Bericht #{id})',
    'The developer has your report ({size}). If you asked for an answer, it comes to the contact you gave.':
        'Der Entwickler hat deinen Bericht ({size}). Wenn du um eine Antwort gebeten hast, kommt sie an den Kontakt, den du angegeben hast.',
    'The report could not be sent: {error}':
        'Der Bericht konnte nicht gesendet werden: {error}',
    'The report is too big to send. Save the zip and send it yourself.':
        'Der Bericht ist zu groß zum Senden. Speichere die Zip-Datei und schick sie selbst.',
    'The server cannot take reports yet. Save the zip and send it yourself.':
        'Der Server kann noch keine Berichte annehmen. Speichere die Zip-Datei und schick sie selbst.',
    'The server cannot take reports yet. Save the zip and send it yourself: to the person who gave you the game, or attach it to an issue.':
        'Der Server kann noch keine Berichte annehmen. Speichere die Zip-Datei und schick sie selbst: an die Person, von der du das Spiel hast, oder hänge sie an ein Issue an.',
    'The server could not be reached. Check the internet connection, or save the zip.':
        'Der Server war nicht erreichbar. Prüfe die Internetverbindung oder speichere die Zip-Datei.',
    "Before the zip is made, your Windows user name in file paths becomes <user>, internet IP addresses become <ip> (addresses of your own network stay), lobby player names (yours and your opponents') become <player>, and passwords, tokens and match keys are left out. Your game files, keys, .pkg and .rap are never included.":
        'Bevor die Zip-Datei entsteht, wird dein Windows-Benutzername in Dateipfaden zu <user>, Internet-IP-Adressen werden zu <ip> (Adressen deines eigenen Netzwerks bleiben), Spielernamen aus der Lobby (deiner und die deiner Gegner) werden zu <player>, und Passwörter, Tokens und Match-Schlüssel werden weggelassen. Deine Spieldateien, Schlüssel, .pkg und .rap sind nie dabei.',
    "{count} bytes": "{count} Bytes",
    "Report a problem": "Problem melden",
    "This makes one zip file on your Desktop with the logs and settings that help to "
    "find the problem. Send the zip to the person who gave you the game, or attach it to "
    "an issue.":
        "Das erstellt eine Zip-Datei auf deinem Desktop mit den Logs und Einstellungen, die "
        "helfen, das Problem zu finden. Schicke die Zip-Datei an die Person, von der du das "
        "Spiel hast, oder hänge sie an ein Issue.",
    "What happened? (optional)": "Was ist passiert? (freiwillig)",
    "Include the date and time, online or offline, fighter and stage, what you expected, and what happened instead.":
        "Nenne Datum und Uhrzeit, ob du online oder offline gespielt hast, Kämpfer und Stage, was du erwartet hast und was stattdessen passiert ist.",
    "What goes into the zip": "Was in die Zip-Datei kommt",
    "Nothing found yet: no game log, no build log.": "Noch nichts gefunden: kein Spiel-Log, kein Build-Log.",
    "Could not look at the files: {error}": "Die Dateien lassen sich nicht ansehen: {error}",
    "Save report on the Desktop": "Bericht auf dem Desktop speichern",
    "Cancel": "Abbrechen",
    "About {size} before it is packed (a zip is smaller).":
        "Etwa {size}, bevor gepackt wird (eine Zip-Datei ist kleiner).",
    "About {size}; the limit is {limit}, so the biggest logs are shortened in the "
    "middle.":
        "Etwa {size}; das Limit ist {limit}, darum werden die größten Logs in der Mitte "
        "gekürzt.",
    "Making the report...": "Erstelle den Bericht...",
    "The report could not be made: {error}": "Der Bericht konnte nicht erstellt werden: {error}",
    "Report saved": "Bericht gespeichert",
    "{size}. Its folder is open.": "{size}. Der Ordner ist geöffnet.",
    "Send this zip to the person who gave you the game, or attach it to an issue at "
    "{url}.":
        "Schicke diese Zip-Datei an die Person, von der du das Spiel hast, oder hänge sie an "
        "ein Issue auf {url}.",
    "Send this zip to the person who gave you the game.":
        "Schicke diese Zip-Datei an die Person, von der du das Spiel hast.",
    "(shortened in the middle)": "(in der Mitte gekürzt)",
    "{name}   left out: {reason}": "{name}   weggelassen: {reason}",
    "Removed from the text files: {user} user or PC names, {ip} IP addresses, {secret} "
    "passwords, tokens or keys, {email} e-mail addresses.":
        "Aus den Textdateien entfernt: {user} Benutzer- oder PC-Namen, {ip} IP-Adressen, "
        "{secret} Passwörter, Tokens oder Schlüssel, {email} E-Mail-Adressen.",
    "Open folder": "Ordner öffnen",
    # ---- launcher/t5dr_launcher.pyw
    "Discord": "Discord",
    "Show what I play in my Discord status (Rich Presence)":
        "In meinem Discord-Status zeigen, was ich spiele (Rich Presence)",
    "\"In lobby\", \"Searching ranked\" or your match (fighters, ranked set score) with a timer, through the "
    "Discord app on this PC. Without Discord running nothing happens.":
        "„In der Lobby“, „Sucht ein Ranked-Match“ oder dein Match (Kämpfer, Stand im Ranked-Set) mit Zeit, über die "
        "Discord-App auf diesem PC. Läuft Discord nicht, passiert nichts.",
    "Power saving (laptops, handhelds)": "Stromsparen (Laptops, Handhelds)",
    "No busy waiting and fewer worker threads: the processor stays cooler and keeps its speed, so the game "
    "holds 60 fps longer. The game itself is the same, online too.":
        "Kein aktives Warten und weniger Arbeits-Threads: Der Prozessor bleibt kühler und behält seinen Takt, "
        "so hält das Spiel die 60 fps länger. Das Spiel selbst bleibt gleich, auch online.",
    "On for this PC.": "An für diesen PC.",
    "Off.": "Aus.",
    "Auto: on for this PC -- {reason}.": "Auto: an für diesen PC -- {reason}.",
    "Auto: off for this PC (no battery, no mobile processor); the game turns it on by itself if it runs on "
    "integrated graphics.":
        "Auto: aus für diesen PC (kein Akku, kein Laptop-Prozessor); läuft das Spiel auf integrierter Grafik, "
        "schaltet es das Stromsparen selbst ein.",
    "Power saving is on.": "Stromsparen ist an.",
    "A": "A",
    "Left punch (1)": "Linker Schlag (1)",
    "Square": "Quadrat",
    "X": "X",
    "Right punch (2)": "Rechter Schlag (2)",
    "S": "S",
    "Triangle": "Dreieck",
    "Y": "Y",
    "Cross": "Kreuz",
    "Left kick (3)": "Linker Tritt (3)",
    "Z": "Z",
    "B": "B",
    "Circle": "Kreis",
    "Right kick (4)": "Rechter Tritt (4)",
    "Arrow keys": "Pfeiltasten",
    "D-pad, left stick": "Steuerkreuz, linker Stick",
    "Move / menus": "Bewegen, Menüs",
    "L1 / R1": "L1 / R1",
    "LB / RB": "LB / RB",
    "Q / W": "Q / W",
    "1 / 2": "1 / 2",
    "L2 / R2": "L2 / R2",
    "LT / RT": "LT / RT",
    "Enter": "Enter",
    "START": "START",
    "Start": "Start",
    "Back": "Back",
    "SELECT": "SELECT",
    "Tab": "Tab",
    "Esc": "Esc",
    "Quit the game": "Spiel beenden",
    "A / B": "A / B",
    "Cross / Circle": "Kreuz / Kreis",
    "Mouse": "Maus",
    "Online tab: accept / decline": "Online-Reiter: annehmen / ablehnen",
    "native Windows build  ·  launcher {version}": "Windows-Version  ·  Launcher {version}",
    "Build": "Bauen",
    "Play offline": "Offline spielen",
    "Settings": "Einstellungen",
    "Play online": "Online spielen",
    "Output: {folder}": "Ausgabe: {folder}",
    "Your game": "Dein Spiel",
    "Package (.pkg)": "Paket (.pkg)",
    "License (.rap)": "Lizenz (.rap)",
    "Browse…": "Durchsuchen…",
    "Supported: Tekken 5: Dark Resurrection Online, PS3 PSN (US), NPUB30009 version 01.00 (online and offline); Tekken 5: Dark Resurrection Online, PS3 PSN (Europe), NPEA00019 version 02.00 or 02.01 (offline, and online against US and European Online players); TEKKEN 5 DARK RESURRECTION, PS3 PSN (Europe), NPEA00019 version 01.00 (offline only) -- the package file and the license (.rap) from your own account. Nothing leaves this PC.":
        "Unterstützt wird: Tekken 5: Dark Resurrection Online, PS3 PSN (US), NPUB30009 Version 01.00 (online und offline); Tekken 5: Dark Resurrection Online, PS3 PSN (Europa), NPEA00019 Version 02.00 oder 02.01 (offline, und online gegen US- und europäische Online-Spieler); TEKKEN 5 DARK RESURRECTION, PS3 PSN (Europa), NPEA00019 Version 01.00 (nur offline) -- die Paketdatei und die Lizenz (.rap) aus deinem eigenen Konto. Nichts verlässt diesen PC.",
    "Build tools on this PC": "Build-Tools auf diesem PC",
    "Needed": "Nötig",
    "Found": "Gefunden",
    "Checking…": "Prüfe…",
    "Details": "Details",
    "Check again": "Noch einmal prüfen",
    "Install missing…": "Fehlendes installieren…",
    "Press BUILD GAME. It takes a few minutes; the game data stays in this folder.":
        "Klicke auf BUILD GAME. Das dauert ein paar Minuten. Die Spieldaten bleiben in "
        "diesem Ordner.",
    "BUILD GAME": "BUILD GAME",
    "Redo every step": "Alle Schritte neu machen",
    "Preparing shaders... (Skip)": "Shader werden vorbereitet... (Überspringen)",
    "Your opponent left the match -- back to the lobby": "Dein Gegner hat das Match verlassen -- zurück zur Lobby",
    "Match over -- back to the lobby": "Match beendet -- zurück zur Lobby",
    "Skip warm-up": "Aufwärmen überspringen",
    "Skipping…": "Überspringe…",
    "Keep the PC responsive (slower)": "PC bedienbar halten (langsamer)",
    "Open build.log": "build.log öffnen",
    "Report a problem...": "Problem melden...",
    "Check my problem": "Mein Problem prüfen",
    "Check my problem...": "Mein Problem prüfen...",
    "Looking…": "Suche…",
    "No known problem found.": "Kein bekanntes Problem gefunden.",
    "If something still goes wrong, \"Report a problem...\" makes one zip with your logs to send to whoever helps you.":
        "Wenn trotzdem etwas schiefgeht, macht „Problem melden...“ eine ZIP-Datei mit deinen Logs, die du an deine Hilfe schicken kannst.",
    "Problem": "Problem",
    "Note": "Hinweis",
    "Help": "Hilfe",
    "The launcher looks in this PC's logs and settings for the problems other players had, and says how to fix them. Nothing is changed and nothing is sent.":
        "Der Launcher sucht in den Logs und Einstellungen dieses PCs nach den Problemen, die andere Spieler hatten, und sagt, wie man sie behebt. Nichts wird geändert und nichts wird gesendet.",
    "Your game package is version {version}": "Dein Spielpaket ist Version {version}",
    'The port works only with version {supported} of the game: TEKKEN 5 DARK RESURRECTION ONLINE, US PSN (NPUB30009), a .pkg of {size} bytes, with its license {rap}; TEKKEN 5 DARK RESURRECTION ONLINE, European PSN (NPEA00019 version 02.00 or 02.01), which also plays online against the US version; or TEKKEN 5 DARK RESURRECTION, European PSN (NPEA00019 version 01.00), a .pkg of {eu_size} bytes, with its license {eu_rap} (offline only). The Japanese release has different game code and cannot be built. Version {version} cannot be used, whatever the license. Choose a {supported} package on the Build tab and press BUILD GAME.':
        'Der Port funktioniert nur mit Version {supported} des Spiels: TEKKEN 5 DARK RESURRECTION ONLINE, US-PSN (NPUB30009), ein .pkg mit {size} Bytes, mit der Lizenz {rap}; TEKKEN 5 DARK RESURRECTION ONLINE, europäisches PSN (NPEA00019 Version 02.00 oder 02.01), das auch online gegen die US-Version spielt; oder TEKKEN 5 DARK RESURRECTION, europäisches PSN (NPEA00019 Version 01.00), ein .pkg mit {eu_size} Bytes, mit der Lizenz {eu_rap} (nur offline). Die japanische Version hat anderen Spielcode und lässt sich nicht bauen. Version {version} kann nicht verwendet werden, egal welche Lizenz. Wähle auf dem Tab Build ein {supported}-Paket und klicke auf BUILD GAME.',
    "build.log: the package says version {version}.": "build.log: Das Paket nennt Version {version}.",
    "Unpacking the game ran out of memory": "Beim Entpacken des Spiels war der Speicher voll",
    "Close other programs (browser, games, launchers) and press BUILD GAME again; since 1.1.5 the launcher unpacks the game in small pieces. If it fails again, check that Windows has a page file (System > About > Advanced system settings > Performance > Virtual memory: automatic).":
        "Schließe andere Programme (Browser, Spiele, Launcher) und drücke noch einmal BUILD GAME; seit 1.1.5 entpackt der Launcher das Spiel in kleinen Stücken. Klappt es wieder nicht, prüfe, ob Windows eine Auslagerungsdatei hat (System > Info > Erweiterte Systemeinstellungen > Leistung > Virtueller Arbeitsspeicher: automatisch).",
    "build.log: the computer ran out of memory while the game data was unpacked.":
        "build.log: Beim Entpacken der Spieldaten ging dem Computer der Speicher aus.",
    "The game package looks damaged or incomplete": "Das Spielpaket scheint beschädigt oder unvollständig",
    "Download the package again (it must be {size} bytes), choose it on the Build tab, tick \"Redo every step\" and press BUILD GAME.":
        "Lade das Paket noch einmal herunter (es muss {size} Bytes haben), wähle es im Tab „Bauen“, setze den Haken bei „Alle Schritte neu machen“ und drücke BUILD GAME.",
    "build.log: the package could not be read to the end or not decrypted.":
        "build.log: Das Paket ließ sich nicht bis zum Ende lesen oder nicht entschlüsseln.",
    "The game says its data is damaged": "Das Spiel meldet beschädigte Daten",
    "On the Build tab tick \"Redo every step\" and press BUILD GAME: it unpacks the game again. If the message comes back, download the package again (it must be {size} bytes).":
        "Setze im Tab „Bauen“ den Haken bei „Alle Schritte neu machen“ und drücke BUILD GAME: Das Spiel wird neu entpackt. Kommt die Meldung wieder, lade das Paket noch einmal herunter (es muss {size} Bytes haben).",
    "Game log: the game showed the message \"{message}\".": "Spiel-Log: Das Spiel zeigte die Meldung „{message}“.",
    "Your graphics card is an older model": "Deine Grafikkarte ist ein älteres Modell",
    "{gpu} is a Direct3D 12 card of the oldest kind (resource binding tier 1: GeForce cards with a Fermi chip, among them some GT 730 models, and older Intel graphics). The game's graphics take several times longer on it than on later cards, whatever the processor: fights can stay below 30 frames per second, and a lower Internal resolution helps only a little. Later cards (a GT 730 with a Kepler chip, GTX 750, Radeon HD 7000 and newer) run the game at full speed.":
        "{gpu} ist eine Direct3D-12-Karte der ältesten Art (Resource Binding Tier 1: GeForce-Karten mit Fermi-Chip, darunter manche GT 730, und ältere Intel-Grafik). Die Grafik des Spiels braucht darauf ein Mehrfaches der Zeit späterer Karten, egal welcher Prozessor: Kämpfe können unter 30 Bildern pro Sekunde bleiben, und eine kleinere interne Auflösung hilft nur wenig. Spätere Karten (eine GT 730 mit Kepler-Chip, GTX 750, Radeon HD 7000 und neuer) schaffen das Spiel mit voller Geschwindigkeit.",
    "Game log: {gpu}, resource binding tier {tier}.": "Spiel-Log: {gpu}, Resource Binding Tier {tier}.",
    "Your processor has {cores} cores": "Dein Prozessor hat {cores} Kerne",
    "The game is made for 4 cores; on {cores} it can stay below 60 frames per second in fights (an i3-3240 reached about 20). Close other programs while you play, keep Windows' power plan on Balanced or High performance, and see \"Low frame rate\" in the help.":
        "Das Spiel ist für 4 Kerne gemacht; mit {cores} kann es in Kämpfen unter 60 Bildern pro Sekunde bleiben (ein i3-3240 kam auf etwa 20). Schließe beim Spielen andere Programme, lass den Energiesparplan von Windows auf „Ausbalanciert“ oder „Höchstleistung“ und sieh unter „Low frame rate“ in der Hilfe nach.",
    "This PC: {cores} cores, {logical} logical processors.":
        "Dieser PC: {cores} Kerne, {logical} logische Prozessoren.",
    "The launcher runs under Wine or Proton": "Der Launcher läuft unter Wine oder Proton",
    "That works, with a few known differences: since 1.1.5 the launcher sets the safe graphics defaults for Wine by itself. A dark blue or black game window (sound playing) means the Proton build does not suit the game: try another one (Proton Experimental, proton-cachyos-slr). See \"Linux and Steam Deck\" in the help.":
        "Das funktioniert, mit ein paar bekannten Unterschieden: Seit 1.1.5 setzt der Launcher die sicheren Grafik-Voreinstellungen für Wine selbst. Ein dunkelblaues oder schwarzes Spielfenster (mit Ton) heißt, dass die Proton-Version nicht zum Spiel passt: Probiere eine andere (Proton Experimental, proton-cachyos-slr). Siehe „Linux and Steam Deck“ in der Hilfe.",
    "This PC: {wine}.": "Dieser PC: {wine}.",
    "The game's graphics did not start under Wine or Proton": "Die Grafik des Spiels ist unter Wine oder Proton nicht gestartet",
    "Try another Proton build first (in Steam: the game's Properties > Compatibility: Proton Experimental, GE-Proton or proton-cachyos). If that does not help, install Microsoft's shader compiler into the game's prefix: protontricks <the game's Steam id> d3dcompiler_47 (plain Wine: winetricks d3dcompiler_47). Plain Wine also needs vkd3d-proton for Direct3D 12. See \"Linux and Steam Deck\" in the help.":
        "Probiere zuerst eine andere Proton-Version (in Steam: Eigenschaften des Spiels > Kompatibilität: Proton Experimental, GE-Proton oder proton-cachyos). Hilft das nicht, installiere Microsofts Shader-Compiler in das Prefix des Spiels: protontricks <Steam-ID des Spiels> d3dcompiler_47 (reines Wine: winetricks d3dcompiler_47). Reines Wine braucht für Direct3D 12 außerdem vkd3d-proton. Siehe „Linux and Steam Deck“ in der Hilfe.",
    "Game log: {line}": "Spiel-Log: {line}",
    "Windows Firewall blocks the game": "Die Windows-Firewall blockiert das Spiel",
    "Online matches then often go through a relay (more lag) or do not connect. Open Windows Security > Firewall & network protection > Allow an app through firewall, and allow t5dr.exe (in {folder}) for private and public networks; or remove the block rule for it there.":
        "Online-Matches laufen dann oft über ein Relay (mehr Verzögerung) oder kommen nicht zustande. Öffne Windows-Sicherheit > Firewall- & Netzwerkschutz > Zugriff von App durch Firewall zulassen und erlaube t5dr.exe (in {folder}) für private und öffentliche Netzwerke, oder entferne dort die Blockier-Regel dafür.",
    "Windows Firewall: a block rule or \"Block all incoming connections\" for t5dr.exe.":
        "Windows-Firewall: eine Blockier-Regel oder „Alle eingehenden Verbindungen blockieren“ für t5dr.exe.",
    "Checking the build…": "Prüfe den Build…",
    "Your name (shown in the game)": "Dein Name (im Spiel sichtbar)",
    "PLAY OFFLINE": "OFFLINE SPIELEN",
    "Arcade, Versus, Practice and the other modes on this PC. To play against people over the "
    "internet, use the":
        "Arcade, Versus, Training und die anderen Modi auf diesem PC. Um über das Internet "
        "gegen andere zu spielen, nutze den",
    "Online tab": "Online-Reiter",
    "Stop game": "Spiel stoppen",
    "Playtime: {hours} h {minutes} min": "Spielzeit: {hours} h {minutes} min",
    "Open newest game log": "Neuestes Spiel-Log öffnen",
    "Open saves folder": "Speicherordner öffnen",
    "The game opens in its own window (DirectX 12). Keyboard and Xbox-style controllers "
    "both work; see Settings for the keys. Esc closes the game. START skips the intro "
    "movie.":
        "Das Spiel öffnet ein eigenes Fenster (DirectX 12). Tastatur und Xbox-Controller "
        "funktionieren beide; die Tasten stehen unter Einstellungen. Esc beendet das Spiel. "
        "START überspringt das Intro-Video.",
    "Display": "Anzeige",
    "The picture is scaled to the window; how sharp it is depends on Internal resolution. "
    "You can also drag the window's edges. Alt+Enter or F11 switches borderless fullscreen "
    "in the game.":
        "Das Bild wird auf das Fenster skaliert; wie scharf es ist, hängt von der internen "
        "Auflösung ab. Du kannst auch an den Rändern des Fensters ziehen. Alt+Enter oder F11 "
        "schaltet im Spiel auf randloses Vollbild um.",
    "Unlocks": "Freischaltungen",
    "Unlock all stages (the Tekken 5 stages, without clearing Arcade)":
        "Alle Stages freischalten (die Tekken-5-Stages, ohne den Arcade-Modus durchzuspielen)",
    "Unlock Jinpachi and Random select (without clearing Arcade)":
        "Jinpachi und die Random-Auswahl freischalten (ohne den Arcade-Modus durchzuspielen)",
    "Unlock all customization items (free in the item shop)":
        "Alle Customize-Items freischalten (gratis im Item-Shop)",
    "Offline only (Arcade, VS, Practice and the rest). Your save is not changed; items you take for free "
    "stay yours (the save is backed up first, in save-backups). Online, both players always get the "
    "same stages; Jinpachi and Random are there in casual matches and rooms, not in ranked.":
        "Nur offline (Arcade, VS, Practice und der Rest). Dein Spielstand wird nicht verändert; Items, die "
        "du dir gratis nimmst, bleiben dir (der Spielstand wird vorher gesichert, in save-backups). Online "
        "bekommen beide Spieler immer dieselben Stages; Jinpachi und Random gibt es in Casual-Matches und "
        "Räumen, nicht in Ranked.",
    "Sound and start": "Ton und Start",
    "Mute sound": "Ton aus",
    "Sound and taskbar flash for lobby notifications": "Ton und Taskleistenblinken für Lobby-Benachrichtigungen",
    "Sound when a match is found:": "Ton, wenn ein Match gefunden wurde:",
    'Announcer ("Get ready for the next battle")': 'Ansage aus dem Spiel ("Get ready for the next battle")',
    "Beep": "Piepton",
    "Your own WAV file": "Eigene WAV-Datei",
    "Choose WAV file…": "WAV-Datei wählen…",
    "Play": "Abspielen",
    "That file is not a WAV sound the launcher can play (plain PCM WAV only).": "Die Datei ist kein WAV-Ton, den der Launcher abspielen kann (nur normales PCM-WAV).",
    "That sound is longer than 5 seconds.": "Der Ton ist länger als 5 Sekunden.",
    "That file is larger than 2 MB.": "Die Datei ist größer als 2 MB.",
    "That file could not be read or copied.": "Die Datei ließ sich nicht lesen oder kopieren.",
    "Your WAV file is gone.": "Deine WAV-Datei ist nicht mehr da.",
    "{problem} The beep is used instead.": "{problem} Stattdessen kommt der Piepton.",
    "Your sound: {name}": "Dein Ton: {name}",
    "The announcer needs your built game (BUILD GAME): until then the beep plays.": "Die Ansage braucht dein gebautes Spiel (BUILD GAME): bis dahin kommt der Piepton.",
    "Choose a WAV sound": "WAV-Ton wählen",
    "WAV sound": "WAV-Ton",
    "Start minimized, without taking focus (for testing)": "Minimiert starten, ohne den Fokus zu nehmen (zum Testen)",
    "Advanced: extra settings, one NAME=VALUE per line":
        "Erweitert: zusätzliche Einstellungen, eine pro Zeile als NAME=WERT",
    "Internal resolution": "Interne Auflösung",
    "VSync": "VSync",
    "On (smooth, default)": "An (flüssig, Standard)",
    "Off (lowest latency, may tear)": "Aus (geringste Verzögerung, Bild kann reißen)",
    "The game always runs at 60 fps, like on the PS3.": "Das Spiel läuft immer mit 60 fps, wie auf der PS3.",
    "Stage blur / glow": "Stage-Unschärfe / Leuchten",
    "Off (default)": "Aus (Standard)",
    "Off": "Aus",
    "Some stages blur the picture (the misty swamp) or let the sun glow. Off shows them sharp, "
    "without the glow. Only your picture changes: online, both players can choose differently.":
        "Manche Stages machen das Bild unscharf (der neblige Sumpf) oder lassen die Sonne leuchten. "
        "Aus zeigt sie scharf, ohne das Leuchten. Nur dein Bild ändert sich: Online können beide "
        "Spieler verschieden wählen.",
    "Training overlay": "Trainings-Anzeige",
    "Also in the other offline modes (Arcade, Versus, ...)": "Auch in den anderen Offline-Modi (Arcade, Versus, ...)",
    "Input display in offline Versus": "Eingabe-Anzeige im Offline-Versus",
    "Offline Versus: both players' inputs, with your own button names from controls.ini ([names]). "
    "Never online. F2 in the game switches it.":
        "Offline-Versus: die Eingaben beider Spieler, mit deinen eigenen Tastennamen aus controls.ini "
        "([names]). Nie online. F2 im Spiel schaltet sie um.",
    "Position:": "Position:",
    "Top": "Oben",
    "Bottom": "Unten",
    "Practice tools": "Trainingswerkzeuge",
    "SELECT combos in Practice (offline only)": "SELECT-Kombinationen im Practice-Modus (nur offline)",
    "Dummy:": "Dummy:",
    "As set in the game's Practice menu": "Wie im Practice-Menü des Spiels eingestellt",
    "Blocks after the first hit": "Blockt nach dem ersten Treffer",
    "Crouches": "Duckt sich",
    "Walks forward and back": "Geht vor und zurück",
    "Sidesteps": "Macht Seitschritte",
    "Dashes in": "Dasht nach vorn",
    "Backdashes": "Macht Backdashes",
    "Backdash cancels": "Backdash-Cancel",
    "Wavedashes": "Wavedash",
    "Does not guard": "Blockt nicht",
    "Guards standing": "Blockt stehend",
    "Guards crouching": "Blockt geduckt",
    "Guards against all attacks": "Blockt alle Angriffe",
    "Standard auto guard": "Standard-Autoblock",
    "No tech roll": "Keine Rolle beim Aufstehen",
    "Quick roll (foreground)": "Schnelle Rolle (Vordergrund)",
    "Quick roll (background)": "Schnelle Rolle (Hintergrund)",
    "Quick recovery": "Schnell aufstehen",
    "Backward roll": "Rückwärtsrolle",
    "Wake-up:": "Aufstehen:",
    "Wake-up: what the dummy does when it is knocked down. Once it stands it guards or moves as chosen above.":
        "Aufstehen: was der Dummy tut, wenn er zu Boden geht. Sobald er steht, blockt oder bewegt er sich wie "
        "oben gewählt.",
    "In Practice, START opens the practice menu: the dummy's behaviour, wake-up and counter-attack, "
    "recordings (8 slots per character, kept for next time), restart position, input delay. Hold SELECT and "
    "press: 3 restart; f+3 / b+3 the dummy against the wall in front of / behind you; df+3 / db+3 you "
    "against the wall; d+3 / u+3 the dummy's wake-up; START remembers the position. 1 records the dummy (you "
    "play it), 2 plays once, 4 in a loop; tap up / down for the slot, forward / back for the behaviour.":
        "Im Practice-Modus öffnet START das Trainingsmenü: Verhalten, Aufstehen und Konter des Dummys, Aufnahmen "
        "(8 Plätze pro Figur, bleiben gespeichert), Startposition, Eingabeverzögerung. SELECT halten und "
        "drücken: 3 Neustart; f+3 / b+3 der Dummy an der Wand vor / hinter dir; df+3 / db+3 du an der Wand; d+3 "
        "/ u+3 das Aufstehen des Dummys; START merkt sich die Position. 1 nimmt den Dummy auf (du steuerst ihn), "
        "2 spielt einmal ab, 4 in Schleife; oben / unten tippen für den Platz, vor / zurück für das Verhalten.",
    "Also online (only your own inputs, no frame data)": "Auch online (nur deine eigenen Eingaben, keine Framedaten)",
    "In Practice: your last inputs with how many frames each was held, and after each exchange the "
    "startup of the move and who can act first (+3, -12). F2 in the game switches it.":
        "Im Practice-Modus: deine letzten Eingaben, jede mit der Zahl der Frames, die sie gehalten wurde, "
        "und nach jedem Schlagabtausch der Startup des Moves und wer zuerst wieder handeln kann (+3, -12). "
        "F2 im Spiel schaltet sie um.",
    "Your screen: {width} x {height}. In fullscreen, {step} matches it.":
        "Dein Bildschirm: {width} x {height}. Im Vollbild passt {step} dazu.",
    "Online input delay": "Online-Input-Delay",
    "Frames. Auto: 1 up to about 60 ms ping, 2 above. 0/1/2 count only when your "
    "opponent picked the same, otherwise Auto. Ranked matches always use 2.":
        "Frames. Auto: 1 bis etwa 60 ms Ping, darüber 2. 0/1/2 gelten nur, wenn dein Gegner "
        "dasselbe gewählt hat, sonst Auto. Ranked-Matches nutzen immer 2.",
    "Open the game's port on my router during online matches (UPnP / NAT-PMP / PCP)":
        "Den Port des Spiels während Online-Matches am Router öffnen (UPnP / NAT-PMP / PCP)",
    "Helps the direct connection when your opponent's router is strict. The port is open only while "
    "you play and is closed again afterwards.":
        "Hilft bei der direkten Verbindung, wenn der Router deines Gegners streng ist. Der Port ist nur "
        "offen, während du spielst, und wird danach wieder geschlossen.",
    "Set up controllers…": "Controller einstellen…",
    "Pick a pad, stick or hitbox, press the buttons you want for 1 2 3 4 and the rest, "
    "or start from a layout.":
        "Wähle ein Pad, einen Stick oder eine Hitbox, drücke die Tasten, die du für 1 2 3 4 "
        "und den Rest willst, oder starte von einem Layout.",
    "(needs the lobby files, which are missing)": "(braucht die Lobby-Dateien, die fehlen)",
    "Action (Tekken default)": "Aktion (Tekken-Standard)",
    "PS3 button": "PS3-Taste",
    "Keyboard": "Tastatur",
    "Xbox controller": "Xbox-Controller",
    "Keyboard and the first XInput controller both drive player 1 (they are combined). "
    "The keyboard only counts while the game window has focus. The game's own Options menu can change "
    "the button layout for offline play; online games use the launcher's buttons only.":
        "Tastatur und der erste XInput-Controller steuern beide Spieler 1 (sie werden "
        "zusammengelegt). Die Tastatur gilt nur, solange das Spielfenster den Fokus hat. Das "
        "Options-Menü des Spiels kann die Tastenbelegung für das Spielen offline ändern; online "
        "gelten nur die Tasten aus dem Launcher.",
    "In this window, on the Online tab, a controller or arcade stick works without mouse "
    "or keyboard: Cross / A accepts a match or rematch and starts a search, Circle / B "
    "declines, leaves or stops the search. It only counts while this window is in front, "
    "and only after the button was let go for a moment. Which stick button is Cross "
    "follows your controls.ini.":
        "In diesem Fenster geht der Online-Reiter auch mit Controller oder Arcade-Stick, "
        "ohne Maus und Tastatur: Kreuz / A nimmt ein Match oder Rematch an und startet eine "
        "Suche, Kreis / B lehnt ab, verlässt oder beendet die Suche. Das gilt nur, solange "
        "dieses Fenster vorne ist, und erst, nachdem du den Knopf kurz losgelassen hast. "
        "Welcher Stick-Knopf Kreuz ist, richtet sich nach deiner controls.ini.",
    "Language": "Sprache",
    "Restart now": "Jetzt neu starten",
    "The language changes when the launcher starts again.": "Die Sprache ändert sich, wenn der Launcher neu startet.",
    "A build is running. Stop it first, or restart the launcher by hand when it is done.":
        "Das Bauen läuft noch. Brich es zuerst ab, oder starte den Launcher selbst neu, wenn "
        "es fertig ist.",
    "Close the game first.": "Schließe zuerst das Spiel.",
    "Choose your Tekken 5 DR Online package": "Wähle dein Paket für Tekken 5 DR Online",
    "All files": "Alle Dateien",
    "PS3 package": "PS3-Paket",
    "Choose your license (.rap)": "Wähle deine Lizenz (.rap)",
    "PS3 license": "PS3-Lizenz",
    "Checking build tools…": "Prüfe die Build-Tools…",
    "missing": "fehlt",
    "ok": "ok",
    "Missing: {names}": "Es fehlt: {names}",
    "Everything the build needs is installed.": "Alles, was das Bauen braucht, ist installiert.",
    "All build tools found.": "Alle Build-Tools gefunden.",
    "{count} build tool(s) missing -- click 'Install missing…'.":
        "{count} Build-Tool(s) fehlen -- klicke auf „Fehlendes installieren…“.",
    "Hide details": "Details ausblenden",
    "Microsoft Visual Studio 2022 Build Tools: the C++ compiler parts only (MSVC x64, "
    "Windows SDK, CMake, Clang). Download about 2.5 GB, about 7 GB on disk, 10-20 "
    "minutes. You accept Microsoft's license terms for the Build Tools "
    "(visualstudio.microsoft.com/license-terms).":
        "Microsoft Visual Studio 2022 Build Tools: nur die C++-Compiler-Teile (MSVC x64, "
        "Windows SDK, CMake, Clang). Download etwa 2,5 GB, etwa 7 GB auf der Festplatte, "
        "10-20 Minuten. Du akzeptierst Microsofts Lizenzbedingungen für die Build Tools "
        "(visualstudio.microsoft.com/license-terms).",
    "Git for Windows (about 70 MB download).": "Git für Windows (etwa 70 MB Download).",
    "Install build tools": "Build-Tools installieren",
    "The build needs these free tools from their makers, installed with Windows' own "
    "installer (winget):\n\n{tools}\n\nWindows will ask for administrator permission. A "
    "console window shows the progress.\n\nInstall now?":
        "Das Bauen braucht diese kostenlosen Tools von ihren Herstellern. Sie werden mit dem "
        "Installer von Windows (winget) installiert:\n\n{tools}\n\nWindows fragt nach "
        "Administratorrechten. Ein Konsolenfenster zeigt den Fortschritt.\n\nJetzt "
        "installieren?",
    "Could not start the installer:\n{error}\n\nIs winget (App Installer) available? On "
    "Windows 10 install 'App Installer' from the Microsoft Store.":
        "Der Installer konnte nicht gestartet werden:\n{error}\n\nIst winget (App-Installer) "
        "vorhanden? Unter Windows 10 installierst du den „App-Installer“ aus dem Microsoft "
        "Store.",
    "Install failed": "Installation fehlgeschlagen",
    "Installer running in its own window…": "Der Installer läuft in einem eigenen Fenster…",
    "Could not start the build: {error}": "Das Bauen konnte nicht gestartet werden: {error}",
    "Building…": "Baue…",
    "Step {n} of {total}: {title}  —  {elapsed}": "Schritt {n} von {total}: {title}  —  {elapsed}",
    "Done in {elapsed}. Open the Play tab.": "Fertig in {elapsed}. Öffne den Reiter Spielen.",
    "Build finished.": "Bauen abgeschlossen.",
    "Cancelled. BUILD GAME continues where it stopped.":
        "Abgebrochen. BUILD GAME macht dort weiter, wo es aufgehört hat.",
    "The build stopped. The message below says why; build.log has the details.":
        "Das Bauen wurde gestoppt. Die Meldung unten sagt warum; build.log hat die Details.",
    "The build failed. See the log above and build.log.":
        "Das Bauen ist fehlgeschlagen. Sieh ins Log oben und in build.log.",
    "Build stopped.": "Bauen gestoppt.",
    "Could not start the game:\n{error}": "Das Spiel konnte nicht gestartet werden:\n{error}",
    "Game started (process {pid}). Log: {log}": "Spiel gestartet (Prozess {pid}). Log: {log}",
    "starting…": "startet…",
    "Running — {elapsed} — {fps}": "Läuft — {elapsed} — {fps}",
    "Click Report a problem.": "Klicke auf „Problem melden...“.",
    "The game closed.": "Das Spiel wurde geschlossen.",
    "A build is running. Wait until it has finished, then start the game.":
        "Das Bauen läuft noch. Warte, bis es fertig ist, und starte dann das Spiel.",
    "A build is running. Stop it and quit?": "Das Bauen läuft noch. Stoppen und beenden?",
    # ---- launcher/updater.py
    "The download timed out or the connection was interrupted. The file is not damaged. "
    "Check your internet connection, VPN, or a firewall that may block the launcher, then press 'Try again'.":
        "Der Download hat zu lange gedauert oder die Verbindung wurde unterbrochen. Die Datei ist nicht beschädigt. "
        "Prüfe deine Internetverbindung, dein VPN oder eine Firewall, die den Launcher blockieren könnte, "
        "und klicke dann auf 'Noch einmal versuchen'.",
    "Connection problem, trying again...": "Verbindungsproblem, neuer Versuch...",
    "Check for updates": "Nach Updates suchen",
    "Could not open a browser. The address: {url}": "Konnte keinen Browser öffnen. Die Adresse: {url}",
    "Updated from {old} to {new}.": "Von {old} auf {new} aktualisiert.",
    "the new version": "die neue Version",
    "The update to {version} failed and could not be undone completely: {error}.\n\nThe "
    "old program files are in\n{folder}\nYour game, saves and settings (the native "
    "folder) were not touched. Download the zip from the releases page and extract it "
    "over this folder.":
        "Das Update auf {version} ist fehlgeschlagen und konnte nicht ganz rückgängig "
        "gemacht werden: {error}.\n\nDie alten Programmdateien liegen in\n{folder}\nDein "
        "Spiel, deine Spielstände und Einstellungen (der Ordner native) wurden nicht "
        "angefasst. Lade die Zip-Datei von der Releases-Seite herunter und entpacke sie über "
        "diesen Ordner.",
    "The update to {version} did not work: {error}.\n\nNothing was changed; this is "
    "still version {current}. Try again later, or download the zip from the releases "
    "page.":
        "Das Update auf {version} hat nicht geklappt: {error}.\n\nEs wurde nichts geändert; "
        "das ist weiterhin Version {current}. Versuche es später noch einmal, oder lade die "
        "Zip-Datei von der Releases-Seite herunter.",
    "Update": "Update",
    "Updates": "Updates",
    "This is a development checkout (no release.json and bundled Python), so it does not "
    "update itself. Use git, or a release zip from\n{page}":
        "Das ist ein Entwickler-Checkout (ohne release.json und ohne mitgeliefertes Python), "
        "darum aktualisiert er sich nicht selbst. Nimm Git oder eine Release-Zip von\n{page}",
    "Update to {version}…": "Auf {version} aktualisieren…",
    "Could not check for updates.\n\n{problem}": "Die Suche nach Updates hat nicht geklappt.\n\n{problem}",
    "Version {version} is available: click 'Update to {version}' at the top.":
        "Version {version} ist da: Klicke oben auf „Auf {version} aktualisieren“.",
    "You have the newest version ({version}).": "Du hast die neueste Version ({version}).",
    "Update available": "Update verfügbar",
    "T5DR Online {version} is available": "T5DR Online {version} ist da",
    "Download: {size}, published {date}.": "Download: {size}, veröffentlicht {date}.",
    "Download: {size}.": "Download: {size}.",
    "You have {version}.": "Du hast {version}.",
    "The launcher downloads it, checks it, replaces its program files and starts again. "
    "Your game, saves and settings (the native folder) stay as they are.":
        "Der Launcher lädt es herunter, prüft es, ersetzt seine Programmdateien und startet "
        "neu. Dein Spiel, deine Spielstände und Einstellungen (der Ordner native) bleiben, "
        "wie sie sind.",
    "After this update the game is built once more (about 2 minutes): the Play tab "
    "offers BUILD GAME. Only the code is rebuilt; the unpacked game and saves are kept.":
        "Nach diesem Update wird das Spiel noch einmal gebaut (etwa 2 Minuten): Der Reiter "
        "Spielen bietet BUILD GAME an. Nur der Code wird neu gebaut; das entpackte Spiel und "
        "deine Spielstände bleiben erhalten.",
    "The game itself does not need to be built again.": "Das Spiel selbst muss nicht neu gebaut werden.",
    "If this update changes the game code, the Play tab asks you to build the game once "
    "(about 2 minutes).":
        "Ändert dieses Update den Spielcode, bittet dich der Reiter Spielen, das Spiel "
        "einmal zu bauen (etwa 2 Minuten).",
    "(no release notes)": "(keine Release-Notes)",
    "Update now": "Jetzt aktualisieren",
    "Later": "Später",
    "Release page": "Release-Seite",
    "Cancelling…": "Breche ab…",
    "Downloading…": "Lade herunter…",
    "Unexpected error: {error}": "Unerwarteter Fehler: {error}",
    "Downloading… {done} of {total}": "Lade herunter… {done} von {total}",
    "Downloading… {done}": "Lade herunter… {done}",
    "Checking the download (SHA-256)…": "Prüfe den Download (SHA-256)…",
    "Unpacking… {percent}%": "Entpacke… {percent}%",
    "Preparing the restart…": "Bereite den Neustart vor…",
    "Try again": "Noch einmal versuchen",
    "Could not start the update step: {error}": "Der Update-Schritt konnte nicht gestartet werden: {error}",
    "Installing {version}: the launcher restarts in a few seconds…":
        "Installiere {version}: Der Launcher startet in ein paar Sekunden neu…",
    "Updating to {version}…": "Aktualisiere auf {version}…",
    # ---- lobby/t5lobby/client.py
    "Contacting the lobby server over UDP...": "Verbinde mit dem Lobby-Server über UDP...",
    "UDP to the lobby server is blocked (firewall?)": "UDP zum Lobby-Server ist blockiert (Firewall?)",
    "Connecting to your opponent...": "Verbinde mit deinem Gegner...",
    "Measuring the connection...": "Messe die Verbindung...",
    "Direct connection not possible; using the lobby server's relay...":
        "Direkte Verbindung nicht möglich; nutze das Relay des Lobby-Servers...",
    "Direct connection found: the match no longer goes through the lobby server.":
        "Direkte Verbindung gefunden: Das Match läuft nicht mehr über den Lobby-Server.",
    "The direct connection was lost; back on the lobby server's relay.":
        "Die direkte Verbindung ist abgerissen; es geht wieder über das Relay des Lobby-Servers.",
    "Direct connection not possible; using the relay server {name}...":
        "Direkte Verbindung nicht möglich; nutze den Relay-Server {name}...",
    "Direct connection found: the match no longer goes through the relay server {name}.":
        "Direkte Verbindung gefunden: Das Match läuft nicht mehr über den Relay-Server {name}.",
    "The direct connection was lost; back on the relay server {name}.":
        "Die direkte Verbindung ist abgerissen; es geht wieder über den Relay-Server {name}.",
    # ---- lobby/t5lobby/dialogs.py
    "No": "Nein",
    "Yes": "Ja",
    "OK": "OK",
    # ---- lobby/t5lobby/fighters.py
    "Random": "Zufall",
    "Western Gate": "Western Gate",
    "Autumn Temple": "Autumn Temple",
    "Meteor Shower": "Meteor Shower",
    "Ghetto Pit": "Ghetto Pit",
    "City Lights": "City Lights",
    "Great Plains": "Great Plains",
    "Galleon": "Galleon",
    "All Hollow's Eve": "All Hollow's Eve",
    "Winter Palace": "Winter Palace",
    "Festival": "Festival",
    "Aurora Australis": "Aurora Australis",
    "Heaven's Gate": "Heaven's Gate",
    "Space Colony": "Space Colony",
    "Pool Party": "Pool Party",
    "Playroom": "Playroom",
    "Wolves' Den": "Wolves' Den",
    "Industrial Complex": "Industrial Complex",
    "Ominous Mist": "Ominous Mist",
    "Dragon's Nest": "Dragon's Nest",
    "Burning Temple": "Burning Temple",
    "Waterfall": "Waterfall",
    "Urban Jungle": "Urban Jungle",
    "City at Sunset": "City at Sunset",
    "Moonlit Wilderness": "Moonlit Wilderness",
    "Pirate's Cove": "Pirate's Cove",
    "Secret Garden": "Secret Garden",
    "Cathedral": "Cathedral",
    "Acid Rain": "Acid Rain",
    "Polar Paradise": "Polar Paradise",
    "Hell's Gate": "Hell's Gate",
    "Final Frontier": "Final Frontier",
    "Poolside": "Poolside",
    "Final Stage": "Final Stage",
    "Stage {number}": "Stage {number}",
    "Tekken 5 stage {number}": "Tekken-5-Stage {number}",
    # ---- lobby/t5lobby/handover.py
    "direct connection": "direkte Verbindung",
    "local network": "lokales Netzwerk",
    "through the lobby server": "über den Lobby-Server",
    "through the relay server {name}": "über den Relay-Server {name}",
    "{name} -- {how}, ping {ms} ms, input delay {delay}": "{name} -- {how}, Ping {ms} ms, Input-Delay {delay}",
    # ---- lobby/t5lobby/i18n_known.py
    "login timeout": "Zeitlimit beim Anmelden",
    "idle timeout": "Zeitlimit: zu lange nichts getan",
    "banned from this server": "von diesem Server gesperrt",
    "too many connections": "zu viele Verbindungen",
    "server full": "Server voll",
    "slow down": "Nicht so schnell",
    "bad request": "Ungültige Anfrage",
    "the server is busy; try again in a few seconds": "Der Server ist gerade ausgelastet; versuch es in ein paar Sekunden noch einmal",
    "the chat is busy; try again in a moment": "Der Chat ist gerade ausgelastet; versuch es gleich noch einmal",
    "that name looks too much like the account {other}": "Der Name ist dem Konto {other} zu ähnlich",
    "that name looks too much like {name}, who is online": "Der Name ist zu ähnlich wie {name} (gerade online)",
    "flooding: disconnected": "zu viele Nachrichten: Verbindung getrennt",
    "this server speaks lobby protocol {version}; update the launcher":
        "Dieser Server nutzt das Lobby-Protokoll {version}; aktualisiere den Launcher",
    "build {build} is not accepted by this server; update the launcher and rebuild the "
    "game":
        "Dieser Server akzeptiert den Build {build} nicht; aktualisiere den Launcher und "
        "baue das Spiel neu",
    "already logged in": "schon angemeldet",
    "this server has no accounts": "Dieser Server hat keine Konten",
    "this server has no guest logins": "Dieser Server erlaubt keine Gäste",
    "too many failed logins; wait a few minutes": "zu viele fehlgeschlagene Anmeldungen; warte ein paar Minuten",
    "too many failed attempts; wait a few minutes": "zu viele fehlgeschlagene Versuche; warte ein paar Minuten",
    "too many password changes; wait a minute": "zu viele Passwortänderungen; warte eine Minute",
    "too many requests for new codes; wait a minute": "zu viele Anfragen nach neuen Codes; warte eine Minute",
    "too many new accounts from this address": "zu viele neue Konten von dieser Adresse",
    "the saved login has expired; log in with your password":
        "Die gespeicherte Anmeldung ist abgelaufen; melde dich mit deinem Passwort an",
    "session expired; log in again": "Sitzung abgelaufen; melde dich neu an",
    "names are 2-16 letters, digits, spaces or _-.[]()!?":
        "Namen haben 2-16 Zeichen: Buchstaben, Ziffern, Leerzeichen oder _-.[]()!?",
    "that name is reserved": "Dieser Name ist reserviert",
    "that name is not allowed here": "Dieser Name ist hier nicht erlaubt",
    "that name belongs to an account": "Dieser Name gehört zu einem Konto",
    "that name is taken": "Dieser Name ist schon vergeben",
    "someone with that name is online": "Jemand mit diesem Namen ist online",
    "wrong name or password": "Name oder Passwort falsch",
    "wrong password": "Passwort falsch",
    "the current password is wrong": "Das aktuelle Passwort ist falsch",
    "passwords are 6-128 characters": "Passwörter haben 6-128 Zeichen",
    "guests have no password": "Gäste haben kein Passwort",
    "guests have no account": "Gäste haben kein Konto",
    "wrong name or recovery code (each code works once)":
        "Name oder Wiederherstellungs-Code falsch (jeder Code gilt nur einmal)",
    "logged in from another place": "an einem anderen Ort angemeldet",
    "this account is banned for good": "Dieses Konto ist für immer gesperrt",
    "this account is banned for good: {reason}": "Dieses Konto ist für immer gesperrt: {reason}",
    "this account is banned until {time}": "Dieses Konto ist bis {time} gesperrt",
    "this account is banned until {time}: {reason}": "Dieses Konto ist bis {time} gesperrt: {reason}",
    "you are {status}": "Das geht gerade nicht (Status: {status})",
    "ranked needs an account": "Ranked braucht ein Konto",
    "ranked matches come from the ranked queue on this server":
        "Ranked-Matches kommen auf diesem Server aus der Ranked-Suche",
    "your character is locked until this ranked set ends":
        "Dein Charakter ist gesperrt, bis dieses Ranked-Set vorbei ist",
    "the ranked set goes on by itself": "Das Ranked-Set geht von selbst weiter",
    "you are in a ranked set ({mine}-{theirs}); leave it first (that counts as a loss)":
        "Du bist in einem Ranked-Set ({mine}-{theirs}); verlass es zuerst (das zählt als Niederlage)",
    "that player is in a ranked set": "Dieser Spieler ist gerade in einem Ranked-Set",
    "you are not in a ranked set": "Du bist in keinem Ranked-Set",
    "finish your running match with the same game build first":
        "Beende zuerst dein laufendes Match mit demselben Spiel-Build",
    "this PC ran its last match at {fps} fps; ranked needs at least {min_fps} (both "
    "games run at the slower PC's speed). Close other programs or lower the resolution "
    "scale, then play a casual match to measure again":
        "Dieser PC hat sein letztes Match mit {fps} fps gespielt; Ranked braucht mindestens "
        "{min_fps} (beide Spiele laufen mit der Geschwindigkeit des langsameren PCs). "
        "Schließe andere Programme oder senke die 3D-Auflösung und spiele dann ein "
        "Casual-Match, um neu zu messen",
    "chat: slow down": "Chat: nicht so schnell",
    "history is kept for accounts only": "Der Verlauf wird nur für Konten gespeichert",
    "no such player": "Diesen Spieler gibt es nicht",
    "no such room": "Diesen Raum gibt es nicht",
    "room is full": "Der Raum ist voll",
    "you cannot join this room": "Du kannst diesem Raum nicht beitreten",
    "not in a room": "Du bist in keinem Raum",
    "no opponent in the room": "Kein Gegner im Raum",
    "that player runs a different build of the game": "Dieser Spieler hat einen anderen Build des Spiels",
    "finish the match first": "Beende zuerst das Match",
    "finish or leave the running match first": "Beende oder verlasse zuerst das laufende Match",
    "that match is over; find a new opponent": "Dieses Match ist vorbei; suche einen neuen Gegner",
    "your opponent is no longer available": "Dein Gegner ist nicht mehr da",
    "that player is not available": "Dieser Spieler ist nicht verfügbar",
    "busy": "beschäftigt",
    "one challenge at a time": "Immer nur eine Herausforderung",
    "that player has challenges pending": "Dieser Spieler hat noch offene Herausforderungen",
    "no such challenge": "Diese Herausforderung gibt es nicht",
    "challenge no longer possible": "Die Herausforderung ist nicht mehr möglich",
    "no such match": "Dieses Match gibt es nicht",
    "match is {state}": "Das Match ist {state}",
    "you cannot block yourself": "Du kannst dich nicht selbst blockieren",
    "the block list is full ({max})": "Die Blockliste ist voll ({max})",
    "that player is not on your block list": "Dieser Spieler steht nicht auf deiner Blockliste",
    "you are not in a set": "Du bist in keinem Set",
    "no such finished match": "Dieses beendete Match gibt es nicht",
    "guests cannot have friends; create an account (free)":
        "Gäste können keine Freunde haben; erstelle ein (kostenloses) Konto",
    "there is no account with that name": "Es gibt kein Konto mit diesem Namen",
    "you cannot add yourself": "Du kannst dich nicht selbst hinzufügen",
    "you blocked that player; unblock them first":
        "Du hast diesen Spieler blockiert; hebe die Blockierung zuerst auf",
    "your friends list is full ({max})": "Deine Freundesliste ist voll ({max})",
    "your last invite to that friend ended a moment ago; try again in {seconds} s":
        "Deine letzte Einladung an diesen Freund ist gerade erst zu Ende; versuch es in {seconds} s wieder",
    "your last challenge to that player ended a moment ago; try again in {seconds} s":
        "Deine letzte Herausforderung an diesen Spieler ist gerade erst zu Ende; versuch es in {seconds} s wieder",
    "too many friend requests from this internet address today; try again tomorrow":
        "Zu viele Freundschaftsanfragen von dieser Internetadresse heute; versuche es morgen wieder",
    "you can send {count} friend requests a day; try again tomorrow":
        "Du kannst {count} Freundschaftsanfragen am Tag senden; versuche es morgen wieder",
    "{count} of your friend requests are waiting for an answer; cancel some first":
        "{count} deiner Freundschaftsanfragen warten auf eine Antwort; ziehe zuerst ein paar zurück",
    "{name} declined your last request; you can ask again in {days} day(s)":
        "{name} hat deine letzte Anfrage abgelehnt; du kannst in {days} Tag(en) wieder anfragen",
    "that player has too many friend requests waiting": "Bei diesem Spieler warten zu viele Freundschaftsanfragen",
    "that player's friends list is full": "Die Freundesliste dieses Spielers ist voll",
    "no friend request from that player": "Keine Freundschaftsanfrage von diesem Spieler",
    "no friend request to that player": "Keine Freundschaftsanfrage an diesen Spieler",
    "that player is not on your friends list": "Dieser Spieler ist nicht in deiner Freundesliste",
    "that friend is not online": "Dieser Freund ist nicht online",
    "that friend's launcher is too old for invites (it needs 1.1.2 or newer)":
        "Der Launcher dieses Freundes ist zu alt für Einladungen (er braucht 1.1.2 oder neuer)",
    "create a room first, then invite": "Erstelle zuerst einen Raum, dann lade ein",
    "that friend is busy right now": "Dieser Freund ist gerade beschäftigt",
    "one invite at a time": "Immer nur eine Einladung",
    "wait a moment before inviting again": "Warte einen Moment, bevor du wieder einlädst",
    "that player has invites pending": "Dieser Spieler hat noch offene Einladungen",
    "that invite is over": "Diese Einladung ist vorbei",
    "the invite is no longer possible": "Die Einladung ist nicht mehr möglich",
    "{name} is back in the lobby": "{name} ist zurück in der Lobby",
    "{name} lost the lobby connection; waiting {seconds} s for them to return":
        "{name} hat die Verbindung zur Lobby verloren; warte {seconds} s auf die Rückkehr",
    "your PC ran its last match at {fps} fps": "dein PC hat sein letztes Match mit {fps} fps gespielt",
    "your opponent's PC ran its last match at {fps} fps":
        "der PC deines Gegners hat sein letztes Match mit {fps} fps gespielt",
    "{name}'s PC ran its last match at {fps} fps": "der PC von {name} hat sein letztes Match mit {fps} fps gespielt",
    "{parts} -- this match runs at the slower PC's speed":
        "{parts} -- dieses Match läuft mit der Geschwindigkeit des langsameren PCs",
    "you two played {count} ranked matches in the last 24 hours; this one is unranked "
    "(limit {max})":
        "Ihr habt in den letzten 24 Stunden {count} Ranked-Matches gegeneinander gespielt; "
        "dieses zählt nicht für Ranked (Limit {max})",
    "your PC's UDP packets did not reach the lobby server; check the firewall":
        "Die UDP-Pakete deines PCs kommen nicht beim Lobby-Server an; prüfe die Firewall",
    "your opponent reported the result; please report yours":
        "Dein Gegner hat das Ergebnis gemeldet; melde bitte auch deins",
    "opponent runs a different build": "Der Gegner hat einen anderen Build",
    "not connected to the lobby": "nicht mit der Lobby verbunden",
    "the lobby server did not answer": "Der Lobby-Server hat nicht geantwortet",
    "no answer to {type}": "Keine Antwort auf {type}",
    "cannot reach {host}:{port} ({error})": "{host}:{port} ist nicht erreichbar ({error})",
    "the server's certificate does not match the pinned one":
        "Das Zertifikat des Servers passt nicht zum festgelegten",
    "this server has no encryption (TLS): a password would cross the internet readable. "
    "Play as a guest, or ask the server's host to set up TLS and give you its "
    "fingerprint.":
        "Dieser Server hat keine Verschlüsselung (TLS): Ein Passwort würde lesbar durchs "
        "Internet gehen. Spiele als Gast, oder bitte den Betreiber des Servers, TLS "
        "einzurichten und dir den Fingerabdruck zu geben.",
    "connection closed": "Verbindung geschlossen",
    "the server sent a malformed match id": "Der Server hat eine ungültige Match-ID geschickt",
    "message too long": "Nachricht zu lang",
    "closed": "geschlossen",
    "Choose your game package (.pkg) first.": "Wähle zuerst dein Spielpaket (.pkg).",
    "The package file does not exist: {file}": "Die Paketdatei gibt es nicht: {file}",
    "{file} is not a PS3 package (.pkg).": "{file} ist kein PS3-Paket (.pkg).",
    "Choose your license file (.rap) first. The .rap is the PSN license of your own purchase (UP0700-NPUB30009_00-...rap, or EP...rap for the European release): it comes from your PS3's exdata folder or from the tool you used to back up your own purchase. The game cannot be built without your own license.":
        'Wähle zuerst deine Lizenzdatei (.rap). Die .rap ist die PSN-Lizenz deines eigenen Kaufs (UP0700-NPUB30009_00-...rap, bei der europäischen Version EP...rap): Du findest sie im exdata-Ordner deiner PS3 oder mit dem Programm, mit dem du deinen eigenen Kauf gesichert hast. Ohne deine eigene Lizenz lässt sich das Spiel nicht bauen.',
    "This package is the Japanese release ({id}). It has different game code and can't be built. The port builds: {supported}.":
        'Dieses Paket ist die japanische Version ({id}). Sie hat anderen Spielcode und lässt sich nicht bauen. Der Port baut: {supported}.',
    "{file} is not a PS3 license: a .rap file is exactly 16 bytes.":
        "{file} ist keine PS3-Lizenz: Eine .rap-Datei ist genau 16 Bytes groß.",
    "This package has no USRDIR/EBOOT.BIN -- it is not a game package (an add-on or "
    "theme?). The port needs {game}.":
        "Dieses Paket enthält keine USRDIR/EBOOT.BIN -- es ist kein Spielpaket (ein Add-on "
        "oder Theme?). Die Portierung braucht {game}.",
    "This package is \"{title}\" ({id}). The port needs {game}.":
        "Dieses Paket ist „{title}“ ({id}). Die Portierung braucht {game}.",
    "This copy is a different version of the game: \"{title}\" version {version}, content "
    "ID {id} (program SHA-1 {sha}...). The port supports only {game}, content ID "
    "{supported}.":
        "Diese Kopie ist eine andere Version des Spiels: „{title}“ Version {version}, "
        "Content-ID {id} (Programm-SHA-1 {sha}...). Die Portierung unterstützt nur {game}, "
        "Content-ID {supported}.",
    # 1.2.1: the build names the edition and every edition it builds (tools/build_game.py, docs/EU.md)
    "This package is {edition} (program content ID {id}). The port cannot build this edition, whatever "
    "the license (.rap): it is another build of the game. The port builds: {supported}.":
        "Dieses Paket ist {edition} (Programm-Content-ID {id}). Diese Ausgabe kann die Portierung nicht "
        "bauen, egal mit welcher Lizenz (.rap): Sie ist ein anderer Build des Spiels. Die Portierung baut: "
        "{supported}.",
    "This package is version {version} of the game (program content ID {id}). The port cannot build this "
    "version, whatever the license (.rap). The port builds: {supported}.":
        "Dieses Paket ist Version {version} des Spiels (Programm-Content-ID {id}). Diese Version kann die "
        "Portierung nicht bauen, egal mit welcher Lizenz (.rap). Die Portierung baut: {supported}.",
    "This copy's program is not one the port knows: \"{title}\" version {version}, content ID {id} (program "
    "SHA-1 {sha}...). The port builds: {supported}.":
        "Das Programm dieser Kopie kennt die Portierung nicht: „{title}“ Version {version}, Content-ID {id} "
        "(Programm-SHA-1 {sha}...). Die Portierung baut: {supported}.",
    # 1.1.5: the package's version, read before the build (tools/build_game.py, launcher/core.py)
    "This package is version {version} of the game (program content ID {id}). The port supports only version "
    "{supported}: {game}, content ID {cid}, {size} bytes. This version cannot be used, whatever the license "
    "(.rap).":
        "Dieses Paket ist Version {version} des Spiels (Content-ID des Programms {id}). Der Port unterstützt nur "
        "Version {supported}: {game}, Content-ID {cid}, {size} Bytes. Diese Version lässt sich nicht verwenden, "
        "mit keiner Lizenz (.rap).",
    "{id}  ({size} bytes) -- version {version} of the game. The port supports only version {supported}; the "
    "build will refuse this package.":
        "{id}  ({size} Bytes) -- Version {version} des Spiels. Der Port unterstützt nur Version {supported}; das "
        "Bauen wird dieses Paket ablehnen.",
    "{id}  ({size} bytes) -- its program has content ID {program}, not the supported one ({supported}). The "
    "build will most likely refuse it.":
        "{id}  ({size} Bytes) -- sein Programm hat die Content-ID {program}, nicht die unterstützte "
        "({supported}). Das Bauen wird es wahrscheinlich ablehnen.",
    # 1.1.5: the game's own message boxes (launcher/core.py dialog_info, dialog_message)
    "The game shows: \"{text}\" {advice}": "Das Spiel zeigt: „{text}“ {advice}",
    "Your built game data is probably damaged. Open the Build tab, tick \"Redo every step\" and press BUILD "
    "GAME. If the message comes back, download the package again: it must be exactly {size} bytes.":
        "Deine gebauten Spieldaten sind wahrscheinlich beschädigt. Öffne den Reiter Bauen, setz den Haken bei "
        "„Alle Schritte neu machen“ und drück BUILD GAME. Kommt die Meldung wieder, lade das Paket neu herunter: "
        "Es muss genau {size} Bytes groß sein.",
    "The game could not write its save, so progress may be lost. Check that the disk is not full and that no "
    "antivirus blocks the folder native\\gamedata.":
        "Das Spiel konnte seinen Spielstand nicht schreiben, Fortschritt kann verloren gehen. Prüf, ob die "
        "Festplatte voll ist und ob ein Virenschutz den Ordner native\\gamedata sperrt.",
    "The game could not read its save. If it happens every time, click Report a problem.":
        "Das Spiel konnte seinen Spielstand nicht lesen. Passiert das jedes Mal, klicke auf „Problem melden...“.",
    "If the game does not go on, click Report a problem.":
        "Geht das Spiel nicht weiter, klicke auf „Problem melden...“.",
    # 1.1.5: the launcher's --search ranked|casual (lobby/t5lobby/tk_tab.py search_on_start)
    "Build the game first (Build tab); then the search starts by itself next time.":
        "Bau zuerst das Spiel (Reiter Bauen); beim nächsten Mal startet die Suche dann von selbst.",
    "Log in to start the search. Tick \"Remember me\" when you log in with your account: next time --search "
    "logs in and starts searching by itself.":
        "Melde dich an, um die Suche zu starten. Setz beim Anmelden mit deinem Konto den Haken bei „Angemeldet "
        "bleiben“: Beim nächsten Mal meldet --search dich an und startet die Suche von selbst.",
    "Ranked matches need an account: log in with your name and password.":
        "Ranked-Matches brauchen ein Konto: Melde dich mit Name und Passwort an.",
    # 1.1.5: a build step that prints nothing for long (launcher/core.py step_quiet_hint)
    "The step \"{title}\" has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
    "working. If nothing changes, press Cancel and then BUILD GAME again; build.log has the details.":
        "Der Schritt „{title}“ hat seit {minutes} Minuten nichts ausgegeben. Auf einem langsamen oder "
        "ausgelasteten PC kann er noch arbeiten. Wenn sich nichts tut, klicke auf Abbrechen und dann wieder auf "
        "BUILD GAME; build.log hat die Details.",
    "Last program started: {tool}.": "Zuletzt gestartetes Programm: {tool}.",
    # 1.2.4: the compile step's progress (launcher/core.py CompileProgress)
    "Compiling: {done} of {total} files done":
        "Kompilieren: {done} von {total} Dateien fertig",
    "Compiling: {done} of {total} files done, less than a minute left":
        "Kompilieren: {done} von {total} Dateien fertig, noch weniger als eine Minute",
    "Compiling: {done} of {total} files done, about {minutes} min left":
        "Kompilieren: {done} von {total} Dateien fertig, noch etwa {minutes} Min.",
    "Compiling {jobs} at a time because only {free} GB of memory are free; closing other programs "
    "makes it faster.":
        "Es werden {jobs} Dateien gleichzeitig kompiliert, weil nur {free} GB Arbeitsspeicher frei sind; wenn du andere Programme schließt, geht es schneller.",
    "The license (.rap) does not belong to this package. Use the .rap whose name matches "
    "the package's content ID ({id}).":
        "Die Lizenz (.rap) gehört nicht zu diesem Paket. Nimm die .rap, deren Name zur "
        "Content-ID des Pakets passt ({id}).",
    "The decrypted game program is missing or not a supported version. Tick \"Redo every step\" and press BUILD GAME again.":
        "Das entschlüsselte Spielprogramm fehlt oder ist keine unterstützte Version. Setze den Haken bei „Alle Schritte neu machen“ und drücke BUILD GAME noch einmal.",
    "Decrypting the game program failed (see the log above). Tick \"Redo every step\" and press BUILD GAME "
    "again; if it fails again, check that the package is {size} bytes.":
        "Das Entschlüsseln des Spielprogramms ist fehlgeschlagen (siehe Log oben). Setz den Haken bei "
        "\"Alle Schritte neu machen\" und drück noch einmal BUILD GAME; klappt es wieder nicht, prüf, "
        "ob das Paket {size} Bytes groß ist.",
    "The package is {size} bytes, the supported one is {supported} bytes: the download is incomplete or it is "
    "a different file. Download it again.":
        "Das Paket ist {size} Bytes groß, das unterstützte {supported} Bytes: Der Download ist unvollständig "
        "oder es ist eine andere Datei. Lade es noch einmal herunter.",
    "The ps3recomp copy in this folder does not match this version of the port. Download "
    "the release again and extract it into an empty folder.":
        "Die ps3recomp-Kopie in diesem Ordner passt nicht zu dieser Version der Portierung. "
        "Lade das Release noch einmal herunter und entpacke es in einen leeren Ordner.",
    "Git is needed to download ps3recomp (the recompiler). Install Git, or use a release "
    "zip, which already contains it.":
        "Git wird gebraucht, um ps3recomp (den Recompiler) herunterzuladen. Installiere Git, "
        "oder nimm eine Release-Zip, die ihn schon enthält.",
    "This package's Python is missing pycryptodome. Download the release again.":
        "Im Python dieses Pakets fehlt pycryptodome. Lade das Release noch einmal herunter.",
    "The C++ build tools (Visual Studio 2022 Build Tools, x64 C++ toolset) are not "
    "installed. Open the launcher's Build tab and click Install next to them.":
        "Die C++-Build-Tools (Visual Studio 2022 Build Tools, x64-C++-Toolset) sind nicht "
        "installiert. Öffne im Launcher den Reiter Bauen und klicke auf „Fehlendes "
        "installieren…“.",
    "clang-cl.exe and lld-link.exe were not found in toolchain\\llvm\\bin. Download the "
    "release again.":
        "clang-cl.exe und lld-link.exe wurden in toolchain\\llvm\\bin nicht gefunden. Lade das "
        "Release noch einmal herunter.",
    "The Windows SDK is missing (needed for Direct3D 12). Install it with the C++ build "
    "tools.":
        "Das Windows SDK fehlt (für Direct3D 12 nötig). Installiere es mit den "
        "C++-Build-Tools.",
    "clang-cl (LLVM 16 or newer) was not found. Install LLVM or the Visual Studio "
    "component 'C++ Clang tools for Windows'.":
        "clang-cl (LLVM 16 oder neuer) wurde nicht gefunden. Installiere LLVM oder die "
        "Visual-Studio-Komponente „C++ Clang tools for Windows“.",
    "CMake and Ninja were not found. Install the Visual Studio component 'C++ CMake "
    "tools for Windows'.":
        "CMake und Ninja wurden nicht gefunden. Installiere die Visual-Studio-Komponente "
        "„C++ CMake tools for Windows“.",
    "CMake and Ninja were not found. On macOS: brew install cmake ninja sdl2 glslang spirv-cross":
        "CMake und Ninja wurden nicht gefunden. Unter macOS: brew install cmake ninja sdl2 glslang "
        "spirv-cross",
    "glslang and spirv-cross were not found; the game's shaders need them. "
    "On macOS: brew install glslang spirv-cross":
        "glslang und spirv-cross wurden nicht gefunden; die Shader des Spiels brauchen sie. "
        "Unter macOS: brew install glslang spirv-cross",
    "Building the game is supported on Windows and macOS only.":
        "Das Spiel lässt sich nur unter Windows und macOS bauen.",
    "This Python refuses pip install (PEP 668; Homebrew's does). Use a virtual environment: python3 -m venv .venv && .venv/bin/pip install pycryptodome, then run the tools with .venv/bin/python.":
        "Dieses Python verweigert pip install (PEP 668; das von Homebrew tut das). Verwende eine virtuelle Umgebung: python3 -m venv .venv && .venv/bin/pip install pycryptodome, und starte die Tools dann mit .venv/bin/python.",
    "expected 1 SPU image, found {count}": "1 SPU-Image erwartet, {count} gefunden",
    "step '{step}' failed: a tool exited with code {code} -- the lines above say why.":
        "Schritt „{step}“ ist fehlgeschlagen: Ein Tool endete mit Code {code} -- die Zeilen "
        "darüber sagen warum.",
    "cancelled": "abgebrochen",
    "step '{step}' could not read or write a file: {reason} ({file}). The folder path is "
    "too long for Windows: move the folder to a short path such as C:\\Games\\T5DR.":
        "Schritt „{step}“ konnte keine Datei lesen oder schreiben: {reason} ({file}). Der "
        "Ordnerpfad ist für Windows zu lang: Verschiebe den Ordner an einen kurzen Pfad wie "
        "C:\\Games\\T5DR.",
    "step '{step}' could not read or write a file: {reason} ({file}). Is the disk full, "
    "or does another program (antivirus, OneDrive) hold the file?":
        "Schritt „{step}“ konnte keine Datei lesen oder schreiben: {reason} ({file}). Ist "
        "die Festplatte voll, oder hält ein anderes Programm (Virenscanner, OneDrive) die "
        "Datei fest?",
    "Python 3.10+": "Python 3.10+",
    "pycryptodome (Python AES)": "pycryptodome (Python AES)",
    "ps3recomp source": "ps3recomp-Quellcode",
    "Game runtime (t5dr.exe)": "Spiel-Runtime (t5dr.exe)",
    "clang-cl + lld-link": "clang-cl + lld-link",
    "C++ build tools (MSVC x64)": "C++-Build-Tools (MSVC x64)",
    "Windows SDK (Direct3D 12)": "Windows SDK (Direct3D 12)",
    "clang-cl 16+ (LLVM)": "clang-cl 16+ (LLVM)",
    "CMake + Ninja": "CMake + Ninja",
    "Xcode command line tools (clang)": "Xcode-Kommandozeilentools (clang)",
    "not found -- xcode-select --install": "nicht gefunden -- xcode-select --install",
    "missing -- brew install cmake ninja": "fehlt -- brew install cmake ninja",
    "glslang + spirv-cross (Metal shaders)": "glslang + spirv-cross (Metal-Shader)",
    "missing -- brew install glslang spirv-cross": "fehlt -- brew install glslang spirv-cross",
    "{version} at {path}": "{version} in {path}",
    "installed": "installiert",
    "missing -- pip install pycryptodome": "fehlt -- pip install pycryptodome",
    "included in this package": "im Paket enthalten",
    "git checkout in deps/": "Git-Checkout in deps/",
    "not present -- will be downloaded with Git": "nicht da -- wird mit Git heruntergeladen",
    "not present and Git is missing": "nicht da, und Git fehlt",
    "precompiled, included in this package": "vorkompiliert, im Paket enthalten",
    "missing from toolchain\\llvm -- extract the release zip again": "fehlt in toolchain\\llvm -- entpacke das Release-Zip noch einmal",
    "missing from this folder -- extract the release zip again": "fehlt in diesem Ordner -- entpacke das Release-Zip noch einmal",
    "This folder is incomplete ({folders} missing). Extract the release zip again with \"Extract All\" into a short path such as {example}, then start T5DR Online.exe from there -- not from inside the zip.":
        "Dieser Ordner ist unvollständig ({folders} fehlt). Entpacke das Release-Zip noch einmal mit \"Alle extrahieren\" in einen kurzen Pfad wie {example} und starte T5DR Online.exe von dort -- nicht aus dem Zip heraus.",
    "This folder is incomplete: extract the release zip again (see the Build tab).": "Dieser Ordner ist unvollständig: Entpacke das Release-Zip noch einmal (siehe Tab Bauen).",
    "not found": "nicht gefunden",
    "missing {tools}": "fehlt: {tools}",
    "System information and the settings you use": "Systeminformationen und die Einstellungen, die du nutzt",
    "What happened (what you wrote)": "Was passiert ist (was du geschrieben hast)",
    "Launcher log": "Launcher-Log",
    "Game log (the newest one)": "Spiel-Log (das neueste)",
    "Game log (the newest {count})": "Spiel-Log (die neuesten {count})",
    "Build log": "Build-Log",
    "Build log (the last build went fine)": "Build-Log (der letzte Build lief gut)",
    "Online: the files of the last match": "Online: die Dateien des letzten Matches",
    "controls.ini (your button settings)": "controls.ini (deine Tastenbelegung)",
    "Desync dumps (game state numbers, binary)": "Desync-Dumps (Zahlen des Spielzustands, binär)",
    "The last replay (the inputs of the last online session, without names)":
        "Das letzte Replay (die Eingaben der letzten Online-Sitzung, ohne Namen)",
    "could not be cleaned of private data": "ließ sich nicht von privaten Daten säubern",
    "no room left in the size limit": "kein Platz mehr im Größenlimit",
    "could not be read": "ließ sich nicht lesen",
    "The launcher cannot write next to its folder or into it, so it cannot update "
    "itself. Download the zip from the releases page instead.":
        "Der Launcher kann neben seinem Ordner und in ihm nicht schreiben, darum kann er "
        "sich nicht selbst aktualisieren. Lade stattdessen die Zip-Datei von der "
        "Releases-Seite herunter.",
    "Refused to download from {host}: not this project's GitHub releases.":
        "Download von {host} abgelehnt: Das sind nicht die GitHub-Releases dieses Projekts.",
    "The download came from {host}. Nothing was changed.": "Der Download kam von {host}. Es wurde nichts geändert.",
    "GitHub did not return a published release.": "GitHub hat kein veröffentlichtes Release geliefert.",
    "The latest release has an unexpected version ({tag}).":
        "Das neueste Release hat eine unerwartete Version ({tag}).",
    "Release {version} has no {name} with SHA256SUMS yet.": "Release {version} hat noch kein {name} mit SHA256SUMS.",
    "The downloaded release does not say it is version {version}. Nothing was changed.":
        "Das heruntergeladene Release sagt nicht, dass es Version {version} ist. Es wurde "
        "nichts geändert.",
    "The downloaded release has no launcher. Nothing was changed.":
        "Dem heruntergeladenen Release fehlt der Launcher. Es wurde nichts geändert.",
    "This folder has no python\\pythonw.exe, so the launcher cannot update itself (a "
    "development checkout?). Download the zip from the releases page instead.":
        "In diesem Ordner fehlt python\\pythonw.exe, darum kann sich der Launcher nicht "
        "selbst aktualisieren (ein Entwickler-Checkout?). Lade stattdessen die Zip-Datei von "
        "der Releases-Seite herunter.",
    "The download was sent to {host}, which is not GitHub's storage for this project. "
    "Nothing was changed.":
        "Der Download wurde an {host} geschickt, das nicht der GitHub-Speicher dieses "
        "Projekts ist. Es wurde nichts geändert.",
    "Release {version}: {name} is not on this project's GitHub releases.":
        "Release {version}: {name} gibt es nicht in den GitHub-Releases dieses Projekts.",
    "Release {version}: {name} is still being uploaded.": "Release {version}: {name} wird noch hochgeladen.",
    "The download stopped early ({done} of {total} bytes). Try again.":
        "Der Download ist zu früh abgebrochen ({done} von {total} Bytes). Versuche es noch "
        "einmal.",
    "The download is not a readable zip ({error}). Nothing was changed.":
        "Der Download ist keine lesbare Zip-Datei ({error}). Es wurde nichts geändert.",
    "The download unpacks to far more than a release should. Nothing was changed.":
        "Der Download enthält viel mehr Daten, als ein Release haben sollte. Es wurde nichts "
        "geändert.",
    "Not enough free disk space: the update needs about {need} MB next to the folder, "
    "{free} MB are free.":
        "Nicht genug freier Speicherplatz: Das Update braucht etwa {need} MB neben dem "
        "Ordner, frei sind {free} MB.",
    "SHA256SUMS of release {version} has no line for {name}. Nothing was changed.":
        "In SHA256SUMS von Release {version} steht keine Zeile für {name}. Es wurde nichts "
        "geändert.",
    "SHA256SUMS and GitHub disagree about the download's checksum. Nothing was changed.":
        "SHA256SUMS und GitHub sind sich über die Prüfsumme des Downloads nicht einig. Es "
        "wurde nichts geändert.",
    "The download is damaged or not the published file: its SHA-256 is {got}..., "
    "SHA256SUMS says {want}.... Nothing was changed.":
        "Der Download ist beschädigt oder nicht die veröffentlichte Datei: Seine SHA-256 ist "
        "{got}..., SHA256SUMS sagt {want}.... Es wurde nichts geändert.",
    "The downloaded release has no python\\pythonw.exe. Nothing was changed.":
        "Dem heruntergeladenen Release fehlt python\\pythonw.exe. Es wurde nichts geändert.",
    "The download is far bigger than a release should be. Nothing was changed.":
        "Der Download ist viel größer, als ein Release sein sollte. Es wurde nichts "
        "geändert.",
    "The download contains an unexpected path ({name}: {why}). Nothing was changed.":
        "Der Download enthält einen unerwarteten Pfad ({name}: {why}). Es wurde nichts "
        "geändert.",
    "The download contains an unexpected path ({name}). Nothing was changed.":
        "Der Download enthält einen unerwarteten Pfad ({name}). Es wurde nichts geändert.",
    "Cancelled.": "Abgebrochen.",
    "Could not download or unpack the update ({error}). Nothing was changed.":
        "Das Update konnte nicht heruntergeladen oder entpackt werden ({error}). Es wurde "
        "nichts geändert.",
    "The download is damaged ({error}). Nothing was changed.":
        "Der Download ist beschädigt ({error}). Es wurde nichts geändert.",
    "the new release contains {names} (the player's files)": "das neue Release enthält {names} (Dateien des Spielers)",
    "release.json does not say {version} after the swap": "release.json nennt nach dem Tausch nicht {version}",
    "launcher\\t5dr_launcher.pyw is missing after the swap": "launcher\\t5dr_launcher.pyw fehlt nach dem Tausch",
    "python\\pythonw.exe is missing after the swap": "python\\pythonw.exe fehlt nach dem Tausch",
    "the update plan is incomplete": "der Update-Plan ist unvollständig",
    "the launcher did not close": "der Launcher wurde nicht geschlossen",
    "programs from the folder were still running ({names}); close them and try again":
        "Programme aus dem Ordner liefen noch ({names}); schließe sie und versuche es noch "
        "einmal",
    "the new launcher {version} did not start": "der neue Launcher {version} ist nicht gestartet",
    "the new launcher did not confirm startup before the timeout":
        "der neue Launcher hat den Start nicht vor Ablauf der Wartezeit bestätigt",
    "could not replace the program files: {error}": "die Programmdateien konnten nicht ersetzt werden: {error}",
    "unexpected error: {error}": "unerwarteter Fehler: {error}",
    "GitHub asks to wait with update checks until {time}.":
        "GitHub bittet, mit der Update-Suche bis {time} zu warten.",
    "GitHub limits update checks right now. Try again later.":
        "GitHub begrenzt gerade die Update-Suchen. Versuche es später noch einmal.",
    "GitHub answered with error {code}. Try again later.":
        "GitHub hat mit Fehler {code} geantwortet. Versuche es später noch einmal.",
    "No connection to GitHub. Check the internet connection and try again.":
        "Keine Verbindung zu GitHub. Prüfe die Internetverbindung und versuche es noch "
        "einmal.",
    "A build is running. Update when it is finished.": "Das Bauen läuft noch. Aktualisiere, wenn es fertig ist.",
    "The game is running. Close it first, then update.": "Das Spiel läuft. Schließe es zuerst, dann aktualisiere.",
    "'Host for friends' is running. Stop hosting first, then update.":
        "„Für Freunde hosten“ läuft. Beende zuerst das Hosten, dann aktualisiere.",
    "An online match was found. Update after the match.":
        "Ein Online-Match wurde gefunden. Aktualisiere nach dem Match.",
    "An online match is running. Update after the match.": "Ein Online-Match läuft. Aktualisiere nach dem Match.",
    "You are searching for or playing an online match. Update afterwards.":
        "Du suchst ein Online-Match oder spielst gerade eins. Aktualisiere danach.",
    "Other programs from this folder are still running ({names}): another launcher "
    "window, the game or a lobby server. Close them, then update.":
        "Andere Programme aus diesem Ordner laufen noch ({names}): ein anderes "
        "Launcher-Fenster, das Spiel oder ein Lobby-Server. Schließe sie, dann aktualisiere.",
    "not a plain relative path": "kein einfacher relativer Pfad",
    "'.', '..' or an empty part": "„.“, „..“ oder ein leerer Teil",
    "outside the folder {folder}": "außerhalb des Ordners {folder}",
    "named like the player's own files": "heißt wie die eigenen Dateien des Spielers",
    "a name Windows does not keep as written": "ein Name, den Windows nicht so speichert, wie er geschrieben ist",
    "Release {version} is a test version; it is not installed automatically.":
        "Release {version} ist eine Testversion; sie wird nicht automatisch installiert.",
    "Release {version} is not signed with the project's release key (no SHA256SUMS.sig). It was not made by "
    "the project's release process; nothing was changed.":
        "Release {version} ist nicht mit dem Release-Schlüssel des Projekts signiert (keine SHA256SUMS.sig). Es "
        "stammt nicht aus dem Release-Ablauf des Projekts; es wurde nichts geändert.",
    "Release {version} failed the signature check ({error}). It was not made by the project's release "
    "process; nothing was changed.":
        "Release {version} hat die Signaturprüfung nicht bestanden ({error}). Es stammt nicht aus dem "
        "Release-Ablauf des Projekts; es wurde nichts geändert.",
    "idle": "frei",
    "room": "im Raum",
    "queue": "in der Suche",
    "match": "im Match",
    "playing": "im Spiel",
    # ---- lobby/t5lobby/discord_rpc.py
    "In lobby": "In der Lobby",
    "Searching ranked": "Sucht ein Ranked-Match",
    "Searching quick match": "Sucht ein Quick Match",
    "Ranked, Set {mine}-{theirs}": "Ranked-Set {mine}-{theirs}",
    "Ranked": "Ranked",
    "Casual": "Casual",
    "In match: {mine} vs {theirs} ({what})": "Im Match: {mine} vs {theirs} ({what})",
    "In match ({what})": "Im Match ({what})",
    # ---- lobby/t5lobby/lag.py
    "Ping {ping} ms should mean about {frames} frames behind.":
        "Bei {ping} ms Ping sind etwa {frames} Frames Rückstand normal.",
    "The games did not report how it went, so there is nothing to compare.":
        "Die Spiele haben nicht gemeldet, wie es lief, darum gibt es nichts zu vergleichen.",
    "It was {observed}.": "Es waren {observed}.",
    "That is what the ping explains.": "Das erklärt der Ping.",
    "That is more than the ping explains.": "Das ist mehr, als der Ping erklärt.",
    "Both PCs ran below full speed.": "Beide PCs liefen unter voller Geschwindigkeit.",
    "Your PC was the slow one ({fps} fps).": "Dein PC war der langsame ({fps} fps).",
    "Your PC was the slow one.": "Dein PC war der langsame.",
    "Your opponent's PC was the slow one ({fps} fps).": "Der PC deines Gegners war der langsame ({fps} fps).",
    "Your opponent's PC was the slow one.": "Der PC deines Gegners war der langsame.",
    "Both PCs kept up, so the connection stalled now and then (jitter or lost packets).":
        "Beide PCs kamen mit, die Verbindung hat also zwischendurch gestockt (Jitter oder "
        "verlorene Pakete).",
    "This match lagged: the games waited {secs} s for each other's inputs.":
        "Dieses Match hat gelaggt: Die Spiele haben {secs} s auf die Eingaben des anderen gewartet.",
    "A wired connection and no uploads during matches help.":
        "Ein LAN-Kabel statt WLAN und keine Uploads während der Matches helfen.",
    # ---- lobby/t5lobby/match_driver.py
    "Your opponent closed the game.": "Dein Gegner hat das Spiel geschlossen.",
    "The connection to your opponent's game was lost.": "Die Verbindung zum Spiel deines Gegners ist abgebrochen.",
    "Your opponent's game stopped responding.": "Das Spiel deines Gegners reagiert nicht mehr.",
    "Your opponent's game did not get to the fight.": "Das Spiel deines Gegners hat es nicht bis zum Kampf geschafft.",
    "Your opponent's game was restarted; the match cannot go on.":
        "Das Spiel deines Gegners wurde neu gestartet; das Match kann nicht weitergehen.",
    "Loading the fight took too long on this PC (slow disk or a busy PC?); the match was stopped.":
        "Das Laden des Kampfs hat auf diesem PC zu lange gedauert (langsame Festplatte oder ausgelasteter "
        "PC?); das Match wurde abgebrochen.",
    "Loading the fight took too long on your opponent's PC; the match was stopped.":
        "Das Laden des Kampfs hat auf dem PC deines Gegners zu lange gedauert; das Match wurde abgebrochen.",
    "Your opponent's game could not be reached (firewall or router?).":
        "Das Spiel deines Gegners war nicht erreichbar (Firewall oder Router?).",
    "Your opponent's game is a different build.": "Das Spiel deines Gegners ist ein anderer Build.",
    "Your opponent's game is in another match.": "Das Spiel deines Gegners ist in einem anderen Match.",
    "The game could not open its network port (another program uses it?).":
        "Das Spiel konnte seinen Netzwerk-Port nicht öffnen (nutzt ihn ein anderes "
        "Programm?).",
    "You closed the game during the match: it counts as a loss.":
        "Du hast das Spiel während des Matches geschlossen: Das zählt als Niederlage.",
    "The game could not get back to character select and closed itself; it starts again for your next match.":
        "Das Spiel kam nicht zur Charakterauswahl zurück und hat sich beendet; zu deinem nächsten Match startet es neu.",
    "Your opponent does not want a rematch.": "Dein Gegner will kein Rematch.",
    "The game is not running any more; leaving the rematch.":
        "Das Spiel läuft nicht mehr; das Rematch wird verlassen.",
    "Rematch against {name}: same connection, the game stays open.":
        "Rematch gegen {name}: dieselbe Verbindung, das Spiel bleibt offen.",
    "The game could not start; leaving the match.": "Das Spiel konnte nicht starten; das Match wird verlassen.",
    "Playing against {summary}": "Du spielst gegen {summary}",
    "The game did not answer its control channel; it is restarted for every opponent "
    "from now on.":
        "Das Spiel hat auf seinem Steuerkanal nicht geantwortet; ab jetzt wird es für jeden "
        "Gegner neu gestartet.",
    "Character select...": "Charakterwahl...",
    "Character select: the fighters come from the launcher, nothing to pick in the game...":
        "Charakterwahl: Die Kämpfer kommen aus dem Launcher, im Spiel gibt es nichts zu wählen...",
    "The game is starting...": "Das Spiel startet...",
    "Fight!": "Fight!",
    "Loading the fight...": "Lade den Kampf...",
    "Stage select...": "Stage-Wahl...",
    "At character select, waiting for the next match.": "In der Charakterwahl, warte auf das nächste Match.",
    "Match over.": "Match vorbei.",
    "Ignored a result the game wrote for an earlier match.":
        "Ein Ergebnis, das das Spiel für ein früheres Match geschrieben hat, wurde "
        "ignoriert.",
    "The match could not be finished ({reason}).": "Das Match konnte nicht beendet werden ({reason}).",
    "The match could not be played ({reason}).": "Das Match konnte nicht gespielt werden ({reason}).",
    "The game stopped unexpectedly; the match does not count (repeated crashes do).":
        "Das Spiel wurde unerwartet beendet; das Match zählt nicht (wiederholte Abstürze "
        "schon).",
    "Result sent (the games went out of sync on {frames} frames); waiting for the "
    "lobby...":
        "Ergebnis gesendet (die Spiele waren in {frames} Frames nicht mehr synchron); warte "
        "auf die Lobby...",
    "Result sent; waiting for the lobby...": "Ergebnis gesendet; warte auf die Lobby...",
    "Lobby: {message}": "Lobby: {message}",
    # ---- lobby/t5lobby/padnav.py
    "(+{count} more)": "(+{count} weitere)",
    # ---- lobby/t5lobby/ranks.py
    "{wins}W {losses}L": "{wins}W {losses}L",
    "{draws}D": "{draws}D",
    "{rank} (placement {done}/{total})": "{rank} (Platzierung {done}/{total})",
    # ---- lobby/t5lobby/sets.py
    "a game was too short to count": "ein Spiel war zu kurz, um zu zählen",
    "a fight ended without a winner": "ein Kampf endete ohne Sieger",
    "too many games without a winner": "zu viele Spiele ohne Sieger",
    "left after the lag check": "nach dem Lag-Check verlassen",
    "the lobby server restarted": "der Lobby-Server wurde neu gestartet",
    "a player left right away": "ein Spieler ist sofort gegangen",
    "the next game could not start": "das nächste Spiel konnte nicht starten",
    "a player left before a game counted": "ein Spieler ist gegangen, bevor ein Spiel gezählt hat",
    "a player lost the lobby connection": "ein Spieler hat die Verbindung zur Lobby verloren",
    "set won": "Set gewonnen",
    "set lost": "Set verloren",
    "Set {mine}-{theirs}": "Set {mine}-{theirs}",
    "game {number} of {best}": "Spiel {number} von {best}",
    "game {number} of {best} again (no winner)": "Spiel {number} von {best} noch einmal (kein Sieger)",
    "starts in {seconds} s": "startet in {seconds} s",
    "The set does not count ({why}); no rating change": "Das Set zählt nicht ({why}); keine Wertungsänderung",
    "The set does not count; no rating change": "Das Set zählt nicht; keine Wertungsänderung",
    "You won the set (your opponent left it)": "Du hast das Set gewonnen (dein Gegner hat es verlassen)",
    "You won the set": "Du hast das Set gewonnen",
    "You lost the set (you left it)": "Du hast das Set verloren (du hast es verlassen)",
    "You lost the set": "Du hast das Set verloren",
    "You won the set {mine}-{theirs}": "Du hast das Set {mine}-{theirs} gewonnen",
    "You lost the set {mine}-{theirs}": "Du hast das Set {mine}-{theirs} verloren",
    "set game {number}": "Set-Spiel {number}",
    # 1.1.9: who left a ranked set, and how; a player away from the set (sets.py, tk_tab.py, the server)
    "You won the set ({how})":
        "Du hast das Set gewonnen ({how})",
    "You lost the set ({how})":
        "Du hast das Set verloren ({how})",
    "you left the set":
        "du hast das Set verlassen",
    "your opponent left the set":
        "dein Gegner hat das Set verlassen",
    "you did not come back within {seconds} s":
        "du bist nicht innerhalb von {seconds} s zurückgekommen",
    "your opponent did not come back within {seconds} s":
        "dein Gegner ist nicht innerhalb von {seconds} s zurückgekommen",
    "you quit a game":
        "du hast ein Spiel abgebrochen",
    "your opponent quit a game":
        "dein Gegner hat ein Spiel abgebrochen",
    "you lost the connection":
        "du hast die Verbindung verloren",
    "your opponent lost the connection":
        "dein Gegner hat die Verbindung verloren",
    "your side could not connect":
        "deine Seite konnte sich nicht verbinden",
    "your opponent's side could not connect":
        'die Seite deines Gegners konnte sich nicht verbinden',
    "a player did not come back in time":
        "ein Spieler kam nicht rechtzeitig zurück",
    "played again: a player was away":
        "neu gespielt: ein Spieler war weg",
    "A player was away; the set's game starts again.":
        'Ein Spieler war weg; das Spiel des Sets startet neu.',
    "{name} is reconnecting -- {seconds} s left":
        "{name} verbindet sich neu -- noch {seconds} s",
    "{name} is back; the set goes on":
        "{name} ist zurück; das Set geht weiter",
    "you are back in the ranked set ({mine}-{theirs}); the next game starts soon":
        "Du bist zurück im Ranked-Set ({mine}-{theirs}); das nächste Spiel startet gleich",
    # ---- lobby/t5lobby/tk_tour.py, tour_text.py (tournaments)
    "A set is played like a casual set with the in-game select; results come from the games. Players who do not accept a called set in time are out.": "Ein Set läuft wie ein lockeres Set mit der Auswahl im Spiel; die Ergebnisse kommen aus den Spielen. Wer ein aufgerufenes Set nicht rechtzeitig annimmt, scheidet aus.",
    "Accepted. Waiting for {name}...": "Angenommen. Warte auf {name}...",
    "Bracket": "Turnierbaum",
    "CALLED": "AUFGERUFEN",
    "Cancel tournament": "Turnier absagen",
    "Cancel {name}? Nobody can play it any more.": "{name} absagen? Dann kann es niemand mehr spielen.",
    "Cancelled": "Abgesagt",
    "Champion: {name}": "Sieger: {name}",
    "Check in": "Einchecken",
    "Check-in": "Check-in",
    "Check-in 10 minutes before": "Check-in 10 Minuten vorher",
    "Check-in 15 minutes before": "Check-in 15 Minuten vorher",
    "Check-in 30 minutes before": "Check-in 30 Minuten vorher",
    "Check-in 5 minutes before": "Check-in 5 Minuten vorher",
    "Check-in 60 minutes before": "Check-in 60 Minuten vorher",
    "Check-in for {name} is open: check in on the Tournaments page, or you are not in the bracket.": "Der Check-in für {name} ist offen: checke auf der Seite Turniere ein, sonst bist du nicht im Turnierbaum.",
    "Checked in.": "Eingecheckt.",
    "Click a set in the bracket.": "Klicke ein Set im Turnierbaum an.",
    "Create": "Anlegen",
    "Create tournament": "Turnier anlegen",
    "Create...": "Anlegen...",
    "Disqualify": "Disqualifizieren",
    "Disqualify which player (name)?": "Welchen Spieler disqualifizieren (Name)?",
    "Disqualify...": "Disqualifizieren...",
    "Double elimination": "Double Elimination",
    "Final": "Finale",
    "Finished": "Beendet",
    "First to 2 games (best of 3)": "Wer zuerst 2 Spiele gewinnt (Best of 3)",
    "First to 3 games (best of 5)": "Wer zuerst 3 Spiele gewinnt (Best of 5)",
    "Format": "Format",
    "Grand final": "Grand Final",
    "Grand final reset": "Grand Final (Reset)",
    "LIVE": "LIVE",
    "Leave the tournament set": "Turnier-Set verlassen",
    "Leave this tournament set?\n\nYou lose the set.": "Dieses Turnier-Set verlassen?\n\nDu verlierst das Set.",
    "Losers final": "Losers-Finale",
    "Losers round {number}": "Losers-Runde {number}",
    "Losers semi-final": "Losers-Halbfinale",
    "NEEDS THE ORGANIZER": "BRAUCHT DEN ORGANISATOR",
    "No check-in": "Kein Check-in",
    "No tournament selected": "Kein Turnier ausgewählt",
    "Only tournament hosts can create tournaments. Ask the server's owner for a host slot.":
        "Nur Turnier-Hosts können Turniere anlegen. Frag den Betreiber des Servers nach einem Host-Platz.",
    "Pick a tournament to see its bracket.": "Wähle ein Turnier, um seinen Turnierbaum zu sehen.",
    "Pick one in the list, or create one.": "Wähle eins in der Liste oder lege eins an.",
    "Players": "Spieler",
    "Players at most": "Höchstens Spieler",
    "Players: {list}": "Spieler: {list}",
    "Quarter-final": "Viertelfinale",
    "Random seeding": "Zufällige Setzliste",
    "Report a result": "Ergebnis eintragen",
    "Reset set": "Set zurücksetzen",
    "Reset set {set}? It is played again from 0-0.": "Set {set} zurücksetzen? Es wird ab 0-0 neu gespielt.",
    "Round {number}": "Runde {number}",
    "Running": "Läuft",
    "Seeded by rating": "Setzliste nach Wertung",
    "Seeding": "Setzliste",
    "Semi-final": "Halbfinale",
    "Sets": "Sets",
    "Side 1 wins": "Seite 1 gewinnt",
    "Side 2 wins": "Seite 2 gewinnt",
    "Sign up": "Anmelden",
    "Sign-up": "Anmeldung",
    "Single elimination": "Single Elimination",
    "Start now": "Jetzt starten",
    "Start {name} now, with the players who are in?": "{name} jetzt starten, mit den Spielern, die dabei sind?",
    "Starts": "Startet",
    "TOURNAMENT": "TURNIER",
    "TOURNAMENT SET · BEST OF {best}": "TURNIER-SET · BEST OF {best}",
    "The bracket is drawn when the tournament starts.": "Der Turnierbaum entsteht, wenn das Turnier startet.",
    "The name needs 3 characters or more.": "Der Name braucht 3 Zeichen oder mehr.",
    "The organizer decided your tournament set.": "Der Organisator hat dein Turnier-Set entschieden.",
    "The organizer reset your tournament set; it is called again.": "Der Organisator hat dein Turnier-Set zurückgesetzt; es wird neu aufgerufen.",
    "The set goes on at {mine}-{theirs}.": "Das Set geht bei {mine}-{theirs} weiter.",
    "The set has no result; the tournament calls it again or its organizer decides": "Das Set hat kein Ergebnis; das Turnier ruft es neu auf oder sein Organisator entscheidet",
    "The set is called again.": "Das Set wird neu aufgerufen.",
    "The tournament was cancelled.": "Das Turnier wurde abgesagt.",
    "The tournament {name} has started: you are seed {seed} of {players}. Your sets are called here.": "Das Turnier {name} hat begonnen: du bist Nummer {seed} von {players} in der Setzliste. Deine Sets werden hier aufgerufen.",
    "The tournament {name} is over: {champion} won it.": "Das Turnier {name} ist vorbei: {champion} hat gewonnen.",
    "The tournament {name} is over: {champion} won it. You finished {place}.": "Das Turnier {name} ist vorbei: {champion} hat gewonnen. Du bist auf {place}.",
    "The tournament {name} was cancelled by its organizer.": "Das Turnier {name} wurde von seinem Organisator abgesagt.",
    "The tournament {name} was cancelled: not enough players.": "Das Turnier {name} wurde abgesagt: zu wenige Spieler.",
    "This tournament had no bracket.": "Dieses Turnier hatte keinen Turnierbaum.",
    "This tournament is for another build of the game.": "Dieses Turnier ist für einen anderen Build des Spiels.",
    "Tournament": "Turnier",
    "Tournament set": "Turnier-Set",
    "Tournament set vs {name}": "Turnier-Set gegen {name}",
    "Tournament {name} created.": "Turnier {name} angelegt.",
    "Tournament {name}: set {set} needs you ({why}). Report the result or reset it.": "Turnier {name}: Set {set} braucht dich ({why}). Trag das Ergebnis ein oder setze es zurück.",
    "Tournament {name}: {code}": "Turnier {name}: {code}",
    "Tournaments": "Turniere",
    "Winners final": "Winners-Finale",
    "Winners round {number}": "Winners-Runde {number}",
    "Winners semi-final": "Winners-Halbfinale",
    "Withdraw": "Zurückziehen",
    "Withdraw from {name}? You are out of the tournament.": "Von {name} zurückziehen? Dann bist du aus dem Turnier raus.",
    "Write the start time as HH:MM, e.g. 20:30.": "Schreib die Startzeit als HH:MM, z. B. 20:30.",
    "You are checked in.": "Du bist eingecheckt.",
    "You are in. Your next set is called here when its players are known.": "Du bist dabei. Dein nächstes Set wird hier aufgerufen, sobald seine Spieler feststehen.",
    "You are out of {name}.": "Du bist aus {name} ausgeschieden.",
    "You are out of {name}: {place}.": "Du bist aus {name} ausgeschieden: {place}.",
    "You are out of {name}: {why}.": "Du bist aus {name} raus: {why}.",
    "You are out: {why}.": "Du bist raus: {why}.",
    "You are signed up.": "Du bist angemeldet.",
    "You are signed up. Check in now, or you are not in the bracket.": "Du bist angemeldet. Checke jetzt ein, sonst bist du nicht im Turnierbaum.",
    "You did not check in for {name}; the tournament started without you.": "Du hast für {name} nicht eingecheckt; das Turnier hat ohne dich begonnen.",
    "You finished {place}.": "Du bist auf {place}.",
    "You left the tournament.": "Du hast das Turnier verlassen.",
    "You won the tournament {name}!": "Du hast das Turnier {name} gewonnen!",
    "Your next set: {set}.": "Dein nächstes Set: {set}.",
    "Your opponent did not show up: you win the set.": "Dein Gegner ist nicht gekommen: du gewinnst das Set.",
    "Your opponent is out of the tournament: you win the set.": "Dein Gegner ist aus dem Turnier raus: du gewinnst das Set.",
    "Your tournament set has no result; the organizer decides how it goes on.": "Dein Turnier-Set hat kein Ergebnis; der Organisator entscheidet, wie es weitergeht.",
    "Your tournament set is ready": "Dein Turnier-Set ist bereit",
    "accept within {seconds} s": "annehmen innerhalb von {seconds} s",
    "accepted -- waiting for {name}...": "angenommen -- warte auf {name}...",
    "best of {best}": "Best of {best}",
    "bye": "Freilos",
    "check-in from {time}": "Check-in ab {time}",
    "decided by the organizer": "vom Organisator entschieden",
    "did not show up": "nicht gekommen",
    "disqualified": "disqualifiziert",
    "disqualified by the organizer": "vom Organisator disqualifiziert",
    "ended {time}": "beendet {time}",
    "in 1 hour": "in 1 Stunde",
    "in 10 minutes": "in 10 Minuten",
    "in 12 hours": "in 12 Stunden",
    "in 15 minutes": "in 15 Minuten",
    "in 2 hours": "in 2 Stunden",
    "in 24 hours": "in 24 Stunden",
    "in 3 hours": "in 3 Stunden",
    "in 30 minutes": "in 30 Minuten",
    "in 5 minutes": "in 5 Minuten",
    "in 6 hours": "in 6 Stunden",
    "no-show": "nicht gekommen",
    "nobody": "niemand",
    "none yet": "noch keine",
    "not needed": "nicht nötig",
    "or at (HH:MM)": "oder um (HH:MM)",
    "organizer {name}": "Organisator {name}",
    "place {place}": "Platz {place}",
    "rated": "gewertet",
    "results disputed": "Ergebnisse umstritten",
    "started {time}": "gestartet {time}",
    "starts {time}": "startet {time}",
    "waiting": "offen",
    "withdrew": "zurückgezogen",
    "{format}, best of {best}": "{format}, Best of {best}",
    "{name} has accepted.": "{name} hat angenommen.",
    "{name} is not online yet.": "{name} ist noch nicht online.",
    "{name} wins": "{name} gewinnt",
    "{name} wins set {set}?": "{name} gewinnt Set {set}?",
    "{name}'s tournament": "Turnier von {name}",
    "{players} of {max} players": "{players} von {max} Spielern",
    "The organizer decided the set.": "Der Organisator hat das Set entschieden.",
    # ---- lobby/t5lobby/i18n_known.py: lobby/t5lobby/server/tournaments.py
    "tournaments need an account": "Turniere brauchen ein Konto",
    "no such tournament": "Dieses Turnier gibt es nicht",
    "only the server's organizers can create tournaments here": "Hier können nur die Organisatoren des Servers Turniere anlegen",
    "a tournament name is 3-40 characters": "Ein Turniername hat 3 bis 40 Zeichen",
    "the format is single or double elimination": "Das Format ist Single oder Double Elimination",
    "a set is first to 2 or first to 3 games": "Ein Set geht auf 2 oder 3 gewonnene Spiele",
    "the player limit is 8, 16, 32 or 64": "Die Spielergrenze ist 8, 16, 32 oder 64",
    "the check-in window is 0, 5, 10, 15, 30 or 60 minutes": "Der Check-in dauert 0, 5, 10, 15, 30 oder 60 Minuten",
    "seeding is random or by rating": "Die Setzliste ist zufällig oder nach Wertung",
    "that start time has passed": "Diese Startzeit ist schon vorbei",
    "a tournament starts within {days} days": "Ein Turnier startet innerhalb von {days} Tagen",
    "this server has as many tournaments as it takes; try again later": "Dieser Server hat schon so viele Turniere, wie er annimmt; versuch es später noch einmal",
    "you already run {count} tournaments; finish or cancel one first": "Du leitest schon {count} Turniere; beende oder sage erst eins ab",
    "update the launcher to play in tournaments": "Aktualisiere den Launcher, um bei Turnieren mitzuspielen",
    "sign-up for that tournament is closed": "Die Anmeldung für dieses Turnier ist geschlossen",
    "that tournament is played with another build of the game": "Dieses Turnier wird mit einem anderen Build des Spiels gespielt",
    "that tournament is full": "Dieses Turnier ist voll",
    "you are not in that tournament": "Du bist nicht in diesem Turnier",
    "that tournament is over": "Dieses Turnier ist vorbei",
    "check-in is not open": "Der Check-in ist nicht offen",
    "that tournament is not running": "Dieses Turnier läuft nicht",
    "that set is not yours to play": "Dieses Set ist nicht deins",
    "that set is not waiting for you": "Dieses Set wartet nicht auf dich",
    "only the organizer can do that": "Das kann nur der Organisator",
    "that tournament name is not allowed here":
        "Dieser Turniername ist hier nicht erlaubt",
    "this internet address runs as many tournaments as one organizer may; finish or cancel one first":
        "Von dieser Internetadresse laufen schon so viele Turniere, wie ein Organisator haben darf; beende oder sage erst eins ab",
    "the organizer took you off this tournament":
        "Der Organisator hat dich aus diesem Turnier genommen",
    "you play in that set yourself: a server tournament admin decides it (or cancel the tournament)":
        "Du spielst dieses Set selbst: Ein Turnier-Admin des Servers entscheidet es (oder sage das Turnier ab)",
    "that tournament has started already": "Dieses Turnier hat schon begonnen",
    "a tournament needs at least 2 players": "Ein Turnier braucht mindestens 2 Spieler",
    "no such player in that tournament": "Diesen Spieler gibt es in diesem Turnier nicht",
    "that player is out already": "Dieser Spieler ist schon ausgeschieden",
    "no such set": "Dieses Set gibt es nicht",
    "that set is decided; override it instead": "Dieses Set ist entschieden; überschreibe es stattdessen",
    "only a played set can be overridden": "Nur ein gespieltes Set kann überschrieben werden",
    "that set has not been played": "Dieses Set wurde noch nicht gespielt",
    "that set was a walkover": "Dieses Set war ein Freilos",
    "set {set} was already played from this result; reset it first": "Set {set} wurde mit diesem Ergebnis schon gespielt; setze erst das zurück",
    "finish your match first, then accept the tournament set": "Beende erst dein Match, dann nimm das Turnier-Set an",
    "finish your set first, then accept the tournament set": "Beende erst dein Set, dann nimm das Turnier-Set an",
    "you are in a tournament set; finish it first": "Du spielst ein Turnier-Set; beende es erst",
    "that player is playing a tournament set": "Dieser Spieler spielt gerade ein Turnier-Set",
    "your tournament set is ready; accept it first": "Dein Turnier-Set ist bereit; nimm es zuerst an",
    "that player has a tournament set to play": "Dieser Spieler muss ein Turnier-Set spielen",
    # ---- lobby/t5lobby/theme.py
    "Good connection": "Gute Verbindung",
    "Laggy connection": "Verbindung mit Lag",
    "OK connection": "Ordentliche Verbindung",
    "Ping not known yet": "Ping noch nicht bekannt",
    "sec": "Sek.",
    # ---- lobby/t5lobby/tk_tab.py
    "Leave set (counts as a loss)": "Set verlassen (zählt als Niederlage)",
    "Leave the ranked set": "Ranked-Set verlassen",
    "Leave this ranked set?\n\nLeaving a ranked set counts as losing it.":
        "Dieses Ranked-Set verlassen?\n\nWer ein Ranked-Set verlässt, hat es verloren.",
    "Rematch? (a new set)": "Rematch? (ein neues Set)",
    "in a room": "in einem Raum",
    "in lobby": "in der Lobby",
    "matching": "im Match-Aufbau",
    "searching": "sucht",
    "full": "voll",
    "open": "offen",
    "Result confirmed": "Ergebnis bestätigt",
    "Result recorded (your opponent did not report)": "Ergebnis gespeichert (dein Gegner hat nichts gemeldet)",
    "Match decided by forfeit": "Match durch Aufgabe entschieden",
    "Result decided by the games' state": "Ergebnis nach dem Stand der Spiele entschieden",
    "You and your opponent reported different results -- not counted":
        "Du und dein Gegner habt verschiedene Ergebnisse gemeldet -- zählt nicht",
    "No result": "Kein Ergebnis",
    "confirmed": "bestätigt",
    "forfeit": "Aufgabe",
    "one-sided": "einseitig",
    "disputed": "strittig",
    "resolved": "entschieden",
    "void": "ungültig",
    "draw": "Remis",
    "loss": "Niederlage",
    "win": "Sieg",
    "the two games went out of sync": "die Spiele liefen nicht mehr synchron",
    "too short to count": "zu kurz zum Zählen",
    "a game crashed": "ein Spiel ist abgestürzt",
    "the reports disagreed": "die Meldungen passten nicht zusammen",
    "left right away": "sofort verlassen",
    "a player left": "ein Spieler ist gegangen",
    "a player lost the connection": "ein Spieler hat die Verbindung verloren",
    "a player did not report": "ein Spieler hat nichts gemeldet",
    "the connection between the games failed": "die Verbindung der Spiele brach ab",
    "both players left": "beide Spieler sind gegangen",
    "no result in time": "kein Ergebnis rechtzeitig",
    "repeated crashes count as losses": "wiederholte Abstürze sind Niederlagen",
    "repeated early quits": "wiederholtes frühes Beenden",
    "repeated missing reports": "wiederholt fehlende Meldungen",
    "scores differed": "die Spielstände waren verschieden",
    "the fight ended without a winner": "der Kampf endete ohne Sieger",
    "Match declined.": "Match abgelehnt.",
    "Nobody accepted in time.": "Niemand hat rechtzeitig angenommen.",
    "Your opponent left.": "Dein Gegner ist gegangen.",
    "No UDP connection to the lobby server (firewall?).": "Keine UDP-Verbindung zum Lobby-Server (Firewall?).",
    "Could not connect the two PCs, not even through the relay.":
        "Die beiden PCs konnten nicht verbunden werden, auch nicht über das Relay.",
    "The lobby server's relay is full; try again in a moment.":
        "Das Relay des Lobby-Servers ist voll; versuche es gleich noch einmal.",
    "Challenge cancelled.": "Herausforderung zurückgezogen.",
    "Challenge declined.": "Herausforderung abgelehnt.",
    "Challenge expired.": "Herausforderung abgelaufen.",
    "direct": "direkt",
    "via the lobby server's relay": "über das Relay des Lobby-Servers",
    "via the relay server {name}": "über den Relay-Server {name}",
    "Lobby error: {error}": "Lobby-Fehler: {error}",
    "guest": "Gast",
    "Not connected. Ranked needs an account; guests play casual matches.":
        "Nicht verbunden. Ranked braucht ein Konto; Gäste spielen Casual-Matches.",
    "Passwords are only sent to servers on this PC / your network, or over an encrypted "
    "(TLS) connection.":
        "Passwörter gehen nur an Server auf diesem PC oder in deinem Netzwerk, oder über "
        "eine verschlüsselte (TLS-)Verbindung.",
    "Select a player and choose Profile, or double-click a player in the leaderboard.":
        "Wähle einen Spieler und dann Profil, oder doppelklicke auf einen Spieler in der Rangliste.",
    "{name} (guest, casual matches only)": "{name} (Gast, nur Casual-Matches)",
    "{record} this session": "{record} in dieser Sitzung",
    "rating {rating}": "Wertung {rating}",
    "main {character}": "Main {character}",
    "server ping {ms} ms": "Server-Ping {ms} ms",
    "encrypted": "verschlüsselt",
    "[Server: {notice}]": "[Server: {notice}]",
    "Server notice: {notice}": "Server-Hinweis: {notice}",
    "The game is not built.": "Das Spiel ist nicht gebaut.",
    "This game is the European version ({title_id}): it plays offline only. Online play needs the US version (NPUB30009) or the European Online edition.":
        "Dieses Spiel ist die europäische Version ({title_id}): Sie spielt nur offline. Online-Spiel braucht die US-Version (NPUB30009) oder die europäische Online-Ausgabe.",
    'Your game is the European version 01.00: offline only':
        'Dein Spiel ist die europäische Version 01.00: nur offline',
    "The European version ({title_id}) plays its offline modes but cannot go online. Online play needs the US version (NPUB30009) or the European Online edition, which play each other in 1.2.1.":
        "Die europäische Version ({title_id}) spielt ihre Offline-Modi, kann aber nicht online spielen. Online-Spiel braucht die US-Version (NPUB30009) oder die europäische Online-Ausgabe; diese spielen ab 1.2.1 gegeneinander.",
    "Build stamp: the game is {title_id}.":
        "Build-Stempel: das Spiel ist {title_id}.",
    "{id}  ({size} bytes) -- the European Online edition: it plays offline, and online against US and European Online players (1.2.1 crossplay).":
        "{id}  ({size} Bytes) -- die europäische Online-Ausgabe: Sie spielt offline, und online gegen US- und europäische Online-Spieler (Crossplay ab 1.2.1).",
    "Your package is the European Online edition (version {version})":
        "Dein Paket ist die europäische Online-Ausgabe (Version {version})",
    "Earlier versions of the launcher did not build it. This one does: choose the package and its license on the Build tab and press BUILD GAME. It plays offline, and online against US and European Online players.":
        "Frühere Versionen des Launchers haben sie nicht gebaut. Diese tut es: Wähle das Paket und seine Lizenz im Tab Build und drücke BUILD GAME. Sie spielt offline, und online gegen US- und europäische Online-Spieler.",
    "build.log: an earlier build refused the European Online edition (version {version}).":
        "build.log: ein früherer Build hat die europäische Online-Ausgabe (Version {version}) abgelehnt.",
    "Your game is the European Online edition":
        "Dein Spiel ist die europäische Online-Ausgabe",
    "The European Online edition ({title_id} version {version}) plays its offline modes, and online against players who have the US version or the European Online edition (1.2.1 crossplay).":
        "Die europäische Online-Ausgabe ({title_id} Version {version}) spielt ihre Offline-Modi, und online gegen Spieler mit der US-Version oder der europäischen Online-Ausgabe (Crossplay ab 1.2.1).",
    "Build stamp: the game is {title_id} version {version}.":
        "Build-Stempel: das Spiel ist {title_id} Version {version}.",
    "This Mac build has no online play. For a test match: tools/build_game.py --macos-online (docs/MACOS_ONLINE_TEST.md).":
        "Dieser Mac-Build hat kein Online-Spiel. Für ein Testmatch: tools/build_game.py --macos-online (docs/MACOS_ONLINE_TEST.md).",
    "Cannot read the build's identity: {error}": "Die Kennung des Builds lässt sich nicht lesen: {error}",
    "Enter a password (6 characters or more), or play as a guest.":
        "Gib ein Passwort ein (6 Zeichen oder mehr), oder spiele als Gast.",
    "Connecting to {server}...": "Verbinde mit {server}...",
    "Pick a character, then Ranked match (accounts) or Quick match.":
        "Wähle einen Charakter, dann Ranked-Match (mit Konto) oder Quick Match.",
    "Encrypted connection (TLS).": "Verschlüsselte Verbindung (TLS).",
    "(logged in with your saved login)": "(mit deiner gespeicherten Anmeldung angemeldet)",
    "In the lobby.": "In der Lobby.",
    "Your saved login has expired; log in with your password.":
        "Deine gespeicherte Anmeldung ist abgelaufen; melde dich mit deinem Passwort an.",
    "Create account": "Konto erstellen",
    "Type the password again:": "Gib das Passwort noch einmal ein:",
    "The two passwords differ.": "Die beiden Passwörter sind verschieden.",
    "Closing the running game for the online match...": "Schließe das laufende Spiel für das Online-Match...",
    "Also forget the saved login on this PC?\n\n(No = you are logged in automatically "
    "next time.)":
        "Auch die gespeicherte Anmeldung auf diesem PC vergessen?\n\n(Nein = du wirst beim "
        "nächsten Mal automatisch angemeldet.)",
    "Log out": "Abmelden",
    "Not connected.": "Nicht verbunden.",
    "Change password": "Passwort ändern",
    "Current password:": "Aktuelles Passwort:",
    "New password (6 characters or more):": "Neues Passwort (6 Zeichen oder mehr):",
    "New password again:": "Neues Passwort noch einmal:",
    "The two new passwords differ.": "Die beiden neuen Passwörter sind verschieden.",
    "Password changed. Saved logins on other PCs have ended.":
        "Passwort geändert. Gespeicherte Anmeldungen auf anderen PCs sind beendet.",
    "Recovery codes": "Wiederherstellungs-Codes",
    "Your password (the old codes stop working):": "Dein Passwort (die alten Codes gelten dann nicht mehr):",
    "Save recovery codes": "Wiederherstellungs-Codes speichern",
    "T5DR Online recovery codes for {name} on {server}":
        "T5DR Online Wiederherstellungs-Codes für {name} auf {server}",
    "Forgot password": "Passwort vergessen",
    "Account name:": "Kontoname:",
    "One of your recovery codes (XXXX-XXXX-XXXX):": "Einer deiner Wiederherstellungs-Codes (XXXX-XXXX-XXXX):",
    "Password reset. {count} recovery code(s) left. Log in with the new password.":
        "Passwort zurückgesetzt. Noch {count} Wiederherstellungs-Code(s) übrig. Melde dich "
        "mit dem neuen Passwort an.",
    "Server certificate": "Server-Zertifikat",
    "For a server with its own (self-signed) certificate: its SHA-256 fingerprint, from "
    "whoever runs it.\nEmpty = no pinning (use tls://host:port for a server with a "
    "normal certificate).":
        "Für einen Server mit eigenem (selbst signiertem) Zertifikat: sein "
        "SHA-256-Fingerabdruck, von dem, der ihn betreibt.\nLeer = kein Pinning (nimm "
        "tls://host:port für einen Server mit normalem Zertifikat).",
    "Searching for an opponent...": "Suche einen Gegner...",
    "Searching for an opponent (ranked: similar rank and a good connection, strict: "
    "within 150 rating points -- this can take a while)...":
        "Suche einen Gegner (Ranked: ähnlicher Rang und gute Verbindung, streng: innerhalb "
        "von 150 Wertungspunkten -- das kann dauern)...",
    "Searching for an opponent (ranked: similar rank and a good connection)...":
        "Suche einen Gegner (Ranked: ähnlicher Rang und gute Verbindung)...",
    "Select a room first.": "Wähle zuerst einen Raum.",
    "Select an opponent in the list first.": "Wähle zuerst in der Liste einen Gegner.",
    "Challenge sent.": "Herausforderung gesendet.",
    "Challenge sent": "Herausforderung gesendet",
    "Blocked players": "Blockierte Spieler",
    "You are never matched with these players (ranked, quick matches, rooms, challenges, "
    "rematches). They are not told. Accounts stay blocked; a guest is blocked until you "
    "log out.":
        "Du wirst mit diesen Spielern nie zusammengebracht (Ranked, Quick Match, Räume, "
        "Herausforderungen, Rematches). Sie erfahren es nicht. Konten bleiben blockiert; ein "
        "Gast ist blockiert, bis du dich abmeldest.",
    "Unblocked {name}.": "{name} ist nicht mehr blockiert.",
    "Unblock": "Freigeben",
    "Block player": "Spieler blockieren",
    "Block {name}?\n\nYou will not be matched with them again. They are not told. You "
    "can unblock them under \"Blocked players...\".":
        "{name} blockieren?\n\nDu wirst nicht mehr mit diesem Spieler zusammengebracht. Er "
        "erfährt es nicht. Du kannst die Sperre unter „Blockierte Spieler...“ aufheben.",
    "Blocked {name}. You will not be matched again.": "{name} blockiert. Ihr werdet nicht mehr zusammengebracht.",
    "you": "du",
    "{name} -- {rank}": "{name} -- {rank}",
    "Rating {rating} +/- {rd}": "Wertung {rating} +/- {rd}",
    "(provisional)": "(vorläufig)",
    "#{place} on the leaderboard": "Platz {place} in der Rangliste",
    "Record {record}": "Bilanz {record}",
    "Played {games}: {wins} won, {losses} lost, win rate {rate} %": "Gespielt {games}: {wins} gewonnen, {losses} verloren, Siegquote {rate} %",
    "Ranked {games}, {rate} % won": "Ranked {games}, {rate} % gewonnen",
    "Casual {games}, {rate} % won": "Casual {games}, {rate} % gewonnen",
    "Stats": "Statistik",
    "Community stats": "Community-Statistik",
    "Accounts": "Konten",
    "Matches": "Matches",
    "Ranked matches": "Ranked-Matches",
    "Last 24 hours": "Letzte 24 Stunden",
    "{matches} matches, {players} players": "{matches} Matches, {players} Spieler",
    "as of {when}": "Stand {when}",
    "All": "Alle",
    "Fighter": "Kämpfer",
    "Wins": "Siege",
    "Win rate": "Siegquote",
    "Picked": "Gewählt",
    "No numbers yet.": "Noch keine Zahlen.",
    "This lobby server has no stats page yet (it comes with server 1.1.5).":
        "Dieser Lobby-Server hat noch keine Statistik (sie kommt mit Server 1.1.5).",
    "Win rate per match; a mirror match counts as one win and one loss. Grey: fewer than {count} matches, not much to go on yet. Click a column to sort.":
        "Siegquote pro Match; ein Spiegelmatch zählt als ein Sieg und eine Niederlage. Grau: weniger als {count} Matches, noch wenig aussagekräftig. Zum Sortieren auf eine Spalte klicken.",
    "ranked matches {count}": "Ranked-Matches {count}",
    "highest rank {rank}": "höchster Rang {rank}",
    "Characters: {list}": "Charaktere: {list}",
    "Matches without result caused in the last 24 h: {count}":
        "Durch dich verursachte Matches ohne Ergebnis in den letzten 24 h: {count}",
    "Recovery codes left: {count}": "Übrige Wiederherstellungs-Codes: {count}",
    "{you} vs {opponent}": "{you} vs {opponent}",
    "casual": "Casual",
    "Opponent: {name} ({rank}, {rating})": "Gegner: {name} ({rank}, {rating})",
    "RANKED": "RANKED",
    "rematch": "Rematch",
    "{name} ({rank}) challenges you": "{name} ({rank}) fordert dich heraus",
    "Accept": "Annehmen",
    "Decline": "Ablehnen",
    "Challenge {state}.": "Herausforderung {state}.",
    "connecting...": "verbinde...",
    "Your opponent accepted.": "Dein Gegner hat angenommen.",
    "Match cancelled ({reason}).": "Match abgebrochen ({reason}).",
    "Ranked match vs {name}": "Ranked-Match gegen {name}",
    "Casual match vs {name}": "Casual-Match gegen {name}",
    "{p1} vs {p2}": "{p1} vs {p2}",
    "ping {ms} ms ({how}), input delay {frames} frames ({delay_ms} ms)":
        "Ping {ms} ms ({how}), Input-Delay {frames} Frames ({delay_ms} ms)",
    "Lost the lobby connection -- reconnecting (your match goes on)...":
        "Verbindung zur Lobby verloren -- verbinde neu (dein Match läuft weiter)...",
    "Reconnected to the lobby.": "Wieder mit der Lobby verbunden.",
    "Lost the lobby connection: {reason}": "Verbindung zur Lobby verloren: {reason}",
    "Lost the connection to the lobby server.": "Verbindung zum Lobby-Server verloren.",
    "Removed from the lobby: {reason}": "Aus der Lobby entfernt: {reason}",
    "The game closed. How did the match against {opponent} end?":
        "Das Spiel wurde geschlossen. Wie ist das Match gegen {opponent} ausgegangen?",
    "I won": "Ich habe gewonnen",
    "I lost": "Ich habe verloren",
    "Draw": "Unentschieden",
    "I quit": "Ich habe aufgegeben",
    "{opponent} wants a rematch": "{opponent} will ein Rematch",
    "Rematch": "Rematch",
    "No thanks": "Nein danke",
    "Result sent; waiting for your opponent's report...": "Ergebnis gesendet; warte auf die Meldung deines Gegners...",
    "Rematch offered; waiting for your opponent...": "Rematch angeboten; warte auf deinen Gegner...",
    "(other version)": "(andere Version)",
    "other version": "andere Version",
    "ranked": "ranked",
    "Searching... ({ranked} in the ranked queue, {quick} quick)":
        "Suche... ({ranked} in der Ranked-Suche, {quick} bei Quick Match)",
    "ping about {ms} ms (estimated; measured directly once you both accept)":
        "Ping etwa {ms} ms (geschätzt; direkt gemessen, sobald ihr beide annehmt)",
    "ping not known yet": "Ping noch nicht bekannt",
    "Opponent found": "Gegner gefunden",
    "accept within {seconds} s?": "innerhalb von {seconds} s annehmen?",
    "waiting for the opponent...": "warte auf den Gegner...",
    "Lag check: {text}": "Lag-Check: {text}",
    "You left after the lag check. No penalty, no rating change.":
        "Du bist nach dem Lag-Check gegangen. Keine Strafe, keine Änderung der Wertung.",
    "Your opponent left after the lag check. No penalty for anyone.":
        "Dein Gegner ist nach dem Lag-Check gegangen. Für keinen von euch gibt es eine "
        "Strafe.",
    "Your opponent left. The set is over.": "Dein Gegner ist gegangen. Das Set ist vorbei.",
    "Rematch {name}": "Rematch mit {name}",
    "Next game": "Nächstes Spiel",
    "Leave": "Verlassen",
    "Block {name}": "{name} blockieren",
    "Leave: too laggy": "Verlassen: zu laggy",
    "You lost.": "Du hast verloren.",
    "You won.": "Du hast gewonnen.",
    "rating {rating} ({delta})": "Wertung {rating} ({delta})",
    "PROMOTED to {rank}!": "AUFGESTIEGEN zu {rank}!",
    "demoted to {rank}": "abgestiegen zu {rank}",
    "placed at {rank}": "eingestuft als {rank}",
    "placement {done}/{total}": "Platzierung {done}/{total}",
    "your opponent": "dein Gegner",
    "Rematch?": "Rematch?",
    "Controller off.": "Controller aus.",
    "No controller found.": "Kein Controller gefunden.",
    "Controller: {summary}": "Controller: {summary}",
    "Cannot start the lobby server: {error}": "Der Lobby-Server lässt sich nicht starten: {error}",
    "Stop hosting": "Hosten beenden",
    "Starting a lobby server on this PC and asking the router to forward its ports...":
        "Starte einen Lobby-Server auf diesem PC und bitte den Router, seine Ports "
        "weiterzuleiten...",
    "Starting a lobby server on this PC...": "Starte einen Lobby-Server auf diesem PC...",
    "<your public IP>": "<deine öffentliche IP>",
    "Hosting. Friends paste this as their Server (copied to the clipboard):\n  {share}":
        "Du hostest. Deine Freunde tragen das als ihren Server ein (in die Zwischenablage "
        "kopiert):\n  {share}",
    "\n  same network: {lan}": "\n  im selben Netzwerk: {lan}",
    "\n  Forward TCP+UDP 7781 and UDP 7782 on your router (or tick 'Open router ports').":
        "\n  Leite TCP+UDP 7781 und UDP 7782 an deinem Router weiter (oder setze den Haken "
        "bei „Router-Ports öffnen“).",
    "Hosting a lobby on this PC. Log in to join it yourself.":
        "Eine Lobby läuft auf diesem PC. Melde dich an, um selbst beizutreten.",
    "Hosting failed: {message}": "Hosten fehlgeschlagen: {message}",
    "Host for friends": "Für Freunde hosten",
    "The lobby server stopped (exit code {code}); see its log in {folder}.":
        "Der Lobby-Server wurde beendet (Exit-Code {code}); sein Log liegt in {folder}.",
    "Stopped hosting.": "Hosten beendet.",
    # in-game character select (branch ingame-select)
    "Pick your fighter in the game ({secs} s; Select = random; no pick = the character set here).":
        "Wähle deinen Kämpfer im Spiel ({secs} s; Select = zufällig; ohne Wahl der hier eingestellte Charakter).",
    "Waiting for your opponent to pick...": "Warte auf die Wahl deines Gegners...",
    "Ranked match (accounts) or Quick match; then pick your fighter in the game (Select = random). The character here is used when you do not pick in time.":
        "Ranked Match (Konten) oder Quick Match; dann wählst du deinen Kämpfer im Spiel (Select = zufällig). Der Charakter hier gilt, wenn du nicht rechtzeitig wählst.",
    "pick your fighter in the game ({secs} s)": "Kämpfer im Spiel wählen ({secs} s)",
    "(locked for this ranked set)": "(fest für dieses Ranked-Set)",
    "Pick your fighter in the game": "Wähle deinen Kämpfer im Spiel",
    "Your opponent is picking": "Dein Gegner wählt",
    # ---- lobby/t5lobby/tk_views.py
    "Rank": "Rang",
    "Rating": "Wertung",
    "Record": "Bilanz",
    "Main": "Main",
    "Ping": "Ping",
    "Room": "Raum",
    "Status": "Status",
    "Owner": "Ersteller",
    "Place": "Platz",
    "State": "Zustand",
    "When": "Wann",
    "Characters": "Charaktere",
    "Opponent": "Gegner",
    "Result": "Ergebnis",
    "Score": "Runden",
    "Check the server address and your internet connection, then try again.":
        "Prüfe die Server-Adresse und deine Internetverbindung und versuche es dann noch "
        "einmal.",
    "Check your internet connection, then try again.":
        "Prüfe deine Internetverbindung und versuche es dann noch einmal.",
    "The server is slow or gone; try again in a minute.":
        "Der Server ist langsam oder weg; versuche es in einer Minute noch einmal.",
    "Log in again.": "Melde dich noch einmal an.",
    "Ask whoever runs the server for its current fingerprint (\"Server certificate...\").":
        "Frage den Betreiber des Servers nach dem aktuellen Fingerabdruck "
        "(„Server-Zertifikat...“).",
    "Check the spelling, or use \"Forgot password...\".":
        "Prüfe die Schreibweise, oder nutze „Passwort vergessen...“.",
    "Check the name and the code; each code works once.": "Prüfe den Namen und den Code; jeder Code gilt nur einmal.",
    "Pick another name, or wait a minute if that was you.":
        "Nimm einen anderen Namen, oder warte eine Minute, falls du das warst.",
    "Log in with that account's password, or pick another name.":
        "Melde dich mit dem Passwort dieses Kontos an, oder nimm einen anderen Namen.",
    "Pick another name.": "Nimm einen anderen Namen.",
    "Update the game to the release this server asks for.":
        "Aktualisiere das Spiel auf das Release, das dieser Server verlangt.",
    "You both need the same release of the game.": "Ihr braucht beide dasselbe Release des Spiels.",
    "Update the launcher to the newest release.": "Aktualisiere den Launcher auf das neueste Release.",
    "Create an account (free) to play ranked.": "Erstelle ein (kostenloses) Konto, um Ranked zu spielen.",
    "Pick another room or create your own.": "Wähle einen anderen Raum oder erstelle einen eigenen.",
    "Log in with your password.": "Melde dich mit deinem Passwort an.",
    "Build the game on the Build tab first.": "Baue das Spiel zuerst im Reiter Bauen.",
    "Allow T5DR Online through the Windows firewall, then search again.":
        "Erlaube T5DR Online in der Windows-Firewall und suche dann noch einmal.",
    "Try again; if it keeps failing, check your firewall or router.":
        "Versuche es noch einmal; klappt es weiter nicht, prüfe deine Firewall oder deinen "
        "Router.",
    "Log in again; your settings are kept.": "Melde dich noch einmal an; deine Einstellungen bleiben erhalten.",
    "Type the same password twice.": "Gib zweimal dasselbe Passwort ein.",
    "Find a new opponent.": "Suche einen neuen Gegner.",
    "Check the Play offline tab: does the game start there?":
        "Sieh im Reiter Offline spielen nach: Startet das Spiel dort?",
    "Against other players over the internet. Log in or play as a guest; the game starts "
    "by itself, straight into the fight, and the result comes back here.":
        "Gegen andere Spieler über das Internet. Melde dich an oder spiele als Gast; das "
        "Spiel startet von selbst, direkt im Kampf, und das Ergebnis kommt hierher zurück.",
    "Server": "Server",
    "Server certificate...": "Server-Zertifikat...",
    "Name": "Name",
    "Log in": "Anmelden",
    "Password": "Passwort",
    "Password again": "Passwort noch einmal",
    "Name: 2 to 16 letters, digits, spaces or _-.[]()!?":
        "Name: 2 bis 16 Buchstaben, Ziffern, Leerzeichen oder _-.[]()!?",
    "Password: 6 to 128 characters": "Passwort: 6 bis 128 Zeichen",
    "Both passwords the same": "Beide Passwörter gleich",
    "You get recovery codes once: the only way back in if you forget the password":
        "Du bekommst die Wiederherstellungs-Codes einmal: der einzige Weg zurück, wenn du "
        "das Passwort vergisst",
    "Remember me": "Angemeldet bleiben",
    "Forgot password...": "Passwort vergessen...",
    "Casual matches with the name above, no account and no password. Ranked matches, the "
    "leaderboard and your match history need an account.":
        "Casual-Matches mit dem Namen oben, ohne Konto und ohne Passwort. Ranked-Matches, "
        "die Rangliste und dein Match-Verlauf brauchen ein Konto.",
    "Play as guest": "Als Gast spielen",
    "Runs a lobby on this PC. Your friends type the address it shows into their Server "
    "box.":
        "Startet eine Lobby auf diesem PC. Deine Freunde tragen die Adresse, die sie zeigt, "
        "in ihr Server-Feld ein.",
    "Open router ports (UPnP)": "Router-Ports öffnen (UPnP)",
    "How it works": "So geht es",
    "Quick match (casual) or Ranked match (account).": "Quick Match (Casual) oder Ranked-Match (mit Konto).",
    "An opponent is found: accept within 15 seconds.": "Ein Gegner wird gefunden: Nimm innerhalb von 15 Sekunden an.",
    "The game opens straight into the fight.": "Das Spiel öffnet sich direkt im Kampf.",
    "The result comes back here: rematch or next game.":
        "Das Ergebnis kommt hierher zurück: Rematch oder nächstes Spiel.",
    "With a controller: A accepts, B declines.": "Mit Controller: A nimmt an, B lehnt ab.",
    "Online nobody can pause the fight: Start does not open the pause menu.":
        "Online kann niemand den Kampf pausieren: Start öffnet kein Pausenmenü.",
    "Intros are skipped by themselves; the replay after a round once both players have pressed Start.":
        "Intros werden von selbst übersprungen, die Wiederholung nach einer Runde, sobald beide Spieler Start gedrückt haben.",
    "Lobby": "Lobby",
    "Leaderboard": "Rangliste",
    "Profile": "Profil",
    "My profile": "Mein Profil",
    "Find an opponent online": "Gegner online finden",
    "Character": "Charakter",
    "Choose your fighter": "Wähle deinen Kämpfer",
    "{star} your main: {character}": "{star} dein Main: {character}",
    "Arrow keys move, Enter picks, Esc closes. With a controller: Cross / A picks, Circle / B closes.":
        "Pfeiltasten bewegen, Enter wählt, Esc schließt. Mit Controller: Kreuz / A wählt, Kreis / B schließt.",
    "Locked for this ranked set": "Für dieses Ranked-Set gesperrt",
    "Ranked match": "Ranked-Match",
    "Quick match": "Quick Match",
    "Casual: the lowest ping first": "Casual: der niedrigste Ping zuerst",
    "Strict (ranked: +-150 rating)": "Streng (Ranked: +-150 Wertung)",
    "Searching": "Suche",
    "Looking for an opponent": "Suche einen Gegner",
    "Searching for": "Suche seit",
    "Stop searching": "Suche beenden",
    "In match": "Im Match",
    "CASUAL": "CASUAL",
    "Input delay": "Input-Delay",
    "Connection": "Verbindung",
    "Players online": "Spieler online",
    "Challenge": "Herausfordern",
    "Rooms": "Räume",
    "Create room": "Raum erstellen",
    "Join room": "Raum beitreten",
    "Leave room": "Raum verlassen",
    "Chat": "Chat",
    "Send": "Senden",
    "Still sending the last message...": "Die letzte Nachricht wird noch gesendet...",
    "Not confirmed: the line may already be in the chat. Send it again only if it is missing.": "Nicht bestätigt: Die Zeile steht vielleicht schon im Chat. Nur erneut senden, wenn sie fehlt.",
    "Refresh": "Aktualisieren",
    "Order: rating minus twice its uncertainty (a few matches are needed to climb). '?' "
    "= provisional.":
        "Reihenfolge: Wertung minus das Doppelte der Unsicherheit (ein paar Matches sind "
        "nötig, um aufzusteigen). „?“ = vorläufig.",
    "Your account": "Dein Konto",
    "Blocked players...": "Blockierte Spieler...",
    "Change password...": "Passwort ändern...",
    "New recovery codes...": "Neue Wiederherstellungs-Codes...",
    "Dismiss": "Ausblenden",
    "Use a controller here": "Controller hier benutzen",
    "none open": "keiner offen",
    "Nobody else is online right now. Ranked match and Quick match keep looking until someone comes.":
        "Gerade ist sonst niemand online. Ranked-Match und Quick Match suchen weiter, bis jemand kommt.",
    "No rooms open. Create one: friends can join it and play in turn.":
        "Keine Räume offen. Mach einen auf: Freunde können beitreten und abwechselnd spielen.",
    "Nobody has a ranked result yet. Win a ranked set to be the first.":
        "Noch hat niemand ein Ranked-Ergebnis. Gewinn ein Ranked-Set und sei der Erste.",
    "In your room “{name}”. Waiting for a second player...":
        "In deinem Raum „{name}“. Warte auf einen zweiten Spieler...",
    "In the room “{name}”. The match starts when you are both ready.":
        "Im Raum „{name}“. Das Match startet, wenn ihr beide bereit seid.",
    "Hosting. Friends type this as their Server:\n{share}":
        "Du hostest. Deine Freunde tragen das als ihren Server ein:\n{share}",
    "Same network: {lan}": "Im selben Netzwerk: {lan}",
    "Guest · casual matches": "Gast · Casual-Matches",
    "Rating {rating}  ·  {record}": "Wertung {rating}  ·  {record}",
    "Main: {character}": "Main: {character}",
    "Server ping {ms} ms": "Server-Ping {ms} ms",
    "Create an account to play ranked": "Erstelle ein Konto, um Ranked zu spielen",
    "Rated: close to your rank, good connection": "Gewertet: nah an deinem Rang, gute Verbindung",
    "Similar rank and a good connection, strict: within 150 rating points (this can take "
    "a while).":
        "Ähnlicher Rang und gute Verbindung, streng: innerhalb von 150 Wertungspunkten (das "
        "kann dauern).",
    "Similar rank and a good connection.": "Ähnlicher Rang und gute Verbindung.",
    "You play {fighter}, costume {n}: chosen here, not in the game.":
        "Du spielst {fighter}, Kostüm {n}: hier gewählt, nicht im Spiel.",
    "You play a random fighter: chosen here, not in the game.":
        "Du spielst einen zufälligen Kämpfer: hier gewählt, nicht im Spiel.",
    "The opponent with the lowest ping first.": "Zuerst der Gegner mit dem niedrigsten Ping.",
    "{ranked} in the ranked queue  ·  {quick} in quick match":
        "{ranked} in der Ranked-Suche  ·  {quick} bei Quick Match",
    "Character select": "Charakterwahl",
    "Stage select": "Stage-Wahl",
    "Match over": "Match vorbei",
    "Waiting for the next match": "Warte auf das nächste Match",
    "Your game is running": "Dein Spiel läuft",
    "Starting the game...": "Das Spiel startet...",
    "Waiting for the game...": "Warte auf das Spiel...",
    "vs your opponent": "gegen deinen Gegner",
    "vs {name}": "gegen {name}",
    "{count} frame  ({ms} ms)": "{count} Frame  ({ms} ms)",
    "{count} frames  ({ms} ms)": "{count} Frames  ({ms} ms)",
    "Direct": "Direkt",
    "Local network": "Lokales Netzwerk",
    "Relay (lobby server)": "Relay (Lobby-Server)",
    "Relay ({name})": "Relay ({name})",
    "Guest": "Gast",
    "{rank}  ·  rating {rating}": "{rank}  ·  Wertung {rating}",
    "SET · GAME {game}": "SET · SPIEL {game}",
    "Opponent hidden": "Gegner verborgen",
    "Name and side are shown once you both accept.": "Name und Seite werden gezeigt, sobald ihr beide annehmt.",
    "(estimated before you connect)": "(geschätzt, bevor ihr verbunden seid)",
    "(measured in your last match together)": "(gemessen in eurem letzten Match)",
    "ping {ms} ms (measured in your last match together)": "Ping {ms} ms (gemessen in eurem letzten Match)",
    "probably a direct connection": "wahrscheinlich eine direkte Verbindung",
    "probably over the local network": "wahrscheinlich über das lokale Netzwerk",
    "probably through a relay server": "wahrscheinlich über einen Relay-Server",
    "Accepted. Waiting for your opponent...": "Angenommen. Warte auf deinen Gegner...",
    "Match ready": "Match bereit",
    "Connecting the two games...": "Verbinde die beiden Spiele...",
    "wants to play you. Accept to start the match.": "will gegen dich spielen. Nimm an, um das Match zu starten.",
    "YOU WIN": "SIEG",
    "YOU LOSE": "NIEDERLAGE",
    "DRAW": "UNENTSCHIEDEN",
    "MATCH OVER": "MATCH VORBEI",
    "NO CONTEST": "KEINE WERTUNG",
    "Casual match": "Casual-Match",
    "ROUNDS  (P1 – P2)": "RUNDEN  (P1 – P2)",
    "ROUNDS  (YOU – THEM)": "RUNDEN  (DU – GEGNER)",
    "GAMES  (YOU – THEM)": "SPIELE  (DU – GEGNER)",
    "SET WON": "SET GEWONNEN",
    "The game waits here for your next match: Rematch, Next game or Leave.":
        "Das Spiel wartet hier auf dein nächstes Match: Rematch, Nächstes Spiel oder Verlassen.",
    "SET LOST": "SET VERLOREN",
    "Ranked set": "Ranked-Set",
    "Ranked set vs {name}": "Ranked-Set gegen {name}",
    "RANKED SET · BEST OF {best}": "RANKED-SET · BEST OF {best}",
    "Game {number} of {best} starts in": "Spiel {number} von {best} startet in",
    "Game {number} of {best} again (no winner), starts in":
        "Spiel {number} von {best} noch einmal (kein Sieger), startet in",
    "Rating {rating}": "Wertung {rating}",
    "PROMOTED": "AUFGESTIEGEN",
    "DEMOTED": "ABGESTIEGEN",
    "PLACED": "EINGESTUFT",
    "Placement match {done} of {total}": "Platzierungsmatch {done} von {total}",
    "Lag check": "Lag-Check",
    "Rematch offered. Waiting for {opp}...": "Rematch angeboten. Warte auf {opp}...",
    "Back to the lobby": "Zurück zur Lobby",
    "New recovery codes": "Neue Wiederherstellungs-Codes",
    "Your account is ready": "Dein Konto ist fertig",
    "These codes are the only way back into your account if you forget the password "
    "(there is no e-mail). Each code works once. Write them down or save them somewhere "
    "safe -- they are not shown again.":
        "Diese Codes sind der einzige Weg zurück in dein Konto, wenn du das Passwort "
        "vergisst (es gibt keine E-Mail). Jeder Code gilt nur einmal. Schreibe sie auf oder "
        "speichere sie an einem sicheren Ort -- sie werden nicht noch einmal angezeigt.",
    "Save to a file...": "In Datei speichern...",
    "I have saved them": "Ich habe sie gespeichert",
    # ---- friends (tk_tab.py, tk_views.py)
    "Request": "Anfrage",
    "Friends": "Freunde",
    "Invite to a match": "Zum Match einladen",
    "Invite to my room": "In den Raum einladen",
    "Invite in {seconds} s": "Einladen in {seconds} s",
    "Remove": "Entfernen",
    "Invite a friend who is online: one click on their side starts a casual match, or brings them into your room.":
        "Lade einen Freund ein, der online ist: Ein Klick auf seiner Seite startet ein Casual-Match oder holt ihn "
        "in deinen Raum.",
    "Add a friend": "Freund hinzufügen",
    "Send request": "Anfrage senden",
    "Their account name. They become your friend when they accept.":
        "Sein Kontoname. Ihr seid Freunde, sobald er annimmt.",
    "Requests": "Anfragen",
    "Take back": "Zurückziehen",
    "Invite from a friend": "Einladung von einem Freund",
    "invites you to the room “{room}”. Accept to join it; the match starts at once.":
        "lädt dich in den Raum „{room}“ ein. Nimm an, um beizutreten; das Match startet sofort.",
    "invites you to a casual match. Accept to start it.":
        "lädt dich zu einem Casual-Match ein. Nimm an, um es zu starten.",
    "Check the spelling: friends are added by their account name.":
        "Prüfe die Schreibweise: Freunde werden mit ihrem Kontonamen hinzugefügt.",
    "in a match": "im Match",
    "offline": "offline",
    "older launcher: no invites": "älterer Launcher: keine Einladungen",
    "Friends ({count})": "Freunde ({count})",
    "offline, last seen {when}": "offline, zuletzt gesehen {when}",
    "Friends need an account. Log in with one to add friends and invite them.":
        "Freunde brauchen ein Konto. Melde dich mit einem an, um Freunde hinzuzufügen und einzuladen.",
    "This lobby server has no friends list (it needs version 1.1.2 or newer).":
        "Dieser Lobby-Server hat keine Freundesliste (dafür braucht er Version 1.1.2 oder neuer).",
    "wants to be your friend": "möchte dein Freund sein",
    "asked: waiting for an answer": "wartet auf Antwort",
    "{online} online · {count} of {max}": "{online} online · {count} von {max}",
    "Your friends see when you are online. Invite one who is online to play.":
        "Deine Freunde sehen, wann du online bist. Lade einen ein, der online ist, um zu spielen.",
    "No friends yet. Add one by account name: they become your friend when they accept.":
        "Noch keine Freunde. Füge einen mit seinem Kontonamen hinzu: Ihr seid Freunde, sobald er annimmt.",
    "Cancel the invite": "Einladung zurückziehen",
    "You and {name} are friends now.": "Du und {name} seid jetzt Freunde.",
    "Friend request sent to {name}. They become your friend when they accept.":
        "Freundschaftsanfrage an {name} gesendet. Ihr seid Freunde, sobald sie angenommen ist.",
    "Request from {name} declined.": "Anfrage von {name} abgelehnt.",
    "Request to {name} taken back.": "Anfrage an {name} zurückgezogen.",
    "Remove friend": "Freund entfernen",
    "Remove {name} from your friends?\n\nYou can ask again later; they have to accept again.":
        "{name} aus deinen Freunden entfernen?\n\nDu kannst später wieder anfragen; die Anfrage muss dann wieder "
        "angenommen werden.",
    "{name} is no longer your friend.": "{name} ist nicht mehr dein Freund.",
    "Select a friend in the list first.": "Wähle zuerst einen Freund in der Liste.",
    "Invite sent to {name}; waiting for an answer ({seconds} s)...":
        "Einladung an {name} gesendet; warte auf eine Antwort ({seconds} s)...",
    "{name} ({rank}) invites you to the room “{room}”": "{name} ({rank}) lädt dich in den Raum „{room}“ ein",
    "{name} ({rank}) invites you to a casual match": "{name} ({rank}) lädt dich zu einem Casual-Match ein",
    "The invite from {name} ran out.": "Die Einladung von {name} ist abgelaufen.",
    "The invite from {name} ended.": "Die Einladung von {name} ist beendet.",
    "{name} declined your invite.": "{name} hat deine Einladung abgelehnt.",
    "{name} did not answer your invite.": "{name} hat auf deine Einladung nicht geantwortet.",
    "The invite to {name} ended.": "Die Einladung an {name} ist beendet.",
    "{name} wants to be your friend: see the Friends tab.":
        "{name} möchte dein Freund sein: siehe den Reiter Freunde.",
    "{name} accepted your friend request.": "{name} hat deine Freundschaftsanfrage angenommen.",
    "{name} declined your friend request.": "{name} hat deine Freundschaftsanfrage abgelehnt.",

    # ---- launcher/replays_ui.py, launcher/t5dr_launcher.pyw (Replays tab)
    "Replays": "Replays",
    "Every online match is saved here. Watch plays it back in the game exactly as it was played: the same "
    "inputs frame by frame, checked against the live match while it plays.":
        "Jedes Online-Match wird hier gespeichert. Ansehen spielt es im Spiel genau so ab, wie es gespielt "
        "wurde: dieselben Eingaben Bild für Bild, während des Abspielens mit dem Live-Match verglichen.",
    "Date": "Datum",
    "Fighters": "Kämpfer",
    "Netcode": "Netcode",
    "WATCH": "ANSEHEN",
    "Stop replay": "Replay stoppen",
    "Delete": "Löschen",
    "Open replays folder": "Replay-Ordner öffnen",
    "Save online matches as replays": "Online-Matches als Replays speichern",
    "Watch replay": "Replay ansehen",
    "{count} of these matches have a replay on this PC ({mark}). Select one to watch it.":
        "{count} dieser Matches haben ein Replay auf diesem PC ({mark}). Wähle eins, um es anzusehen.",
    "None of these matches has a replay on this PC (replays are saved on the PC that played, while \"Save online matches as replays\" is on).":
        "Keins dieser Matches hat ein Replay auf diesem PC (Replays werden auf dem PC gespeichert, der gespielt hat, solange „Online-Matches als Replays speichern“ an ist).",
    "No replay of this match on this PC.": "Kein Replay dieses Matches auf diesem PC.",
    "{fighters}, saved on this PC.": "{fighters}, auf diesem PC gespeichert.",
    "This replay is no longer on this PC.": "Dieses Replay ist nicht mehr auf diesem PC.",
    "Keep the players' names in replays": "Die Namen der Spieler in Replays behalten",
    "Rollback": "Rollback",
    "Lockstep": "Lockstep",
    "(name not saved)": "(Name nicht gespeichert)",
    "{matches} match(es) in {files} file(s) in {folder}": "{matches} Match(es) in {files} Datei(en) in {folder}",
    "No replays yet. Play an online match: it is saved here.":
        "Noch keine Replays. Spiel ein Online-Match: es wird hier gespeichert.",
    "not finished": "nicht beendet",
    "won {mine}-{theirs}": "gewonnen {mine}-{theirs}",
    "lost {mine}-{theirs}": "verloren {mine}-{theirs}",
    "Close the running game first (Stop game on the Play tab).":
        "Schließ zuerst das laufende Spiel (Spiel stoppen im Tab Offline spielen).",
    "Build the game first (Build tab).": "Bau zuerst das Spiel (Tab Build).",
    "This replay cannot be played: {why}": "Dieses Replay lässt sich nicht abspielen: {why}",
    "Recorded with another version of the game: it may not play back the same.":
        "Mit einer anderen Version des Spiels aufgenommen: es läuft vielleicht nicht gleich ab.",
    "Playing {fighters} ({when})...": "Spiele {fighters} ab ({when})...",
    "The replay ended before the end of the match.": "Das Replay endete vor dem Ende des Matches.",
    "Replay over: identical to the live match ({checks} checks, same result).":
        "Replay zu Ende: identisch mit dem Live-Match ({checks} Prüfungen, gleiches Ergebnis).",
    "Replay over, but it went a different way from frame {frame} on (the game or its version differs from "
    "the one that played it).":
        "Replay zu Ende, aber ab Bild {frame} lief es anders (das Spiel oder seine Version ist nicht die, mit "
        "der gespielt wurde).",
    "Replay over.": "Replay zu Ende.",
    "Delete this replay file? It holds {n} match(es) against the same opponent.":
        "Diese Replay-Datei löschen? Sie enthält {n} Match(es) gegen denselben Gegner.",
    # ---- lobby/t5lobby/tk_spectate.py, server/spectating.py, launcher Settings (spectating live matches)
    "Spectators":
        "Zuschauer",
    "Friends and room visitors may watch my online matches":
        "Freunde und Raumbesucher dürfen meine Online-Matches ansehen",
    "Automatically watch":
        "Automatisch zuschauen",
    "Automatically watch the match at my room's table while I wait for my turn":
        "Das Match an meinem Tisch im Raum automatisch ansehen, während ich auf meine Runde warte",
    "Not while the game is being built.":
        "Nicht, während das Spiel gebaut wird.",
    "Not while your own game is open: it stays ready so your next match starts quickly.":
        "Nicht, während dein eigenes Spiel offen ist: Es bleibt bereit, damit dein nächstes Match schnell startet.",
    "Your room's matches are shown automatically while you wait.":
        "Die Matches deines Raums werden beim Warten automatisch gezeigt.",
    "Your room's matches are no longer shown automatically.":
        "Die Matches deines Raums werden nicht mehr automatisch gezeigt.",
    "Automatically watch matches while idle":
        "Während Wartezeiten automatisch Matches ansehen",
    "Also my ranked matches":
        "Auch meine Ranked-Matches",
    "They see the match a few seconds late, in their own game. Only when both players allow it; a "
    "ranked match only when both allow ranked too.":
        "Sie sehen das Match ein paar Sekunden später, in ihrem eigenen Spiel. Nur wenn beide Spieler es "
        "erlauben; ein Ranked-Match nur, wenn beide auch Ranked erlauben.",
    "Watch":
        "Zuschauen",
    "Spectating":
        "Zuschauen",
    "Stop watching":
        "Nicht mehr zuschauen",
    "Watching":
        "Du schaust zu",
    "Waiting for the match data...":
        "Warte auf die Matchdaten...",
    "About {seconds} s behind the live match.":
        "Etwa {seconds} s hinter dem Live-Match.",
    "It plays from the start of the players' session, a few seconds behind.":
        "Es läuft ab dem Beginn der Session der Spieler, ein paar Sekunden zurück.",
    "Watching {p1} vs {p2}.":
        "Du schaust {p1} vs {p2} zu.",
    "Spectators watching your match: {count}":
        "Zuschauer bei deinem Match: {count}",
    "The live match is over.":
        "Das Live-Match ist vorbei.",
    "The players turned spectators off.":
        "Die Spieler haben Zuschauer ausgeschaltet.",
    "The match data stopped coming.":
        "Die Matchdaten kommen nicht mehr an.",
    "This session is too long to watch from its start.":
        "Diese Session ist zu lang, um sie von Anfang an anzusehen.",
    "Your own match is starting.":
        "Dein eigenes Match beginnt.",
    "The match data was damaged.":
        "Die Matchdaten waren beschädigt.",
    "You stopped watching.":
        "Du schaust nicht mehr zu.",
    "A friend of the players took your place: the match has as many spectators as it can take.":
        "Ein Freund der Spieler hat deinen Platz bekommen: Das Match hat so viele Zuschauer, wie es aufnehmen kann.",
    "this launcher cannot watch matches; update it":
        "Dieser Launcher kann keine Matches ansehen; aktualisiere ihn",
    "that match is not being played right now":
        "Dieses Match wird gerade nicht gespielt",
    "you are playing in that match":
        "Du spielst in diesem Match",
    "you are in a match yourself":
        "Du bist selbst in einem Match",
    "only friends of a player can watch this match":
        "Nur Freunde eines Spielers können dieses Match ansehen",
    "the players do not allow spectators":
        "Die Spieler erlauben keine Zuschauer",
    "neither player can send the match right now":
        "Gerade kann keiner der Spieler das Match senden",
    "this match cannot be watched any more":
        "Dieses Match kann nicht mehr angesehen werden",
    "this match has {count} spectators already":
        "Dieses Match hat schon {count} Zuschauer",
    "the server cannot show more matches right now":
        "Der Server kann gerade keine weiteren Matches zeigen",
    "too many matches are watched from your network; stop watching one first":
        "Aus deinem Netz werden schon zu viele Matches angeschaut; hör erst bei einem auf",
    "the places for guests at this match are taken; log in with an account to watch":
        "Die Plätze für Gäste bei diesem Match sind belegt; melde dich mit einem Konto an, um zuzuschauen",
    "the server cannot show guests more matches right now; log in with an account to watch":
        "Der Server kann Gästen gerade keine weiteren Matches zeigen; melde dich mit einem Konto an, um zuzuschauen",
    # firewall hint on the Online tab (t5lobby.fwcheck, tk_tab.fw_hint_text)
    "Firewall":
        "Firewall",
    "How to fix":
        "So behebst du es",
    "Windows Firewall blocks {program} on this network. Matches still connect, but some only "
    "through a relay, with more lag.":
        "Die Windows-Firewall blockiert {program} in diesem Netzwerk. Matches kommen trotzdem "
        "zustande, manche aber nur über ein Relay, mit mehr Lag.",
    "A firewall seems to block T5DR Online's network traffic on this PC.":
        "Eine Firewall scheint den Netzwerkverkehr von T5DR Online auf diesem PC zu blockieren.",
    # patch 0063 (igpu-4k-stall): Internal resolution Auto, integrated-graphics and GPU-bound hints
    "Auto (matches the screen)":
        "Auto (passend zum Bildschirm)",
    "The game picks the step that matches your screen when it starts, at most 1080p on integrated graphics (they share the processor's memory and power).":
        "Das Spiel wählt beim Start die Stufe, die zu deinem Bildschirm passt, mit integrierter Grafik höchstens 1080p (sie teilt sich Speicher und Strom mit dem Prozessor).",
    "On this PC: {step}.":
        "Auf diesem PC: {step}.",
    "{step} on integrated graphics: a busy built-in GPU slows the processor too (they share its power and memory). For 60 fps choose Auto in Settings -> Internal resolution: {better} here.":
        "{step} mit integrierter Grafik: eine ausgelastete eingebaute GPU bremst auch den Prozessor (sie teilen sich Strom und Speicher). Für 60 fps wähle Auto unter Einstellungen -> Interne Auflösung: hier {better}.",
    "Auto is the default on integrated graphics.":
        "Mit integrierter Grafik ist Auto der Standard.",
    "Your processor ran at {ghz} GHz ({percent} % of its normal speed): set Windows power mode to Best performance.":
        "Dein Prozessor lief mit {ghz} GHz ({percent} % seiner normalen Geschwindigkeit): stell den Energiemodus von Windows auf Beste Leistung.",
    "Extra settings below set {setting}: that wins over this choice.":
        "Die zusätzlichen Einstellungen unten setzen {setting}: das gilt statt dieser Auswahl.",
    "Fights were slower than 60 fps because of the graphics (GPU-bound): choose a lower Internal resolution in Settings.":
        "Kämpfe liefen langsamer als 60 fps wegen der Grafik (GPU-limitiert): wähle in den Einstellungen eine niedrigere interne Auflösung.",
    "Fights were slower than 60 fps: the integrated graphics were busy and slowed the processor too. A lower Internal resolution in Settings helps.":
        "Kämpfe liefen langsamer als 60 fps: die integrierte Grafik war ausgelastet und hat auch den Prozessor gebremst. Eine niedrigere interne Auflösung in den Einstellungen hilft.",
    "Fights were slower than 60 fps because of the graphics card: it is too slow for this game. Internal resolution Lowest helps a little at most.":
        "Kämpfe liefen langsamer als 60 fps wegen der Grafikkarte: sie ist zu langsam für das Spiel. Die interne Auflösung Niedrigste hilft höchstens ein wenig.",
    "Fights were slower than 60 fps because of the processor: close other programs while you play. A lower Internal resolution does not help.":
        "Kämpfe liefen langsamer als 60 fps wegen des Prozessors: schließe beim Spielen andere Programme. Eine niedrigere interne Auflösung hilft nicht.",
    # patch 0123: frames held by the driver or the display (core.speed_hint)
    "Fights were slower than 60 fps: the graphics card waited for its driver or the screen and was mostly idle. Try VSync Off in Settings. A lower Internal resolution does not help.":
        "Kämpfe liefen langsamer als 60 fps: die Grafikkarte hat auf ihren Treiber oder den Bildschirm gewartet und war meist untätig. Versuche VSync Aus in den Einstellungen. Eine niedrigere interne Auflösung hilft nicht.",
    # ---- private and community rooms (lobby/t5lobby/tk_rooms.py; the server's messages: i18n_known.py)
    "private rooms need a newer launcher; update it": "Private Räume brauchen einen neueren Launcher; aktualisiere ihn",
    "only the room's host can do that": "Das kann nur der Gastgeber des Raums",
    "too many wrong room passwords; try again in {seconds} s":
        "Zu viele falsche Raum-Passwörter; versuche es in {seconds} s wieder",
    "wrong room password": "Falsches Raum-Passwort",
    "the room's password changed; try again": "Das Passwort des Raums hat sich geändert; versuche es noch einmal",
    "no room has that invite code": "Kein Raum hat diesen Einladungscode",
    "rooms hold 2 to {count} players": "In einen Raum passen 2 bis {count} Spieler",
    "room passwords are 4-64 characters, no space at either end":
        "Raum-Passwörter haben 4-64 Zeichen, ohne Leerzeichen am Anfang oder Ende",
    "private and community rooms are casual (unranked)": "Private und Community-Räume sind casual (nicht ranked)",
    "you are in that room": "Du bist in diesem Raum",
    "the room's host removed you from this room": "Der Gastgeber hat dich aus diesem Raum entfernt",
    "the room's host turned away password guesses from your network; ask the host for an invite":
        "Der Gastgeber des Raums hat Passwort-Versuche aus deinem Netz abgewiesen; bitte ihn um eine Einladung",
    "only a room with a password counts wrong guesses": "Nur ein Raum mit Passwort zählt falsche Versuche",
    "that player is not in your room": "Dieser Spieler ist nicht in deinem Raum",
    "you cannot remove yourself; leave the room instead":
        "Du kannst dich nicht selbst entfernen; verlasse den Raum stattdessen",
    "you can remove that player after their match": "Du kannst diesen Spieler nach seinem Match entfernen",
    "only rooms for 3 or more players take turns": "Nur Räume für 3 oder mehr Spieler wechseln sich ab",
    "you sit out in the room; press Back in line to play again":
        "Du setzt im Raum aus; drücke Wieder anstellen, um wieder zu spielen",
    "the room picks the next match by itself": "Der Raum wählt das nächste Match selbst",
    "the room's host removed that player from this room": "Der Gastgeber hat diesen Spieler aus diesem Raum entfernt",
    "only the room's players can watch its match": "Nur die Spieler des Raums können sein Match zuschauen",
    "Anybody": "Alle",
    "Back in line": "Wieder anstellen",
    "Back in line: you play when it is your turn.": "Wieder angestellt: Du spielst, wenn du dran bist.",
    "Copy invite code": "Einladungscode kopieren",
    "Create a room": "Raum erstellen",
    "Everyone in turn": "Alle der Reihe nach",
    "Hide the room from the room list": "Raum in der Raumliste verstecken",
    "In the room “{name}”: {count}/{size} players, taking turns.":
        "Im Raum „{name}“: {count}/{size} Spieler, ihr wechselt euch ab.",
    "Invite code": "Einladungscode",
    "Line: {names}": "Reihe: {names}",
    "New invite code": "Neuer Einladungscode",
    "Next: {p1} vs {p2} in {seconds} s": "Als Nächstes: {p1} gegen {p2} in {seconds} s",
    "No room selected. Join a room with its invite code (XXXX-XXXX-XXXX):":
        "Kein Raum gewählt. Tritt einem Raum mit seinem Einladungscode bei (XXXX-XXXX-XXXX):",
    "Password (4-64 characters):": "Passwort (4-64 Zeichen):",
    "Players in the room:": "Spieler im Raum:",
    "Players:": "Spieler:",
    "Playing: {p1} vs {p2}": "Es spielen: {p1} gegen {p2}",
    "Private (invite code)": "Privat (Einladungscode)",
    "Private (password)": "Privat (Passwort)",
    "Remove player": "Spieler entfernen",
    "Remove {name} from the room? They cannot come back into it.":
        "{name} aus dem Raum entfernen? Er kann nicht wieder hinein.",
    "Removed {name} from the room.": "{name} wurde aus dem Raum entfernt.",
    "Wrong passwords in the last 10 minutes: {count} (networks: {networks})":
        "Falsche Passwörter in den letzten 10 Minuten: {count} (Netze: {networks})",
    "Turn away the guessers": "Passwort-Rater abweisen",
    "Networks turned away: {count}. They cannot try passwords on this room any more.":
        "Abgewiesene Netze: {count}. Von dort kann niemand mehr Passwörter für diesen Raum ausprobieren.",
    "Room created.": "Raum erstellt.",
    "Room created. Press Copy invite code to see the code you can share.":
        "Raum erstellt. Drücke Einladungscode kopieren, um den Code zum Weitergeben zu sehen.",
    "Room name (optional):": "Name des Raums (optional):",
    "Room password": "Raum-Passwort",
    "Room passwords are 4-64 characters, with no space at the start or end.":
        "Raum-Passwörter haben 4-64 Zeichen, ohne Leerzeichen am Anfang oder Ende.",
    "Room settings": "Raum-Einstellungen",
    "Room settings saved.": "Raum-Einstellungen gespeichert.",
    "Room settings...": "Raum-Einstellungen...",
    "Sit out": "Aussetzen",
    "The invite code is in the field next to the button: select it and press Ctrl+C to copy it.":
        "Der Einladungscode steht im Feld neben dem Knopf: markiere ihn und drücke Strg+C, um ihn zu kopieren.",
    "The room's invite code (XXXX-XXXX-XXXX):": "Einladungscode des Raums (XXXX-XXXX-XXXX):",
    "Turns (3 or more players):": "Reihenfolge (ab 3 Spielern):",
    "Who can join:": "Wer beitreten kann:",
    "Winner stays": "Gewinner bleibt",
    "You sit out: your turns are skipped until you press Back in line.":
        "Du setzt aus: Deine Runden werden übersprungen, bis du Wieder anstellen drückst.",
    "Your room: {name}": "Dein Raum: {name}",
    "hidden": "versteckt",
    "invites you to the private room “{room}”. Accept to join it without its password.":
        "lädt dich in den privaten Raum „{room}“ ein. Nimm an, um ohne sein Passwort hineinzukommen.",
    "private": "privat",
    "private (invite code)": "privat (Einladungscode)",
    "private (password)": "privat (Passwort)",
    "{count}/{size} players": "{count}/{size} Spieler",
    "{name} (host)": "{name} (Gastgeber)",
    "{name} (sitting out)": "{name} (setzt aus)",
    "{name} ({rank}) invites you to the private room “{room}”":
        "{name} ({rank}) lädt dich in den privaten Raum „{room}“ ein",
    "“{room}” is private. Its password:": "„{room}“ ist privat. Sein Passwort:",
    "this server has no private rooms": "Dieser Server hat keine privaten Räume",
    # training rooms and the health handicap (1.1.5)
    "My health (casual)": "Meine Gesundheit (locker)",
    "TRAINING OVER": "TRAINING VORBEI",
    "TRAINING: endless health, nothing counted; hold SELECT for 1 s to pick again": "TRAINING: endlose Gesundheit, nichts zählt; SELECT 1 s halten, um neu zu wählen",
    "Training fight over -- nothing is counted": "Trainingskampf vorbei -- nichts wird gezählt",
    "Training room: endless health, nothing counted": "Trainingsraum: endlose Gesundheit, nichts zählt",
    "Training vs {name}": "Training gegen {name}",
    "health: you {you} %, opponent {opponent} %": "Gesundheit: du {you} %, Gegner {opponent} %",
    "training": "Training",
    "training: endless health, nothing counted": "Training: endlose Gesundheit, nichts zählt",
    "{percent} %": "{percent} %",
    "training rooms need a newer launcher; update it": "Trainingsräume brauchen einen neueren Launcher; aktualisiere ihn",
    "training rooms are casual (unranked)": "Trainingsräume sind locker (ohne Wertung)",
    "the health handicap needs a newer launcher; update it": "Das Gesundheits-Handicap braucht einen neueren Launcher; aktualisiere ihn",
    "life is 30 to 100 in steps of 10": "Die Gesundheit ist 30 bis 100 in Zehnerschritten",
    "life is 30 to 150 in steps of 10": "Die Gesundheit ist 30 bis 150 in Zehnerschritten",
    "this server has no training rooms": "Dieser Server hat keine Trainingsräume",
    "this server has no health handicap": "Dieser Server hat kein Gesundheits-Handicap",
    # Settings -> Graphics (patch 0079)
    "Graphics (weak graphics cards)":
        "Grafik (schwache Grafikkarten)",
    "Shadows":
        "Schatten",
    "Effects":
        "Effekte",
    "On (default)":
        "An (Standard)",
    "Off: no shadows of the fighters and the stage. Saves graphics work and some processor time.":
        "Aus: keine Schatten der Kämpfer und der Stage. Spart "
        "Grafikarbeit und etwas Prozessorzeit.",
    "Off: no hit sparks or other hit effects (also the EWGF lightning), flames, smoke, mist, glows or "
    "waterfalls. Saves graphics work (the most on misty stages) and some processor time.":
        "Aus: keine Treffer-Funken und keine anderen "
        "Treffer-Effekte (auch der EWGF-Blitz fehlt), keine "
        "Flammen, kein Rauch, Nebel, Leuchten und keine "
        "Wasserfälle. Spart Grafikarbeit (am "
        "meisten auf nebligen Stages) und etwas Prozessorzeit.",
    "Lowest (old graphics cards)":
        "Am niedrigsten (alte Grafikkarten)",
    "Default":
        "Standard",
    "Lowest: Internal resolution Lowest; stage blur / glow and shadows off. Effects stay on: the hit effects show what happens in a fight. Default puts them back. Only your picture changes: online, both players can choose differently.":
        "Am niedrigsten: Interne Auflösung „Am niedrigsten“; Stage-Unschärfe / Leuchten und Schatten aus. Die Effekte bleiben an: Die Treffer-Effekte zeigen, was im Kampf passiert. „Standard“ stellt sie wieder her. Nur dein Bild ändert sich: Online kann jeder Spieler selbst wählen.",
    # ---- 1.2.1: launcher/problem_check.py old_cpu
    "Your processor is too old for the game":
        "Dein Prozessor ist zu alt für das Spiel",
    "The game needs a processor with SSE4.1: Intel Core 2 from 2008 on (E7000, E8000, Q8000, Q9000) or any Core i3/i5/i7, AMD FX, A-series from 2012 or Ryzen. This one does not have it, so the game stops at its start.":
        "Das Spiel braucht einen Prozessor mit SSE4.1: Intel Core 2 ab 2008 (E7000, E8000, Q8000, Q9000) oder jeden Core i3/i5/i7, AMD FX, A-Serie ab 2012 oder Ryzen. Dieser hat es nicht, deshalb hält das Spiel gleich beim Start an.",
    "This PC: no SSE4.1.":
        "Dieser PC: kein SSE4.1.",
    # ---- 1.2.1: Old PC settings (launcher/core.py OLD_PC_PRESET)
    "a processor with {cores} cores":
        "ein Prozessor mit {cores} Kernen",
    "an old graphics card ({name}: resource binding tier 1)":
        "eine alte Grafikkarte ({name}: Resource Binding Tier 1)",
    "This PC looks like an old PC ({why}), so the launcher chose the Old PC settings: Internal resolution Lowest, no stage blur, no shadows and no effects. Settings -> Graphics -> Default puts the normal look back.":
        "Dieser PC sieht nach einem alten PC aus ({why}), deshalb hat der Launcher die Einstellungen für alte PCs gewählt: Interne Auflösung „Am niedrigsten“, keine Stage-Unschärfe, keine Schatten und keine Effekte. Einstellungen -> Grafik -> „Standard“ stellt das normale Bild wieder her.",
    "Old PC":
        "Alter PC",
    "Old PC: like Lowest, and the effects off too -- for a 2-core processor or a graphics card from before ~2013. The launcher chooses it by itself once on such a PC, as long as you have not changed these settings.":
        "Alter PC: wie „Am niedrigsten“, dazu die Effekte aus -- für einen Prozessor mit 2 Kernen oder eine Grafikkarte von vor ~2013. Der Launcher wählt das auf so einem PC einmal von selbst, solange du diese Einstellungen nicht geändert hast.",
    # ---- lobby/t5lobby/tk_casual.py
    "Any side": "Seite egal",
    "P1 (left)": "P1 (links)",
    "P2 (right)": "P2 (rechts)",
    "Challenges, invites, rooms:": "Herausforderungen, Einladungen, Räume:",
    "Random stage": "Zufällige Stage",
    "wants to be P{n} on {stage}": "will P{n} sein, auf {stage}",
    "wants to be P{n}": "will P{n} sein",
    "wants to play on {stage}": "will auf {stage} spielen",
    "You both wanted P{n}: a coin flip made you P{m}.": "Ihr wolltet beide P{n}: Der Münzwurf macht dich zu P{m}.",
    "Your opponent wanted another stage: a coin flip chose {stage}.":
        "Dein Gegner wollte eine andere Stage: Der Münzwurf hat {stage} gewählt.",
    "P{n} on {stage}": "P{n} auf {stage}",
    "Rematch: swap sides": "Rematch: Seiten tauschen",
    "with the sides swapped": "mit getauschten Seiten",
    # the fold button right of the Online tab's lists (tk_views.toggle_top)
    "Hide": "Ausblenden",
    "Show": "Einblenden",
    # 1.1.9: several open challenges, input delay, sorted lists, split leaderboard (tk_challenges.py)
    "Casual L": "Casual N",
    "Casual W": "Casual S",
    "Challenge withdrawn: a match started.": "Herausforderung hinfällig: Ein Match hat begonnen.",
    "input delays above 2 frames need a newer launcher and server": "Input-Delays über 2 Frames brauchen einen neueren Launcher und Server",
    "Delay: auto": "Delay: auto",
    "Delay: {frames}": "Delay: {frames}",
    "Input delay {frames} (auto, from the ping)": "Input-Delay {frames} (auto, nach dem Ping)",
    "Input delay {frames} (chosen by the challenger)": "Input-Delay {frames} (vom Herausforderer gewählt)",
    "Low for {ping} ms (Auto: {auto}): expect heavy rollback and slow loading screens.": "Niedrig für {ping} ms (Auto: {auto}): viel Rollback und langsame Ladebildschirme.",
    "Input delay: {delay}.": "Input-Delay: {delay}.",
    "Unavailable": "Nicht verfügbar",
    "Ranked L": "Ranked N",
    "Ranked W": "Ranked S",
    "The challenge from {name} ran out.": "Die Herausforderung von {name} ist abgelaufen.",
    "The challenge from {name} was withdrawn: a match started.": "Die Herausforderung von {name} ist hinfällig: Ein Match hat begonnen.",
    "You challenged that player already: your open challenges are under the list.": "Du hast diesen Spieler schon herausgefordert: Deine offenen Herausforderungen stehen unter der Liste.",
    "You challenged {name}.": "Du hast {name} herausgefordert.",
    "You took back your challenge to {name}.": "Du hast deine Herausforderung an {name} zurückgezogen.",
    "Your challenge to {name} was not answered in time.": "Deine Herausforderung an {name} wurde nicht rechtzeitig beantwortet.",
    "Your challenge to {name} was withdrawn: a match started.": "Deine Herausforderung an {name} ist hinfällig: Ein Match hat begonnen.",
    "Your open challenges": "Deine offenen Herausforderungen",
    "auto": "auto",
    "input delay {delay}": "Input-Delay {delay}",
    "{name} accepted your challenge.": "{name} hat deine Herausforderung angenommen.",
    "{name} challenges you.": "{name} fordert dich heraus.",
    "{name} declined your challenge.": "{name} hat deine Herausforderung abgelehnt.",
    "{name} took back the challenge.": "{name} hat die Herausforderung zurückgezogen.",
    "you challenged that player already": "Du hast diesen Spieler schon herausgefordert",
    "too many challenges at once": "Zu viele Herausforderungen auf einmal",
    "bad field: delay": "Ungültiges Feld: delay",
    # launcher Settings "Screen side" and the Online tab's casual row ("Always left", 1.1.9, casual matches only;
    # docs/NETPLAY.md)
    "Screen side": 'Bildschirmseite',
    "As dealt": "Wie zugeteilt",
    "Always left": "Immer links",
    "Always right": "Immer rechts",
    "Casual matches only: show your fighter on the chosen side and swap left/right controls when mirrored. The mirrored picture also swaps the fighters' arms and legs: a throw with the left arm looks like one with the right arm, but you still break it with 1. Ranked and Quick matches keep the dealt side. Offline nothing is mirrored.":
        "Nur Casual-Matches: Zeige deinen Kämpfer auf der gewählten Seite und vertausche bei gespiegeltem Bild die Links-/Rechts-Eingaben. Das gespiegelte Bild vertauscht auch Arme und Beine der Kämpfer: Ein Wurf mit dem linken Arm sieht aus wie einer mit dem rechten, du befreist dich aber weiterhin mit 1. Ranked und Quick Match behalten die zugeteilte Seite. Offline wird nichts gespiegelt.",
    "Graphics compatibility warning": "Warnung zur Grafikkompatibilität",
    "Could not stop the shader warm-up": "Das Shader-Aufwärmen konnte nicht gestoppt werden",
    "This PC lists older Intel graphics ({gpus}). Intel HD 4400-class graphics may lack a working Direct3D 12 driver and may not run the game. Building the game does not add graphics support. If this PC has another graphics card, select it in Windows Graphics settings. Continue building?":
        "Dieser PC meldet ältere Intel-Grafik ({gpus}). Bei Grafikchips der Klasse Intel HD 4400 fehlt möglicherweise ein funktionierender Direct3D-12-Treiber, sodass das Spiel nicht läuft. Das Bauen des Spiels ergänzt keine Grafikunterstützung. Falls der PC eine weitere Grafikkarte hat, wähle sie in den Windows-Grafikeinstellungen aus. Mit dem Bauen fortfahren?",
    "Launcher button bindings and macros take priority over the game's Controller Setup. Set them in Settings > Set up controllers… in the launcher.":
        "Tastenbelegungen und Makros des Launchers haben Vorrang vor Controller Setup im Spiel. Stelle sie im Launcher unter Einstellungen > Controller einrichten… ein.",
    "Casual matches only (challenges, friends' invites, rooms): when you are P2, your screen shows the fight mirrored with you on the left, and your left and right are swapped. Your opponent sees the normal picture. Ranked and Quick matches stay as they are. Offline: Versus fights show the P2 side.":
        'Nur Casual-Matches (Herausforderungen, Einladungen von Freunden, Räume): Wenn du P2 bist, zeigt dein Bildschirm den Kampf gespiegelt mit dir links, und links und rechts sind für dich getauscht. Dein Gegner sieht das normale Bild. Ranked- und Quick-Matches bleiben, wie sie sind. Offline: Versus-Kämpfe zeigen die P2-Seite.',
    # Replay folder in Settings (docs/REPLAYS.md)
    "Replay folder":
        "Replay-Ordner",
    "Choose an existing folder for new replays. Leave this empty to use the default. Old replays stay where they are unless you choose to move them.":
        "Wähle einen vorhandenen Ordner für neue Replays. Lass das Feld leer, um den Standardordner zu verwenden. Alte Replays bleiben an ihrem bisherigen Ort, bis du sie verschiebst.",
    "Browse...":
        "Durchsuchen...",
    "Use default folder":
        "Standardordner verwenden",
    "Apply folder":
        "Ordner übernehmen",
    "Using replay folder: {folder}":
        "Verwendeter Replay-Ordner: {folder}",
    "Move existing replays from {source} to {destination}? Choose No to leave them where they are.":
        "Vorhandene Replays von {source} nach {destination} verschieben? Wähle Nein, um sie am bisherigen Ort zu lassen.",
    "Moved {moved} replay file(s). {retained} file(s) remain in {source}; existing files were not replaced.":
        "{moved} Replay-Datei(en) verschoben. {retained} Datei(en) bleiben in {source}; vorhandene Dateien wurden nicht ersetzt.",
    "Could not move replays: {error}. The original files have been kept.":
        "Replays konnten nicht verschoben werden: {error}. Die Originaldateien wurden behalten.",
    "Close the running game before changing the replay folder.":
        "Schließe das laufende Spiel, bevor du den Replay-Ordner änderst.",
    "Replay folder {folder} is missing or is not writable. Using the default folder: {default}.":
        "Der Replay-Ordner {folder} fehlt oder ist nicht beschreibbar. Der Standardordner wird verwendet: {default}.",
    "The default replay folder {folder} is not writable. Replays cannot be saved there.":
        "Der Standardordner für Replays {folder} ist nicht beschreibbar. Dort können keine Replays gespeichert werden.",
    "Rematch starts in {seconds} s unless you decline.": "Rematch startet in {seconds} s, wenn du nicht ablehnst.",
    "Draw.": "Unentschieden.",
    "No rematch. Back to the lobby.": "Kein Rematch. Zurück zur Lobby.",
    "Rematch! Starting...": "Rematch! Es geht los...",
    "Take it back": "Zurücknehmen",
    "Time is up. Back to the lobby.": "Die Zeit ist um. Zurück zur Lobby.",
    "You want a rematch. Waiting for {name}...": "Du willst ein Rematch. Warte auf {name}...",
    "{name} does not want a rematch.": "{name} will kein Rematch.",
    "{name} is deciding...": "{name} überlegt noch...",
    "{name} wants a rematch!": "{name} will ein Rematch!",
    "invalid rematch policy": "Ungültige Rematch-Regel",
    "auto_skip_after_round must be boolean": "Die Option zum Überspringen muss an oder aus sein",
    "rematch rules require an updated launcher": "Rematch-Regeln erfordern einen aktuellen Launcher",
    "rematch rules require a classic casual room": "Rematch-Regeln erfordern einen klassischen Casual-Raum",
    "round skips require an updated launcher": "Das Überspringen erfordert einen aktuellen Launcher",
    "Auto-skip replays and round endings (both players agree)": "Replays und Rundenende automatisch überspringen (beide stimmen zu)",
    "Round endings": "Rundenende",
    "Skip replays and round endings automatically (offline)": "Replays und Rundenende automatisch überspringen (offline)",
    "Online the skip counts only when both players tick \"Auto-skip replays and round endings\" in the Online tab (casual matches; never ranked).": "Online zählt das Überspringen nur, wenn beide Spieler im Online-Reiter „Replays und Rundenende automatisch überspringen (beide stimmen zu)“ ankreuzen (Casual-Matches, nie Ranked).",
    "Rematch rule:": "Rematch-Regel:",
    "Both players confirm": "Beide Spieler bestätigen",
    "Start automatically unless declined": "Automatisch starten, sofern nicht abgelehnt",
    "Skip replays after rounds (both players must agree)": "Replays nach Runden überspringen (beide müssen zustimmen)",
    "this server has no in-game rematch": "Dieser Server bietet kein Rematch im Spiel an",
    "this server has no automatic round skips": "Dieser Server bietet kein automatisches Überspringen nach Runden an",
    # Server chat-filter notices (1.2.0).
    "Message blocked: hate terms are not allowed.": "Nachricht blockiert: Menschenfeindliche Begriffe sind nicht erlaubt.",
    "This name is not allowed.": "Dieser Name ist nicht erlaubt.",
    "This room name is not allowed.": "Dieser Raumname ist nicht erlaubt.",
    "Chat is muted for this account.": "Der Chat ist für dieses Konto stummgeschaltet.",
    "Cannot load the chat filter. Check T5L_CHAT_FILTER_PATH.": "Der Chatfilter kann nicht geladen werden. Prüfe T5L_CHAT_FILTER_PATH.",
    # Personal player mutes (1.2.0).
    "Muted players...": "Stummgeschaltete Spieler...",
    "Muted players": "Stummgeschaltete Spieler",
    "Mute": "Stummschalten",
    "Unmute": "Stummschaltung aufheben",
    "Muted {name}.": "{name} stummgeschaltet.",
    "Unmuted {name}.": "Stummschaltung von {name} aufgehoben.",
    "Mute hides their lobby, room and private chat, mentions and invites for you. You can still play together. Block also prevents matches and ends friendship. Accounts remember mutes on this server; guests remember them on this device.": "Stummschalten blendet die Lobby-, Raum- und privaten Nachrichten, Erwähnungen und Einladungen dieses Spielers für dich aus. Ihr könnt weiterhin zusammen spielen. Blockieren verhindert außerdem Matches und beendet die Freundschaft. Bei Konten bleiben Stummschaltungen auf diesem Server gespeichert, bei Gästen auf diesem Gerät.",
    "Mute hides this player's chat, mentions and invites for you. Block also prevents matches and private messages.": "Stummschalten blendet die Nachrichten, Erwähnungen und Einladungen dieses Spielers für dich aus. Blockieren verhindert außerdem Matches und private Nachrichten.",

    "Personal mute is unavailable on this server.": "Persönliches Stummschalten ist auf diesem Server nicht verfügbar.",
    "Chat is muted until {until}.": "Der Chat ist bis {until} stummgeschaltet.",

    # netext: online feel, connection line, search options, Remove my data
    'Responsive': 'Reaktionsschnell',
    'Balanced': 'Ausgewogen',
    'Smooth': 'Flüssig',
    'Online feel:': 'Online-Gefühl:',
    'For Auto. Responsive: the least delay. Balanced: one frame more when a PC cannot keep up with its rollbacks. Smooth: more delay, fewer and smaller rollbacks. Different choices meet at Balanced.': 'Für Auto. Reaktionsschnell: so wenig Delay wie möglich. Ausgewogen: ein Frame mehr, wenn ein PC mit seinen Rollbacks nicht mitkommt. Flüssig: mehr Delay, weniger und kleinere Rollbacks. Verschiedene Wahlen treffen sich bei Ausgewogen.',
    'Show the connection line in online matches (ping, delay, rollbacks; F3 in the game)': 'Verbindungszeile in Online-Matches zeigen (Ping, Delay, Rollbacks; F3 im Spiel)',
    'Show win records in online matches (wins, losses and win rate on the select and VS screens)':
        'Siegesbilanz in Online-Matches zeigen (Siege, Niederlagen und Siegquote auf dem Auswahl- und VS-Bildschirm)',
    "Ranked matches show the ranked record, other matches the record of all matches. Off: neither player's record is shown in your matches.":
        'Ranked-Matches zeigen die Ranked-Bilanz, andere Matches die Bilanz aller Matches. Aus: In deinen Matches wird die Bilanz keines Spielers gezeigt.',
    'F3 (connection line)': 'F3 (Verbindungszeile)',
    'Search options': 'Suchoptionen',
    'Search options...': 'Suchoptionen...',
    'Search options: {options}.': 'Suchoptionen: {options}.',
    "For Quick match and Ranked match. Your opponent's options count too. The more you choose, the longer the search can take.": 'Für Quick Match und Ranked. Die Optionen deines Gegners zählen auch. Je mehr du wählst, desto länger kann die Suche dauern.',
    'Highest ping': 'Höchster Ping',
    'Any': 'Beliebig',
    'No opponents on Wi-Fi': 'Keine Gegner im WLAN',
    'Only opponents whose PC keeps 60 fps': 'Nur Gegner, deren PC 60 fps hält',
    "Wi-Fi and speed come from your opponent's launcher (its last match); a launcher that does not say is not left out.": 'WLAN und Tempo meldet der Launcher deines Gegners (sein letztes Match); ein Launcher, der nichts meldet, wird nicht ausgeschlossen.',
    'Your area': 'Deine Region',
    'Auto (the nearest server)': 'Auto (der nächste Server)',
    'Language you speak': 'Deine Sprache',
    "The launcher's language": 'Die Sprache des Launchers',
    'This server has no search options yet: they count once it has.': 'Dieser Server hat noch keine Suchoptionen: Sie zählen, sobald er sie hat.',
    'North America': 'Nordamerika',
    'South America': 'Südamerika',
    'Europe': 'Europa',
    'Africa': 'Afrika',
    'Asia': 'Asien',
    'Oceania': 'Ozeanien',
    'ping up to {ms} ms': 'Ping bis {ms} ms',
    'no Wi-Fi': 'kein WLAN',
    'steady 60 fps': 'stabile 60 fps',
    'Remove my data': 'Meine Daten entfernen',
    'Remove my data...': 'Meine Daten entfernen...',
    'Choose what goes. Nothing is removed before you confirm twice.': 'Wähle, was weg soll. Nichts wird entfernt, bevor du zweimal bestätigst.',
    'My account {name} on {server}: profile, rating, friends, blocks, saved logins. Your matches stay in other players\' history as "deleted player".': 'Mein Konto {name} auf {server}: Profil, Wertung, Freunde, Blockierungen, gespeicherte Logins. Deine Matches bleiben im Verlauf der anderen Spieler als "deleted player".',
    'My account on the server: log in with your account first (a guest has nothing on the server).': 'Mein Konto auf dem Server: melde dich zuerst mit deinem Konto an (ein Gast hat nichts auf dem Server).',
    'On this PC': 'Auf diesem PC',
    'Online tab settings and saved logins': 'Einstellungen des Online-Tabs und gespeicherte Logins',
    'Replays ({count} files)': 'Replays ({count} Dateien)',
    'Game logs ({count} files)': 'Spiel-Logs ({count} Dateien)',
    'The save the game uses online': 'Der Spielstand, den das Spiel online nutzt',
    "This PC's measured rollback cost": 'Die gemessenen Rollback-Kosten dieses PCs',
    'Nothing of the online play is stored on this PC.': 'Vom Online-Spiel ist auf diesem PC nichts gespeichert.',
    "The game build, your offline save and the launcher's settings stay.": 'Der Spiel-Build, dein Offline-Spielstand und die Einstellungen des Launchers bleiben.',
    'Remove...': 'Entfernen...',
    'Nothing chosen.': 'Nichts gewählt.',
    '- your account on the server': '- dein Konto auf dem Server',
    'Remove this?\n\n{what}': 'Das entfernen?\n\n{what}',
    'Your password:': 'Dein Passwort:',
    'This cannot be undone. The server removes your account {name} now: {matches} match(es) and {sets} set(s) keep their result under "deleted player", {friends} friend(s) lose you from their list.\n\nRemove it?': 'Das lässt sich nicht rückgängig machen. Der Server entfernt jetzt dein Konto {name}: {matches} Match(es) und {sets} Set(s) behalten ihr Ergebnis unter "deleted player", {friends} Freund(e) verlieren dich aus ihrer Liste.\n\nEntfernen?',
    'Your account and its data were removed from the server.': 'Dein Konto und seine Daten wurden vom Server entfernt.',
    'This cannot be undone. Remove the chosen files from this PC?': 'Das lässt sich nicht rückgängig machen. Die gewählten Dateien von diesem PC entfernen?',
    'Removed {removed} item(s); {failed} could not be removed (in use?): {first}': '{removed} Eintrag/Einträge entfernt; {failed} ließ(en) sich nicht entfernen (in Benutzung?): {first}',
    'Removed: {what}.': 'Entfernt: {what}.',
    'Not connected. Your account was removed from the server.': 'Nicht verbunden. Dein Konto wurde vom Server entfernt.',
    'guests have no account on the server: there is nothing to remove': 'Gäste haben kein Konto auf dem Server: Es gibt nichts zu entfernen',
    'too many requests; wait a minute': 'Zu viele Anfragen; warte eine Minute',
    'this account no longer exists': 'Dieses Konto gibt es nicht mehr',
    'you are {status}: finish or leave it first': 'Du bist {status}: beende oder verlasse das zuerst',
    'you are in a set: finish or leave it first': 'Du bist in einem Set: beende oder verlasse es zuerst',
    'you take part in a tournament that is not over: leave it (or let it end) first': 'Du nimmst an einem Turnier teil, das noch läuft: verlasse es zuerst (oder warte, bis es endet)',
    'this account was removed': 'Dieses Konto wurde entfernt',
    'this server cannot remove accounts yet; ask its host': 'Dieser Server kann noch keine Konten entfernen; frag seinen Betreiber',
    "EU edition": "EU-Ausgabe",
    "US edition": "US-Ausgabe",
    "Sound for a challenge:": "Ton bei einer Herausforderung:",
    "New challenger (default)": "Neuer Herausforderer (Standard)",
    "Chime": "Glockenklang",
    "{problem} The chime is used instead.": "{problem} Stattdessen erklingt der Glockenton.",
    "The announcer needs your built game (BUILD GAME): until then the chime plays.": "Der Ansager braucht dein gebautes Spiel (BUILD GAME): Bis dahin erklingt der Glockenton.",
    "For an incoming challenge or invite when you are in another window. The announcer is read from your own game (after BUILD GAME); without it the chime plays. Your own sound: a WAV file of at most 5 seconds and 2 MB, copied into the launcher's folder.": "Bei einer eingehenden Herausforderung oder Einladung, wenn du in einem anderen Fenster bist. Der Ansager wird aus deinem eigenen Spiel gelesen (nach BUILD GAME); ohne ihn erklingt der Glockenton. Dein eigener Ton: eine WAV-Datei von höchstens 5 Sekunden und 2 MB, die in den Ordner des Launchers kopiert wird.",
    "For a found match or tournament set when you are in another window. The announcer is read from your own game (after BUILD GAME); without it the beep plays. Your own sound: a WAV file of at most 5 seconds and 2 MB, copied into the launcher's folder.": "Bei einem gefundenen Match oder Turnierset, wenn du in einem anderen Fenster bist. Der Ansager wird aus deinem eigenen Spiel gelesen (nach BUILD GAME); ohne ihn erklingt der Signalton. Dein eigener Ton: eine WAV-Datei von höchstens 5 Sekunden und 2 MB, die in den Ordner des Launchers kopiert wird.",
    'Video clips': 'Videoclips',
    'Keep the last 30 seconds': 'Die letzten 30 Sekunden aufzeichnen',
    'Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 in Videos/T5DR Online. Includes game sound only. Disabled while power saving is on. Windows only.': 'Strg+F10 drücken oder SELECT + R3 1 Sekunde halten, um eine MP4 in Videos/T5DR Online zu speichern. Nur mit Spielton. Bei aktivem Energiesparen deaktiviert. Nur unter Windows.',
}

# Replay viewer and local library.
MESSAGES.update({
    'Back 10 s': '10 s zurück',
    'Favourite': 'Favorit',
    'Favourites only': 'Nur Favoriten',
    'Forward 10 s': '10 s vor',
    'Frame step': 'Einzelbild',
    'Frame {frame} / {end}': 'Frame {frame} / {end}',
    'Pause': 'Pause',
    'Replay over: unverified from frame {frame} (player control).': 'Replay beendet: ab Frame {frame} ungeprüft (Spielersteuerung).',
    'Resume': 'Fortsetzen',
    'Round {n}': 'Runde {n}',
    'START (Enter) pauses or resumes; SELECT (Tab) ends playback. Taking control uses the local pad and marks playback unverified from that frame. Older replays may need earlier matches to play first.': 'START (Enter) pausiert oder setzt fort; SELECT (Tab) beendet das Replay. Übernehmen nutzt dein lokales Pad und markiert das Replay ab diesem Frame als ungeprüft. Bei älteren Replays müssen eventuell vorherige Matches zuerst laufen.',
    'Speed': 'Tempo',
    'Take P{side}': 'P{side} übernehmen',
    'Unverified: player control': 'Ungeprüft: Spielersteuerung',
    'Verified playback': 'Geprüftes Replay',
})

MESSAGES['This replay command is unavailable at the current frame.'] = 'Dieser Replay-Befehl ist beim aktuellen Frame nicht verfügbar.'

# Practice while searching.
MESSAGES.update({
    "NEW CHALLENGER": "NEUER HERAUSFORDERER",
    "Starting Practice before searching...": "Practice wird vor der Suche gestartet...",
    "Practice could not start; search was not started.": "Practice konnte nicht gestartet werden; die Suche wurde nicht gestartet.",
})

# 1.2.3: the ranked costume beside the fighter (tk_costume.py)
MESSAGES.update({
    'Costume {n} ({button})': 'Kostüm {n} ({button})',
    'Costume (ranked)': 'Kostüm (Ranked)',
    'This server picks ranked costumes in the game.': 'Dieser Server lässt das Ranked-Kostüm im Spiel wählen.',
    'Ranked: your fighter and costume from here. Quick match and casual: pick your fighter in the game (the confirm button is the costume, Select = random); the fighter here is used when you do not pick in time.':
        'Ranked: Kämpfer und Kostüm von hier. Quick Match und Casual: Wähle deinen Kämpfer im Spiel (die Taste, mit der du bestätigst, ist das Kostüm, Select = zufällig); der Kämpfer hier gilt, wenn du nicht rechtzeitig wählst.',
})

# ---- profile picture (launcher/t5dr_launcher.pyw Settings, lobby/t5lobby/tk_profile_pic.py)
MESSAGES.update({
    "Profile picture":
        "Profilbild",
    "Show a picture of my customized fighter on my own profile card":
        "Ein Bild meines angepassten Kämpfers auf meiner eigenen Profilkarte zeigen",
    "The launcher takes it by itself with a short hidden game when your fighter's customization changed. It stays on this PC: nothing is sent to the server and no other player sees it.":
        "Der Launcher nimmt es selbst mit einem kurzen, unsichtbaren Spiel auf, wenn sich die Anpassung deines Kämpfers geändert hat. Es bleibt auf diesem PC: Nichts wird an den Server gesendet, und kein anderer Spieler sieht es.",
    "{fighter}, costume {number}":
        "{fighter}, Kostüm {number}",
    "Profile pictures of your fighters":
        "Profilbilder deiner Kämpfer",
})

# ---- battery warning before Play and Build (launcher/core.py battery_warning)
MESSAGES.update({
    "Plug in the charger so the sound does not crackle.":
        "Netzteil anschließen, damit der Ton nicht knackt.",
})
# ---- t5-oldhw-019: the SSE2 runtime (tools/build_game.py choose_runtime, launcher core/problem_check)
MESSAGES.update({
    'This processor has no SSE4.1, and the game here was built for one that has it. Click BUILD GAME: it builds the version for this processor. Your saves are kept.':
        'Diesem Prozessor fehlt SSE4.1, und das Spiel hier wurde für einen Prozessor mit SSE4.1 gebaut. Klicke auf BUILD GAME: Es baut die Version für diesen Prozessor. Deine Spielstände bleiben erhalten.',
    'The game here was built for processors without SSE4.1; this one has it. Click BUILD GAME for the faster version. Your saves are kept.':
        'Das Spiel hier wurde für Prozessoren ohne SSE4.1 gebaut; dieser hat SSE4.1. Klicke auf BUILD GAME für die schnellere Version. Deine Spielstände bleiben erhalten.',
    'This processor lacks the SSE4.1 instructions, and the game here was built for one that has them. Press BUILD GAME again: it builds the version for this processor.':
        'Diesem Prozessor fehlen die SSE4.1-Befehle, und das Spiel hier wurde für einen Prozessor mit ihnen gebaut. Drücke noch einmal BUILD GAME: Es baut die Version für diesen Prozessor.',
    'Your processor has no SSE4.1: the game uses its slower build':
        'Dein Prozessor hat kein SSE4.1: Das Spiel nutzt seine langsamere Version',
    'BUILD GAME picks the build for processors without SSE4.1 by itself. It needs about 1.3 times the processor time of the normal build, and these processors are slow for the game: expect well under 60 frames per second in fights (estimates: Phenom II X4/X6 about 35-45, Core 2 Quad about 20-25, Core 2 Duo 10-15 with broken sound). If the game stops at its start because the processor is too old, press BUILD GAME again.':
        'BUILD GAME wählt die Version für Prozessoren ohne SSE4.1 von selbst. Sie braucht etwa 1,3-mal so viel Prozessorzeit wie die normale, und diese Prozessoren sind für das Spiel langsam: Rechne mit deutlich unter 60 Bildern pro Sekunde in Kämpfen (Schätzungen: Phenom II X4/X6 etwa 35-45, Core 2 Quad etwa 20-25, Core 2 Duo 10-15 mit gestörtem Ton). Wenn das Spiel beim Start anhält, weil der Prozessor zu alt ist, drücke noch einmal BUILD GAME.',
    'Copy slot {n} over your offline costumes? Close the offline game first. The current costumes are backed up first.':
        'Slot {n} über deine Offline-Kostüme kopieren? Schließe vorher das Offline-Spiel. Die aktuellen Kostüme werden vorher gesichert.',
    'Costume slots (online)':
        'Kostüm-Slots (online)',
    'Load slot':
        'Slot laden',
    'Load this slot into my save':
        'Diesen Slot in meinen Spielstand laden',
    'Offline save (default)':
        'Offline-Speicher (Standard)',
    'Online games now wear this look.':
        'Online-Spiele zeigen jetzt diesen Look.',
    'Pick slot 1 to 3 first; the offline save is not a slot.':
        'Wähle zuerst Slot 1 bis 3; der Offline-Speicher ist kein Slot.',
    'Pick the look online games use. Save copies your current offline costumes into the slot; load copies a slot into your offline save (the old save is backed up first). Offline play is not affected.':
        'Wähle den Look, den Online-Spiele tragen. Speichern kopiert deine aktuellen Offline-Kostüme in den Slot; Laden kopiert einen Slot in deinen Offline-Speicher (der alte Speicher wird vorher gesichert). Offline-Spiel bleibt unberührt.',
    'Save my costumes to this slot':
        'Meine Kostüme in diesen Slot speichern',
    'Slot {n}':
        'Slot {n}',
    'Slot {n} is now your offline costumes.':
        'Slot {n} ist jetzt dein Offline-Kostüm.',
    'That did not work: the slot is empty, or the save is missing or damaged.':
        'Das hat nicht geklappt: Der Slot ist leer, oder der Speicher fehlt oder ist beschädigt.',
    'Your current costumes are saved in slot {n}.':
        'Deine aktuellen Kostüme sind in Slot {n} gespeichert.',
    'empty':
        'leer',
    "Replace the costumes in slot {n} with your current offline costumes? The slot's old costumes are kept in save-backups first.":
        'Die Kostüme in Slot {n} durch deine aktuellen Offline-Kostüme ersetzen? Die alten Kostüme des Slots werden vorher in save-backups gesichert.',
})
# ---- Play by IP (lobby/t5lobby/tk_direct.py window, tk_views.py card in the login view's side column):
#      two friends play with no lobby server; status / reason / port lines of DESIGN_P1 7
MESSAGES.update({
    "A game is already running. Close it first.":
        "Es läuft schon ein Spiel. Schließe es zuerst.",
    "Asking your router to open the ports...":
        "Dein Router wird gebeten, die Ports zu öffnen...",
    "Connected to {name}. Opening the game connection...":
        "Mit {name} verbunden. Die Spielverbindung wird geöffnet...",
    "Connecting to the host...":
        "Verbinde mit dem Host...",
    "Could not reach the host. Check the address, and that the host pressed Host and opened TCP port {port}.":
        "Der Host ist nicht erreichbar. Prüfe die Adresse und ob der Host „Hosten“ gedrückt und TCP-Port {port} geöffnet hat.",
    "Draw against {name}.":
        "Unentschieden gegen {name}.",
    "Host":
        "Hosten",
    "Host a match, or type your friend's address and press Join.":
        "Hoste ein Match oder gib die Adresse deines Freundes ein und drücke „Beitreten“.",
    "Host's address:":
        "Adresse des Hosts:",
    "Hosting stopped.":
        "Hosten beendet.",
    "IPv6 addresses do not work here. Ask the host for an IPv4 address.":
        "IPv6-Adressen gehen hier nicht. Frag den Host nach einer IPv4-Adresse.",
    "In the same home network your friend types: {lan}":
        "Im selben Heimnetz gibt dein Freund ein: {lan}",
    "Join":
        "Beitreten",
    "Leave the match? Your game closes and the session ends for both of you.":
        "Das Match verlassen? Dein Spiel schließt sich und die Sitzung endet für euch beide.",
    "Log out of the lobby first. Play by IP works without a server.":
        "Melde dich zuerst von der Lobby ab. Per IP spielen geht ohne Server.",
    "Match over. Waiting for the result...":
        "Match vorbei. Warte auf das Ergebnis...",
    "Measuring the connection to {name}...":
        "Messe die Verbindung zu {name}...",
    "Nobody joined for 30 minutes. Hosting stopped and the ports are closed again.":
        "30 Minuten lang ist niemand beigetreten. Hosten beendet, die Ports sind wieder zu.",
    "Nobody pressed Play again. To play on, press Host and Join again.":
        "Niemand hat „Nochmal spielen“ gedrückt. Um weiterzuspielen, drückt wieder „Hosten“ und „Beitreten“.",
    "Only the host needs open ports: TCP {tcp} and UDP {udp}. The launcher asks your router to open them when Settings allow it.":
        "Nur der Host braucht offene Ports: TCP {tcp} und UDP {udp}. Der Launcher bittet deinen Router, sie zu öffnen, wenn die Einstellungen es erlauben.",
    "Other connections turned away: {count}":
        "Andere Verbindungen abgewiesen: {count}",
    "Play a friend directly by address. No account and no lobby server.":
        "Spiele direkt gegen einen Freund, nur mit seiner Adresse. Kein Konto und kein Lobby-Server.",
    "Play a friend directly, with no account and no lobby server. Casual matches only; nothing is reported anywhere. One of you hosts, the other types the host's address.":
        "Spiele direkt gegen einen Freund, ohne Konto und ohne Lobby-Server. Nur Casual-Matches; nichts wird irgendwo gemeldet. Einer von euch hostet, der andere gibt die Adresse des Hosts ein.",
    "Play again":
        "Nochmal spielen",
    "Play by IP":
        "Per IP spielen",
    "Play by IP is not available in this launcher.":
        "Per IP spielen gibt es in diesem Launcher nicht.",
    "Play by IP is running. Leave it first, then log in.":
        "Per IP spielen läuft. Beende es zuerst, dann melde dich an.",
    "Play by IP stopped. Press Host or Join again.":
        "Per IP spielen wurde beendet. Drücke wieder „Hosten“ oder „Beitreten“.",
    "Playing against {name}.":
        "Spiel gegen {name} läuft.",
    "Playing against {name}. The launchers lost their connection: the match goes on, but Play again will not be offered.":
        "Spiel gegen {name} läuft. Die Launcher haben ihre Verbindung verloren: Das Match geht weiter, aber „Nochmal spielen“ gibt es danach nicht.",
    "Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in the router.":
        "Router-Ports sind in den Einstellungen aus. Leite TCP {tcp} und UDP {udp} im Router an diesen PC ({lan}) weiter.",
    "Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC in the router.":
        "Router-Ports sind in den Einstellungen aus. Leite TCP {tcp} und UDP {udp} im Router an diesen PC weiter.",
    "Starting the match against {name}...":
        "Starte das Match gegen {name}...",
    "Starting the match against {name}: ping {ms} ms, input delay {delay} frames.":
        "Starte das Match gegen {name}: Ping {ms} ms, Input-Delay {delay} Frames.",
    "TCP port {port} is in use on this PC. Close the other program and press Host again.":
        "TCP-Port {port} wird auf diesem PC schon benutzt. Schließe das andere Programm und drücke wieder „Hosten“.",
    "The connection to the other PC was lost.":
        "Die Verbindung zum anderen PC ist abgebrochen.",
    "The game cannot continue this session. To play on, press Host and Join again.":
        "Das Spiel kann diese Sitzung nicht fortsetzen. Um weiterzuspielen, drückt wieder „Hosten“ und „Beitreten“.",
    "The game did not start.":
        "Das Spiel ist nicht gestartet.",
    "The host answered, but its UDP port {port} is not open. The host must open UDP {port} too.":
        "Der Host hat geantwortet, aber sein UDP-Port {port} ist nicht offen. Der Host muss auch UDP {port} öffnen.",
    "The host could not connect to this PC twice. Wait a minute, then try again.":
        "Der Host hat diesen PC zweimal nicht erreicht. Warte eine Minute und versuche es dann noch einmal.",
    "The host is busy with another player. Try again in a moment.":
        "Der Host ist gerade mit einem anderen Spieler beschäftigt. Versuche es gleich noch einmal.",
    "The match against {name} did not count: the connection between the games failed.":
        "Das Match gegen {name} zählt nicht: Die Verbindung zwischen den Spielen ist gescheitert.",
    "The match against {name} did not count: the two games did not agree.":
        "Das Match gegen {name} zählt nicht: Die beiden Spiele liefen auseinander.",
    "The other PC answered, but not like a T5DR Online host.":
        "Der andere PC hat geantwortet, aber nicht wie ein T5DR-Online-Host.",
    "The other PC sent something this version does not understand. Both players need the same version.":
        "Der andere PC hat etwas geschickt, das diese Version nicht versteht. Beide Spieler brauchen dieselbe Version.",
    "The other launcher is a different version. Both players need the same version of T5DR Online.":
        "Der andere Launcher hat eine andere Version. Beide Spieler brauchen dieselbe Version von T5DR Online.",
    "The session is over.":
        "Die Sitzung ist vorbei.",
    "The two game builds differ. Both players need the same version of T5DR Online and the same game.":
        "Die beiden Spiel-Builds sind verschieden. Beide Spieler brauchen dieselbe Version von T5DR Online und dasselbe Spiel.",
    "Type the host's address in numbers, like 203.0.113.5 or 203.0.113.5:7810.":
        "Gib die Adresse des Hosts in Zahlen ein, etwa 203.0.113.5 oder 203.0.113.5:7810.",
    "UDP port {port} is in use on this PC. Close the other program and try again.":
        "UDP-Port {port} wird auf diesem PC schon benutzt. Schließe das andere Programm und versuche es noch einmal.",
    "Waiting for your friend. Tell them your address.":
        "Warte auf deinen Freund. Sag ihm deine Adresse.",
    "Waiting for {name} to play again...":
        "Warte, ob {name} nochmal spielen will...",
    "Windows Firewall blocks {program}. Your friend cannot connect until you allow it for this network.":
        "Die Windows-Firewall blockiert {program}. Dein Freund kann sich erst verbinden, wenn du es für dieses Netzwerk erlaubst.",
    "Windows Firewall will ask about {program}. Choose Allow, or your friend cannot connect.":
        "Die Windows-Firewall wird nach {program} fragen. Wähle „Zugriff zulassen“, sonst kann sich dein Freund nicht verbinden.",
    "You are joining (player 2).":
        "Du trittst bei (Spieler 2).",
    "You are the host (player 1).":
        "Du bist der Host (Spieler 1).",
    "You left the match.":
        "Du hast das Match verlassen.",
    "You left. The session is over.":
        "Du bist gegangen. Die Sitzung ist vorbei.",
    "You lost against {name}.":
        "Du hast gegen {name} verloren.",
    "You lost {mine}-{theirs} against {name}.":
        "Du hast {mine}-{theirs} gegen {name} verloren.",
    "You won against {name}.":
        "Du hast gegen {name} gewonnen.",
    "You won {mine}-{theirs} against {name}.":
        "Du hast {mine}-{theirs} gegen {name} gewonnen.",
    "Your internet provider gives you no public IPv4 address of your own (DS-Lite or CGNAT). Friends outside your home probably cannot connect to this PC. Let your friend host.":
        "Dein Internetanbieter gibt dir keine eigene öffentliche IPv4-Adresse (DS-Lite oder CGNAT). Freunde außerhalb deines Zuhauses können sich wahrscheinlich nicht mit diesem PC verbinden. Lass deinen Freund hosten.",
    "Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in the router.":
        "Dein Router hat die Ports nicht geöffnet. Leite TCP {tcp} und UDP {udp} im Router an diesen PC ({lan}) weiter.",
    "Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC in the router.":
        "Dein Router hat die Ports nicht geöffnet. Leite TCP {tcp} und UDP {udp} im Router an diesen PC weiter.",
    "Your router opened the ports. Read your public address from the router's status page.":
        "Dein Router hat die Ports geöffnet. Deine öffentliche Adresse steht auf der Statusseite des Routers.",
    "Your router opened the ports. Your friend types: {address}":
        "Dein Router hat die Ports geöffnet. Dein Freund gibt ein: {address}",
    "{name} closed the game. The session is over.":
        "{name} hat das Spiel geschlossen. Die Sitzung ist vorbei.",
    "{name} is connecting...":
        "{name} verbindet sich...",
    "{name} left the match.":
        "{name} hat das Match verlassen.",
    "{name} left. The session is over.":
        "{name} ist gegangen. Die Sitzung ist vorbei.",
    "{name} reached you, but UDP port {port} did not get through. Check that UDP {port} is forwarded to this PC.":
        "{name} hat dich erreicht, aber UDP-Port {port} kam nicht durch. Prüfe, ob UDP {port} an diesen PC weitergeleitet wird.",
    "{name} wants to play again.":
        "{name} will nochmal spielen.",
})

# Local players on one PC.
MESSAGES.update({
    "One player": "Ein Spieler",
    "Keyboard and controller": "Tastatur und Controller",
    "Two on the keyboard": "Zwei an der Tastatur",
    "Two controllers": "Zwei Controller",
    "Your keyboard layouts share these keys: {keys}. Change them below.": "Deine Tastaturbelegungen teilen diese Tasten: {keys}. Ändere sie unten.",
    "Players on this PC": "Spieler an diesem PC",
    "Swap players": "Spieler tauschen",
    "Custom": "Benutzerdefiniert",
    "Player {keyboard}: keyboard. Player {controller}: controller. Swap players to switch sides.": "Spieler {keyboard}: Tastatur. Spieler {controller}: Controller. Mit „Spieler tauschen“ die Seiten wechseln.",
    "Player 1: first controller or keyboard. Player 2: second controller.": "Spieler 1: erster Controller oder Tastatur. Spieler 2: zweiter Controller.",
    "Player 1: keyboard and first controller, as usual.": "Spieler 1: Tastatur und erster Controller wie bisher.",
    "Custom player assignments. Choose a setup above or edit each controller below.": "Eigene Spielerzuordnung. Wähle oben eine Einrichtung oder bearbeite unten jeden Controller.",
    "Player setup changed. Save to keep it.": "Spielereinrichtung geändert. Zum Behalten speichern."
})

MESSAGES.update({"No keys bound": "Keine Tasten belegt"})

# Reviewed local-player controls.
MESSAGES.update({
    "Second keyboard player: choose \"Two on the keyboard\" above.": "Zweiter Tastaturspieler: oben „Zwei an der Tastatur“ wählen.",
    "Keyboard, player {n}": "Tastatur, Spieler {n}",
    "not used in this setup": "in dieser Einrichtung nicht verwendet",
    "Only the controller assigned to player {n}": "Nur der Controller von Spieler {n}",
    "arrow keys": "Pfeiltasten",
    "number pad {keys} (Num Lock on)": "Ziffernblock {keys} (Num Lock an)",
    "Space": "Leertaste",
    "Backspace": "Rücktaste",
    "Up arrow": "Pfeil hoch",
    "Left arrow": "Pfeil links",
    "Down arrow": "Pfeil runter",
    "Right arrow": "Pfeil rechts",
    "none": "keine",
    "Player {n}: {directions} and {attacks}. Start: {start}; Select: {select}.": "Spieler {n}: {directions} und {attacks}. Start: {start}; Select: {select}.",
    "Controllers are not used in this setup.": "Controller werden in dieser Einrichtung nicht verwendet.",
    "One player gives you your old keys back.": "„Ein Spieler“ gibt dir deine alten Tasten zurück.",
    "Xbox controllers": "Xbox-Controller",
    "DirectInput controllers": "DirectInput-Controller",
    "PlayStation controllers read directly": "direkt gelesene PlayStation-Controller",
    "Not read: {controllers}. To enable them, set {setting} = 1 in controls.ini.": "Nicht gelesen: {controllers}. Zum Aktivieren {setting} = 1 in controls.ini setzen.",
    "A controller assigned to player {player} is now assigned automatically so the first two players can use it.": "Ein Controller von Spieler {player} wird jetzt automatisch zugeordnet, damit die ersten beiden Spieler ihn verwenden können.",
    "Left stick, 8-way d-pad: a hitbox or stick in left-stick mode sends the direction as a stick; the game then reads it as d-pad presses. Left+Right (or Up+Down) at once happens on keyboards and hitboxes; the game cannot take both. These settings follow the controller when you swap players.": "Linker Stick, 8-Wege-Steuerkreuz: Eine Hitbox oder ein Arcade-Stick im Stick-Modus sendet Richtungen als Stick; das Spiel liest sie als Steuerkreuz. Links+Rechts (oder Hoch+Runter) gleichzeitig kann bei Tastaturen und Hitboxen vorkommen; das Spiel kann nicht beides verarbeiten. Diese Einstellungen folgen dem Controller beim Spielertausch.",
})

MESSAGES.update({"number pad {keys}": "Ziffernblock {keys}"})

# BUILD GAME: package selection, key refresh and decrypt diagnostics.
MESSAGES.update({
    "Choose your game package (.pkg) and its license (.rap) first. Both come from your own PSN purchase; T5DR Online does not contain the game.":
        "Wähle zuerst dein Spielpaket (.pkg) und seine Lizenz (.rap). Beide stammen aus deinem eigenen PSN-Kauf; T5DR Online enthält das Spiel nicht.",
    'Decrypting the game program failed (see the log above). The package has the right size. Tick "Redo every step" and press BUILD GAME again. If it fails again, the license file (.rap) or the key data does not fit: press "Report a problem".':
        'Das Entschlüsseln des Spielprogramms ist fehlgeschlagen (siehe Log oben). Das Paket hat die richtige Größe. Setze den Haken bei „Alle Schritte neu machen“ und drück noch einmal BUILD GAME. Klappt es wieder nicht, passen die Lizenzdatei (.rap) oder die Schlüsseldaten nicht: Drück „Problem melden“.',
    "Could not download the public PS3 key data from raw.githubusercontent.com (needed once, a few KB), even after 3 tries. Some internet providers and security programs block this host. Check your internet connection or firewall and press BUILD GAME again.":
        "Die öffentlichen PS3-Schlüsseldaten konnten auch nach 3 Versuchen nicht von raw.githubusercontent.com geladen werden (einmalig nötig, ein paar KB). Manche Internetanbieter und Sicherheitsprogramme blockieren diesen Host. Prüfe deine Internetverbindung oder Firewall und drück noch einmal BUILD GAME.",
    "Windows could not verify the certificate of raw.githubusercontent.com: run Windows Update, check the PC's date and time, or turn off HTTPS scanning in the antivirus program, then press BUILD GAME again.":
        "Windows konnte das Zertifikat von raw.githubusercontent.com nicht prüfen: Führe Windows Update aus, prüfe Datum und Uhrzeit des PCs oder schalte die HTTPS-Prüfung im Antivirenprogramm aus. Drück dann noch einmal BUILD GAME.",
    "Could not update the public PS3 key data; keeping the existing file for this package.":
        "Die öffentlichen PS3-Schlüsseldaten konnten nicht aktualisiert werden; für dieses Paket bleibt die vorhandene Datei erhalten.",
})

MESSAGES.update({"There is no free group of keyboard keys. Change the existing keys below, then try again.": "Es ist keine Tastengruppe frei. Ändere unten die vorhandenen Tasten und versuche es erneut."})

# Controller-reader review: player-facing guidance.
MESSAGES.update({
    "Online only one of you can play: the game follows the keys or the controller pressed last. Leave the other one alone during an online match.": "Online kann nur einer von euch spielen: Das Spiel folgt den zuletzt gedrückten Tasten oder dem zuletzt benutzten Controller. Lass den anderen während eines Online-Matches in Ruhe.",
    "Your old keys are back: arrow keys and A S Z X. Start: Enter; Select: Tab.": "Deine alten Tasten sind zurück: Pfeiltasten und A S Z X. Start: Enter; Select: Tab.",
    "Controller navigation is disabled by T5_PAD_NAV=0.": "Die Controller-Steuerung ist durch T5_PAD_NAV=0 ausgeschaltet."
})
