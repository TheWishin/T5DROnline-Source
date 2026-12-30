"""French texts for the launcher and the Online tab (t5lobby/i18n.py).

English text -> French text. The English text is the key, exactly as written in t("...") / N_("...");
the French one keeps the same {placeholders}. Friendly French in the tu-form, short and the way players
talk ("manette", "match", "salon"). Names players know from the game and the lobby stay as they are:
Quick Match, Ranked, BUILD GAME, Rematch, Rollback, lobby, input delay, ping, the character and rank names.

Machine-assisted translation: corrections from players are welcome (docs/ONLINE.md "Languages").
Same keys and groups as i18n_de.py; tests/test_i18n.py and tools/i18n_extract.py check every catalog.
"""

MESSAGES = {
    "This is not a defect of T5DR Online.":
        "Ce n'est pas un défaut de T5DR Online.",
    "This is a connection problem on this PC or its network.":
        "C'est un problème de connexion sur ce PC ou son réseau.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; the package is missing.":
        "BUILD GAME a besoin du paquet (.pkg) et de la licence (.rap) de ta propre copie ; le paquet manque.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; the license is missing.":
        "BUILD GAME a besoin du paquet (.pkg) et de la licence (.rap) de ta propre copie ; la licence manque.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; both are missing.":
        "BUILD GAME a besoin du paquet (.pkg) et de la licence (.rap) de ta propre copie ; les deux manquent.",
    "T5DR Online does not include these files and the developer cannot send them.":
        "T5DR Online ne fournit pas ces fichiers et le développeur ne peut pas te les envoyer.",
    "Choose both files on the Build tab; a report is not needed for this.":
        "Choisis les deux fichiers dans l'onglet Compiler ; inutile d'envoyer un rapport pour cela.",
    "The chosen .rap is not a valid 16-byte license file.":
        "Le fichier .rap choisi n'est pas une licence valide de 16 octets.",
    "Choose the license (.rap) from your own copy on the Build tab.":
        "Choisis la licence (.rap) de ta propre copie dans l'onglet Compiler.",
    "The chosen game version or edition cannot be built by this port.":
        "Ce portage ne peut pas compiler la version ou l'édition du jeu choisie.",
    "Check the supported editions on the Build tab and choose a supported copy you own.":
        "Consulte les éditions compatibles dans l'onglet Compiler et choisis une copie compatible que tu possèdes.",
    "The build could not download key data from raw.githubusercontent.com.":
        "La compilation n'a pas pu télécharger les données de clés depuis raw.githubusercontent.com.",
    "Some networks block this host; try again later or on another network.":
        "Certains réseaux bloquent ce serveur ; réessaie plus tard ou sur un autre réseau.",
    "What happened?": "Que s'est-il passé ?",
    "Please describe what happened before sending this report.":
        "Décris ce qui s'est passé avant d'envoyer ce rapport.",
    "Please write one sentence about what happened, in any language. Press Send again to send it without.":
        "Écris une phrase sur ce qui s'est passé, dans la langue de ton choix. Appuie encore sur Envoyer pour l'envoyer sans texte.",
    "Press Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 to {folder}. "
    "Includes game sound only. Disabled while power saving is on. Windows only.":
        "Appuyez sur Ctrl+F10 ou maintenez SELECT + R3 pendant 1 seconde pour enregistrer un MP4 dans {folder}. Inclut uniquement le son du jeu. Désactivé en mode économie d’énergie. Windows uniquement.",
    "RecompLauncher updates this copy":
        "RecompLauncher met à jour cette copie",
    "Use the login saved on this PC for {name} on {server} in this copy?":
        "Utiliser pour cette copie la connexion de {name} sur {server} enregistrée sur ce PC ?",
    "Save report in the reports folder":
        "Enregistrer le rapport dans le dossier reports",
    "The zip with your logs and settings will be saved in {folder}.":
        "Le fichier zip contenant tes journaux et réglages sera enregistré dans {folder}.",
    "Arcade Mode with the Tekken 5 stages":
        "Mode Arcade avec les stages de Tekken 5",
    "Auto": 'Auto',
    'Auto: as the game does it (the European version vibrates, the US version does not). Xbox controllers only.':
        'Auto : comme dans le jeu (la version européenne vibre, la version américaine non). Manettes Xbox uniquement.',
    "Controller vibration": "Vibration de la manette",
    "Weak": "Faible",
    "Normal": "Normale",
    "OpenRecomp-FGC is open: you can be online in one launcher at a time.":
        "OpenRecomp-FGC est ouvert : tu peux être en ligne dans un seul lanceur à la fois.",
    "Search stopped because the game is running in another launcher. You are still logged in.":
        "Recherche arrêtée car le jeu tourne dans un autre lanceur. Tu restes connecté.",
    "{count} other player(s) are searching with a different build":
        "{count} autres joueurs cherchent avec une build différente",
    'T5DR Online {latest} is out. Update the launcher (it offers the update when it starts, or press "Check for updates").':
        'T5DR Online {latest} est disponible. Mets le lanceur à jour (il propose la mise à jour au démarrage, ou clique sur « Rechercher des mises à jour »).',
    "{gpu}: graphics device lost": "{gpu} : périphérique graphique perdu",
    "Game log: {gpu} was selected and the graphics device was lost.":
        "Journal du jeu : {gpu} était sélectionné et le périphérique graphique a été perdu.",
    "{gpu} lost the graphics device (exit code 12). Close GPU-heavy programs and overlays, and choose Lowest (0.5x) Internal resolution. If this PC has another GPU, select it for t5dr.exe in Windows Graphics settings. A newer Intel driver does not help: since 2021 Intel's drivers switch DirectX 12 off for this chip. These steps may not fix it. If it still fails, click Report a problem and send the report to the maintainer.":
        "{gpu} a perdu le périphérique graphique (code de sortie 12). Ferme les programmes gourmands en GPU et les overlays, puis choisis la résolution interne la plus basse (0,5x). Si ce PC a un autre GPU, sélectionne-le pour t5dr.exe dans les paramètres graphiques de Windows. Un pilote Intel plus récent n'aide pas : depuis 2021, les pilotes d'Intel désactivent DirectX 12 sur cette puce. Ces étapes peuvent ne pas résoudre le problème. Si l'échec persiste, clique sur Signaler un problème et envoie le rapport au mainteneur.",
    "private messages are unavailable": "les messages privés sont indisponibles",
    "private messages: slow down": "messages privés : ralentis",
    "write a private message first": "écris d'abord un message privé",
    "muted is a boolean": "muted doit être un booléen",
    "the private mute list is full": "la liste des messages privés masqués est pleine",
    "private reports: slow down": "signalements privés : ralentis",
    "choose between 1 and 5 private message lines": "choisis entre 1 et 5 lignes de messages privés",
    "these private message lines cannot be verified; reconnect and try new lines":
        "ces lignes de messages privés ne peuvent pas être vérifiées ; reconnecte-toi et essaie avec de nouvelles lignes",
    # Private chat.
    "Private messages": "Messages privés",
    "Private messages ({count})": "Messages privés ({count})",
    "Message player": "Envoyer un message",
    "Private messages are relayed, not saved by the server. Only lines you select are sent with a report.":
        "Le serveur transmet les messages privés sans les enregistrer. Seules les lignes que tu sélectionnes sont envoyées avec un signalement.",
    "Message {name}": "Message à {name}",
    "Report selected lines": "Signaler les lignes sélectionnées",
    "Select up to {count} lines to report.": "Sélectionne jusqu'à {count} lignes à signaler.",
    "Send selected lines to moderators?": "Envoyer les lignes sélectionnées aux modérateurs ?",
    "Report sent to moderators.": "Signalement envoyé aux modérateurs.",
    "Private chat is unavailable on this server.": "Le chat privé est indisponible sur ce serveur.",
    "Private messages are kept only until you log out or close the launcher.":
        "Les messages privés sont conservés seulement jusqu'à ta déconnexion ou la fermeture du lanceur.",
    "Block {name}? This also leaves any running match against them.":
        "Bloquer {name} ? Tu quitteras aussi tout match en cours contre cette personne.",
    "DEV": "DEV",
    "Mention a player with @name; press Tab to complete.": "Mentionnez un joueur avec @name ; appuyez sur Tab pour compléter.",
    # ---- lobby/t5lobby/tk_ranked_chars.py and its profile column headings (1.2.0)
    "Ranked by character": "Ranked par personnage",
    "No ranked games played.": "Aucune partie Ranked jouée.",
    "Games": "Parties",
    "Losses": "Défaites",
    "Draws": "Matchs nuls",
    # Simultaneous room tables (1.2.0)
    "mode is line or tables": "le mode est line ou tables",
    "table is 1 to {count}": "la table va de 1 à {count}",
    "simultaneous room tables need a newer launcher; update it": "les tables simultanées nécessitent un launcher plus récent ; mets-le à jour",
    "simultaneous room tables are casual and cannot be training rooms": "les tables simultanées sont amicales et ne peuvent pas être des salons d'entraînement",
    "this room does not have simultaneous tables": "ce salon n'a pas de tables simultanées",
    "choose two different players for the table": "choisis deux joueurs différents pour la table",
    "choose available players and an idle table": "choisis des joueurs disponibles et une table libre",
    "you cannot pair these players": "tu ne peux pas former une paire avec ces joueurs",
    "One match, taking turns": "Un match, chacun son tour",
    "Several matches at once": "Plusieurs matchs à la fois",
    "Room format:": "Format du salon :",
    "Tables...": "Tables...",
    "Room tables": "Tables du salon",
    "Table {table}: {players}": "Table {table} : {players}",
    "Empty table": "Table libre",
    "Available: {names}": "Disponibles : {names}",
    "Away: {names}": "Absents : {names}",
    "Table:": "Table :",
    "Player 1:": "Joueur 1 :",
    "Player 2:": "Joueur 2 :",
    "Set pair": "Former la paire",
    "Watch table": "Regarder la table",
    "Select two different available players.": "Choisis deux joueurs disponibles différents.",
    "Select a table.": "Choisis une table.",
    "Available to play": "Disponible pour jouer",
    "You are away until you press Available to play.": "Tu restes absent jusqu'à ce que tu appuies sur Disponible pour jouer.",
    "You are available for a free table.": "Tu es disponible pour une table libre.",
    "this server has no simultaneous room tables": "ce serveur ne propose pas de tables simultanées dans les salons",
    # Casual first-to sets (1.2.0)
    "the casual set goes on by itself": "le set amical continue automatiquement",
    "FT{wins}": "FT{wins}",
    "Casual sets:": "Sets amicaux :",
    "First to:": "Premier à :",
    "Older launchers play single games.": "Les anciens launchers jouent des parties individuelles.",
    "Casual set": "Set amical",
    "Casual set vs {name}": "Set amical contre {name}",
    "CASUAL SET · FT{wins}": "SET AMICAL · FT{wins}",
    "Leave set": "Quitter le set",
    "Leave the casual set": "Quitter le set amical",
    "Leave this casual set?\n\nCompleted games keep their results. No set penalty or rating change.": "Quitter ce set amical ?\n\nLes résultats des parties terminées sont conservés. Aucune pénalité de set ni changement de classement.",
    "The casual set ended {mine}-{theirs}. Completed games keep their results; no rating change.": "Le set amical s'est terminé à {mine}-{theirs}. Les résultats des parties terminées sont conservés ; aucun changement de classement.",
    "first_to: 1, 2, 3, 5 or 10": "first_to : 1, 2, 3, 5 ou 10",
    # ---- launcher/controls_edit.py
    "Removed {sources} from your buttons: that is L2 / R2 at rest on a PlayStation pad, so the game held them all the time. Save to keep this.":
        "{sources} retiré de tes boutons : c'est L2 / R2 au repos sur une manette PlayStation, donc le jeu les gardait enfoncés en permanence. Enregistre pour garder ce changement.",
    "Attack buttons": "Boutons d'attaque",
    "Several buttons with one press (macros)": "Plusieurs boutons en un appui (macros)",
    "Start, Select and the other buttons": "Start, Select et les autres boutons",
    "Directions": "Directions",
    "1 (Left Punch)": "1 (Poing gauche)",
    "2 (Right Punch)": "2 (Poing droit)",
    "3 (Left Kick)": "3 (Pied gauche)",
    "4 (Right Kick)": "4 (Pied droit)",
    "Select": "Select",
    "Start / pause": "Start / pause",
    "Down": "Bas",
    "Left": "Gauche",
    "Up": "Haut",
    "Right": "Droite",
    "PlayStation pad, default": "Manette PlayStation, par défaut",
    "Xbox pad, default": "Manette Xbox, par défaut",
    "X Y A B are 1 2 3 4; bumpers and triggers are L1 R1 L2 R2.":
        "X Y A B sont 1 2 3 4 ; bumpers et gâchettes sont L1 R1 L2 R2.",
    "Square Triangle Cross Circle are 1 2 3 4 (DualShock 4, DualSense and most "
    "PS3/PS4-mode sticks).":
        "Carré Triangle Croix Rond sont 1 2 3 4 (DualShock 4, DualSense et la plupart des sticks en mode PS3/PS4).",
    "Switch pad, default": "Manette Switch, par défaut",
    "Y X B A are 1 2 3 4 (Switch Pro controller, sticks in Switch mode).":
        "Y X B A sont 1 2 3 4 (manette Switch Pro, sticks en mode Switch).",
    "Xbox-style pad (generic)": "Manette type Xbox (générique)",
    "A B X Y buttons and LB RB, for Xbox-like pads that Windows does not give to XInput.":
        "Boutons A B X Y et LB RB, pour les manettes type Xbox que Windows ne confie pas à XInput.",
    "8-button stick (Vewlix layout)": "Stick 8 boutons (disposition Vewlix)",
    "Top row 1 2 [1+2] [1+3], bottom row 3 4 [3+4] [2+4]: X Y RB LB over A B RT LT.":
        "Rangée du haut 1 2 [1+2] [1+3], du bas 3 4 [3+4] [2+4] : X Y RB LB au-dessus de A B RT LT.",
    "Top row 1 2 [1+2] [1+3], bottom row 3 4 [3+4] [2+4]: B1 B4 B6 B5 over B2 B3 B8 B7.":
        "Rangée du haut 1 2 [1+2] [1+3], du bas 3 4 [3+4] [2+4] : B1 B4 B6 B5 au-dessus de B2 B3 B8 B7.",
    "6-button stick (Noir / Sega Astro)": "Stick 6 boutons (Noir / Sega Astro)",
    "Top row 1 2 [1+2], bottom row 3 4 [3+4]: X Y RB over A B RT. LB and LT stay L1 and "
    "L2.":
        "Rangée du haut 1 2 [1+2], du bas 3 4 [3+4] : X Y RB au-dessus de A B RT. LB et LT restent L1 et L2.",
    "Top row 1 2 [1+2], bottom row 3 4 [3+4]: B1 B4 B6 over B2 B3 B8. B5 and B7 stay L1 "
    "and L2.":
        "Rangée du haut 1 2 [1+2], du bas 3 4 [3+4] : B1 B4 B6 au-dessus de B2 B3 B8. B5 et B7 restent L1 et L2.",
    "Hitbox": "Hitbox",
    "The 8-button layout above. Directions come from the d-pad or the left stick, which "
    "is read as 8-way d-pad presses; left+right (up+down) at once cancel.":
        "La disposition 8 boutons ci-dessus. Les directions viennent de la croix ou du stick gauche, lu comme une "
        "croix 8 directions ; gauche+droite (haut+bas) en même temps s'annulent.",
    "The 8-button layout above. Directions come from the hat or the left stick, which is "
    "read as 8-way d-pad presses; left+right (up+down) at once cancel.":
        "La disposition 8 boutons ci-dessus. Les directions viennent du hat ou du stick gauche, lu comme une croix 8 "
        "directions ; gauche+droite (haut+bas) en même temps s'annulent.",
    "The file has {n} settings; the game reads at most {max}.":
        "Le fichier contient {n} réglages ; le jeu en lit au plus {max}.",
    "The file has {n} sections; the game reads at most {max}.":
        "Le fichier contient {n} sections ; le jeu en lit au plus {max}.",
    "Changed lines of {sections} that would have overridden this ({what}).":
        "Lignes modifiées de {sections} qui auraient remplacé ceci ({what}).",
    "Lines of your file in other sections still change some buttons.":
        "Des lignes de ton fichier dans d'autres sections changent encore certains boutons.",
    "Other lines in your file ({sections}) still change this layout.":
        "D'autres lignes de ton fichier ({sections}) changent encore cette disposition.",
    "{n} lines removed.": "{n} lignes supprimées.",
    # ---- launcher/controls_ui.py
    "DirectInput controller": "Manette DirectInput",
    "Xbox pad (XInput)": "Manette Xbox (XInput)",
    "PlayStation pad, read directly": "Manette PlayStation, lue directement",
    "Arrows move; A S on top are 1 2, Z X below are 3 4. Q W are L1 R1, 1 2 are L2 R2, Enter is Start, Tab is Select.": "Les flèches déplacent ; A S en haut sont 1 2, Z X en dessous 3 4. Q W sont L1 R1, 1 2 sont L2 R2, Entrée est Start, Tab est Select.",
    "Arrows move; number pad 4 5 are 1 2, 1 2 are 3 4, 6 is 1+2, 3 is 3+4 (Num Lock on).": "Les flèches déplacent ; pavé numérique 4 5 sont 1 2, 1 2 sont 3 4, 6 est 1+2, 3 est 3+4 (Verr Num actif).",
    "Esc (leaves the game)": "Échap (quitte le jeu)",
    "F11 (fullscreen)": "F11 (plein écran)",
    'F2 (training overlay)': "F2 (affichage d'entraînement)",
    "Keyboard, second player": "Clavier, second joueur",
    "Keyboard: WASD and U I J K": "Clavier : WASD et U I J K",
    "Keyboard: arrows and A S Z X": "Clavier : flèches et A S Z X",
    "Keyboard: arrows and number pad": "Clavier : flèches et pavé numérique",
    "Keyboard: pick a game button, then Set selected (or double-click it) and press the key. Esc stops. The game reads the keyboard while its window has the focus.": "Clavier : choisis un bouton du jeu, puis « Régler la sélection » (ou double-clic) et appuie sur la touche. Échap arrête. Le jeu lit le clavier tant que sa fenêtre a le focus.",
    "Press only that one key. Esc stops.": "Appuie sur cette seule touche. Échap arrête.",
    "Press the key for {button}...": "Appuie sur la touche pour {button}...",
    "W A S D move; U I are 1 2, J K are 3 4, O is 1+2, L is 3+4. Y P are L1 R1, H and ; are L2 R2, Enter is Start, Backspace is Select.": "W A S D déplacent ; U I sont 1 2, J K sont 3 4, O est 1+2, L est 3+4. Y P sont L1 R1, H et ; sont L2 R2, Entrée est Start, Retour arrière est Select.",
    "{key} is the game's own key; press another one.": '{key} est une touche du jeu lui-même ; appuie sur une autre.',
    "{source} is also {other} for the second keyboard player.": "{source} est aussi {other} pour le second joueur au clavier.",
    "Controls - T5DR Online": "Commandes - T5DR Online",
    "Press a button on a controller to pick it, then set its buttons. The game reads the "
    "file when it starts.":
        "Appuie sur un bouton d'une manette pour la choisir, puis règle ses boutons. Le jeu lit le fichier au "
        "démarrage.",
    "Controllers": "Manettes",
    "Player": "Joueur",
    "Controller": "Manette",
    "Pressed now": "Appuyé",
    "Move through this window with the controller": "Naviguer dans cette fenêtre à la manette",
    "Buttons": "Boutons",
    "Game button": "Bouton du jeu",
    "Controller button": "Bouton de la manette",
    "Set up all buttons": "Régler tous les boutons",
    "Set up directions": "Régler les directions",
    "Set selected": "Régler la sélection",
    "Clear": "Effacer",
    "Layout": "Disposition",
    "Use this layout": "Utiliser cette disposition",
    "Reset to defaults": "Rétablir par défaut",
    "Your changes apply to": "Tes changements s'appliquent à",
    "Player and directions": "Joueur et directions",
    "Automatic": "Automatique",
    "Player 1": "Joueur 1",
    "Player 2": "Joueur 2",
    "8-way d-pad": "Croix 8 directions",
    "Analog stick": "Stick analogique",
    "Both cancel (neutral)": "Les deux s'annulent (neutre)",
    "Up wins (Up+Down is Up)": "Haut l'emporte (Haut+Bas = Haut)",
    "Last direction wins": "La dernière direction l'emporte",
    "Pass both through": "Laisser passer les deux",
    "This controller is": "Cette manette est",
    "Left stick": "Stick gauche",
    "Opposite directions": "Directions opposées",
    "Skip": "Passer",
    "Stop": "Arrêter",
    "Save": "Enregistrer",
    "Revert": "Rétablir",
    "Close": "Fermer",
    "no controller": "aucune manette",
    "Controllers cannot be read on this PC.": "Impossible de lire les manettes sur ce PC.",
    "No controller found. Plug one in; it shows up here by itself.":
        "Aucune manette trouvée. Branches-en une ; elle apparaîtra ici toute seule.",
    "No controller chosen": "Aucune manette choisie",
    "This controller model ({vid}:{pid})": "Ce modèle de manette ({vid}:{pid})",
    "This controller model (no USB ID)": "Ce modèle de manette (sans ID USB)",
    "All DirectInput controllers": "Toutes les manettes DirectInput",
    "All Xbox pads (XInput)": "Toutes les manettes Xbox (XInput)",
    "no player": "aucun joueur",
    "player {n}": "joueur {n}",
    "yours": "perso",
    "Your own layout": "Ta propre disposition",
    "Player {n}": "Joueur {n}",
    "Buttons you set yourself, or a mix. Pick a layout to start from it.":
        "Des boutons réglés par toi, ou un mélange. Choisis une disposition pour partir de celle-ci.",
    "On the controller: {up} / {down} choose a button, {accept} sets it, {clear} clears "
    "it, {save} saves, {back} closes. The game reads the file when it starts.":
        "À la manette : {up} / {down} choisissent un bouton, {accept} le règle, {clear} l'efface, {save} enregistre, "
        "{back} ferme. Le jeu lit le fichier au démarrage.",
    "(no game button)": "(aucun bouton du jeu)",
    "Press a button on a controller first, or pick one in the list.":
        "Appuie d'abord sur un bouton d'une manette, ou choisis-en une dans la liste.",
    "Press the button for {button}...": "Appuie sur le bouton pour {button}...",
    "Press only that one button on the controller.": "Appuie uniquement sur ce bouton de la manette.",
    "{n} of {total}.": "{n} sur {total}.",
    "Wait a few seconds to skip it.": "Attends quelques secondes pour le passer.",
    "That was several buttons at once ({sources}). Press one button only.":
        "C'était plusieurs boutons à la fois ({sources}). Appuie sur un seul.",
    "{button}: skipped.": "{button} : passé.",
    "{button} = {source}.": "{button} = {source}.",
    "{source} was {other}; that one has no button now.": "{source} était {other} ; celui-ci n'a plus de bouton.",
    "Stopped.": "Arrêté.",
    "{button}: cleared.": "{button} : effacé.",
    "Layout: {name}.": "Disposition : {name}.",
    "Pick a layout in the list first.": "Choisis d'abord une disposition dans la liste.",
    "Put {name} back to the default buttons? Your comments and other settings in "
    "controls.ini stay.":
        "Remettre {name} sur les boutons par défaut ? Tes commentaires et autres réglages dans controls.ini restent.",
    "The part of the file that is for all {kind} controllers has button lines too. Reset "
    "those as well?":
        "La partie du fichier pour toutes les manettes {kind} contient aussi des lignes de boutons. Les remettre par "
        "défaut aussi ?",
    "Reset to the defaults. Save to keep it.": "Remis par défaut. Enregistre pour le garder.",
    "{name} is {player}. Save to keep it.": "{name} est {player}. Enregistre pour le garder.",
    "controls.ini changed": "controls.ini a changé",
    "controls.ini was changed by something else since this screen opened. Overwrite it "
    "with your settings? (The old file is kept as controls.ini.bak.)":
        "controls.ini a été modifié par autre chose depuis l'ouverture de cet écran. L'écraser avec tes réglages ? "
        "(L'ancien fichier est gardé sous controls.ini.bak.)",
    "Could not save: {error}": "Impossible d'enregistrer : {error}",
    "Saved {path}. The game reads it when it starts.": "{path} enregistré. Le jeu le lit au démarrage.",
    "The game that is running keeps its old buttons until you start it again.":
        "Le jeu en cours garde ses anciens boutons jusqu'à ce que tu le relances.",
    "Changes undone.": "Changements annulés.",
    "There are unsaved changes. Save them first, or close with the mouse.":
        "Il y a des changements non enregistrés. Enregistre-les d'abord, ou ferme avec la souris.",
    "Controls": "Commandes",
    "Save the changes to controls.ini?": "Enregistrer les changements dans controls.ini ?",
    # ---- launcher/core.py
    "Auto (laptops, handhelds, integrated graphics)": "Auto (portables, handhelds, puce graphique intégrée)",
    "On": "Activé",
    "a mobile processor": "un processeur mobile",
    "battery saver is on": "l'économiseur de batterie de Windows est activé",
    "the Power saver power plan is on": "le mode de gestion « Économie d'énergie » est actif",
    "this PC has a battery (laptop or handheld)": "ce PC a une batterie (portable ou handheld)",
    "Inputs": "Inputs",
    "Inputs + frame data": "Inputs + données de frames",
    "Auto (Windows language)": "Auto (langue de Windows)",
    "No package chosen.": "Aucun paquet choisi.",
    "File not found.": "Fichier introuvable.",
    "Cannot read the file: {error}": "Impossible de lire le fichier : {error}",
    "This is not a PS3 package (.pkg).": "Ce n'est pas un paquet PS3 (.pkg).",
    "{id}  ({size} bytes) -- the supported version": "{id}  ({size} octets) -- la version prise en charge",
    '{id}  ({size} bytes) -- the European version 01.00: it plays offline only and cannot go online (the European Online edition, version 02.00 or 02.01, can).':
        "{id}  ({size} octets) -- la version européenne 01.00 : elle ne joue qu'hors ligne et ne peut pas aller en ligne (l'édition européenne Online, version 02.00 ou 02.01, le peut).",
    "checking the game version inside the package…": "vérification de la version du jeu dans le paquet…",
    "{id}  ({size} bytes) -- Tekken 5 DR, but not the supported package ({supported}). "
    "The build will most likely refuse it.":
        "{id}  ({size} octets) -- Tekken 5 DR, mais pas le paquet pris en charge ({supported}). La compilation le "
        "refusera très probablement.",
    "{id}  ({size} bytes) -- not Tekken 5 DR Online ({title_id}).":
        "{id}  ({size} octets) -- pas Tekken 5 DR Online ({title_id}).",
    "No license chosen. The .rap is the PSN license of your own purchase (UP0700-NPUB30009_00-...rap): from your PS3's exdata folder or the tool you used to back up your own purchase. The game cannot be built without your own license.":
        "Aucune licence choisie. Le .rap est la licence PSN de ton propre achat (UP0700-NPUB30009_00-...rap) : il vient du dossier exdata de ta PS3 ou de l'outil avec lequel tu as sauvegardé ton achat. Le jeu ne peut pas être créé sans ta propre licence.",
    "Not a PS3 license: a .rap file is exactly 16 bytes.":
        "Ce n'est pas une licence PS3 : un fichier .rap fait exactement 16 octets.",
    "{name} -- matches the supported package": "{name} -- correspond au paquet pris en charge",
    "{name} -- matches the package": "{name} -- correspond au paquet",
    "{name} -- the name does not match the package's content ID; it may be the wrong "
    "license.":
        "{name} -- le nom ne correspond pas au content ID du paquet ; ce n'est peut-être pas la bonne licence.",
    "The output folder": "Le dossier de sortie",
    "This folder": "Ce dossier",
    "{label} has a long path ({bytes} bytes). Windows allows only {max} characters for a "
    "file path, and the build writes files about {room} characters deeper. Move the "
    "folder to a short path, for example {example}.":
        "{label} a un chemin long ({bytes} octets). Windows n'autorise que {max} caractères pour un chemin de "
        "fichier, et la compilation écrit des fichiers environ {room} caractères plus loin. Déplace le dossier vers "
        "un chemin court, par exemple {example}.",
    "This folder is inside OneDrive. OneDrive would upload about 1 GB of game data and "
    "can lock files while the game is built. Move the folder out of OneDrive, for "
    "example to {example}.":
        "Ce dossier est dans OneDrive. OneDrive enverrait environ 1 Go de données du jeu et peut verrouiller des "
        "fichiers pendant la compilation. Sors le dossier de OneDrive, par exemple vers {example}.",
    "This folder is in Program Files, where Windows does not let programs write. Move it "
    "to a folder of your own, for example {example}.":
        "Ce dossier est dans Program Files (Programmes), où Windows n'autorise pas les programmes à écrire. "
        "Déplace-le dans un dossier à toi, par exemple {example}.",
    "Windows does not let the launcher write into this folder. Move it to a folder of "
    "your own, for example {example}.":
        "Windows n'autorise pas le launcher à écrire dans ce dossier. Déplace-le dans un dossier à toi, par exemple "
        "{example}.",
    "This folder is on a network share. Building and playing from there is slow and was "
    "not tested; copy it to a local drive.":
        "Ce dossier est sur un partage réseau. Compiler et jouer depuis là est lent et n'a pas été testé ; copie-le "
        "sur un disque local.",
    "The last build was not finished. Click BUILD GAME: it continues with what is already there.":
        "La dernière compilation n'est pas allée au bout. Clique sur BUILD GAME : elle reprend avec ce qui est déjà là.",
    "The game is not built yet. Open the Build tab, choose your .pkg and .rap, press "
    "BUILD GAME.":
        "Le jeu n'est pas encore compilé. Ouvre l'onglet Compiler, choisis ton .pkg et ton .rap, puis appuie sur "
        "BUILD GAME.",
    "t5dr.exe is there but the game data is missing. Build again.":
        "t5dr.exe est là, mais les données du jeu manquent. Recompile.",
    "The decrypted program has SHA-1 {sha}..., not the supported version. Build again "
    "from the supported package.":
        "Le programme déchiffré a le SHA-1 {sha}..., ce n'est pas la version prise en charge. Recompile à partir du "
        "paquet pris en charge.",
    "Build the game once (about 2 minutes): this version of the launcher changes the "
    "game code. Click BUILD GAME. Your unpacked game and saves are kept; only the code "
    "is translated and compiled again.":
        "Compile le jeu une fois (environ 2 minutes) : cette version du launcher change le code du jeu. Clique sur "
        "BUILD GAME. Ton jeu décompressé et tes sauvegardes sont conservés ; seul le code est retraduit et "
        "recompilé.",
    "Ready: {title_id} v{version}, program SHA-1 {sha}... verified, built {when}.":
        "Prêt : {title_id} v{version}, SHA-1 du programme {sha}... vérifié, compilé {when}.",
    "Check & decrypt": "Vérifier et déchiffrer",
    "Key data": "Données de clés",
    "Recompiler": "Recompilateur",
    "Unpack": "Extraire",
    "Compile": "Compiler",
    "Game files": "Fichiers du jeu",
    "Sound core": "Moteur audio",
    "Shaders": "Shaders",
    "Translate code": "Traduire le code",
    "The translation step has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
    "working. If nothing changes, close other programs, press Cancel and then BUILD GAME again; build.log "
    "has the details.":
        "L'étape « Traduire le code » n'a rien affiché depuis {minutes} minutes. Sur un PC lent ou très occupé, elle "
        "peut encore travailler. Si rien ne change, ferme les autres programmes, clique sur Annuler puis à nouveau "
        "sur BUILD GAME ; build.log contient les détails.",
    "The graphics card stopped working for the game (the driver crashed, was reset or "
    "updated). Start the game again. If it happens again, update the graphics driver.":
        "La carte graphique a cessé de fonctionner pour le jeu (le pilote a planté, a été réinitialisé ou mis à "
        "jour). Relance le jeu. Si ça se reproduit, mets à jour le pilote graphique.",
    "This PC's graphics card or driver cannot run Direct3D 12. Install the newest "
    "graphics driver from AMD, Intel or NVIDIA.":
        "La carte graphique ou le pilote de ce PC ne gère pas Direct3D 12. Installe le dernier pilote graphique "
        "d'AMD, Intel ou NVIDIA.",
    "This processor is too old for the game: it lacks the SSE4.1 instructions "
    "(processors from about 2008 on have them).":
        "Ce processeur est trop ancien pour le jeu : il lui manque les instructions SSE4.1 (les processeurs depuis "
        "2008 environ les ont).",
    "The game was built on a PC with a newer processor (AVX2). Press BUILD GAME to build "
    "it again for this PC; your saves are kept.":
        "Le jeu a été compilé sur un PC avec un processeur plus récent (AVX2). Appuie sur BUILD GAME pour le "
        "recompiler pour ce PC ; tes sauvegardes sont conservées.",
    "t5dr_game.dll could not be loaded (missing or blocked). Press BUILD GAME again, and "
    "look in the antivirus quarantine.":
        "Impossible de charger t5dr_game.dll (absent ou bloqué). Appuie à nouveau sur BUILD GAME et regarde dans la "
        "quarantaine de l'antivirus.",
    "The game could not get back to character select after the last match and closed "
    "itself. It starts again for your next match.":
        "Le jeu n'a pas pu revenir à la sélection des personnages après le dernier match et s'est fermé. Il "
        "redémarre pour ton prochain match.",
    "The game stopped after a crash (exit code {code}). The game log has the details.":
        "Le jeu s'est arrêté après un plantage (code de sortie {code}). Le journal du jeu contient les détails.",
    "The game stopped (exit code {code}). The game log has the details.":
        "Le jeu s'est arrêté (code de sortie {code}). Le journal du jeu contient les détails.",
    "t5dr.exe is not built yet": "t5dr.exe n'est pas encore compilé",
    "Lowest (0.5x)": "Minimale (0,5x)",
    "Lower (0.75x)": "Basse (0,75x)",
    "Native (720p)": "Native (720p)",
    "1080p (1.5x)": "1080p (1,5x)",
    "1440p (2x)": "1440p (2x)",
    "4K (3x)": "4K (3x)",
    "The 3D scene at half size (a quarter of its pixels); HUD and text stay sharp. "
    "For integrated graphics and old laptops.":
        "La scène 3D à moitié de sa taille (un quart de ses pixels) ; le HUD et le texte restent nets. Pour les "
        "puces graphiques intégrées et les vieux portables.",
    "The 3D scene at 3/4 size (about half of its pixels); HUD and text stay sharp. "
    "For weak graphics cards.":
        "La scène 3D aux 3/4 de sa taille (environ la moitié de ses pixels) ; le HUD et le texte restent nets. Pour "
        "les cartes graphiques modestes.",
    "The PS3's 1280 x 720. Light on any graphics card; the picture is scaled to your window.":
        "Le 1280 x 720 de la PS3. Léger pour toute carte graphique ; l'image est mise à l'échelle de ta fenêtre.",
    "1920 x 1080: 2.25x the pixels of Native. Sharp on Full HD screens. "
    "If fights drop below 60 fps, go one step down.":
        "1920 x 1080 : 2,25x les pixels de Native. Net sur les écrans Full HD. Si les combats passent sous 60 fps, "
        "descends d'un cran.",
    "2560 x 1440: 4x the pixels of Native. For strong graphics cards. "
    "If fights drop below 60 fps, go one step down.":
        "2560 x 1440 : 4x les pixels de Native. Pour les cartes graphiques puissantes. Si les combats passent sous "
        "60 fps, descends d'un cran.",
    "3840 x 2160: 9x the pixels of Native. For very strong graphics cards "
    "(an RTX 3090 needs 1-2 ms of a 16.7 ms frame). If fights drop below 60 fps, go one step down.":
        "3840 x 2160 : 9x les pixels de Native. Pour les cartes graphiques très puissantes (une RTX 3090 utilise 1-2 "
        "ms d'une image de 16,7 ms). Si les combats passent sous 60 fps, descends d'un cran.",
    "Auto (by ping)": "Auto (selon le ping)",
    "Window, 1280 x 720 (native; larger with Windows display scaling)":
        "Fenêtre, 1280 x 720 (native ; plus grande avec la mise à l'échelle de Windows)",
    "Window, 1920 x 1080": "Fenêtre, 1920 x 1080",
    "Window, 2560 x 1440": "Fenêtre, 2560 x 1440",
    "Maximized window": "Fenêtre agrandie",
    "Borderless fullscreen (Alt+Enter or F11 switches in the game)":
        "Plein écran sans bordure (Alt+Entrée ou F11 bascule en jeu)",
    # Display: own window size, Picture format (ps3recomp patch 0107)
    'pixels': 'pixels',
    'Window, my own size:':
        'Fenêtre, taille personnalisée :',
    'Width {wmin}-{wmax} and height {hmin}-{hmax}, whole numbers. Until then the game uses {w} x {h}.':
        'Largeur {wmin}-{wmax} et hauteur {hmin}-{hmax}, nombres entiers. En attendant, le jeu utilise {w} x {h}.',
    'Picture format':
        "Format d'image",
    'Whole picture (16:9, black bars on other screens; default)':
        'Image entière (16:9, bandes noires sur les autres écrans ; par défaut)',
    'Fill the screen (no bars; cuts the left and right edges)':
        "Remplir l'écran (sans bandes ; coupe les bords gauche et droit)",
    'Stretch to the screen (no bars; fighters look wider)':
        "Étirer à l'écran (sans bandes ; les combattants paraissent plus larges)",
    '4:3 (the middle of the picture; the sides are cut off)':
        "4:3 (le centre de l'image ; les côtés sont coupés)",
    'Arcade 4:3 (like the arcade machine: a 4:3 picture, life bars at its edges)':
        'Arcade 4:3 (comme la borne d’arcade : image 4:3, barres de vie aux bords)',
    'Arcade 4:3 shows the game like the arcade machine did: a 4:3 picture with larger life bars at its edges, offline and online.':
        'Arcade 4:3 montre le jeu comme la borne d’arcade : une image 4:3 avec de plus grandes barres de vie aux bords, hors ligne et en ligne.',
    'Sides of the screen':
        'Côtés de l’écran',
    'Blurred picture':
        'Image floue',
    'Black':
        'Noir',
    'What is shown beside a 4:3 picture on a wider screen.':
        'Ce qui s’affiche à côté d’une image 4:3 sur un écran plus large.',
    'For screens that are not 16:9, such as 16:10 and 3:2 laptops. The game draws 16:9, so Fill cuts a little off the sides and Stretch widens everything. Only your picture changes: online, both players can choose differently.':
        'Pour les écrans qui ne sont pas en 16:9, comme les portables 16:10 et 3:2. Le jeu dessine en 16:9 : Remplir coupe donc un peu les côtés et Étirer élargit tout. Seule ton image change : en ligne, les deux joueurs peuvent choisir différemment.',
    # ---- launcher/online.py
    "Online play": "Jeu en ligne",
    "The lobby files (lobby/t5lobby) are missing from this copy of the launcher, so "
    "online play is not available.\n\n({reason})":
        "Les fichiers du lobby (lobby/t5lobby) manquent dans cette copie du launcher, le jeu en ligne n'est donc pas "
        "disponible.\n\n({reason})",
    # ---- launcher/problem_report_ui.py
    # Report a problem: Send to the developer (problem_report_ui.py, report_send.py); one Discord server
    'New launcher':
        'Nouveau launcher',
    'Optional launcher with Tekken 5 DR and Tekken 4 in one window; this launcher keeps working.':
        'Launcher facultatif avec Tekken 5 DR et Tekken 4 dans une seule fenêtre ; ce launcher continue de fonctionner.',
    'Contact (optional, e.g. your Discord name):':
        'Contact (facultatif, par ex. ton nom Discord) :',
    'Enough reports from this PC for today. Save the zip and send it yourself.':
        "Assez de rapports de ce PC pour aujourd'hui. Enregistre le zip et envoie-le toi-même.",
    'Making the report and sending it...':
        'Création du rapport et envoi...',
    'OpenRecomp-FGC Discord':
        'OpenRecomp-FGC Discord',
    'Press Send: your logs and settings go straight to the developer. Or save the zip and send it yourself.':
        'Appuie sur Envoyer : tes journaux et réglages vont directement au développeur. Ou enregistre le zip et envoie-le toi-même.',
    'Questions? Ask the players in the OpenRecomp-FGC Discord: {url}':
        'Des questions ? Demande aux joueurs sur le OpenRecomp-FGC Discord : {url}',
    'Save on the Desktop instead':
        'Enregistrer sur le Bureau à la place',
    'Send to the developer':
        'Envoyer au développeur',
    'Sending... {done} of {total}':
        'Envoi... {done} sur {total}',
    'Sends your logs to the developer with your lobby name. No game files, no keys, no passwords.':
        'Envoie tes journaux au développeur avec ton nom du lobby. Pas de fichiers du jeu, pas de clés, pas de mots de passe.',
    'Sent, thanks (report #{id})':
        'Envoyé, merci (rapport #{id})',
    'The developer has your report ({size}). If you asked for an answer, it comes to the contact you gave.':
        'Le développeur a ton rapport ({size}). Si tu as demandé une réponse, elle arrivera au contact que tu as donné.',
    'The report could not be sent: {error}':
        "Le rapport n'a pas pu être envoyé : {error}",
    'The report is too big to send. Save the zip and send it yourself.':
        'Le rapport est trop gros pour être envoyé. Enregistre le zip et envoie-le toi-même.',
    'The server cannot take reports yet. Save the zip and send it yourself.':
        'Le serveur ne prend pas encore de rapports. Enregistre le zip et envoie-le toi-même.',
    'The server cannot take reports yet. Save the zip and send it yourself: to the person who gave you the game, or attach it to an issue.':
        "Le serveur ne prend pas encore de rapports. Enregistre le zip et envoie-le toi-même : à la personne qui t'a donné le jeu, ou joins-le à une issue.",
    'The server could not be reached. Check the internet connection, or save the zip.':
        'Impossible de joindre le serveur. Vérifie la connexion internet ou enregistre le zip.',
    "Before the zip is made, your Windows user name in file paths becomes <user>, internet IP addresses become <ip> (addresses of your own network stay), lobby player names (yours and your opponents') become <player>, and passwords, tokens and match keys are left out. Your game files, keys, .pkg and .rap are never included.":
        "Avant de créer le zip, ton nom d'utilisateur Windows dans les chemins devient <user>, les adresses IP internet deviennent <ip> (celles de ton propre réseau restent), les noms des joueurs du lobby (le tien et ceux de tes adversaires) deviennent <player>, et les mots de passe, tokens et clés de match sont retirés. Tes fichiers du jeu, clés, .pkg et .rap ne sont jamais inclus.",
    "{count} bytes": "{count} octets",
    "Report a problem": "Signaler un problème",
    "This makes one zip file on your Desktop with the logs and settings that help to "
    "find the problem. Send the zip to the person who gave you the game, or attach it to "
    "an issue.":
        "Cela crée un fichier zip sur ton Bureau avec les journaux et réglages qui aident à trouver le problème. "
        "Envoie le zip à la personne qui t'a donné le jeu, ou joins-le à une issue.",
    "What happened? (optional)": "Que s'est-il passé ? (facultatif)",
    "Include the date and time, online or offline, fighter and stage, what you expected, and what happened instead.":
        "Indique la date et l’heure, si tu jouais en ligne ou hors ligne, le personnage et le stage, ce que tu attendais et ce qui s’est passé à la place.",
    "What goes into the zip": "Ce qui va dans le zip",
    "Nothing found yet: no game log, no build log.":
        "Rien trouvé pour l'instant : aucun journal du jeu, aucun journal de compilation.",
    "Could not look at the files: {error}": "Impossible d'examiner les fichiers : {error}",
    "Save report on the Desktop": "Enregistrer le rapport sur le Bureau",
    "Cancel": "Annuler",
    "About {size} before it is packed (a zip is smaller).": "Environ {size} avant compression (le zip est plus petit).",
    "About {size}; the limit is {limit}, so the biggest logs are shortened in the "
    "middle.":
        "Environ {size} ; la limite est de {limit}, donc les plus gros journaux sont raccourcis au milieu.",
    "Making the report...": "Création du rapport...",
    "The report could not be made: {error}": "Impossible de créer le rapport : {error}",
    "Report saved": "Rapport enregistré",
    "{size}. Its folder is open.": "{size}. Son dossier est ouvert.",
    "Send this zip to the person who gave you the game, or attach it to an issue at "
    "{url}.":
        "Envoie ce zip à la personne qui t'a donné le jeu, ou joins-le à une issue sur {url}.",
    "Send this zip to the person who gave you the game.": "Envoie ce zip à la personne qui t'a donné le jeu.",
    "(shortened in the middle)": "(raccourci au milieu)",
    "{name}   left out: {reason}": "{name}   retiré : {reason}",
    "Removed from the text files: {user} user or PC names, {ip} IP addresses, {secret} "
    "passwords, tokens or keys, {email} e-mail addresses.":
        "Retiré des fichiers texte : {user} noms d'utilisateur ou de PC, {ip} adresses IP, {secret} mots de passe, "
        "tokens ou clés, {email} adresses e-mail.",
    "Open folder": "Ouvrir le dossier",
    # ---- launcher/t5dr_launcher.pyw
    "Discord": "Discord",
    "Show what I play in my Discord status (Rich Presence)":
        "Afficher ce que je joue dans mon statut Discord (Rich Presence)",
    "\"In lobby\", \"Searching ranked\" or your match (fighters, ranked set score) with a timer, through the "
    "Discord app on this PC. Without Discord running nothing happens.":
        "« Dans le lobby », « Recherche Ranked » ou ton match (personnages, score du set Ranked) avec un chrono, via "
        "l'appli Discord de ce PC. Sans Discord lancé, rien ne se passe.",
    "Power saving (laptops, handhelds)": "Économie d'énergie (portables, handhelds)",
    "No busy waiting and fewer worker threads: the processor stays cooler and keeps its speed, so the game "
    "holds 60 fps longer. The game itself is the same, online too.":
        "Pas d'attente active et moins de threads de travail : le processeur chauffe moins et garde sa vitesse, donc "
        "le jeu tient les 60 fps plus longtemps. Le jeu lui-même est identique, en ligne aussi.",
    "On for this PC.": "Activé sur ce PC.",
    "Off.": "Désactivé.",
    "Auto: on for this PC -- {reason}.": "Auto : activé sur ce PC -- {reason}.",
    "Auto: off for this PC (no battery, no mobile processor); the game turns it on by itself if it runs on "
    "integrated graphics.":
        "Auto : désactivé sur ce PC (pas de batterie, pas de processeur mobile) ; le jeu l'active tout seul s'il "
        "tourne sur une puce graphique intégrée.",
    "Power saving is on.": "L'économie d'énergie est activée.",
    "A": "A",
    "Left punch (1)": "Poing gauche (1)",
    "Square": "Carré",
    "X": "X",
    "Right punch (2)": "Poing droit (2)",
    "S": "S",
    "Triangle": "Triangle",
    "Y": "Y",
    "Cross": "Croix",
    "Left kick (3)": "Pied gauche (3)",
    "Z": "Z",
    "B": "B",
    "Circle": "Rond",
    "Right kick (4)": "Pied droit (4)",
    "Arrow keys": "Flèches",
    "D-pad, left stick": "Croix, stick gauche",
    "Move / menus": "Déplacement / menus",
    "L1 / R1": "L1 / R1",
    "LB / RB": "LB / RB",
    "Q / W": "Q / W",
    "1 / 2": "1 / 2",
    "L2 / R2": "L2 / R2",
    "LT / RT": "LT / RT",
    "Enter": "Entrée",
    "START": "START",
    "Start": "Start",
    "Back": "Back",
    "SELECT": "SELECT",
    "Tab": "Tab",
    "Esc": "Échap",
    "Quit the game": "Quitter le jeu",
    "A / B": "A / B",
    "Cross / Circle": "Croix / Rond",
    "Mouse": "Souris",
    "Online tab: accept / decline": "Onglet En ligne : accepter / refuser",
    "native Windows build  ·  launcher {version}": "version Windows  ·  launcher {version}",
    "Build": "Compiler",
    "Play offline": "Jouer hors ligne",
    "Settings": "Paramètres",
    "Play online": "Jouer en ligne",
    "Output: {folder}": "Sortie : {folder}",
    "Your game": "Ton jeu",
    "Package (.pkg)": "Paquet (.pkg)",
    "License (.rap)": "Licence (.rap)",
    "Browse…": "Parcourir…",
    "Supported: Tekken 5: Dark Resurrection Online, PS3 PSN (US), NPUB30009 version 01.00 (online and offline); Tekken 5: Dark Resurrection Online, PS3 PSN (Europe), NPEA00019 version 02.00 or 02.01 (offline, and online against US and European Online players); TEKKEN 5 DARK RESURRECTION, PS3 PSN (Europe), NPEA00019 version 01.00 (offline only) -- the package file and the license (.rap) from your own account. Nothing leaves this PC.":
        "Pris en charge : Tekken 5: Dark Resurrection Online, PS3 PSN (US), NPUB30009 version 01.00 (en ligne et hors ligne) ; Tekken 5: Dark Resurrection Online, PS3 PSN (Europe), NPEA00019 version 02.00 ou 02.01 (hors ligne, et en ligne contre les joueurs US et de l'édition Online européenne) ; TEKKEN 5 DARK RESURRECTION, PS3 PSN (Europe), NPEA00019 version 01.00 (hors ligne uniquement) -- le fichier du paquet et la licence (.rap) de ton propre compte. Rien ne quitte ce PC.",
    "Build tools on this PC": "Outils de compilation sur ce PC",
    "Needed": "Requis",
    "Found": "Trouvé",
    "Checking…": "Vérification…",
    "Details": "Détails",
    "Check again": "Revérifier",
    "Install missing…": "Installer ce qui manque…",
    "Press BUILD GAME. It takes a few minutes; the game data stays in this folder.":
        "Appuie sur BUILD GAME. Ça prend quelques minutes ; les données du jeu restent dans ce dossier.",
    "BUILD GAME": "BUILD GAME",
    "Redo every step": "Refaire toutes les étapes",
    "Preparing shaders... (Skip)": "Préparation des shaders... (Passer)",
    "Your opponent left the match -- back to the lobby": "Ton adversaire a quitté le match -- retour au lobby",
    "Match over -- back to the lobby": "Match terminé -- retour au lobby",
    "Skip warm-up": "Passer le préchauffage",
    "Skipping…": "Passage…",
    "Keep the PC responsive (slower)": "Garder le PC réactif (plus lent)",
    "Open build.log": "Ouvrir build.log",
    "Report a problem...": "Signaler un problème...",
    "Check my problem": "Vérifier mon problème",
    "Check my problem...": "Vérifier mon problème...",
    "Looking…": "Recherche…",
    "No known problem found.": "Aucun problème connu trouvé.",
    "If something still goes wrong, \"Report a problem...\" makes one zip with your logs to send to whoever helps you.":
        "Si quelque chose ne va toujours pas, « Signaler un problème... » crée un zip avec vos logs à envoyer à la personne qui vous aide.",
    "Problem": "Problème",
    "Note": "Remarque",
    "Help": "Aide",
    "The launcher looks in this PC's logs and settings for the problems other players had, and says how to fix them. Nothing is changed and nothing is sent.":
        "Le launcher cherche dans les logs et les réglages de ce PC les problèmes que d'autres joueurs ont eus, et indique comment les corriger. Rien n'est modifié et rien n'est envoyé.",
    "Your game package is version {version}": "Votre paquet du jeu est la version {version}",
    'The port works only with version {supported} of the game: TEKKEN 5 DARK RESURRECTION ONLINE, US PSN (NPUB30009), a .pkg of {size} bytes, with its license {rap}; TEKKEN 5 DARK RESURRECTION ONLINE, European PSN (NPEA00019 version 02.00 or 02.01), which also plays online against the US version; or TEKKEN 5 DARK RESURRECTION, European PSN (NPEA00019 version 01.00), a .pkg of {eu_size} bytes, with its license {eu_rap} (offline only). The Japanese release has different game code and cannot be built. Version {version} cannot be used, whatever the license. Choose a {supported} package on the Build tab and press BUILD GAME.':
        "Le portage ne fonctionne qu'avec la version {supported} du jeu : TEKKEN 5 DARK RESURRECTION ONLINE, PSN américain (NPUB30009), un .pkg de {size} octets, avec sa licence {rap} ; TEKKEN 5 DARK RESURRECTION ONLINE, PSN européen (NPEA00019 version 02.00 ou 02.01), qui joue aussi en ligne contre la version américaine ; ou TEKKEN 5 DARK RESURRECTION, PSN européen (NPEA00019 version 01.00), un .pkg de {eu_size} octets, avec sa licence {eu_rap} (hors ligne uniquement). La version japonaise a un autre code de jeu et ne peut pas être créée. La version {version} est inutilisable, quelle que soit la licence. Choisis un paquet {supported} dans l'onglet Build et clique sur BUILD GAME.",
    "build.log: the package says version {version}.": "build.log : le paquet indique la version {version}.",
    "Unpacking the game ran out of memory": "La mémoire a manqué pendant l'extraction du jeu",
    "Close other programs (browser, games, launchers) and press BUILD GAME again; since 1.1.5 the launcher unpacks the game in small pieces. If it fails again, check that Windows has a page file (System > About > Advanced system settings > Performance > Virtual memory: automatic).":
        "Fermez les autres programmes (navigateur, jeux, launchers) et appuyez à nouveau sur BUILD GAME ; depuis la 1.1.5, le launcher extrait le jeu en petits morceaux. Si cela échoue encore, vérifiez que Windows a un fichier d'échange (Système > Informations système > Paramètres avancés du système > Performances > Mémoire virtuelle : automatique).",
    "build.log: the computer ran out of memory while the game data was unpacked.":
        "build.log : l'ordinateur a manqué de mémoire pendant l'extraction des données du jeu.",
    "The game package looks damaged or incomplete": "Le paquet du jeu semble endommagé ou incomplet",
    "Download the package again (it must be {size} bytes), choose it on the Build tab, tick \"Redo every step\" and press BUILD GAME.":
        "Téléchargez à nouveau le paquet (il doit faire {size} octets), choisissez-le dans l'onglet Compiler, cochez « Refaire toutes les étapes » et appuyez sur BUILD GAME.",
    "build.log: the package could not be read to the end or not decrypted.":
        "build.log : le paquet n'a pas pu être lu jusqu'au bout ou déchiffré.",
    "The game says its data is damaged": "Le jeu signale des données endommagées",
    "On the Build tab tick \"Redo every step\" and press BUILD GAME: it unpacks the game again. If the message comes back, download the package again (it must be {size} bytes).":
        "Dans l'onglet Compiler, cochez « Refaire toutes les étapes » et appuyez sur BUILD GAME : le jeu est extrait à nouveau. Si le message revient, téléchargez à nouveau le paquet (il doit faire {size} octets).",
    "Game log: the game showed the message \"{message}\".": "Log du jeu : le jeu a affiché le message « {message} ».",
    "Your graphics card is an older model": "Votre carte graphique est un modèle ancien",
    "{gpu} is a Direct3D 12 card of the oldest kind (resource binding tier 1: GeForce cards with a Fermi chip, among them some GT 730 models, and older Intel graphics). The game's graphics take several times longer on it than on later cards, whatever the processor: fights can stay below 30 frames per second, and a lower Internal resolution helps only a little. Later cards (a GT 730 with a Kepler chip, GTX 750, Radeon HD 7000 and newer) run the game at full speed.":
        "{gpu} est une carte Direct3D 12 du type le plus ancien (resource binding tier 1 : cartes GeForce à puce Fermi, dont certaines GT 730, et anciens graphiques Intel). Les graphismes du jeu y prennent plusieurs fois plus de temps que sur les cartes plus récentes, quel que soit le processeur : les combats peuvent rester sous 30 images par seconde, et baisser la Résolution interne n'aide que peu. Les cartes plus récentes (une GT 730 à puce Kepler, GTX 750, Radeon HD 7000 et au-delà) font tourner le jeu à pleine vitesse.",
    "Game log: {gpu}, resource binding tier {tier}.": "Log du jeu : {gpu}, resource binding tier {tier}.",
    "Your processor has {cores} cores": "Votre processeur a {cores} cœurs",
    "The game is made for 4 cores; on {cores} it can stay below 60 frames per second in fights (an i3-3240 reached about 20). Close other programs while you play, keep Windows' power plan on Balanced or High performance, and see \"Low frame rate\" in the help.":
        "Le jeu est fait pour 4 cœurs ; avec {cores}, il peut rester sous 60 images par seconde en combat (un i3-3240 atteignait environ 20). Fermez les autres programmes pendant que vous jouez, laissez le mode d'alimentation de Windows sur Utilisation normale ou Performances élevées, et voyez « Low frame rate » dans l'aide.",
    "This PC: {cores} cores, {logical} logical processors.": "Ce PC : {cores} cœurs, {logical} processeurs logiques.",
    "The launcher runs under Wine or Proton": "Le launcher tourne sous Wine ou Proton",
    "That works, with a few known differences: since 1.1.5 the launcher sets the safe graphics defaults for Wine by itself. A dark blue or black game window (sound playing) means the Proton build does not suit the game: try another one (Proton Experimental, proton-cachyos-slr). See \"Linux and Steam Deck\" in the help.":
        "Cela fonctionne, avec quelques différences connues : depuis la 1.1.5, le launcher règle lui-même les réglages graphiques sûrs pour Wine. Une fenêtre de jeu bleu foncé ou noire (avec le son) signifie que cette version de Proton ne convient pas au jeu : essayez-en une autre (Proton Experimental, proton-cachyos-slr). Voyez « Linux and Steam Deck » dans l'aide.",
    "This PC: {wine}.": "Ce PC : {wine}.",
    "The game's graphics did not start under Wine or Proton": "Les graphismes du jeu n’ont pas démarré sous Wine ou Proton",
    "Try another Proton build first (in Steam: the game's Properties > Compatibility: Proton Experimental, GE-Proton or proton-cachyos). If that does not help, install Microsoft's shader compiler into the game's prefix: protontricks <the game's Steam id> d3dcompiler_47 (plain Wine: winetricks d3dcompiler_47). Plain Wine also needs vkd3d-proton for Direct3D 12. See \"Linux and Steam Deck\" in the help.":
        "Essayez d’abord une autre version de Proton (dans Steam : Propriétés du jeu > Compatibilité : Proton Experimental, GE-Proton ou proton-cachyos). Si cela ne suffit pas, installez le compilateur de shaders de Microsoft dans le préfixe du jeu : protontricks <l’identifiant Steam du jeu> d3dcompiler_47 (Wine seul : winetricks d3dcompiler_47). Wine seul a aussi besoin de vkd3d-proton pour Direct3D 12. Voir « Linux and Steam Deck » dans l’aide.",
    "Game log: {line}": "Journal du jeu : {line}",
    "Windows Firewall blocks the game": "Le pare-feu Windows bloque le jeu",
    "Online matches then often go through a relay (more lag) or do not connect. Open Windows Security > Firewall & network protection > Allow an app through firewall, and allow t5dr.exe (in {folder}) for private and public networks; or remove the block rule for it there.":
        "Les matchs en ligne passent alors souvent par un relais (plus de lag) ou ne se connectent pas. Ouvrez Sécurité Windows > Pare-feu et protection du réseau > Autoriser une application via le pare-feu, et autorisez t5dr.exe (dans {folder}) pour les réseaux privés et publics, ou supprimez-y la règle qui le bloque.",
    "Windows Firewall: a block rule or \"Block all incoming connections\" for t5dr.exe.":
        "Pare-feu Windows : une règle de blocage ou « Bloquer toutes les connexions entrantes » pour t5dr.exe.",
    "Checking the build…": "Vérification de la compilation…",
    "Your name (shown in the game)": "Ton nom (affiché dans le jeu)",
    "PLAY OFFLINE": "JOUER HORS LIGNE",
    "Arcade, Versus, Practice and the other modes on this PC. To play against people over the "
    "internet, use the":
        "Arcade, Versus, Practice et les autres modes sur ce PC. Pour jouer contre d'autres joueurs sur internet :",
    "Online tab": "onglet En ligne",
    "Stop game": "Arrêter le jeu",
    "Playtime: {hours} h {minutes} min": "Temps de jeu : {hours} h {minutes} min",
    "Open newest game log": "Ouvrir le dernier journal du jeu",
    "Open saves folder": "Ouvrir le dossier des sauvegardes",
    "The game opens in its own window (DirectX 12). Keyboard and Xbox-style controllers "
    "both work; see Settings for the keys. Esc closes the game. START skips the intro "
    "movie.":
        "Le jeu s'ouvre dans sa propre fenêtre (DirectX 12). Le clavier et les manettes type Xbox fonctionnent ; les "
        "touches sont dans Paramètres. Échap ferme le jeu. START passe la vidéo d'intro.",
    "Display": "Affichage",
    "The picture is scaled to the window; how sharp it is depends on Internal resolution. "
    "You can also drag the window's edges. Alt+Enter or F11 switches borderless fullscreen "
    "in the game.":
        "L'image est mise à l'échelle de la fenêtre ; sa netteté dépend de la Résolution interne. Tu peux aussi "
        "tirer les bords de la fenêtre. Alt+Entrée ou F11 bascule en plein écran sans bordure en jeu.",
    "Unlocks": "Déblocages",
    "Unlock all stages (the Tekken 5 stages, without clearing Arcade)":
        "Débloquer tous les stages (ceux de Tekken 5, sans finir le mode Arcade)",
    "Unlock Jinpachi and Random select (without clearing Arcade)":
        "Débloquer Jinpachi et la sélection Random (sans finir le mode Arcade)",
    "Unlock all customization items (free in the item shop)":
        "Débloquer tous les objets de personnalisation (gratuits dans l'ITEM SHOP)",
    "Offline only (Arcade, VS, Practice and the rest). Your save is not changed; items you take for free "
    "stay yours (the save is backed up first, in save-backups). Online, both players always get the "
    "same stages; Jinpachi and Random are there in casual matches and rooms, not in ranked.":
        "Hors ligne seulement (Arcade, VS, Practice et le reste). Ta sauvegarde n'est pas modifiée ; les "
        "objets que tu prends gratuitement restent à toi (la sauvegarde est d'abord copiée, dans "
        "save-backups). En ligne, les deux joueurs ont toujours les mêmes stages ; Jinpachi et Random sont "
        "là dans les matchs amicaux et les salons, pas en Ranked.",
    "Sound and start": "Son et démarrage",
    "Mute sound": "Couper le son",
    "Sound and taskbar flash for lobby notifications": "Son et clignotement dans la barre des tâches pour les notifications du salon",
    "Sound when a match is found:": "Son quand un match est trouvé :",
    'Announcer ("Get ready for the next battle")': 'Annonceur du jeu ("Get ready for the next battle")',
    "Beep": "Bip",
    "Your own WAV file": "Ton propre fichier WAV",
    "Choose WAV file…": "Choisir un fichier WAV…",
    "Play": "Écouter",
    "That file is not a WAV sound the launcher can play (plain PCM WAV only).": "Ce fichier n'est pas un son WAV que le launcher peut lire (WAV PCM simple uniquement).",
    "That sound is longer than 5 seconds.": "Ce son dure plus de 5 secondes.",
    "That file is larger than 2 MB.": "Ce fichier dépasse 2 Mo.",
    "That file could not be read or copied.": "Impossible de lire ou de copier ce fichier.",
    "Your WAV file is gone.": "Ton fichier WAV n'est plus là.",
    "{problem} The beep is used instead.": "{problem} Le bip est utilisé à la place.",
    "Your sound: {name}": "Ton son : {name}",
    "The announcer needs your built game (BUILD GAME): until then the beep plays.": "L'annonceur a besoin de ton jeu construit (BUILD GAME) : d'ici là, c'est le bip.",
    "Choose a WAV sound": "Choisir un son WAV",
    "WAV sound": "Son WAV",
    "Start minimized, without taking focus (for testing)": "Démarrer réduit, sans prendre le focus (pour les tests)",
    "Advanced: extra settings, one NAME=VALUE per line": "Avancé : réglages supplémentaires, un NOM=VALEUR par ligne",
    "Internal resolution": "Résolution interne",
    "VSync": "VSync",
    "On (smooth, default)": "Activée (fluide, par défaut)",
    "Off (lowest latency, may tear)": "Désactivée (latence minimale, déchirures possibles)",
    "The game always runs at 60 fps, like on the PS3.": "Le jeu tourne toujours à 60 fps, comme sur PS3.",
    "Stage blur / glow": "Flou / halo des stages",
    "Off (default)": "Désactivé (par défaut)",
    "Off": "Désactivé",
    "Some stages blur the picture (the misty swamp) or let the sun glow. Off shows them sharp, "
    "without the glow. Only your picture changes: online, both players can choose differently.":
        "Certains stages floutent l'image (le marais brumeux) ou font briller le soleil. Désactivé les montre nets, "
        "sans le halo. Seule ton image change : en ligne, chaque joueur peut choisir différemment.",
    "Training overlay": "Overlay d'entraînement",
    "Also in the other offline modes (Arcade, Versus, ...)":
        "Aussi dans les autres modes hors ligne (Arcade, Versus, ...)",
    "Input display in offline Versus": "Affichage des entrées en Versus hors ligne",
    "Offline Versus: both players' inputs, with your own button names from controls.ini ([names]). "
    "Never online. F2 in the game switches it.":
        "Versus hors ligne : les entrées des deux joueurs, avec tes propres noms de boutons de "
        "controls.ini ([names]). Jamais en ligne. F2 dans le jeu le change.",
    "Position:": "Position :",
    "Top": "Haut",
    "Bottom": "Bas",
    "Practice tools": "Outils d'entraînement",
    "SELECT combos in Practice (offline only)": "Combinaisons avec SELECT en Practice (hors ligne seulement)",
    "Dummy:": "Mannequin :",
    "As set in the game's Practice menu": "Comme dans le menu Practice du jeu",
    "Blocks after the first hit": "Bloque après le premier coup",
    "Crouches": "S'accroupit",
    "Walks forward and back": "Avance et recule",
    "Sidesteps": "Fait des pas de côté",
    "Dashes in": "Fait des dashs avant",
    "Backdashes": "Fait des backdashs",
    "Backdash cancels": "Annule ses backdashs",
    "Wavedashes": "Fait des wavedashs",
    "Does not guard": "Ne bloque pas",
    "Guards standing": "Bloque debout",
    "Guards crouching": "Bloque accroupi",
    "Guards against all attacks": "Bloque toutes les attaques",
    "Standard auto guard": "Garde automatique standard",
    "No tech roll": "Pas de roulade au relevé",
    "Quick roll (foreground)": "Roulade rapide (premier plan)",
    "Quick roll (background)": "Roulade rapide (arrière-plan)",
    "Quick recovery": "Relevé rapide",
    "Backward roll": "Roulade arrière",
    "Wake-up:": "Relevé :",
    "Wake-up: what the dummy does when it is knocked down. Once it stands it guards or moves as chosen above.":
        "Relevé : ce que fait le mannequin quand il est mis au sol. Une fois debout, il bloque ou bouge comme "
        "choisi plus haut.",
    "In Practice, START opens the practice menu: the dummy's behaviour, wake-up and counter-attack, "
    "recordings (8 slots per character, kept for next time), restart position, input delay. Hold SELECT and "
    "press: 3 restart; f+3 / b+3 the dummy against the wall in front of / behind you; df+3 / db+3 you "
    "against the wall; d+3 / u+3 the dummy's wake-up; START remembers the position. 1 records the dummy (you "
    "play it), 2 plays once, 4 in a loop; tap up / down for the slot, forward / back for the behaviour.":
        "En Practice, START ouvre le menu d'entraînement : comportement, relevé et contre-attaque du mannequin, "
        "enregistrements (8 emplacements par personnage, conservés), position de départ, délai d'entrée. "
        "Maintiens SELECT et appuie : 3 recommencer ; f+3 / b+3 le mannequin contre le mur devant / derrière toi "
        "; df+3 / db+3 toi contre le mur ; d+3 / u+3 le relevé du mannequin ; START mémorise la position. 1 "
        "enregistre le mannequin (tu le contrôles), 2 rejoue une fois, 4 en boucle ; touche haut / bas pour "
        "l'emplacement, avant / arrière pour le comportement.",
    "Also online (only your own inputs, no frame data)":
        "Aussi en ligne (seulement tes inputs, sans données de frames)",
    "In Practice: your last inputs with how many frames each was held, and after each exchange the "
    "startup of the move and who can act first (+3, -12). F2 in the game switches it.":
        "En Practice : tes derniers inputs avec le nombre de frames où chacun a été tenu, et après chaque échange le "
        "startup du coup et qui peut agir en premier (+3, -12). F2 en jeu l'active ou le désactive.",
    "Your screen: {width} x {height}. In fullscreen, {step} matches it.":
        "Ton écran : {width} x {height}. En plein écran, {step} lui correspond.",
    "Online input delay": "Input delay en ligne",
    "Frames. Auto: 1 up to about 60 ms ping, 2 above. 0/1/2 count only when your "
    "opponent picked the same, otherwise Auto. Ranked matches always use 2.":
        "Frames. Auto : 1 jusqu'à environ 60 ms de ping, 2 au-delà. 0/1/2 ne comptent que si ton adversaire a choisi "
        "pareil, sinon Auto. Les matchs Ranked utilisent toujours 2.",
    "Open the game's port on my router during online matches (UPnP / NAT-PMP / PCP)":
        "Ouvrir le port du jeu sur mon routeur pendant les matchs en ligne (UPnP / NAT-PMP / PCP)",
    "Helps the direct connection when your opponent's router is strict. The port is open only while "
    "you play and is closed again afterwards.":
        "Aide la connexion directe quand le routeur de ton adversaire est strict. Le port n'est ouvert que pendant "
        "que tu joues et se referme ensuite.",
    "Set up controllers…": "Régler les manettes…",
    "Pick a pad, stick or hitbox, press the buttons you want for 1 2 3 4 and the rest, "
    "or start from a layout.":
        "Choisis une manette, un stick ou un hitbox, appuie sur les boutons voulus pour 1 2 3 4 et le reste, ou pars "
        "d'une disposition.",
    "(needs the lobby files, which are missing)": "(nécessite les fichiers du lobby, qui manquent)",
    "Action (Tekken default)": "Action (par défaut dans Tekken)",
    "PS3 button": "Bouton PS3",
    "Keyboard": "Clavier",
    "Xbox controller": "Manette Xbox",
    "Keyboard and the first XInput controller both drive player 1 (they are combined). "
    "The keyboard only counts while the game window has focus. The game's own Options menu can change "
    "the button layout for offline play; online games use the launcher's buttons only.":
        "Le clavier et la première manette XInput contrôlent tous deux le joueur 1 (ils sont combinés). Le clavier "
        "ne compte que quand la fenêtre du jeu a le focus. Le menu Options du jeu peut changer la disposition des "
        "boutons pour jouer hors ligne ; en ligne, seuls les boutons du launcher comptent.",
    "In this window, on the Online tab, a controller or arcade stick works without mouse "
    "or keyboard: Cross / A accepts a match or rematch and starts a search, Circle / B "
    "declines, leaves or stops the search. It only counts while this window is in front, "
    "and only after the button was let go for a moment. Which stick button is Cross "
    "follows your controls.ini.":
        "Dans cette fenêtre, sur l'onglet En ligne, une manette ou un stick arcade marche sans souris ni clavier : "
        "Croix / A accepte un match ou un Rematch et lance une recherche, Rond / B refuse, quitte ou arrête la "
        "recherche. Ça ne compte que quand cette fenêtre est au premier plan, et seulement après avoir relâché le "
        "bouton un instant. Le bouton du stick qui fait Croix suit ton controls.ini.",
    "Language": "Langue",
    "Restart now": "Redémarrer maintenant",
    "The language changes when the launcher starts again.": "La langue change au prochain démarrage du launcher.",
    "A build is running. Stop it first, or restart the launcher by hand when it is done.":
        "Une compilation est en cours. Arrête-la d'abord, ou relance le launcher toi-même quand elle sera finie.",
    "Close the game first.": "Ferme d'abord le jeu.",
    "Choose your Tekken 5 DR Online package": "Choisis ton paquet Tekken 5 DR Online",
    "All files": "Tous les fichiers",
    "PS3 package": "Paquet PS3",
    "Choose your license (.rap)": "Choisis ta licence (.rap)",
    "PS3 license": "Licence PS3",
    "Checking build tools…": "Vérification des outils de compilation…",
    "missing": "manquant",
    "ok": "ok",
    "Missing: {names}": "Manquant : {names}",
    "Everything the build needs is installed.": "Tout ce dont la compilation a besoin est installé.",
    "All build tools found.": "Tous les outils de compilation sont là.",
    "{count} build tool(s) missing -- click 'Install missing…'.":
        "{count} outil(s) de compilation manquant(s) -- clique sur « Installer ce qui manque… ».",
    "Hide details": "Masquer les détails",
    "Microsoft Visual Studio 2022 Build Tools: the C++ compiler parts only (MSVC x64, "
    "Windows SDK, CMake, Clang). Download about 2.5 GB, about 7 GB on disk, 10-20 "
    "minutes. You accept Microsoft's license terms for the Build Tools "
    "(visualstudio.microsoft.com/license-terms).":
        "Microsoft Visual Studio 2022 Build Tools : uniquement les parties du compilateur C++ (MSVC x64, Windows "
        "SDK, CMake, Clang). Téléchargement d'environ 2,5 Go, environ 7 Go sur le disque, 10-20 minutes. Tu acceptes "
        "les conditions de licence de Microsoft pour les Build Tools (visualstudio.microsoft.com/license-terms).",
    "Git for Windows (about 70 MB download).": "Git for Windows (téléchargement d'environ 70 Mo).",
    "Install build tools": "Installer les outils de compilation",
    "The build needs these free tools from their makers, installed with Windows' own "
    "installer (winget):\n\n{tools}\n\nWindows will ask for administrator permission. A "
    "console window shows the progress.\n\nInstall now?":
        "La compilation a besoin de ces outils gratuits de leurs éditeurs, installés avec l'installateur de Windows "
        "(winget) :\n\n{tools}\n\nWindows va demander l'autorisation administrateur. Une fenêtre de console affiche "
        "la progression.\n\nInstaller maintenant ?",
    "Could not start the installer:\n{error}\n\nIs winget (App Installer) available? On "
    "Windows 10 install 'App Installer' from the Microsoft Store.":
        "Impossible de lancer l'installateur :\n{error}\n\nwinget (Programme d'installation d'application) est-il "
        "disponible ? Sous Windows 10, installe « Programme d'installation d'application » depuis le Microsoft "
        "Store.",
    "Install failed": "Échec de l'installation",
    "Installer running in its own window…": "L'installateur tourne dans sa propre fenêtre…",
    "Could not start the build: {error}": "Impossible de lancer la compilation : {error}",
    "Building…": "Compilation…",
    "Step {n} of {total}: {title}  —  {elapsed}": "Étape {n} sur {total} : {title}  —  {elapsed}",
    "Done in {elapsed}. Open the Play tab.": "Terminé en {elapsed}. Ouvre l'onglet Jouer hors ligne.",
    "Build finished.": "Compilation terminée.",
    "Cancelled. BUILD GAME continues where it stopped.": "Annulé. BUILD GAME reprend là où il s'est arrêté.",
    "The build stopped. The message below says why; build.log has the details.":
        "La compilation s'est arrêtée. Le message ci-dessous dit pourquoi ; build.log contient les détails.",
    "The build failed. See the log above and build.log.":
        "La compilation a échoué. Regarde le journal ci-dessus et build.log.",
    "Build stopped.": "Compilation arrêtée.",
    "Could not start the game:\n{error}": "Impossible de lancer le jeu :\n{error}",
    "Game started (process {pid}). Log: {log}": "Jeu lancé (processus {pid}). Journal : {log}",
    "starting…": "démarrage…",
    "Running — {elapsed} — {fps}": "En cours — {elapsed} — {fps}",
    "Click Report a problem.": "Clique sur « Signaler un problème... ».",
    "The game closed.": "Le jeu s'est fermé.",
    "A build is running. Wait until it has finished, then start the game.":
        "Une compilation est en cours. Attends qu'elle se termine, puis lance le jeu.",
    "A build is running. Stop it and quit?": "Une compilation est en cours. L'arrêter et quitter ?",
    # ---- launcher/updater.py
    "The download timed out or the connection was interrupted. The file is not damaged. "
    "Check your internet connection, VPN, or a firewall that may block the launcher, then press 'Try again'.":
        "Le téléchargement a pris trop de temps ou la connexion a été interrompue. Le fichier n'est pas endommagé. "
        "Vérifie ta connexion Internet, ton VPN ou un pare-feu qui pourrait bloquer le lanceur, puis clique "
        "sur 'Réessayer'.",
    "Connection problem, trying again...": "Problème de connexion, nouvel essai...",
    "Check for updates": "Rechercher des mises à jour",
    "Could not open a browser. The address: {url}": "Impossible d'ouvrir un navigateur. L'adresse : {url}",
    "Updated from {old} to {new}.": "Mis à jour de {old} vers {new}.",
    "the new version": "la nouvelle version",
    "The update to {version} failed and could not be undone completely: {error}.\n\nThe "
    "old program files are in\n{folder}\nYour game, saves and settings (the native "
    "folder) were not touched. Download the zip from the releases page and extract it "
    "over this folder.":
        "La mise à jour vers {version} a échoué et n'a pas pu être entièrement annulée : {error}.\n\nLes anciens "
        "fichiers du programme sont dans\n{folder}\nTon jeu, tes sauvegardes et tes réglages (le dossier native) "
        "n'ont pas été touchés. Télécharge le zip depuis la page des releases et extrais-le par-dessus ce dossier.",
    "The update to {version} did not work: {error}.\n\nNothing was changed; this is "
    "still version {current}. Try again later, or download the zip from the releases "
    "page.":
        "La mise à jour vers {version} n'a pas marché : {error}.\n\nRien n'a été changé ; c'est toujours la version "
        "{current}. Réessaie plus tard, ou télécharge le zip depuis la page des releases.",
    "Update": "Mise à jour",
    "Updates": "Mises à jour",
    "This is a development checkout (no release.json and bundled Python), so it does not "
    "update itself. Use git, or a release zip from\n{page}":
        "Ceci est une copie de développement (sans release.json ni Python fourni), elle ne se met donc pas à jour "
        "toute seule. Utilise git, ou un zip de release depuis\n{page}",
    "Update to {version}…": "Mettre à jour vers {version}…",
    "Could not check for updates.\n\n{problem}": "Impossible de rechercher les mises à jour.\n\n{problem}",
    "Version {version} is available: click 'Update to {version}' at the top.":
        "La version {version} est disponible : clique sur « Mettre à jour vers {version} » en haut.",
    "You have the newest version ({version}).": "Tu as la dernière version ({version}).",
    "Update available": "Mise à jour disponible",
    "T5DR Online {version} is available": "T5DR Online {version} est disponible",
    "Download: {size}, published {date}.": "Téléchargement : {size}, publié le {date}.",
    "Download: {size}.": "Téléchargement : {size}.",
    "You have {version}.": "Tu as la {version}.",
    "The launcher downloads it, checks it, replaces its program files and starts again. "
    "Your game, saves and settings (the native folder) stay as they are.":
        "Le launcher la télécharge, la vérifie, remplace ses fichiers et redémarre. Ton jeu, tes sauvegardes et tes "
        "réglages (le dossier native) restent tels quels.",
    "After this update the game is built once more (about 2 minutes): the Play tab "
    "offers BUILD GAME. Only the code is rebuilt; the unpacked game and saves are kept.":
        "Après cette mise à jour, le jeu est recompilé une fois (environ 2 minutes) : l'onglet Jouer hors ligne "
        "propose BUILD GAME. Seul le code est recompilé ; le jeu décompressé et les sauvegardes sont conservés.",
    "The game itself does not need to be built again.": "Le jeu lui-même n'a pas besoin d'être recompilé.",
    "If this update changes the game code, the Play tab asks you to build the game once "
    "(about 2 minutes).":
        "Si cette mise à jour change le code du jeu, l'onglet Jouer hors ligne te demande de le compiler une fois "
        "(environ 2 minutes).",
    "(no release notes)": "(pas de notes de version)",
    "Update now": "Mettre à jour",
    "Later": "Plus tard",
    "Release page": "Page de la version",
    "Cancelling…": "Annulation…",
    "Downloading…": "Téléchargement…",
    "Unexpected error: {error}": "Erreur inattendue : {error}",
    "Downloading… {done} of {total}": "Téléchargement… {done} sur {total}",
    "Downloading… {done}": "Téléchargement… {done}",
    "Checking the download (SHA-256)…": "Vérification du téléchargement (SHA-256)…",
    "Unpacking… {percent}%": "Décompression… {percent} %",
    "Preparing the restart…": "Préparation du redémarrage…",
    "Try again": "Réessayer",
    "Could not start the update step: {error}": "Impossible de lancer l'étape de mise à jour : {error}",
    "Installing {version}: the launcher restarts in a few seconds…":
        "Installation de {version} : le launcher redémarre dans quelques secondes…",
    "Updating to {version}…": "Mise à jour vers {version}…",
    # ---- lobby/t5lobby/client.py
    "Contacting the lobby server over UDP...": "Contact du serveur du lobby en UDP...",
    "UDP to the lobby server is blocked (firewall?)": "L'UDP vers le serveur du lobby est bloqué (pare-feu ?)",
    "Connecting to your opponent...": "Connexion à ton adversaire...",
    "Measuring the connection...": "Mesure de la connexion...",
    "Direct connection not possible; using the lobby server's relay...":
        "Connexion directe impossible ; passage par le relais du serveur du lobby...",
    "Direct connection found: the match no longer goes through the lobby server.":
        "Connexion directe trouvée : le match ne passe plus par le serveur du lobby.",
    "The direct connection was lost; back on the lobby server's relay.":
        "La connexion directe a été perdue ; retour sur le relais du serveur du lobby.",
    "Direct connection not possible; using the relay server {name}...":
        "Connexion directe impossible ; passage par le serveur relais {name}...",
    "Direct connection found: the match no longer goes through the relay server {name}.":
        "Connexion directe trouvée : le match ne passe plus par le serveur relais {name}.",
    "The direct connection was lost; back on the relay server {name}.":
        "La connexion directe a été perdue ; retour sur le serveur relais {name}.",
    # ---- lobby/t5lobby/dialogs.py
    "No": "Non",
    "Yes": "Oui",
    "OK": "OK",
    # ---- lobby/t5lobby/fighters.py
    "Random": "Aléatoire",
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
    "Tekken 5 stage {number}": "Stage {number} de Tekken 5",
    # ---- lobby/t5lobby/handover.py
    "direct connection": "connexion directe",
    "local network": "réseau local",
    "through the lobby server": "via le serveur du lobby",
    "through the relay server {name}": "via le serveur relais {name}",
    "{name} -- {how}, ping {ms} ms, input delay {delay}": "{name} -- {how}, ping {ms} ms, input delay {delay}",
    # ---- lobby/t5lobby/i18n_known.py
    "login timeout": "délai de connexion dépassé",
    "idle timeout": "délai d'inactivité dépassé",
    "banned from this server": "banni de ce serveur",
    "too many connections": "trop de connexions",
    "server full": "serveur plein",
    "slow down": "doucement",
    "bad request": "requête invalide",
    "the server is busy; try again in a few seconds": "le serveur est occupé ; réessaie dans quelques secondes",
    "the chat is busy; try again in a moment": "le chat est occupé ; réessaie dans un instant",
    "that name looks too much like the account {other}": "ce nom ressemble trop au compte {other}",
    "that name looks too much like {name}, who is online": "ce nom ressemble trop à {name}, qui est en ligne",
    "flooding: disconnected": "flood : déconnecté",
    "this server speaks lobby protocol {version}; update the launcher":
        "ce serveur utilise le protocole de lobby {version} ; mets à jour le launcher",
    "build {build} is not accepted by this server; update the launcher and rebuild the "
    "game":
        "ce serveur n'accepte pas la build {build} ; mets à jour le launcher et recompile le jeu",
    "already logged in": "déjà connecté",
    "this server has no accounts": "ce serveur n'a pas de comptes",
    "this server has no guest logins": "ce serveur n'accepte pas les invités",
    "too many failed logins; wait a few minutes": "trop de connexions échouées ; attends quelques minutes",
    "too many failed attempts; wait a few minutes": "trop de tentatives échouées ; attends quelques minutes",
    "too many password changes; wait a minute": "trop de changements de mot de passe ; attends une minute",
    "too many requests for new codes; wait a minute": "trop de demandes de nouveaux codes ; attends une minute",
    "too many new accounts from this address": "trop de nouveaux comptes depuis cette adresse",
    "the saved login has expired; log in with your password":
        "la connexion enregistrée a expiré ; connecte-toi avec ton mot de passe",
    "session expired; log in again": "session expirée ; reconnecte-toi",
    "names are 2-16 letters, digits, spaces or _-.[]()!?":
        "les noms font 2 à 16 caractères : lettres, chiffres, espaces ou _-.[]()!?",
    "that name is reserved": "ce nom est réservé",
    "that name is not allowed here": "ce nom n'est pas autorisé ici",
    "that name belongs to an account": "ce nom appartient à un compte",
    "that name is taken": "ce nom est déjà pris",
    "someone with that name is online": "quelqu'un avec ce nom est en ligne",
    "wrong name or password": "nom ou mot de passe incorrect",
    "wrong password": "mot de passe incorrect",
    "the current password is wrong": "le mot de passe actuel est incorrect",
    "passwords are 6-128 characters": "les mots de passe font 6 à 128 caractères",
    "guests have no password": "les invités n'ont pas de mot de passe",
    "guests have no account": "les invités n'ont pas de compte",
    "wrong name or recovery code (each code works once)":
        "nom ou code de récupération incorrect (chaque code ne sert qu'une fois)",
    "logged in from another place": "connecté depuis un autre endroit",
    "this account is banned for good": "ce compte est banni définitivement",
    "this account is banned for good: {reason}": "ce compte est banni définitivement : {reason}",
    "this account is banned until {time}": "ce compte est banni jusqu'au {time}",
    "this account is banned until {time}: {reason}": "ce compte est banni jusqu'au {time} : {reason}",
    "you are {status}": "impossible pour l'instant (statut : {status})",
    "ranked needs an account": "le Ranked nécessite un compte",
    "ranked matches come from the ranked queue on this server":
        "sur ce serveur, les matchs Ranked viennent de la file Ranked",
    "your character is locked until this ranked set ends":
        "ton personnage est verrouillé jusqu'à la fin de ce set Ranked",
    "the ranked set goes on by itself": "le set Ranked continue tout seul",
    "you are in a ranked set ({mine}-{theirs}); leave it first (that counts as a loss)":
        "tu es dans un set Ranked ({mine}-{theirs}) ; quitte-le d'abord (ça compte comme une défaite)",
    "that player is in a ranked set": "ce joueur est dans un set Ranked",
    "you are not in a ranked set": "tu n'es pas dans un set Ranked",
    "finish your running match with the same game build first":
        "termine d'abord ton match en cours avec la même build du jeu",
    "this PC ran its last match at {fps} fps; ranked needs at least {min_fps} (both "
    "games run at the slower PC's speed). Close other programs or lower the resolution "
    "scale, then play a casual match to measure again":
        "ce PC a joué son dernier match à {fps} fps ; le Ranked demande au moins {min_fps} (les deux jeux tournent à "
        "la vitesse du PC le plus lent). Ferme d'autres programmes ou baisse la résolution interne, puis joue un "
        "match casual pour mesurer à nouveau",
    "chat: slow down": "chat : doucement",
    "history is kept for accounts only": "l'historique n'est gardé que pour les comptes",
    "no such player": "joueur introuvable",
    "no such room": "salon introuvable",
    "room is full": "le salon est plein",
    "you cannot join this room": "tu ne peux pas rejoindre ce salon",
    "not in a room": "tu n'es pas dans un salon",
    "no opponent in the room": "pas d'adversaire dans le salon",
    "that player runs a different build of the game": "ce joueur a une autre build du jeu",
    "finish the match first": "termine d'abord le match",
    "finish or leave the running match first": "termine ou quitte d'abord le match en cours",
    "that match is over; find a new opponent": "ce match est terminé ; trouve un nouvel adversaire",
    "your opponent is no longer available": "ton adversaire n'est plus disponible",
    "that player is not available": "ce joueur n'est pas disponible",
    "busy": "occupé",
    "one challenge at a time": "un défi à la fois",
    "that player has challenges pending": "ce joueur a des défis en attente",
    "no such challenge": "défi introuvable",
    "challenge no longer possible": "le défi n'est plus possible",
    "no such match": "match introuvable",
    "match is {state}": "état du match : {state}",
    "you cannot block yourself": "tu ne peux pas te bloquer toi-même",
    "the block list is full ({max})": "la liste de blocage est pleine ({max})",
    "that player is not on your block list": "ce joueur n'est pas dans ta liste de blocage",
    "you are not in a set": "tu n'es pas dans un set",
    "no such finished match": "match terminé introuvable",
    "guests cannot have friends; create an account (free)":
        "les invités ne peuvent pas avoir d'amis ; crée un compte (gratuit)",
    "there is no account with that name": "aucun compte ne porte ce nom",
    "you cannot add yourself": "tu ne peux pas t'ajouter toi-même",
    "you blocked that player; unblock them first": "tu as bloqué ce joueur ; débloque-le d'abord",
    "your friends list is full ({max})": "ta liste d'amis est pleine ({max})",
    "your last invite to that friend ended a moment ago; try again in {seconds} s":
        "ta dernière invitation à cet ami vient de se terminer ; réessaie dans {seconds} s",
    "your last challenge to that player ended a moment ago; try again in {seconds} s":
        "ton dernier défi à ce joueur vient de se terminer ; réessaie dans {seconds} s",
    "too many friend requests from this internet address today; try again tomorrow":
        "trop de demandes d'ami depuis cette adresse internet aujourd'hui ; réessaie demain",
    "you can send {count} friend requests a day; try again tomorrow":
        "tu peux envoyer {count} demandes d'ami par jour ; réessaie demain",
    "{count} of your friend requests are waiting for an answer; cancel some first":
        "{count} de tes demandes d'ami attendent une réponse ; retire-en d'abord quelques-unes",
    "{name} declined your last request; you can ask again in {days} day(s)":
        "{name} a refusé ta dernière demande ; tu pourras redemander dans {days} jour(s)",
    "that player has too many friend requests waiting": "ce joueur a trop de demandes d'ami en attente",
    "that player's friends list is full": "la liste d'amis de ce joueur est pleine",
    "no friend request from that player": "aucune demande d'ami de ce joueur",
    "no friend request to that player": "aucune demande d'ami à ce joueur",
    "that player is not on your friends list": "ce joueur n'est pas dans ta liste d'amis",
    "that friend is not online": "cet ami n'est pas en ligne",
    "that friend's launcher is too old for invites (it needs 1.1.2 or newer)":
        "le launcher de cet ami est trop ancien pour les invitations (il faut la 1.1.2 ou plus récente)",
    "create a room first, then invite": "crée d'abord un salon, puis invite",
    "that friend is busy right now": "cet ami est occupé en ce moment",
    "one invite at a time": "une invitation à la fois",
    "wait a moment before inviting again": "attends un instant avant d'inviter à nouveau",
    "that player has invites pending": "ce joueur a des invitations en attente",
    "that invite is over": "cette invitation est terminée",
    "the invite is no longer possible": "l'invitation n'est plus possible",
    "{name} is back in the lobby": "{name} est de retour dans le lobby",
    "{name} lost the lobby connection; waiting {seconds} s for them to return":
        "{name} a perdu la connexion au lobby ; attente de {seconds} s pour son retour",
    "your PC ran its last match at {fps} fps": "ton PC a joué son dernier match à {fps} fps",
    "your opponent's PC ran its last match at {fps} fps":
        "le PC de ton adversaire a joué son dernier match à {fps} fps",
    "{name}'s PC ran its last match at {fps} fps": "le PC de {name} a joué son dernier match à {fps} fps",
    "{parts} -- this match runs at the slower PC's speed": "{parts} -- ce match tourne à la vitesse du PC le plus lent",
    "you two played {count} ranked matches in the last 24 hours; this one is unranked "
    "(limit {max})":
        "vous avez joué {count} matchs Ranked ensemble ces dernières 24 heures ; celui-ci ne compte pas en Ranked "
        "(limite {max})",
    "your PC's UDP packets did not reach the lobby server; check the firewall":
        "les paquets UDP de ton PC n'ont pas atteint le serveur du lobby ; vérifie le pare-feu",
    "your opponent reported the result; please report yours":
        "ton adversaire a signalé le résultat ; signale le tien aussi",
    "opponent runs a different build": "l'adversaire a une autre build",
    "not connected to the lobby": "pas connecté au lobby",
    "the lobby server did not answer": "le serveur du lobby n'a pas répondu",
    "no answer to {type}": "pas de réponse à {type}",
    "cannot reach {host}:{port} ({error})": "impossible de joindre {host}:{port} ({error})",
    "the server's certificate does not match the pinned one":
        "le certificat du serveur ne correspond pas à celui enregistré",
    "this server has no encryption (TLS): a password would cross the internet readable. "
    "Play as a guest, or ask the server's host to set up TLS and give you its "
    "fingerprint.":
        "ce serveur n'a pas de chiffrement (TLS) : un mot de passe traverserait internet en clair. Joue en invité, "
        "ou demande à l'hébergeur du serveur de configurer TLS et de te donner son empreinte.",
    "connection closed": "connexion fermée",
    "the server sent a malformed match id": "le serveur a envoyé un ID de match mal formé",
    "message too long": "message trop long",
    "closed": "fermée",
    "Choose your game package (.pkg) first.": "Choisis d'abord ton paquet du jeu (.pkg).",
    "The package file does not exist: {file}": "Le fichier du paquet n'existe pas : {file}",
    "{file} is not a PS3 package (.pkg).": "{file} n'est pas un paquet PS3 (.pkg).",
    "Choose your license file (.rap) first. The .rap is the PSN license of your own purchase (UP0700-NPUB30009_00-...rap, or EP...rap for the European release): it comes from your PS3's exdata folder or from the tool you used to back up your own purchase. The game cannot be built without your own license.":
        "Choisis d'abord ton fichier de licence (.rap). Le .rap est la licence PSN de ton propre achat (UP0700-NPUB30009_00-...rap, ou EP...rap pour la version européenne) : il vient du dossier exdata de ta PS3 ou de l'outil avec lequel tu as sauvegardé ton propre achat. Le jeu ne peut pas être créé sans ta propre licence.",
    "This package is the Japanese release ({id}). It has different game code and can't be built. The port builds: {supported}.":
        'Ce paquet est la version japonaise ({id}). Elle a un autre code de jeu et ne peut pas être créée. Le portage crée : {supported}.',
    "{file} is not a PS3 license: a .rap file is exactly 16 bytes.":
        "{file} n'est pas une licence PS3 : un fichier .rap fait exactement 16 octets.",
    "This package has no USRDIR/EBOOT.BIN -- it is not a game package (an add-on or "
    "theme?). The port needs {game}.":
        "Ce paquet n'a pas de USRDIR/EBOOT.BIN -- ce n'est pas un paquet de jeu (un add-on ou un thème ?). Le "
        "portage a besoin de {game}.",
    "This package is \"{title}\" ({id}). The port needs {game}.":
        "Ce paquet est « {title} » ({id}). Le portage a besoin de {game}.",
    "This copy is a different version of the game: \"{title}\" version {version}, content "
    "ID {id} (program SHA-1 {sha}...). The port supports only {game}, content ID "
    "{supported}.":
        "Cette copie est une autre version du jeu : « {title} » version {version}, content ID {id} (SHA-1 du "
        "programme {sha}...). Le portage ne prend en charge que {game}, content ID {supported}.",
    # 1.2.1: the build names the edition and every edition it builds (tools/build_game.py, docs/EU.md)
    "This package is {edition} (program content ID {id}). The port cannot build this edition, whatever "
    "the license (.rap): it is another build of the game. The port builds: {supported}.":
        "Ce paquet est {edition} (content ID du programme {id}). Le portage ne peut pas compiler cette "
        "édition, quelle que soit la licence (.rap) : c'est une autre compilation du jeu. Le portage compile "
        ": {supported}.",
    "This package is version {version} of the game (program content ID {id}). The port cannot build this "
    "version, whatever the license (.rap). The port builds: {supported}.":
        "Ce paquet est la version {version} du jeu (content ID du programme {id}). Le portage ne peut pas "
        "compiler cette version, quelle que soit la licence (.rap). Le portage compile : {supported}.",
    "This copy's program is not one the port knows: \"{title}\" version {version}, content ID {id} (program "
    "SHA-1 {sha}...). The port builds: {supported}.":
        "Le portage ne connaît pas le programme de cette copie : « {title} » version {version}, content ID "
        "{id} (SHA-1 du programme {sha}...). Le portage compile : {supported}.",
    # 1.1.5: the package's version, read before the build (tools/build_game.py, launcher/core.py)
    "This package is version {version} of the game (program content ID {id}). The port supports only version "
    "{supported}: {game}, content ID {cid}, {size} bytes. This version cannot be used, whatever the license "
    "(.rap).":
        "Ce paquet est la version {version} du jeu (content ID du programme {id}). Le port ne prend en charge "
        "que la version {supported} : {game}, content ID {cid}, {size} octets. Cette version est inutilisable, "
        "quelle que soit la licence (.rap).",
    "{id}  ({size} bytes) -- version {version} of the game. The port supports only version {supported}; the "
    "build will refuse this package.":
        "{id}  ({size} octets) -- version {version} du jeu. Le port ne prend en charge que la version "
        "{supported} ; la compilation refusera ce paquet.",
    "{id}  ({size} bytes) -- its program has content ID {program}, not the supported one ({supported}). The "
    "build will most likely refuse it.":
        "{id}  ({size} octets) -- son programme a le content ID {program}, pas celui pris en charge "
        "({supported}). La compilation le refusera très probablement.",
    # 1.1.5: the game's own message boxes (launcher/core.py dialog_info, dialog_message)
    "The game shows: \"{text}\" {advice}": "Le jeu affiche : « {text} » {advice}",
    "Your built game data is probably damaged. Open the Build tab, tick \"Redo every step\" and press BUILD "
    "GAME. If the message comes back, download the package again: it must be exactly {size} bytes.":
        "Les données du jeu compilé sont probablement abîmées. Ouvre l'onglet Compiler, coche « Refaire toutes "
        "les étapes » et appuie sur BUILD GAME. Si le message revient, télécharge à nouveau le paquet : il doit "
        "faire exactement {size} octets.",
    "The game could not write its save, so progress may be lost. Check that the disk is not full and that no "
    "antivirus blocks the folder native\\gamedata.":
        "Le jeu n'a pas pu écrire sa sauvegarde : la progression peut être perdue. Vérifie que le disque n'est "
        "pas plein et qu'aucun antivirus ne bloque le dossier native\\gamedata.",
    "The game could not read its save. If it happens every time, click Report a problem.":
        "Le jeu n'a pas pu lire sa sauvegarde. Si cela arrive à chaque fois, clique sur « Signaler un "
        "problème... ».",
    "If the game does not go on, click Report a problem.":
        "Si le jeu ne continue pas, clique sur « Signaler un problème... ».",
    # 1.1.5: the launcher's --search ranked|casual (lobby/t5lobby/tk_tab.py search_on_start)
    "Build the game first (Build tab); then the search starts by itself next time.":
        "Compile d'abord le jeu (onglet Compiler) ; la prochaine fois, la recherche démarrera toute seule.",
    "Log in to start the search. Tick \"Remember me\" when you log in with your account: next time --search "
    "logs in and starts searching by itself.":
        "Connecte-toi pour lancer la recherche. Coche « Se souvenir de moi » en te connectant avec ton compte : "
        "la prochaine fois, --search te connecte et lance la recherche tout seul.",
    "Ranked matches need an account: log in with your name and password.":
        "Les matchs Ranked demandent un compte : connecte-toi avec ton nom et ton mot de passe.",
    # 1.1.5: a build step that prints nothing for long (launcher/core.py step_quiet_hint)
    "The step \"{title}\" has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
    "working. If nothing changes, press Cancel and then BUILD GAME again; build.log has the details.":
        "L'étape « {title} » n'a rien affiché depuis {minutes} minutes. Sur un PC lent ou très occupé, elle peut "
        "encore travailler. Si rien ne change, clique sur Annuler puis à nouveau sur BUILD GAME ; build.log "
        "contient les détails.",
    "Last program started: {tool}.": "Dernier programme lancé : {tool}.",
    # 1.2.4: the compile step's progress (launcher/core.py CompileProgress)
    "Compiling: {done} of {total} files done":
        "Compilation : {done} fichiers sur {total} terminés",
    "Compiling: {done} of {total} files done, less than a minute left":
        "Compilation : {done} fichiers sur {total} terminés, moins d'une minute restante",
    "Compiling: {done} of {total} files done, about {minutes} min left":
        "Compilation : {done} fichiers sur {total} terminés, environ {minutes} min restantes",
    "Compiling {jobs} at a time because only {free} GB of memory are free; closing other programs "
    "makes it faster.":
        "Compilation de {jobs} fichiers à la fois, car seuls {free} Go de mémoire sont libres ; fermer d'autres programmes accélère la compilation.",
    "The license (.rap) does not belong to this package. Use the .rap whose name matches "
    "the package's content ID ({id}).":
        "La licence (.rap) ne correspond pas à ce paquet. Utilise le .rap dont le nom correspond au content ID du "
        "paquet ({id}).",
    "The decrypted game program is missing or not a supported version. Tick \"Redo every step\" and press BUILD GAME again.":
        "Le programme du jeu déchiffré manque ou n'est pas une version prise en charge. Cochez « Refaire toutes les étapes » et appuyez de nouveau sur BUILD GAME.",
    "Decrypting the game program failed (see the log above). Tick \"Redo every step\" and press BUILD GAME "
    "again; if it fails again, check that the package is {size} bytes.":
        "Le déchiffrement du programme du jeu a échoué (voir le journal ci-dessus). Coche « Refaire toutes les "
        "étapes » et appuie à nouveau sur BUILD GAME ; si ça échoue encore, vérifie que le paquet fait {size} "
        "octets.",
    "The package is {size} bytes, the supported one is {supported} bytes: the download is incomplete or it is "
    "a different file. Download it again.":
        "Le paquet fait {size} octets, celui pris en charge {supported} octets : le téléchargement est incomplet ou "
        "c'est un autre fichier. Télécharge-le à nouveau.",
    "The ps3recomp copy in this folder does not match this version of the port. Download "
    "the release again and extract it into an empty folder.":
        "La copie de ps3recomp dans ce dossier ne correspond pas à cette version du portage. Télécharge à nouveau la "
        "release et extrais-la dans un dossier vide.",
    "Git is needed to download ps3recomp (the recompiler). Install Git, or use a release "
    "zip, which already contains it.":
        "Git est nécessaire pour télécharger ps3recomp (le recompilateur). Installe Git, ou utilise un zip de "
        "release, qui le contient déjà.",
    "This package's Python is missing pycryptodome. Download the release again.":
        "Il manque pycryptodome dans le Python de ce paquet. Télécharge à nouveau la release.",
    "The C++ build tools (Visual Studio 2022 Build Tools, x64 C++ toolset) are not "
    "installed. Open the launcher's Build tab and click Install next to them.":
        "Les outils de compilation C++ (Visual Studio 2022 Build Tools, ensemble d'outils C++ x64) ne sont pas "
        "installés. Ouvre l'onglet Compiler du launcher et clique sur « Installer ce qui manque… ».",
    "clang-cl.exe and lld-link.exe were not found in toolchain\\llvm\\bin. Download the "
    "release again.":
        "clang-cl.exe et lld-link.exe sont introuvables dans toolchain\\llvm\\bin. Télécharge à nouveau la release.",
    "The Windows SDK is missing (needed for Direct3D 12). Install it with the C++ build "
    "tools.":
        "Le Windows SDK manque (nécessaire pour Direct3D 12). Installe-le avec les outils de compilation C++.",
    "clang-cl (LLVM 16 or newer) was not found. Install LLVM or the Visual Studio "
    "component 'C++ Clang tools for Windows'.":
        "clang-cl (LLVM 16 ou plus récent) est introuvable. Installe LLVM ou le composant Visual Studio « C++ Clang "
        "tools for Windows ».",
    "CMake and Ninja were not found. Install the Visual Studio component 'C++ CMake "
    "tools for Windows'.":
        "CMake et Ninja sont introuvables. Installe le composant Visual Studio « C++ CMake tools for Windows ».",
    "CMake and Ninja were not found. On macOS: brew install cmake ninja sdl2 glslang spirv-cross":
        "CMake et Ninja sont introuvables. Sous macOS : brew install cmake ninja sdl2 glslang spirv-cross",
    "glslang and spirv-cross were not found; the game's shaders need them. "
    "On macOS: brew install glslang spirv-cross":
        "glslang et spirv-cross sont introuvables ; les shaders du jeu en ont besoin. Sous macOS : brew install glslang spirv-cross",
    "Building the game is supported on Windows and macOS only.":
        "Le jeu ne peut être compilé que sous Windows et macOS.",
    "This Python refuses pip install (PEP 668; Homebrew's does). Use a virtual environment: python3 -m venv .venv && .venv/bin/pip install pycryptodome, then run the tools with .venv/bin/python.":
        "Ce Python refuse pip install (PEP 668 ; celui de Homebrew le fait). Utilisez un environnement virtuel : python3 -m venv .venv && .venv/bin/pip install pycryptodome, puis lancez les outils avec .venv/bin/python.",
    "expected 1 SPU image, found {count}": "1 image SPU attendue, {count} trouvée(s)",
    "step '{step}' failed: a tool exited with code {code} -- the lines above say why.":
        "l'étape « {step} » a échoué : un outil s'est terminé avec le code {code} -- les lignes ci-dessus disent "
        "pourquoi.",
    "cancelled": "annulé",
    "step '{step}' could not read or write a file: {reason} ({file}). The folder path is "
    "too long for Windows: move the folder to a short path such as C:\\Games\\T5DR.":
        "l'étape « {step} » n'a pas pu lire ou écrire un fichier : {reason} ({file}). Le chemin du dossier est trop "
        "long pour Windows : déplace le dossier vers un chemin court comme C:\\Games\\T5DR.",
    "step '{step}' could not read or write a file: {reason} ({file}). Is the disk full, "
    "or does another program (antivirus, OneDrive) hold the file?":
        "l'étape « {step} » n'a pas pu lire ou écrire un fichier : {reason} ({file}). Le disque est-il plein, ou un "
        "autre programme (antivirus, OneDrive) bloque-t-il le fichier ?",
    "Python 3.10+": "Python 3.10+",
    "pycryptodome (Python AES)": "pycryptodome (Python AES)",
    "ps3recomp source": "source de ps3recomp",
    "Game runtime (t5dr.exe)": "Runtime du jeu (t5dr.exe)",
    "clang-cl + lld-link": "clang-cl + lld-link",
    "C++ build tools (MSVC x64)": "Outils de compilation C++ (MSVC x64)",
    "Windows SDK (Direct3D 12)": "Windows SDK (Direct3D 12)",
    "clang-cl 16+ (LLVM)": "clang-cl 16+ (LLVM)",
    "CMake + Ninja": "CMake + Ninja",
    "Xcode command line tools (clang)": "Outils en ligne de commande Xcode (clang)",
    "not found -- xcode-select --install": "introuvable -- xcode-select --install",
    "missing -- brew install cmake ninja": "manquant -- brew install cmake ninja",
    "glslang + spirv-cross (Metal shaders)": "glslang + spirv-cross (shaders Metal)",
    "missing -- brew install glslang spirv-cross": "manquant -- brew install glslang spirv-cross",
    "{version} at {path}": "{version} dans {path}",
    "installed": "installé",
    "missing -- pip install pycryptodome": "manquant -- pip install pycryptodome",
    "included in this package": "inclus dans ce paquet",
    "git checkout in deps/": "checkout git dans deps/",
    "not present -- will be downloaded with Git": "absent -- sera téléchargé avec Git",
    "not present and Git is missing": "absent, et Git manque",
    "precompiled, included in this package": "précompilé, inclus dans ce paquet",
    "missing from toolchain\\llvm -- extract the release zip again": "manquant dans toolchain\\llvm -- extrais à nouveau le zip de la release",
    "missing from this folder -- extract the release zip again": "manquant dans ce dossier -- extrais à nouveau le zip de la release",
    "This folder is incomplete ({folders} missing). Extract the release zip again with \"Extract All\" into a short path such as {example}, then start T5DR Online.exe from there -- not from inside the zip.":
        "Ce dossier est incomplet ({folders} manquant). Extrais à nouveau le zip de la release avec \"Extraire tout\" dans un chemin court comme {example}, puis lance T5DR Online.exe depuis là -- pas depuis l'intérieur du zip.",
    "This folder is incomplete: extract the release zip again (see the Build tab).": "Ce dossier est incomplet : extrais à nouveau le zip de la release (voir l'onglet Compiler).",
    "not found": "introuvable",
    "missing {tools}": "manquant : {tools}",
    "System information and the settings you use": "Infos système et les réglages que tu utilises",
    "What happened (what you wrote)": "Ce qui s'est passé (ce que tu as écrit)",
    "Launcher log": "Journal du launcher",
    "Game log (the newest one)": "Journal du jeu (le plus récent)",
    "Game log (the newest {count})": "Journaux du jeu (les {count} plus récents)",
    "Build log": "Journal de compilation",
    "Build log (the last build went fine)": "Journal de compilation (la dernière compilation s'est bien passée)",
    "Online: the files of the last match": "En ligne : les fichiers du dernier match",
    "controls.ini (your button settings)": "controls.ini (tes réglages de boutons)",
    "Desync dumps (game state numbers, binary)": "Dumps de désynchro (valeurs de l'état du jeu, binaire)",
    "The last replay (the inputs of the last online session, without names)":
        "Le dernier replay (les entrées de la dernière session en ligne, sans noms)",
    "could not be cleaned of private data": "impossible d'en retirer les données privées",
    "no room left in the size limit": "plus de place dans la limite de taille",
    "could not be read": "illisible",
    "The launcher cannot write next to its folder or into it, so it cannot update "
    "itself. Download the zip from the releases page instead.":
        "Le launcher ne peut écrire ni à côté de son dossier ni dedans, il ne peut donc pas se mettre à jour. "
        "Télécharge plutôt le zip depuis la page des releases.",
    "Refused to download from {host}: not this project's GitHub releases.":
        "Téléchargement depuis {host} refusé : ce ne sont pas les releases GitHub de ce projet.",
    "The download came from {host}. Nothing was changed.": "Le téléchargement venait de {host}. Rien n'a été changé.",
    "GitHub did not return a published release.": "GitHub n'a renvoyé aucune release publiée.",
    "The latest release has an unexpected version ({tag}).": "La dernière release a une version inattendue ({tag}).",
    "Release {version} has no {name} with SHA256SUMS yet.":
        "La release {version} n'a pas encore de {name} avec SHA256SUMS.",
    "The downloaded release does not say it is version {version}. Nothing was changed.":
        "La release téléchargée n'indique pas être la version {version}. Rien n'a été changé.",
    "The downloaded release has no launcher. Nothing was changed.":
        "La release téléchargée n'a pas de launcher. Rien n'a été changé.",
    "This folder has no python\\pythonw.exe, so the launcher cannot update itself (a "
    "development checkout?). Download the zip from the releases page instead.":
        "Ce dossier n'a pas de python\\pythonw.exe, le launcher ne peut donc pas se mettre à jour (une copie de "
        "développement ?). Télécharge plutôt le zip depuis la page des releases.",
    "The download was sent to {host}, which is not GitHub's storage for this project. "
    "Nothing was changed.":
        "Le téléchargement a été redirigé vers {host}, qui n'est pas le stockage GitHub de ce projet. Rien n'a été "
        "changé.",
    "Release {version}: {name} is not on this project's GitHub releases.":
        "Release {version} : {name} n'est pas dans les releases GitHub de ce projet.",
    "Release {version}: {name} is still being uploaded.": "Release {version} : {name} est encore en cours d'envoi.",
    "The download stopped early ({done} of {total} bytes). Try again.":
        "Le téléchargement s'est arrêté trop tôt ({done} sur {total} octets). Réessaie.",
    "The download is not a readable zip ({error}). Nothing was changed.":
        "Le téléchargement n'est pas un zip lisible ({error}). Rien n'a été changé.",
    "The download unpacks to far more than a release should. Nothing was changed.":
        "Le téléchargement se décompresse en bien plus qu'une release ne devrait. Rien n'a été changé.",
    "Not enough free disk space: the update needs about {need} MB next to the folder, "
    "{free} MB are free.":
        "Pas assez d'espace disque : la mise à jour a besoin d'environ {need} Mo à côté du dossier, {free} Mo sont "
        "libres.",
    "SHA256SUMS of release {version} has no line for {name}. Nothing was changed.":
        "Le SHA256SUMS de la release {version} n'a pas de ligne pour {name}. Rien n'a été changé.",
    "SHA256SUMS and GitHub disagree about the download's checksum. Nothing was changed.":
        "SHA256SUMS et GitHub ne sont pas d'accord sur la somme de contrôle du téléchargement. Rien n'a été changé.",
    "The download is damaged or not the published file: its SHA-256 is {got}..., "
    "SHA256SUMS says {want}.... Nothing was changed.":
        "Le téléchargement est endommagé ou n'est pas le fichier publié : son SHA-256 est {got}..., SHA256SUMS "
        "indique {want}.... Rien n'a été changé.",
    "The downloaded release has no python\\pythonw.exe. Nothing was changed.":
        "La release téléchargée n'a pas de python\\pythonw.exe. Rien n'a été changé.",
    "The download is far bigger than a release should be. Nothing was changed.":
        "Le téléchargement est bien plus gros qu'une release ne devrait l'être. Rien n'a été changé.",
    "The download contains an unexpected path ({name}: {why}). Nothing was changed.":
        "Le téléchargement contient un chemin inattendu ({name} : {why}). Rien n'a été changé.",
    "The download contains an unexpected path ({name}). Nothing was changed.":
        "Le téléchargement contient un chemin inattendu ({name}). Rien n'a été changé.",
    "Cancelled.": "Annulé.",
    "Could not download or unpack the update ({error}). Nothing was changed.":
        "Impossible de télécharger ou de décompresser la mise à jour ({error}). Rien n'a été changé.",
    "The download is damaged ({error}). Nothing was changed.":
        "Le téléchargement est endommagé ({error}). Rien n'a été changé.",
    "the new release contains {names} (the player's files)":
        "la nouvelle release contient {names} (les fichiers du joueur)",
    "release.json does not say {version} after the swap": "release.json n'indique pas {version} après l'échange",
    "launcher\\t5dr_launcher.pyw is missing after the swap": "launcher\\t5dr_launcher.pyw manque après l'échange",
    "python\\pythonw.exe is missing after the swap": "python\\pythonw.exe manque après l'échange",
    "the update plan is incomplete": "le plan de mise à jour est incomplet",
    "the launcher did not close": "le launcher ne s'est pas fermé",
    "programs from the folder were still running ({names}); close them and try again":
        "des programmes du dossier tournaient encore ({names}) ; ferme-les et réessaie",
    "the new launcher {version} did not start": "le nouveau launcher {version} n'a pas démarré",
    "the new launcher did not confirm startup before the timeout":
        "le nouveau launcher n'a pas confirmé son démarrage avant la fin du délai d'attente",
    "could not replace the program files: {error}": "impossible de remplacer les fichiers du programme : {error}",
    "unexpected error: {error}": "erreur inattendue : {error}",
    "GitHub asks to wait with update checks until {time}.":
        "GitHub demande d'attendre {time} avant de rechercher des mises à jour.",
    "GitHub limits update checks right now. Try again later.":
        "GitHub limite les recherches de mises à jour en ce moment. Réessaie plus tard.",
    "GitHub answered with error {code}. Try again later.": "GitHub a répondu avec l'erreur {code}. Réessaie plus tard.",
    "No connection to GitHub. Check the internet connection and try again.":
        "Pas de connexion à GitHub. Vérifie la connexion internet et réessaie.",
    "A build is running. Update when it is finished.":
        "Une compilation est en cours. Mets à jour quand elle sera finie.",
    "The game is running. Close it first, then update.": "Le jeu tourne. Ferme-le d'abord, puis mets à jour.",
    "'Host for friends' is running. Stop hosting first, then update.":
        "« Héberger pour des amis » est actif. Arrête d'héberger d'abord, puis mets à jour.",
    "An online match was found. Update after the match.": "Un match en ligne a été trouvé. Mets à jour après le match.",
    "An online match is running. Update after the match.":
        "Un match en ligne est en cours. Mets à jour après le match.",
    "You are searching for or playing an online match. Update afterwards.":
        "Tu cherches ou joues un match en ligne. Mets à jour après.",
    "Other programs from this folder are still running ({names}): another launcher "
    "window, the game or a lobby server. Close them, then update.":
        "D'autres programmes de ce dossier tournent encore ({names}) : une autre fenêtre du launcher, le jeu ou un "
        "serveur de lobby. Ferme-les, puis mets à jour.",
    "not a plain relative path": "pas un simple chemin relatif",
    "'.', '..' or an empty part": "« . », « .. » ou une partie vide",
    "outside the folder {folder}": "hors du dossier {folder}",
    "named like the player's own files": "nommé comme les fichiers du joueur",
    "a name Windows does not keep as written": "un nom que Windows ne garde pas tel quel",
    "Release {version} is a test version; it is not installed automatically.":
        "La release {version} est une version de test ; elle n'est pas installée automatiquement.",
    "Release {version} is not signed with the project's release key (no SHA256SUMS.sig). It was not made by "
    "the project's release process; nothing was changed.":
        "La release {version} n'est pas signée avec la clé de release du projet (pas de SHA256SUMS.sig). Elle ne "
        "vient pas du processus de release du projet ; rien n'a été changé.",
    "Release {version} failed the signature check ({error}). It was not made by the project's release "
    "process; nothing was changed.":
        "La release {version} n'a pas passé la vérification de signature ({error}). Elle ne vient pas du processus "
        "de release du projet ; rien n'a été changé.",
    "idle": "libre",
    "room": "dans un salon",
    "queue": "en recherche",
    "match": "en match",
    "playing": "en jeu",
    # ---- lobby/t5lobby/discord_rpc.py
    "In lobby": "Dans le lobby",
    "Searching ranked": "Recherche Ranked",
    "Searching quick match": "Recherche Quick Match",
    "Ranked, Set {mine}-{theirs}": "Ranked, set {mine}-{theirs}",
    "Ranked": "Ranked",
    "Casual": "Amical",
    "In match: {mine} vs {theirs} ({what})": "En match : {mine} vs {theirs} ({what})",
    "In match ({what})": "En match ({what})",
    # ---- lobby/t5lobby/lag.py
    "Ping {ping} ms should mean about {frames} frames behind.":
        "Avec {ping} ms de ping, environ {frames} frames de retard, c'est normal.",
    "The games did not report how it went, so there is nothing to compare.":
        "Les jeux n'ont pas dit comment ça s'est passé, il n'y a donc rien à comparer.",
    "It was {observed}.": "C'était {observed}.",
    "That is what the ping explains.": "C'est ce que le ping explique.",
    "That is more than the ping explains.": "C'est plus que ce que le ping explique.",
    "Both PCs ran below full speed.": "Les deux PC ont tourné en dessous de leur pleine vitesse.",
    "Your PC was the slow one ({fps} fps).": "C'est ton PC qui était lent ({fps} fps).",
    "Your PC was the slow one.": "C'est ton PC qui était lent.",
    "Your opponent's PC was the slow one ({fps} fps).": "C'est le PC de ton adversaire qui était lent ({fps} fps).",
    "Your opponent's PC was the slow one.": "C'est le PC de ton adversaire qui était lent.",
    "Both PCs kept up, so the connection stalled now and then (jitter or lost packets).":
        "Les deux PC ont suivi, donc la connexion a calé de temps en temps (jitter ou paquets perdus).",
    "This match lagged: the games waited {secs} s for each other's inputs.":
        "Ce match a eu du lag : les jeux ont attendu {secs} s les entrées de l'autre.",
    "A wired connection and no uploads during matches help.":
        "Une connexion filaire et aucun envoi de fichiers pendant les matchs aident.",
    # ---- lobby/t5lobby/match_driver.py
    "Your opponent closed the game.": "Ton adversaire a fermé le jeu.",
    "The connection to your opponent's game was lost.": "La connexion au jeu de ton adversaire a été perdue.",
    "Your opponent's game stopped responding.": "Le jeu de ton adversaire ne répond plus.",
    "Your opponent's game did not get to the fight.": "Le jeu de ton adversaire n'est pas arrivé jusqu'au combat.",
    "Your opponent's game was restarted; the match cannot go on.":
        "Le jeu de ton adversaire a redémarré ; le match ne peut pas continuer.",
    "Loading the fight took too long on this PC (slow disk or a busy PC?); the match was stopped.":
        "Le chargement du combat a pris trop de temps sur ce PC (disque lent ou PC trop occupé ?) ; le match "
        "a été arrêté.",
    "Loading the fight took too long on your opponent's PC; the match was stopped.":
        "Le chargement du combat a pris trop de temps sur le PC de ton adversaire ; le match a été arrêté.",
    "Your opponent's game could not be reached (firewall or router?).":
        "Impossible de joindre le jeu de ton adversaire (pare-feu ou routeur ?).",
    "Your opponent's game is a different build.": "Le jeu de ton adversaire est une autre build.",
    "Your opponent's game is in another match.": "Le jeu de ton adversaire est dans un autre match.",
    "The game could not open its network port (another program uses it?).":
        "Le jeu n'a pas pu ouvrir son port réseau (un autre programme l'utilise ?).",
    "You closed the game during the match: it counts as a loss.":
        "Tu as fermé le jeu pendant le match : ça compte comme une défaite.",
    "The game could not get back to character select and closed itself; it starts again for your next match.":
        "Le jeu n'a pas pu revenir à la sélection des personnages et s'est fermé ; il redémarre pour ton prochain "
        "match.",
    "Your opponent does not want a rematch.": "Ton adversaire ne veut pas de Rematch.",
    "The game is not running any more; leaving the rematch.": "Le jeu ne tourne plus ; on quitte le Rematch.",
    "Rematch against {name}: same connection, the game stays open.":
        "Rematch contre {name} : même connexion, le jeu reste ouvert.",
    "The game could not start; leaving the match.": "Le jeu n'a pas pu démarrer ; on quitte le match.",
    "Playing against {summary}": "Tu joues contre {summary}",
    "The game did not answer its control channel; it is restarted for every opponent "
    "from now on.":
        "Le jeu n'a pas répondu sur son canal de contrôle ; il sera désormais relancé pour chaque adversaire.",
    "Character select...": "Sélection du personnage...",
    "Character select: the fighters come from the launcher, nothing to pick in the game...":
        "Sélection du personnage : les combattants viennent du lanceur, rien à choisir dans le jeu...",
    "The game is starting...": "Le jeu démarre...",
    "Fight!": "Fight!",
    "Loading the fight...": "Chargement du combat...",
    "Stage select...": "Sélection du stage...",
    "At character select, waiting for the next match.": "À la sélection des personnages, en attente du prochain match.",
    "Match over.": "Match terminé.",
    "Ignored a result the game wrote for an earlier match.":
        "Un résultat écrit par le jeu pour un match précédent a été ignoré.",
    "The match could not be finished ({reason}).": "Le match n'a pas pu être terminé ({reason}).",
    "The match could not be played ({reason}).": "Le match n'a pas pu être joué ({reason}).",
    "The game stopped unexpectedly; the match does not count (repeated crashes do).":
        "Le jeu s'est arrêté de façon inattendue ; le match ne compte pas (les plantages répétés, si).",
    "Result sent (the games went out of sync on {frames} frames); waiting for the "
    "lobby...":
        "Résultat envoyé (les jeux se sont désynchronisés sur {frames} frames) ; en attente du lobby...",
    "Result sent; waiting for the lobby...": "Résultat envoyé ; en attente du lobby...",
    "Lobby: {message}": "Lobby : {message}",
    # ---- lobby/t5lobby/padnav.py
    "(+{count} more)": "(+{count} de plus)",
    # ---- lobby/t5lobby/ranks.py
    "{wins}W {losses}L": "{wins}V {losses}D",
    "{draws}D": "{draws}N",
    "{rank} (placement {done}/{total})": "{rank} (placement {done}/{total})",
    # ---- lobby/t5lobby/sets.py
    "a game was too short to count": "une partie était trop courte pour compter",
    "a fight ended without a winner": "un combat s'est terminé sans vainqueur",
    "too many games without a winner": "trop de parties sans vainqueur",
    "left after the lag check": "parti après le test de lag",
    "the lobby server restarted": "le serveur du lobby a redémarré",
    "a player left right away": "un joueur est parti tout de suite",
    "the next game could not start": "la partie suivante n'a pas pu démarrer",
    "a player left before a game counted": "un joueur est parti avant qu'une partie compte",
    "a player lost the lobby connection": "un joueur a perdu la connexion au lobby",
    "set won": "set gagné",
    "set lost": "set perdu",
    "Set {mine}-{theirs}": "Set {mine}-{theirs}",
    "game {number} of {best}": "partie {number} sur {best}",
    "game {number} of {best} again (no winner)": "partie {number} sur {best} à rejouer (pas de vainqueur)",
    "starts in {seconds} s": "commence dans {seconds} s",
    "The set does not count ({why}); no rating change": "Le set ne compte pas ({why}) ; pas de changement de cote",
    "The set does not count; no rating change": "Le set ne compte pas ; pas de changement de cote",
    "You won the set (your opponent left it)": "Tu as gagné le set (ton adversaire l'a quitté)",
    "You won the set": "Tu as gagné le set",
    "You lost the set (you left it)": "Tu as perdu le set (tu l'as quitté)",
    "You lost the set": "Tu as perdu le set",
    "You won the set {mine}-{theirs}": "Tu as gagné le set {mine}-{theirs}",
    "You lost the set {mine}-{theirs}": "Tu as perdu le set {mine}-{theirs}",
    "set game {number}": "partie {number} du set",
    # 1.1.9: who left a ranked set, and how; a player away from the set (sets.py, tk_tab.py, the server)
    "You won the set ({how})":
        "Tu as gagné le set ({how})",
    "You lost the set ({how})":
        "Tu as perdu le set ({how})",
    "you left the set":
        "tu as quitté le set",
    "your opponent left the set":
        "ton adversaire a quitté le set",
    'you did not come back within {seconds} s':
        "tu n'es pas revenu en {seconds} s",
    'your opponent did not come back within {seconds} s':
        "ton adversaire n'est pas revenu en {seconds} s",
    "you quit a game":
        "tu as abandonné une partie",
    "your opponent quit a game":
        "ton adversaire a abandonné une partie",
    "you lost the connection":
        "tu as perdu la connexion",
    "your opponent lost the connection":
        "ton adversaire a perdu la connexion",
    'your side could not connect':
        "ton côté n'a pas pu se connecter",
    "your opponent's side could not connect":
        "le côté de ton adversaire n'a pas pu se connecter",
    'a player did not come back in time':
        "un joueur n'est pas revenu à temps",
    "played again: a player was away":
        "rejouée : un joueur était absent",
    "A player was away; the set's game starts again.":
        'Un joueur était absent ; la partie du set recommence.',
    "{name} is reconnecting -- {seconds} s left":
        "{name} se reconnecte -- encore {seconds} s",
    "{name} is back; the set goes on":
        "{name} est de retour ; le set continue",
    "you are back in the ranked set ({mine}-{theirs}); the next game starts soon":
        "tu es de retour dans le set classé ({mine}-{theirs}) ; la prochaine partie commence bientôt",
    # ---- lobby/t5lobby/tk_tour.py, tour_text.py (tournaments)
    "A set is played like a casual set with the in-game select; results come from the games. Players who do not accept a called set in time are out.": "Un set se joue comme un set amical avec la sélection dans le jeu ; les résultats viennent des parties. Qui n'accepte pas à temps un set appelé est éliminé.",
    "Accepted. Waiting for {name}...": "Accepté. En attente de {name}...",
    "Bracket": "Bracket",
    "CALLED": "APPELÉ",
    "Cancel tournament": "Annuler le tournoi",
    "Cancel {name}? Nobody can play it any more.": "Annuler {name} ? Plus personne ne pourra y jouer.",
    "Cancelled": "Annulé",
    "Champion: {name}": "Champion : {name}",
    "Check in": "Faire le check-in",
    "Check-in": "Check-in",
    "Check-in 10 minutes before": "Check-in 10 minutes avant",
    "Check-in 15 minutes before": "Check-in 15 minutes avant",
    "Check-in 30 minutes before": "Check-in 30 minutes avant",
    "Check-in 5 minutes before": "Check-in 5 minutes avant",
    "Check-in 60 minutes before": "Check-in 60 minutes avant",
    "Check-in for {name} is open: check in on the Tournaments page, or you are not in the bracket.": "Le check-in de {name} est ouvert : fais-le sur la page Tournois, sinon tu ne seras pas dans le bracket.",
    "Checked in.": "Check-in fait.",
    "Click a set in the bracket.": "Clique sur un set du bracket.",
    "Create": "Créer",
    "Create tournament": "Créer un tournoi",
    "Create...": "Créer...",
    "Disqualify": "Disqualifier",
    "Disqualify which player (name)?": "Disqualifier quel joueur (nom) ?",
    "Disqualify...": "Disqualifier...",
    "Double elimination": "Élimination double",
    "Final": "Finale",
    "Finished": "Terminé",
    "First to 2 games (best of 3)": "2 parties gagnantes (au meilleur des 3)",
    "First to 3 games (best of 5)": "3 parties gagnantes (au meilleur des 5)",
    "Format": "Format",
    "Grand final": "Grande finale",
    "Grand final reset": "Grande finale (reset)",
    "LIVE": "EN DIRECT",
    "Leave the tournament set": "Quitter le set de tournoi",
    "Leave this tournament set?\n\nYou lose the set.": "Quitter ce set de tournoi ?\n\nTu perds le set.",
    "Losers final": "Finale Losers",
    "Losers round {number}": "Tour {number} Losers",
    "Losers semi-final": "Demi-finale Losers",
    "NEEDS THE ORGANIZER": "ATTEND L'ORGANISATEUR",
    "No check-in": "Sans check-in",
    "No tournament selected": "Aucun tournoi sélectionné",
    "Only tournament hosts can create tournaments. Ask the server's owner for a host slot.":
        "Seuls les hôtes de tournoi peuvent créer des tournois. Demande une place d'hôte au propriétaire du serveur.",
    "Pick a tournament to see its bracket.": "Choisis un tournoi pour voir son bracket.",
    "Pick one in the list, or create one.": "Choisis-en un dans la liste, ou crées-en un.",
    "Players": "Joueurs",
    "Players at most": "Joueurs au maximum",
    "Players: {list}": "Joueurs : {list}",
    "Quarter-final": "Quart de finale",
    "Random seeding": "Seeding aléatoire",
    "Report a result": "Saisir un résultat",
    "Reset set": "Réinitialiser le set",
    "Reset set {set}? It is played again from 0-0.": "Réinitialiser le set {set} ? Il est rejoué depuis 0-0.",
    "Round {number}": "Tour {number}",
    "Running": "En cours",
    "Seeded by rating": "Seeding par cote",
    "Seeding": "Seeding",
    "Semi-final": "Demi-finale",
    "Sets": "Sets",
    "Side 1 wins": "Côté 1 gagne",
    "Side 2 wins": "Côté 2 gagne",
    "Sign up": "S'inscrire",
    "Sign-up": "Inscriptions",
    "Single elimination": "Élimination simple",
    "Start now": "Lancer maintenant",
    "Start {name} now, with the players who are in?": "Lancer {name} maintenant, avec les joueurs présents ?",
    "Starts": "Début",
    "TOURNAMENT": "TOURNOI",
    "TOURNAMENT SET · BEST OF {best}": "SET DE TOURNOI · AU MEILLEUR DES {best}",
    "The bracket is drawn when the tournament starts.": "Le bracket est tiré au début du tournoi.",
    "The name needs 3 characters or more.": "Le nom doit faire 3 caractères ou plus.",
    "The organizer decided your tournament set.": "L'organisateur a décidé de ton set de tournoi.",
    "The organizer reset your tournament set; it is called again.": "L'organisateur a réinitialisé ton set de tournoi ; il est relancé.",
    "The set goes on at {mine}-{theirs}.": "Le set reprend à {mine}-{theirs}.",
    "The set has no result; the tournament calls it again or its organizer decides": "Le set n'a pas de résultat ; le tournoi le relance ou son organisateur décide",
    "The set is called again.": "Le set est relancé.",
    "The tournament was cancelled.": "Le tournoi a été annulé.",
    "The tournament {name} has started: you are seed {seed} of {players}. Your sets are called here.": "Le tournoi {name} a commencé : tu es la tête de série {seed} sur {players}. Tes sets sont appelés ici.",
    "The tournament {name} is over: {champion} won it.": "Le tournoi {name} est terminé : {champion} l'a gagné.",
    "The tournament {name} is over: {champion} won it. You finished {place}.": "Le tournoi {name} est terminé : {champion} l'a gagné. Tu as terminé : {place}.",
    "The tournament {name} was cancelled by its organizer.": "Le tournoi {name} a été annulé par son organisateur.",
    "The tournament {name} was cancelled: not enough players.": "Le tournoi {name} a été annulé : pas assez de joueurs.",
    "This tournament had no bracket.": "Ce tournoi n'a pas eu de bracket.",
    "This tournament is for another build of the game.": "Ce tournoi est pour un autre build du jeu.",
    "Tournament": "Tournoi",
    "Tournament set": "Set de tournoi",
    "Tournament set vs {name}": "Set de tournoi contre {name}",
    "Tournament {name} created.": "Tournoi {name} créé.",
    "Tournament {name}: set {set} needs you ({why}). Report the result or reset it.": "Tournoi {name} : le set {set} a besoin de toi ({why}). Saisis le résultat ou réinitialise-le.",
    "Tournament {name}: {code}": "Tournoi {name} : {code}",
    "Tournaments": "Tournois",
    "Winners final": "Finale Winners",
    "Winners round {number}": "Tour {number} Winners",
    "Winners semi-final": "Demi-finale Winners",
    "Withdraw": "Se retirer",
    "Withdraw from {name}? You are out of the tournament.": "Te retirer de {name} ? Tu quittes le tournoi.",
    "Write the start time as HH:MM, e.g. 20:30.": "Écris l'heure de début sous la forme HH:MM, par ex. 20:30.",
    "You are checked in.": "Ton check-in est fait.",
    "You are in. Your next set is called here when its players are known.": "Tu es qualifié. Ton prochain set est appelé ici dès que ses joueurs sont connus.",
    "You are out of {name}.": "Tu es éliminé de {name}.",
    "You are out of {name}: {place}.": "Tu es éliminé de {name} : {place}.",
    "You are out of {name}: {why}.": "Tu es éliminé de {name} : {why}.",
    "You are out: {why}.": "Tu es éliminé : {why}.",
    "You are signed up.": "Tu es inscrit.",
    "You are signed up. Check in now, or you are not in the bracket.": "Tu es inscrit. Fais le check-in maintenant, sinon tu ne seras pas dans le bracket.",
    "You did not check in for {name}; the tournament started without you.": "Tu n'as pas fait le check-in pour {name} ; le tournoi a commencé sans toi.",
    "You finished {place}.": "Tu as terminé : {place}.",
    "You left the tournament.": "Tu as quitté le tournoi.",
    "You won the tournament {name}!": "Tu as gagné le tournoi {name} !",
    "Your next set: {set}.": "Ton prochain set : {set}.",
    "Your opponent did not show up: you win the set.": "Ton adversaire ne s'est pas présenté : tu gagnes le set.",
    "Your opponent is out of the tournament: you win the set.": "Ton adversaire est éliminé du tournoi : tu gagnes le set.",
    "Your tournament set has no result; the organizer decides how it goes on.": "Ton set de tournoi n'a pas de résultat ; l'organisateur décide de la suite.",
    "Your tournament set is ready": "Ton set de tournoi est prêt",
    "accept within {seconds} s": "accepter sous {seconds} s",
    "accepted -- waiting for {name}...": "accepté -- en attente de {name}...",
    "best of {best}": "au meilleur des {best}",
    "bye": "exempt",
    "check-in from {time}": "check-in dès {time}",
    "decided by the organizer": "décidé par l'organisateur",
    "did not show up": "absent",
    "disqualified": "disqualification",
    "disqualified by the organizer": "disqualifié par l'organisateur",
    "ended {time}": "terminé {time}",
    "in 1 hour": "dans 1 heure",
    "in 10 minutes": "dans 10 minutes",
    "in 12 hours": "dans 12 heures",
    "in 15 minutes": "dans 15 minutes",
    "in 2 hours": "dans 2 heures",
    "in 24 hours": "dans 24 heures",
    "in 3 hours": "dans 3 heures",
    "in 30 minutes": "dans 30 minutes",
    "in 5 minutes": "dans 5 minutes",
    "in 6 hours": "dans 6 heures",
    "no-show": "absence",
    "nobody": "personne",
    "none yet": "aucun pour l'instant",
    "not needed": "pas nécessaire",
    "or at (HH:MM)": "ou à (HH:MM)",
    "organizer {name}": "organisé par {name}",
    "place {place}": "place {place}",
    "rated": "classé",
    "results disputed": "résultats contestés",
    "started {time}": "commencé {time}",
    "starts {time}": "début {time}",
    "waiting": "à venir",
    "withdrew": "retiré",
    "{format}, best of {best}": "{format}, au meilleur des {best}",
    "{name} has accepted.": "{name} a accepté.",
    "{name} is not online yet.": "{name} n'est pas encore en ligne.",
    "{name} wins": "{name} gagne",
    "{name} wins set {set}?": "{name} gagne le set {set} ?",
    "{name}'s tournament": "Tournoi de {name}",
    "{players} of {max} players": "{players} joueurs sur {max}",
    "The organizer decided the set.": "L'organisateur a décidé du set.",
    # ---- lobby/t5lobby/i18n_known.py: lobby/t5lobby/server/tournaments.py
    "tournaments need an account": "les tournois nécessitent un compte",
    "no such tournament": "tournoi introuvable",
    "only the server's organizers can create tournaments here": "ici, seuls les organisateurs du serveur peuvent créer des tournois",
    "a tournament name is 3-40 characters": "le nom d'un tournoi fait de 3 à 40 caractères",
    "the format is single or double elimination": "le format est l'élimination simple ou double",
    "a set is first to 2 or first to 3 games": "un set se joue en 2 ou 3 parties gagnantes",
    "the player limit is 8, 16, 32 or 64": "la limite de joueurs est 8, 16, 32 ou 64",
    "the check-in window is 0, 5, 10, 15, 30 or 60 minutes": "le check-in dure 0, 5, 10, 15, 30 ou 60 minutes",
    "seeding is random or by rating": "le seeding est aléatoire ou par cote",
    "that start time has passed": "cette heure de début est déjà passée",
    "a tournament starts within {days} days": "un tournoi commence dans les {days} jours",
    "this server has as many tournaments as it takes; try again later": "ce serveur a déjà autant de tournois qu'il en accepte ; réessaie plus tard",
    "you already run {count} tournaments; finish or cancel one first": "tu organises déjà {count} tournois ; termines-en ou annules-en un d'abord",
    "update the launcher to play in tournaments": "mets à jour le launcher pour jouer des tournois",
    "sign-up for that tournament is closed": "les inscriptions à ce tournoi sont closes",
    "that tournament is played with another build of the game": "ce tournoi se joue avec un autre build du jeu",
    "that tournament is full": "ce tournoi est complet",
    "you are not in that tournament": "tu n'es pas dans ce tournoi",
    "that tournament is over": "ce tournoi est terminé",
    "check-in is not open": "le check-in n'est pas ouvert",
    "that tournament is not running": "ce tournoi n'est pas en cours",
    "that set is not yours to play": "ce set n'est pas le tien",
    "that set is not waiting for you": "ce set ne t'attend pas",
    "only the organizer can do that": "seul l'organisateur peut faire ça",
    "that tournament name is not allowed here":
        "ce nom de tournoi n'est pas autorisé ici",
    "this internet address runs as many tournaments as one organizer may; finish or cancel one first":
        "cette adresse internet a déjà autant de tournois qu'un organisateur peut en avoir ; termine ou annule-en un d'abord",
    "the organizer took you off this tournament":
        "l'organisateur t'a retiré de ce tournoi",
    "you play in that set yourself: a server tournament admin decides it (or cancel the tournament)":
        "tu joues ce set toi-même : un administrateur des tournois du serveur le décide (ou annule le tournoi)",
    "that tournament has started already": "ce tournoi a déjà commencé",
    "a tournament needs at least 2 players": "un tournoi a besoin d'au moins 2 joueurs",
    "no such player in that tournament": "ce joueur n'est pas dans ce tournoi",
    "that player is out already": "ce joueur est déjà éliminé",
    "no such set": "set introuvable",
    "that set is decided; override it instead": "ce set est déjà décidé ; corrige-le plutôt",
    "only a played set can be overridden": "seul un set joué peut être corrigé",
    "that set has not been played": "ce set n'a pas encore été joué",
    "that set was a walkover": "ce set était un forfait",
    "set {set} was already played from this result; reset it first": "le set {set} a déjà été joué avec ce résultat ; réinitialise-le d'abord",
    "finish your match first, then accept the tournament set": "termine d'abord ton match, puis accepte le set du tournoi",
    "finish your set first, then accept the tournament set": "termine d'abord ton set, puis accepte le set du tournoi",
    "you are in a tournament set; finish it first": "tu es dans un set de tournoi ; termine-le d'abord",
    "that player is playing a tournament set": "ce joueur joue un set de tournoi",
    "your tournament set is ready; accept it first": "ton set de tournoi est prêt ; accepte-le d'abord",
    "that player has a tournament set to play": "ce joueur a un set de tournoi à jouer",
    # ---- lobby/t5lobby/theme.py
    "Good connection": "Bonne connexion",
    "Laggy connection": "Connexion qui lag",
    "OK connection": "Connexion correcte",
    "Ping not known yet": "Ping pas encore connu",
    "sec": "sec",
    # ---- lobby/t5lobby/tk_tab.py
    "Leave set (counts as a loss)": "Quitter le set (compte comme défaite)",
    "Leave the ranked set": "Quitter le set Ranked",
    "Leave this ranked set?\n\nLeaving a ranked set counts as losing it.":
        "Quitter ce set Ranked ?\n\nQuitter un set Ranked compte comme une défaite.",
    "Rematch? (a new set)": "Rematch ? (un nouveau set)",
    "in a room": "dans un salon",
    "in lobby": "dans le lobby",
    "matching": "matchmaking",
    "searching": "en recherche",
    "full": "plein",
    "open": "ouvert",
    "Result confirmed": "Résultat confirmé",
    "Result recorded (your opponent did not report)": "Résultat enregistré (ton adversaire n'a rien signalé)",
    "Match decided by forfeit": "Match décidé par forfait",
    "Result decided by the games' state": "Résultat décidé par l'état des jeux",
    "You and your opponent reported different results -- not counted":
        "Toi et ton adversaire avez signalé des résultats différents -- non compté",
    "No result": "Pas de résultat",
    "confirmed": "confirmé",
    "forfeit": "forfait",
    "one-sided": "unilatéral",
    "disputed": "contesté",
    "resolved": "résolu",
    "void": "annulé",
    "draw": "nul",
    "loss": "défaite",
    "win": "victoire",
    "the two games went out of sync": "les deux jeux se sont désynchronisés",
    "too short to count": "trop court pour compter",
    "a game crashed": "un jeu a planté",
    "the reports disagreed": "les signalements ne concordaient pas",
    "left right away": "parti tout de suite",
    "a player left": "un joueur est parti",
    "a player lost the connection": "un joueur a perdu la connexion",
    "a player did not report": "un joueur n'a rien signalé",
    "the connection between the games failed": "la connexion entre les jeux a échoué",
    "both players left": "les deux joueurs sont partis",
    "no result in time": "pas de résultat à temps",
    "repeated crashes count as losses": "les plantages répétés sont des défaites",
    "repeated early quits": "abandons précoces répétés",
    "repeated missing reports": "signalements manquants répétés",
    "scores differed": "les scores différaient",
    "the fight ended without a winner": "le combat s'est terminé sans vainqueur",
    "Match declined.": "Match refusé.",
    "Nobody accepted in time.": "Personne n'a accepté à temps.",
    "Your opponent left.": "Ton adversaire est parti.",
    "No UDP connection to the lobby server (firewall?).": "Pas de connexion UDP au serveur du lobby (pare-feu ?).",
    "Could not connect the two PCs, not even through the relay.":
        "Impossible de connecter les deux PC, même via le relais.",
    "The lobby server's relay is full; try again in a moment.":
        "Le relais du serveur du lobby est plein ; réessaie dans un instant.",
    "Challenge cancelled.": "Défi annulé.",
    "Challenge declined.": "Défi refusé.",
    "Challenge expired.": "Défi expiré.",
    "direct": "directe",
    "via the lobby server's relay": "via le relais du serveur du lobby",
    "via the relay server {name}": "via le serveur relais {name}",
    "Lobby error: {error}": "Erreur du lobby : {error}",
    "guest": "invité",
    "Not connected. Ranked needs an account; guests play casual matches.":
        "Pas connecté. Le Ranked nécessite un compte ; les invités jouent des matchs amicaux.",
    "Passwords are only sent to servers on this PC / your network, or over an encrypted "
    "(TLS) connection.":
        "Les mots de passe ne sont envoyés qu'aux serveurs sur ce PC ou ton réseau, ou via une connexion chiffrée "
        "(TLS).",
    "Select a player and choose Profile, or double-click a player in the leaderboard.":
        "Sélectionne un joueur puis Profil, ou double-clique sur un joueur dans le classement.",
    "{name} (guest, casual matches only)": "{name} (invité, matchs amicaux seulement)",
    "{record} this session": "{record} cette session",
    "rating {rating}": "cote {rating}",
    "main {character}": "main {character}",
    "server ping {ms} ms": "ping serveur {ms} ms",
    "encrypted": "chiffré",
    "[Server: {notice}]": "[Serveur : {notice}]",
    "Server notice: {notice}": "Annonce du serveur : {notice}",
    "The game is not built.": "Le jeu n'est pas compilé.",
    "This game is the European version ({title_id}): it plays offline only. Online play needs the US version (NPUB30009) or the European Online edition.":
        "Ce jeu est la version européenne ({title_id}) : elle se joue hors ligne seulement. Le jeu en ligne demande la version US (NPUB30009) ou l'édition Online européenne.",
    'Your game is the European version 01.00: offline only':
        'Ton jeu est la version européenne 01.00 : hors ligne uniquement',
    "The European version ({title_id}) plays its offline modes but cannot go online. Online play needs the US version (NPUB30009) or the European Online edition, which play each other in 1.2.1.":
        "La version européenne ({title_id}) joue ses modes hors ligne mais ne peut pas jouer en ligne. Le jeu en ligne demande la version US (NPUB30009) ou l'édition Online européenne, qui jouent l'une contre l'autre depuis 1.2.1.",
    "Build stamp: the game is {title_id}.":
        "Tampon du build : le jeu est {title_id}.",
    "{id}  ({size} bytes) -- the European Online edition: it plays offline, and online against US and European Online players (1.2.1 crossplay).":
        "{id}  ({size} octets) -- l'édition Online européenne : elle se joue hors ligne, et en ligne contre les joueurs US et de l'édition Online européenne (jeu croisé depuis 1.2.1).",
    "Your package is the European Online edition (version {version})":
        "Ton paquet est l'édition Online européenne (version {version})",
    "Earlier versions of the launcher did not build it. This one does: choose the package and its license on the Build tab and press BUILD GAME. It plays offline, and online against US and European Online players.":
        "Les versions précédentes du launcher ne la compilaient pas. Celle-ci le fait : choisis le paquet et sa licence dans l'onglet Build et appuie sur BUILD GAME. Elle se joue hors ligne, et en ligne contre les joueurs US et de l'édition Online européenne.",
    "build.log: an earlier build refused the European Online edition (version {version}).":
        "build.log : une compilation précédente a refusé l'édition Online européenne (version {version}).",
    "Your game is the European Online edition":
        "Ton jeu est l'édition Online européenne",
    "The European Online edition ({title_id} version {version}) plays its offline modes, and online against players who have the US version or the European Online edition (1.2.1 crossplay).":
        "L'édition Online européenne ({title_id} version {version}) joue ses modes hors ligne, et en ligne contre les joueurs qui ont la version US ou l'édition Online européenne (jeu croisé depuis 1.2.1).",
    "Build stamp: the game is {title_id} version {version}.":
        "Tampon de compilation : le jeu est {title_id} version {version}.",
    "This Mac build has no online play. For a test match: tools/build_game.py --macos-online (docs/MACOS_ONLINE_TEST.md).":
        "Cette version Mac n'a pas de jeu en ligne. Pour un match de test : tools/build_game.py --macos-online (docs/MACOS_ONLINE_TEST.md).",
    "Cannot read the build's identity: {error}": "Impossible de lire l'identité de la build : {error}",
    "Enter a password (6 characters or more), or play as a guest.":
        "Entre un mot de passe (6 caractères ou plus), ou joue en invité.",
    "Connecting to {server}...": "Connexion à {server}...",
    "Pick a character, then Ranked match (accounts) or Quick match.":
        "Choisis un personnage, puis match Ranked (avec compte) ou Quick Match.",
    "Encrypted connection (TLS).": "Connexion chiffrée (TLS).",
    "(logged in with your saved login)": "(connecté avec ta connexion enregistrée)",
    "In the lobby.": "Dans le lobby.",
    "Your saved login has expired; log in with your password.":
        "Ta connexion enregistrée a expiré ; connecte-toi avec ton mot de passe.",
    "Create account": "Créer un compte",
    "Type the password again:": "Retape le mot de passe :",
    "The two passwords differ.": "Les deux mots de passe sont différents.",
    "Closing the running game for the online match...": "Fermeture du jeu en cours pour le match en ligne...",
    "Also forget the saved login on this PC?\n\n(No = you are logged in automatically "
    "next time.)":
        "Oublier aussi la connexion enregistrée sur ce PC ?\n\n(Non = tu seras connecté automatiquement la prochaine "
        "fois.)",
    "Log out": "Se déconnecter",
    "Not connected.": "Pas connecté.",
    "Change password": "Changer le mot de passe",
    "Current password:": "Mot de passe actuel :",
    "New password (6 characters or more):": "Nouveau mot de passe (6 caractères ou plus) :",
    "New password again:": "Nouveau mot de passe, encore :",
    "The two new passwords differ.": "Les deux nouveaux mots de passe sont différents.",
    "Password changed. Saved logins on other PCs have ended.":
        "Mot de passe changé. Les connexions enregistrées sur d'autres PC ont pris fin.",
    "Recovery codes": "Codes de récupération",
    "Your password (the old codes stop working):": "Ton mot de passe (les anciens codes ne marcheront plus) :",
    "Save recovery codes": "Enregistrer les codes de récupération",
    "T5DR Online recovery codes for {name} on {server}": "Codes de récupération T5DR Online pour {name} sur {server}",
    "Forgot password": "Mot de passe oublié",
    "Account name:": "Nom du compte :",
    "One of your recovery codes (XXXX-XXXX-XXXX):": "Un de tes codes de récupération (XXXX-XXXX-XXXX) :",
    "Password reset. {count} recovery code(s) left. Log in with the new password.":
        "Mot de passe réinitialisé. Il reste {count} code(s) de récupération. Connecte-toi avec le nouveau mot de "
        "passe.",
    "Server certificate": "Certificat du serveur",
    "For a server with its own (self-signed) certificate: its SHA-256 fingerprint, from "
    "whoever runs it.\nEmpty = no pinning (use tls://host:port for a server with a "
    "normal certificate).":
        "Pour un serveur avec son propre certificat (auto-signé) : son empreinte SHA-256, donnée par celui qui le "
        "gère.\nVide = pas d'épinglage (utilise tls://host:port pour un serveur avec un certificat normal).",
    "Searching for an opponent...": "Recherche d'un adversaire...",
    "Searching for an opponent (ranked: similar rank and a good connection, strict: "
    "within 150 rating points -- this can take a while)...":
        "Recherche d'un adversaire (Ranked : rang proche et bonne connexion, strict : à moins de 150 points de cote "
        "-- ça peut prendre du temps)...",
    "Searching for an opponent (ranked: similar rank and a good connection)...":
        "Recherche d'un adversaire (Ranked : rang proche et bonne connexion)...",
    "Select a room first.": "Choisis d'abord un salon.",
    "Select an opponent in the list first.": "Choisis d'abord un adversaire dans la liste.",
    "Challenge sent.": "Défi envoyé.",
    "Challenge sent": "Défi envoyé",
    "Blocked players": "Joueurs bloqués",
    "You are never matched with these players (ranked, quick matches, rooms, challenges, "
    "rematches). They are not told. Accounts stay blocked; a guest is blocked until you "
    "log out.":
        "Tu ne seras jamais mis face à ces joueurs (Ranked, Quick Match, salons, défis, rematchs). Ils ne sont pas "
        "prévenus. Les comptes restent bloqués ; un invité est bloqué jusqu'à ta déconnexion.",
    "Unblocked {name}.": "{name} débloqué.",
    "Unblock": "Débloquer",
    "Block player": "Bloquer le joueur",
    "Block {name}?\n\nYou will not be matched with them again. They are not told. You "
    "can unblock them under \"Blocked players...\".":
        "Bloquer {name} ?\n\nTu ne seras plus mis face à ce joueur. Il n'est pas prévenu. Tu peux le débloquer dans "
        "« Joueurs bloqués... ».",
    "Blocked {name}. You will not be matched again.": "{name} bloqué. Vous ne serez plus mis face à face.",
    "you": "toi",
    "{name} -- {rank}": "{name} -- {rank}",
    "Rating {rating} +/- {rd}": "Cote {rating} +/- {rd}",
    "(provisional)": "(provisoire)",
    "#{place} on the leaderboard": "n° {place} au classement",
    "Record {record}": "Bilan {record}",
    "Played {games}: {wins} won, {losses} lost, win rate {rate} %": "Joués {games} : {wins} gagnés, {losses} perdus, {rate} % de victoires",
    "Ranked {games}, {rate} % won": "Ranked {games}, {rate} % gagnés",
    "Casual {games}, {rate} % won": "Amical {games}, {rate} % gagnés",
    "Stats": "Statistiques",
    "Community stats": "Statistiques de la communauté",
    "Accounts": "Comptes",
    "Matches": "Matchs",
    "Ranked matches": "Matchs ranked",
    "Last 24 hours": "Dernières 24 heures",
    "{matches} matches, {players} players": "{matches} matchs, {players} joueurs",
    "as of {when}": "au {when}",
    "All": "Tous",
    "Fighter": "Combattant",
    "Wins": "Victoires",
    "Win rate": "% de victoires",
    "Picked": "Choisi",
    "No numbers yet.": "Pas encore de chiffres.",
    "This lobby server has no stats page yet (it comes with server 1.1.5).":
        "Ce serveur de lobby n'a pas encore de statistiques (elles arrivent avec le serveur 1.1.5).",
    "Win rate per match; a mirror match counts as one win and one loss. Grey: fewer than {count} matches, not much to go on yet. Click a column to sort.":
        "Victoires par match ; un match miroir compte pour une victoire et une défaite. En gris : moins de {count} matchs, encore peu fiable. Cliquez sur une colonne pour trier.",
    "ranked matches {count}": "matchs Ranked {count}",
    "highest rank {rank}": "meilleur rang {rank}",
    "Characters: {list}": "Personnages : {list}",
    "Matches without result caused in the last 24 h: {count}":
        "Matchs sans résultat causés ces dernières 24 h : {count}",
    "Recovery codes left: {count}": "Codes de récupération restants : {count}",
    "{you} vs {opponent}": "{you} vs {opponent}",
    "casual": "amical",
    "Opponent: {name} ({rank}, {rating})": "Adversaire : {name} ({rank}, {rating})",
    "RANKED": "RANKED",
    "rematch": "Rematch",
    "{name} ({rank}) challenges you": "{name} ({rank}) te défie",
    "Accept": "Accepter",
    "Decline": "Refuser",
    "Challenge {state}.": "Défi : {state}.",
    "connecting...": "connexion...",
    "Your opponent accepted.": "Ton adversaire a accepté.",
    "Match cancelled ({reason}).": "Match annulé ({reason}).",
    "Ranked match vs {name}": "Match Ranked contre {name}",
    "Casual match vs {name}": "Match amical contre {name}",
    "{p1} vs {p2}": "{p1} vs {p2}",
    "ping {ms} ms ({how}), input delay {frames} frames ({delay_ms} ms)":
        "ping {ms} ms ({how}), input delay de {frames} frames ({delay_ms} ms)",
    "Lost the lobby connection -- reconnecting (your match goes on)...":
        "Connexion au lobby perdue -- reconnexion (ton match continue)...",
    "Reconnected to the lobby.": "Reconnecté au lobby.",
    "Lost the lobby connection: {reason}": "Connexion au lobby perdue : {reason}",
    "Lost the connection to the lobby server.": "Connexion au serveur du lobby perdue.",
    "Removed from the lobby: {reason}": "Retiré du lobby : {reason}",
    "The game closed. How did the match against {opponent} end?":
        "Le jeu s'est fermé. Comment s'est terminé le match contre {opponent} ?",
    "I won": "J'ai gagné",
    "I lost": "J'ai perdu",
    "Draw": "Égalité",
    "I quit": "J'ai abandonné",
    "{opponent} wants a rematch": "{opponent} veut un Rematch",
    "Rematch": "Rematch",
    "No thanks": "Non merci",
    "Result sent; waiting for your opponent's report...":
        "Résultat envoyé ; en attente du signalement de ton adversaire...",
    "Rematch offered; waiting for your opponent...": "Rematch proposé ; en attente de ton adversaire...",
    "(other version)": "(autre version)",
    "other version": "autre version",
    "ranked": "Ranked",
    "Searching... ({ranked} in the ranked queue, {quick} quick)":
        "Recherche... ({ranked} en file Ranked, {quick} en Quick Match)",
    "ping about {ms} ms (estimated; measured directly once you both accept)":
        "ping d'environ {ms} ms (estimé ; mesuré en direct dès que vous acceptez tous les deux)",
    "ping not known yet": "ping pas encore connu",
    "Opponent found": "Adversaire trouvé",
    "accept within {seconds} s?": "accepter sous {seconds} s ?",
    "waiting for the opponent...": "en attente de l'adversaire...",
    "Lag check: {text}": "Test de lag : {text}",
    "You left after the lag check. No penalty, no rating change.":
        "Tu es parti après le test de lag. Pas de pénalité, pas de changement de cote.",
    "Your opponent left after the lag check. No penalty for anyone.":
        "Ton adversaire est parti après le test de lag. Pas de pénalité pour personne.",
    "Your opponent left. The set is over.": "Ton adversaire est parti. Le set est terminé.",
    "Rematch {name}": "Rematch contre {name}",
    "Next game": "Partie suivante",
    "Leave": "Quitter",
    "Block {name}": "Bloquer {name}",
    "Leave: too laggy": "Quitter : trop de lag",
    "You lost.": "Tu as perdu.",
    "You won.": "Tu as gagné.",
    "rating {rating} ({delta})": "cote {rating} ({delta})",
    "PROMOTED to {rank}!": "PROMU au rang {rank} !",
    "demoted to {rank}": "rétrogradé au rang {rank}",
    "placed at {rank}": "placé au rang {rank}",
    "placement {done}/{total}": "placement {done}/{total}",
    "your opponent": "ton adversaire",
    "Rematch?": "Rematch ?",
    "Controller off.": "Manette désactivée.",
    "No controller found.": "Aucune manette trouvée.",
    "Controller: {summary}": "Manette : {summary}",
    "Cannot start the lobby server: {error}": "Impossible de lancer le serveur du lobby : {error}",
    "Stop hosting": "Arrêter d'héberger",
    "Starting a lobby server on this PC and asking the router to forward its ports...":
        "Lancement d'un serveur de lobby sur ce PC et demande au routeur de rediriger ses ports...",
    "Starting a lobby server on this PC...": "Lancement d'un serveur de lobby sur ce PC...",
    "<your public IP>": "<ton IP publique>",
    "Hosting. Friends paste this as their Server (copied to the clipboard):\n  {share}":
        "Hébergement en cours. Tes amis collent ceci comme Serveur (copié dans le presse-papiers) :\n  {share}",
    "\n  same network: {lan}": "\n  même réseau : {lan}",
    "\n  Forward TCP+UDP 7781 and UDP 7782 on your router (or tick 'Open router ports').":
        "\n  Redirige TCP+UDP 7781 et UDP 7782 sur ton routeur (ou coche « Ouvrir les ports du routeur »).",
    "Hosting a lobby on this PC. Log in to join it yourself.":
        "Un lobby est hébergé sur ce PC. Connecte-toi pour le rejoindre toi aussi.",
    "Hosting failed: {message}": "Échec de l'hébergement : {message}",
    "Host for friends": "Héberger pour des amis",
    "The lobby server stopped (exit code {code}); see its log in {folder}.":
        "Le serveur du lobby s'est arrêté (code de sortie {code}) ; son journal est dans {folder}.",
    "Stopped hosting.": "Hébergement arrêté.",
    # in-game character select (branch ingame-select)
    "Pick your fighter in the game ({secs} s; Select = random; no pick = the character set here).":
        "Choisis ton combattant dans le jeu ({secs} s ; Select = aléatoire ; sans choix = le personnage choisi ici).",
    "Waiting for your opponent to pick...": "En attente du choix de ton adversaire...",
    "Ranked match (accounts) or Quick match; then pick your fighter in the game (Select = random). The character here is used when you do not pick in time.":
        "Match Ranked (avec compte) ou Quick Match ; puis choisis ton combattant dans le jeu (Select = aléatoire). "
        "Le personnage d'ici sert si tu ne choisis pas à temps.",
    "pick your fighter in the game ({secs} s)": "choisis ton combattant dans le jeu ({secs} s)",
    "(locked for this ranked set)": "(verrouillé pour ce set Ranked)",
    "Pick your fighter in the game": "Choisis ton combattant dans le jeu",
    "Your opponent is picking": "Ton adversaire choisit",
    # ---- lobby/t5lobby/tk_views.py
    "Rank": "Rang",
    "Rating": "Cote",
    "Record": "Bilan",
    "Main": "Main",
    "Ping": "Ping",
    "Room": "Salon",
    "Status": "Statut",
    "Owner": "Créateur",
    "Place": "Place",
    "State": "État",
    "When": "Quand",
    "Characters": "Personnages",
    "Opponent": "Adversaire",
    "Result": "Résultat",
    "Score": "Rounds",
    "Check the server address and your internet connection, then try again.":
        "Vérifie l'adresse du serveur et ta connexion internet, puis réessaie.",
    "Check your internet connection, then try again.": "Vérifie ta connexion internet, puis réessaie.",
    "The server is slow or gone; try again in a minute.": "Le serveur est lent ou absent ; réessaie dans une minute.",
    "Log in again.": "Reconnecte-toi.",
    "Ask whoever runs the server for its current fingerprint (\"Server certificate...\").":
        "Demande à celui qui gère le serveur son empreinte actuelle (« Certificat du serveur... »).",
    "Check the spelling, or use \"Forgot password...\".":
        "Vérifie l'orthographe, ou utilise « Mot de passe oublié... ».",
    "Check the name and the code; each code works once.":
        "Vérifie le nom et le code ; chaque code ne sert qu'une fois.",
    "Pick another name, or wait a minute if that was you.":
        "Choisis un autre nom, ou attends une minute si c'était toi.",
    "Log in with that account's password, or pick another name.":
        "Connecte-toi avec le mot de passe de ce compte, ou choisis un autre nom.",
    "Pick another name.": "Choisis un autre nom.",
    "Update the game to the release this server asks for.":
        "Mets à jour le jeu vers la version demandée par ce serveur.",
    "You both need the same release of the game.": "Vous avez besoin tous les deux de la même version du jeu.",
    "Update the launcher to the newest release.": "Mets à jour le launcher vers la dernière version.",
    "Create an account (free) to play ranked.": "Crée un compte (gratuit) pour jouer en Ranked.",
    "Pick another room or create your own.": "Choisis un autre salon ou crée le tien.",
    "Log in with your password.": "Connecte-toi avec ton mot de passe.",
    "Build the game on the Build tab first.": "Compile d'abord le jeu dans l'onglet Compiler.",
    "Allow T5DR Online through the Windows firewall, then search again.":
        "Autorise T5DR Online dans le pare-feu Windows, puis relance la recherche.",
    "Try again; if it keeps failing, check your firewall or router.":
        "Réessaie ; si ça échoue encore, vérifie ton pare-feu ou ton routeur.",
    "Log in again; your settings are kept.": "Reconnecte-toi ; tes réglages sont conservés.",
    "Type the same password twice.": "Tape deux fois le même mot de passe.",
    "Find a new opponent.": "Trouve un nouvel adversaire.",
    "Check the Play offline tab: does the game start there?":
        "Regarde l'onglet Jouer hors ligne : le jeu s'y lance-t-il ?",
    "Against other players over the internet. Log in or play as a guest; the game starts "
    "by itself, straight into the fight, and the result comes back here.":
        "Contre d'autres joueurs sur internet. Connecte-toi ou joue en invité ; le jeu se lance tout seul, "
        "directement dans le combat, et le résultat revient ici.",
    "Server": "Serveur",
    "Server certificate...": "Certificat du serveur...",
    "Name": "Nom",
    "Log in": "Se connecter",
    "Password": "Mot de passe",
    "Password again": "Confirmer le mot de passe",
    "Name: 2 to 16 letters, digits, spaces or _-.[]()!?": "Nom : 2 à 16 lettres, chiffres, espaces ou _-.[]()!?",
    "Password: 6 to 128 characters": "Mot de passe : 6 à 128 caractères",
    "Both passwords the same": "Les deux mots de passe identiques",
    "You get recovery codes once: the only way back in if you forget the password":
        "Tu reçois des codes de récupération une seule fois : le seul moyen de revenir si tu oublies le mot de passe",
    "Remember me": "Se souvenir de moi",
    "Forgot password...": "Mot de passe oublié...",
    "Casual matches with the name above, no account and no password. Ranked matches, the "
    "leaderboard and your match history need an account.":
        "Matchs amicaux avec le nom ci-dessus, sans compte ni mot de passe. Les matchs Ranked, le classement et ton "
        "historique demandent un compte.",
    "Play as guest": "Jouer en invité",
    "Runs a lobby on this PC. Your friends type the address it shows into their Server "
    "box.":
        "Lance un lobby sur ce PC. Tes amis tapent l'adresse affichée dans leur champ Serveur.",
    "Open router ports (UPnP)": "Ouvrir les ports du routeur (UPnP)",
    "How it works": "Comment ça marche",
    "Quick match (casual) or Ranked match (account).": "Quick Match (amical) ou match Ranked (avec compte).",
    "An opponent is found: accept within 15 seconds.": "Un adversaire est trouvé : accepte sous 15 secondes.",
    "The game opens straight into the fight.": "Le jeu s'ouvre directement sur le combat.",
    "The result comes back here: rematch or next game.": "Le résultat revient ici : Rematch ou partie suivante.",
    "With a controller: A accepts, B declines.": "À la manette : A accepte, B refuse.",
    "Online nobody can pause the fight: Start does not open the pause menu.":
        "En ligne, personne ne peut mettre le combat en pause : Start n'ouvre pas le menu de pause.",
    "Intros are skipped by themselves; the replay after a round once both players have pressed Start.":
        "Les intros sont passées d'elles-mêmes ; le replay après une manche dès que les deux joueurs ont appuyé sur Start.",
    "Lobby": "Lobby",
    "Leaderboard": "Classement",
    "Profile": "Profil",
    "My profile": "Mon profil",
    "Find an opponent online": "Trouve un adversaire en ligne",
    "Character": "Personnage",
    "Choose your fighter": "Choisis ton combattant",
    "{star} your main: {character}": "{star} ton main : {character}",
    "Arrow keys move, Enter picks, Esc closes. With a controller: Cross / A picks, Circle / B closes.":
        "Les flèches déplacent, Entrée choisit, Échap ferme. À la manette : Croix / A choisit, Rond / B ferme.",
    "Locked for this ranked set": "Verrouillé pour ce set Ranked",
    "Ranked match": "Match Ranked",
    "Quick match": "Quick Match",
    "Casual: the lowest ping first": "Amical : le ping le plus bas d'abord",
    "Strict (ranked: +-150 rating)": "Strict (Ranked : +-150 de cote)",
    "Searching": "Recherche",
    "Looking for an opponent": "Recherche d'un adversaire",
    "Searching for": "Recherche depuis",
    "Stop searching": "Arrêter la recherche",
    "In match": "En match",
    "CASUAL": "AMICAL",
    "Input delay": "Input delay",
    "Connection": "Connexion",
    "Players online": "Joueurs en ligne",
    "Challenge": "Défier",
    "Rooms": "Salons",
    "Create room": "Créer un salon",
    "Join room": "Rejoindre le salon",
    "Leave room": "Quitter le salon",
    "Chat": "Chat",
    "Send": "Envoyer",
    "Still sending the last message...": "Envoi du dernier message en cours...",
    "Not confirmed: the line may already be in the chat. Send it again only if it is missing.": "Non confirmé : la ligne est peut-être déjà dans le chat. Renvoyez-la seulement si elle manque.",
    "Refresh": "Actualiser",
    "Order: rating minus twice its uncertainty (a few matches are needed to climb). '?' "
    "= provisional.":
        "Ordre : cote moins deux fois son incertitude (quelques matchs sont nécessaires pour monter). « ? » = "
        "provisoire.",
    "Your account": "Ton compte",
    "Blocked players...": "Joueurs bloqués...",
    "Change password...": "Changer le mot de passe...",
    "New recovery codes...": "Nouveaux codes de récupération...",
    "Dismiss": "Masquer",
    "Use a controller here": "Utiliser une manette ici",
    "none open": "aucun ouvert",
    "Nobody else is online right now. Ranked match and Quick match keep looking until someone comes.":
        "Personne d'autre n'est en ligne pour l'instant. Match Ranked et Quick Match "
        "continuent de chercher jusqu'à ce que quelqu'un arrive.",
    "No rooms open. Create one: friends can join it and play in turn.":
        "Aucun salon ouvert. Crées-en un : tes amis peuvent le rejoindre et jouer à tour de rôle.",
    "Nobody has a ranked result yet. Win a ranked set to be the first.":
        "Personne n'a encore de résultat classé. Gagne un set classé pour être le premier.",
    "In your room “{name}”. Waiting for a second player...":
        "Dans ton salon « {name} ». En attente d'un deuxième joueur...",
    "In the room “{name}”. The match starts when you are both ready.":
        "Dans le salon « {name} ». Le match commence quand vous êtes prêts tous les deux.",
    "Hosting. Friends type this as their Server:\n{share}":
        "Hébergement en cours. Tes amis tapent ceci comme Serveur :\n{share}",
    "Same network: {lan}": "Même réseau : {lan}",
    "Guest · casual matches": "Invité · matchs amicaux",
    "Rating {rating}  ·  {record}": "Cote {rating}  ·  {record}",
    "Main: {character}": "Main : {character}",
    "Server ping {ms} ms": "Ping serveur {ms} ms",
    "Create an account to play ranked": "Crée un compte pour jouer en Ranked",
    "Rated: close to your rank, good connection": "Classé : proche de ton rang, bonne connexion",
    "Similar rank and a good connection, strict: within 150 rating points (this can take "
    "a while).":
        "Rang proche et bonne connexion, strict : à moins de 150 points de cote (ça peut prendre du temps).",
    "Similar rank and a good connection.": "Rang proche et bonne connexion.",
    "You play {fighter}, costume {n}: chosen here, not in the game.":
        "Tu joues {fighter}, costume {n} : choisi ici, pas dans le jeu.",
    "You play a random fighter: chosen here, not in the game.":
        "Tu joues un combattant au hasard : choisi ici, pas dans le jeu.",
    "The opponent with the lowest ping first.": "D'abord l'adversaire avec le ping le plus bas.",
    "{ranked} in the ranked queue  ·  {quick} in quick match": "{ranked} en file Ranked  ·  {quick} en Quick Match",
    "Character select": "Sélection du personnage",
    "Stage select": "Sélection du stage",
    "Match over": "Match terminé",
    "Waiting for the next match": "En attente du prochain match",
    "Your game is running": "Ton jeu tourne",
    "Starting the game...": "Lancement du jeu...",
    "Waiting for the game...": "En attente du jeu...",
    "vs your opponent": "contre ton adversaire",
    "vs {name}": "contre {name}",
    "{count} frame  ({ms} ms)": "{count} frame  ({ms} ms)",
    "{count} frames  ({ms} ms)": "{count} frames  ({ms} ms)",
    "Direct": "Directe",
    "Local network": "Réseau local",
    "Relay (lobby server)": "Relais (serveur du lobby)",
    "Relay ({name})": "Relais ({name})",
    "Guest": "Invité",
    "{rank}  ·  rating {rating}": "{rank}  ·  cote {rating}",
    "SET · GAME {game}": "SET · PARTIE {game}",
    "Opponent hidden": "Adversaire masqué",
    "Name and side are shown once you both accept.":
        "Le nom et le côté s'affichent dès que vous acceptez tous les deux.",
    "(estimated before you connect)": "(estimé avant la connexion)",
    "(measured in your last match together)": "(mesuré lors de votre dernier match ensemble)",
    "ping {ms} ms (measured in your last match together)":
        "ping de {ms} ms (mesuré lors de votre dernier match ensemble)",
    "probably a direct connection": "probablement une connexion directe",
    "probably over the local network": "probablement via le réseau local",
    "probably through a relay server": "probablement via un serveur relais",
    "Accepted. Waiting for your opponent...": "Accepté. En attente de ton adversaire...",
    "Match ready": "Match prêt",
    "Connecting the two games...": "Connexion des deux jeux...",
    "wants to play you. Accept to start the match.": "veut t'affronter. Accepte pour lancer le match.",
    "YOU WIN": "VICTOIRE",
    "YOU LOSE": "DÉFAITE",
    "DRAW": "ÉGALITÉ",
    "MATCH OVER": "MATCH TERMINÉ",
    "NO CONTEST": "SANS RÉSULTAT",
    "Casual match": "Match amical",
    "ROUNDS  (P1 – P2)": "ROUNDS  (P1 – P2)",
    "ROUNDS  (YOU – THEM)": "ROUNDS  (TOI – ADV.)",
    "GAMES  (YOU – THEM)": "PARTIES  (TOI – ADV.)",
    "SET WON": "SET GAGNÉ",
    "The game waits here for your next match: Rematch, Next game or Leave.":
        "Le jeu attend ici ton prochain match : Rematch, Partie suivante ou Quitter.",
    "SET LOST": "SET PERDU",
    "Ranked set": "Set Ranked",
    "Ranked set vs {name}": "Set Ranked contre {name}",
    "RANKED SET · BEST OF {best}": "SET RANKED · AU MEILLEUR DES {best}",
    "Game {number} of {best} starts in": "La partie {number} sur {best} commence dans",
    "Game {number} of {best} again (no winner), starts in":
        "Partie {number} sur {best} à rejouer (pas de vainqueur), commence dans",
    "Rating {rating}": "Cote {rating}",
    "PROMOTED": "PROMU",
    "DEMOTED": "RÉTROGRADÉ",
    "PLACED": "PLACÉ",
    "Placement match {done} of {total}": "Match de placement {done} sur {total}",
    "Lag check": "Test de lag",
    "Rematch offered. Waiting for {opp}...": "Rematch proposé. En attente de {opp}...",
    "Back to the lobby": "Retour au lobby",
    "New recovery codes": "Nouveaux codes de récupération",
    "Your account is ready": "Ton compte est prêt",
    "These codes are the only way back into your account if you forget the password "
    "(there is no e-mail). Each code works once. Write them down or save them somewhere "
    "safe -- they are not shown again.":
        "Ces codes sont le seul moyen de revenir dans ton compte si tu oublies le mot de passe (il n'y a pas "
        "d'e-mail). Chaque code ne sert qu'une fois. Note-les ou enregistre-les dans un endroit sûr -- ils ne seront "
        "plus affichés.",
    "Save to a file...": "Enregistrer dans un fichier...",
    "I have saved them": "Je les ai enregistrés",
    # ---- friends (tk_tab.py, tk_views.py)
    "Request": "Demande",
    "Friends": "Amis",
    "Invite to a match": "Inviter à un match",
    "Invite to my room": "Inviter dans mon salon",
    "Invite in {seconds} s": "Inviter dans {seconds} s",
    "Remove": "Supprimer",
    "Invite a friend who is online: one click on their side starts a casual match, or brings them into your room.":
        "Invite un ami en ligne : un clic de son côté lance un match amical, ou le fait entrer dans ton salon.",
    "Add a friend": "Ajouter un ami",
    "Send request": "Envoyer la demande",
    "Their account name. They become your friend when they accept.":
        "Son nom de compte. Vous devenez amis dès qu'il accepte.",
    "Requests": "Demandes",
    "Take back": "Retirer",
    "Invite from a friend": "Invitation d'un ami",
    "invites you to the room “{room}”. Accept to join it; the match starts at once.":
        "t'invite dans le salon « {room} ». Accepte pour le rejoindre ; le match commence tout de suite.",
    "invites you to a casual match. Accept to start it.": "t'invite à un match amical. Accepte pour le lancer.",
    "Check the spelling: friends are added by their account name.":
        "Vérifie l'orthographe : les amis s'ajoutent par leur nom de compte.",
    "in a match": "en match",
    "offline": "hors ligne",
    "older launcher: no invites": "vieux launcher : pas d'invitations",
    "Friends ({count})": "Amis ({count})",
    "offline, last seen {when}": "hors ligne depuis {when}",
    "Friends need an account. Log in with one to add friends and invite them.":
        "Les amis nécessitent un compte. Connecte-toi avec un compte pour ajouter des amis et les inviter.",
    "This lobby server has no friends list (it needs version 1.1.2 or newer).":
        "Ce serveur de lobby n'a pas de liste d'amis (il faut la version 1.1.2 ou plus récente).",
    "wants to be your friend": "veut être ton ami",
    "asked: waiting for an answer": "en attente de réponse",
    "{online} online · {count} of {max}": "{online} en ligne · {count} sur {max}",
    "Your friends see when you are online. Invite one who is online to play.":
        "Tes amis voient quand tu es en ligne. Invite-en un qui est en ligne pour jouer.",
    "No friends yet. Add one by account name: they become your friend when they accept.":
        "Pas encore d'amis. Ajoute-en un par son nom de compte : vous devenez amis dès qu'il accepte.",
    "Cancel the invite": "Annuler l'invitation",
    "You and {name} are friends now.": "Toi et {name}, vous êtes amis maintenant.",
    "Friend request sent to {name}. They become your friend when they accept.":
        "Demande d'ami envoyée à {name}. Vous devenez amis dès qu'il accepte.",
    "Request from {name} declined.": "Demande de {name} refusée.",
    "Request to {name} taken back.": "Demande à {name} retirée.",
    "Remove friend": "Supprimer l'ami",
    "Remove {name} from your friends?\n\nYou can ask again later; they have to accept again.":
        "Retirer {name} de tes amis ?\n\nTu pourras redemander plus tard ; il devra accepter à nouveau.",
    "{name} is no longer your friend.": "{name} n'est plus ton ami.",
    "Select a friend in the list first.": "Choisis d'abord un ami dans la liste.",
    "Invite sent to {name}; waiting for an answer ({seconds} s)...":
        "Invitation envoyée à {name} ; en attente de réponse ({seconds} s)...",
    "{name} ({rank}) invites you to the room “{room}”": "{name} ({rank}) t'invite dans le salon « {room} »",
    "{name} ({rank}) invites you to a casual match": "{name} ({rank}) t'invite à un match amical",
    "The invite from {name} ran out.": "L'invitation de {name} a expiré.",
    "The invite from {name} ended.": "L'invitation de {name} est terminée.",
    "{name} declined your invite.": "{name} a refusé ton invitation.",
    "{name} did not answer your invite.": "{name} n'a pas répondu à ton invitation.",
    "The invite to {name} ended.": "L'invitation à {name} est terminée.",
    "{name} wants to be your friend: see the Friends tab.": "{name} veut être ton ami : regarde l'onglet Amis.",
    "{name} accepted your friend request.": "{name} a accepté ta demande d'ami.",
    "{name} declined your friend request.": "{name} a refusé ta demande d'ami.",

    # ---- launcher/replays_ui.py, launcher/t5dr_launcher.pyw (Replays tab), problem_report.py
    "Replays":
        "Replays",
    "Every online match is saved here. Watch plays it back in the game exactly as it was played: the same inputs frame by frame, checked against the live match while it plays.":
        "Chaque match en ligne est enregistré ici. Regarder le rejoue dans le jeu exactement comme il a été joué : les mêmes entrées image par image, comparées au match en direct pendant la lecture.",
    "Date":
        "Date",
    "Fighters":
        "Combattants",
    "Netcode":
        "Netcode",
    "WATCH":
        "REGARDER",
    "Stop replay":
        "Arrêter le replay",
    "Delete":
        "Supprimer",
    "Open replays folder":
        "Ouvrir le dossier des replays",
    "Save online matches as replays":
        "Enregistrer les matchs en ligne comme replays",
    "Watch replay": "Voir le replay",
    "{count} of these matches have a replay on this PC ({mark}). Select one to watch it.":
        "{count} de ces matchs ont un replay sur ce PC ({mark}). Choisissez-en un pour le voir.",
    "None of these matches has a replay on this PC (replays are saved on the PC that played, while \"Save online matches as replays\" is on).":
        "Aucun de ces matchs n'a de replay sur ce PC (les replays sont enregistrés sur le PC qui a joué, tant que « Enregistrer les matchs en ligne comme replays » est activé).",
    "No replay of this match on this PC.": "Pas de replay de ce match sur ce PC.",
    "{fighters}, saved on this PC.": "{fighters}, enregistré sur ce PC.",
    "This replay is no longer on this PC.": "Ce replay n'est plus sur ce PC.",
    "Keep the players' names in replays":
        "Garder les noms des joueurs dans les replays",
    "Rollback":
        "Rollback",
    "Lockstep":
        "Lockstep",
    "(name not saved)":
        "(nom non enregistré)",
    "{matches} match(es) in {files} file(s) in {folder}":
        "{matches} match(s) dans {files} fichier(s) dans {folder}",
    "No replays yet. Play an online match: it is saved here.":
        "Pas encore de replays. Joue un match en ligne : il est enregistré ici.",
    "not finished":
        "pas terminé",
    "won {mine}-{theirs}":
        "gagné {mine}-{theirs}",
    "lost {mine}-{theirs}":
        "perdu {mine}-{theirs}",
    "Close the running game first (Stop game on the Play tab).":
        "Ferme d'abord le jeu ouvert (Arrêter le jeu dans l'onglet Jouer hors ligne).",
    "Build the game first (Build tab).":
        "Compile d'abord le jeu (onglet Compiler).",
    "This replay cannot be played: {why}":
        "Ce replay ne peut pas être lu : {why}",
    "Recorded with another version of the game: it may not play back the same.":
        "Enregistré avec une autre version du jeu : il peut ne pas se rejouer à l'identique.",
    "Playing {fighters} ({when})...":
        "Lecture de {fighters} ({when})...",
    "The replay ended before the end of the match.":
        "Le replay s'est arrêté avant la fin du match.",
    "Replay over: identical to the live match ({checks} checks, same result).":
        "Replay terminé : identique au match en direct ({checks} vérifications, même résultat).",
    "Replay over, but it went a different way from frame {frame} on (the game or its version differs from the one that played it).":
        "Replay terminé, mais à partir de l'image {frame} il s'est passé autre chose (le jeu ou sa version n'est pas celui qui l'a joué).",
    "Replay over.":
        "Replay terminé.",
    "Delete this replay file? It holds {n} match(es) against the same opponent.":
        "Supprimer ce fichier de replay ? Il contient {n} match(s) contre le même adversaire.",
    # ---- lobby/t5lobby/tk_spectate.py, server/spectating.py, launcher Settings (spectating live matches)
    "Spectators":
        "Spectateurs",
    "Friends and room visitors may watch my online matches":
        "Mes amis et les visiteurs de mon salon peuvent regarder mes matchs en ligne",
    "Automatically watch":
        "Regarder automatiquement",
    "Automatically watch the match at my room's table while I wait for my turn":
        "Regarder automatiquement le match de ma table du salon pendant que j'attends mon tour",
    "Not while the game is being built.":
        "Pas pendant la compilation du jeu.",
    "Not while your own game is open: it stays ready so your next match starts quickly.":
        "Pas tant que ton propre jeu est ouvert : il reste prêt pour que ton prochain match démarre vite.",
    "Your room's matches are shown automatically while you wait.":
        "Les matchs de ton salon s'affichent automatiquement pendant que tu attends.",
    "Your room's matches are no longer shown automatically.":
        "Les matchs de ton salon ne s'affichent plus automatiquement.",
    "Automatically watch matches while idle":
        "Regarder automatiquement des matchs pendant l'attente",
    "Also my ranked matches":
        "Aussi mes matchs Ranked",
    "They see the match a few seconds late, in their own game. Only when both players allow it; a "
    "ranked match only when both allow ranked too.":
        "Ils voient le match quelques secondes plus tard, dans leur propre jeu. Seulement si les deux "
        "joueurs l'autorisent ; un match Ranked seulement si les deux autorisent aussi le Ranked.",
    "Watch":
        "Regarder",
    "Spectating":
        "Spectateur",
    "Stop watching":
        "Arrêter de regarder",
    "Watching":
        "En direct",
    "Waiting for the match data...":
        "En attente des données du match...",
    "About {seconds} s behind the live match.":
        "Environ {seconds} s de retard sur le match en direct.",
    "It plays from the start of the players' session, a few seconds behind.":
        "La lecture part du début de la session des joueurs, avec quelques secondes de retard.",
    "Watching {p1} vs {p2}.":
        "Tu regardes {p1} vs {p2}.",
    "Spectators watching your match: {count}":
        "Spectateurs de ton match : {count}",
    "The live match is over.":
        "Le match en direct est terminé.",
    "The players turned spectators off.":
        "Les joueurs ont désactivé les spectateurs.",
    "The match data stopped coming.":
        "Les données du match n'arrivent plus.",
    "This session is too long to watch from its start.":
        "Cette session est trop longue pour être regardée depuis le début.",
    "Your own match is starting.":
        "Ton propre match commence.",
    "The match data was damaged.":
        "Les données du match étaient endommagées.",
    "You stopped watching.":
        "Tu as arrêté de regarder.",
    "A friend of the players took your place: the match has as many spectators as it can take.":
        "Un ami des joueurs a pris ta place : le match a autant de spectateurs qu'il peut en accueillir.",
    "this launcher cannot watch matches; update it":
        "ce launcher ne peut pas regarder de matchs ; mets-le à jour",
    "that match is not being played right now":
        "ce match n'est pas en cours",
    "you are playing in that match":
        "tu joues dans ce match",
    "you are in a match yourself":
        "tu es toi-même dans un match",
    "only friends of a player can watch this match":
        "seuls les amis d'un joueur peuvent regarder ce match",
    "the players do not allow spectators":
        "les joueurs n'autorisent pas les spectateurs",
    "neither player can send the match right now":
        "aucun joueur ne peut envoyer le match pour l'instant",
    "this match cannot be watched any more":
        "ce match ne peut plus être regardé",
    "this match has {count} spectators already":
        "ce match a déjà {count} spectateurs",
    "the server cannot show more matches right now":
        "le serveur ne peut pas montrer plus de matchs pour l'instant",
    "too many matches are watched from your network; stop watching one first":
        "trop de matchs sont regardés depuis ton réseau ; arrête d'abord d'en regarder un",
    "the places for guests at this match are taken; log in with an account to watch":
        "les places pour les invités de ce match sont prises ; connecte-toi avec un compte pour regarder",
    "the server cannot show guests more matches right now; log in with an account to watch":
        "le serveur ne peut pas montrer plus de matchs aux invités pour l'instant ; connecte-toi avec un compte pour regarder",
    # firewall hint on the Online tab (t5lobby.fwcheck, tk_tab.fw_hint_text)
    "Firewall":
        "Pare-feu",
    "How to fix":
        "Comment corriger",
    "Windows Firewall blocks {program} on this network. Matches still connect, but some only "
    "through a relay, with more lag.":
        "Le pare-feu Windows bloque {program} sur ce réseau. Les matchs se connectent quand même, "
        "mais certains seulement via un relais, avec plus de lag.",
    "A firewall seems to block T5DR Online's network traffic on this PC.":
        "Un pare-feu semble bloquer le trafic réseau de T5DR Online sur ce PC.",
    # patch 0063 (igpu-4k-stall): Internal resolution Auto, integrated-graphics and GPU-bound hints
    "Auto (matches the screen)":
        "Auto (selon l'écran)",
    "The game picks the step that matches your screen when it starts, at most 1080p on integrated graphics (they share the processor's memory and power).":
        "Le jeu choisit au démarrage le niveau qui correspond à ton écran, au plus 1080p avec une puce graphique intégrée (elle partage la mémoire et l'énergie du processeur).",
    "On this PC: {step}.":
        "Sur ce PC : {step}.",
    "{step} on integrated graphics: a busy built-in GPU slows the processor too (they share its power and memory). For 60 fps choose Auto in Settings -> Internal resolution: {better} here.":
        "{step} avec une puce graphique intégrée : une puce graphique occupée ralentit aussi le processeur (ils partagent son énergie et sa mémoire). Pour 60 fps, choisis Auto dans Paramètres -> Résolution interne : ici {better}.",
    "Auto is the default on integrated graphics.":
        "Avec une puce graphique intégrée, Auto est le réglage par défaut.",
    "Your processor ran at {ghz} GHz ({percent} % of its normal speed): set Windows power mode to Best performance.":
        "Ton processeur a tourné à {ghz} GHz ({percent} % de sa vitesse normale) : règle le mode d'alimentation de Windows sur Meilleures performances.",
    "Extra settings below set {setting}: that wins over this choice.":
        "Les réglages supplémentaires ci-dessous mettent {setting} : cela l'emporte sur ce choix.",
    "Fights were slower than 60 fps because of the graphics (GPU-bound): choose a lower Internal resolution in Settings.":
        "Les combats étaient sous 60 fps à cause du graphisme (limité par le GPU) : choisis une résolution interne plus basse dans Réglages.",
    "Fights were slower than 60 fps: the integrated graphics were busy and slowed the processor too. A lower Internal resolution in Settings helps.":
        "Les combats étaient sous 60 fps : la puce graphique intégrée était occupée et a aussi ralenti le processeur. Une résolution interne plus basse dans Réglages aide.",
    "Fights were slower than 60 fps because of the graphics card: it is too slow for this game. Internal resolution Lowest helps a little at most.":
        "Les combats étaient sous 60 fps à cause de la carte graphique : elle est trop lente pour ce jeu. La résolution interne la plus basse aide un peu tout au plus.",
    "Fights were slower than 60 fps because of the processor: close other programs while you play. A lower Internal resolution does not help.":
        "Les combats étaient sous 60 fps à cause du processeur : ferme les autres programmes pendant que tu joues. Une résolution interne plus basse n'aide pas.",
    # patch 0123: frames held by the driver or the display (core.speed_hint)
    "Fights were slower than 60 fps: the graphics card waited for its driver or the screen and was mostly idle. Try VSync Off in Settings. A lower Internal resolution does not help.":
        "Les combats étaient plus lents que 60 fps : la carte graphique attendait son pilote ou l'écran et restait presque inactive. Essaie VSync Désactivée dans les Paramètres. Une résolution interne plus basse n'aide pas.",
    # ---- private and community rooms (lobby/t5lobby/tk_rooms.py; the server's messages: i18n_known.py)
    "private rooms need a newer launcher; update it":
        "les salons privés demandent un launcher plus récent ; mets-le à jour",
    "only the room's host can do that": "seul l'hôte du salon peut faire ça",
    "too many wrong room passwords; try again in {seconds} s":
        "trop de mots de passe de salon faux ; réessaie dans {seconds} s",
    "wrong room password": "mot de passe du salon faux",
    "the room's password changed; try again": "le mot de passe du salon a changé ; réessaie",
    "no room has that invite code": "aucun salon n'a ce code d'invitation",
    "rooms hold 2 to {count} players": "un salon accueille de 2 à {count} joueurs",
    "room passwords are 4-64 characters, no space at either end":
        "les mots de passe de salon font 4 à 64 caractères, sans espace au début ni à la fin",
    "private and community rooms are casual (unranked)":
        "les salons privés et communautaires sont amicaux (pas de Ranked)",
    "you are in that room": "tu es déjà dans ce salon",
    "the room's host removed you from this room": "l'hôte t'a retiré de ce salon",
    "the room's host turned away password guesses from your network; ask the host for an invite":
        "l'hôte du salon a refoulé les essais de mot de passe venant de ton réseau ; demande-lui une invitation",
    "only a room with a password counts wrong guesses": "seul un salon avec mot de passe compte les essais faux",
    "that player is not in your room": "ce joueur n'est pas dans ton salon",
    "you cannot remove yourself; leave the room instead": "tu ne peux pas te retirer toi-même ; quitte plutôt le salon",
    "you can remove that player after their match": "tu pourras retirer ce joueur après son match",
    "only rooms for 3 or more players take turns": "seuls les salons de 3 joueurs ou plus jouent à tour de rôle",
    "you sit out in the room; press Back in line to play again":
        "tu passes ton tour dans le salon ; appuie sur Revenir dans la file pour rejouer",
    "the room picks the next match by itself": "le salon choisit lui-même le match suivant",
    "the room's host removed that player from this room": "l'hôte a retiré ce joueur de ce salon",
    "only the room's players can watch its match": "seuls les joueurs du salon peuvent regarder son match",
    "Anybody": "Tout le monde",
    "Back in line": "Revenir dans la file",
    "Back in line: you play when it is your turn.": "De retour dans la file : tu joues quand c'est ton tour.",
    "Copy invite code": "Copier le code d'invitation",
    "Create a room": "Créer un salon",
    "Everyone in turn": "Chacun son tour",
    "Hide the room from the room list": "Masquer le salon de la liste des salons",
    "In the room “{name}”: {count}/{size} players, taking turns.":
        "Dans le salon « {name} » : {count}/{size} joueurs, chacun son tour.",
    "Invite code": "Code d'invitation",
    "Line: {names}": "File : {names}",
    "New invite code": "Nouveau code d'invitation",
    "Next: {p1} vs {p2} in {seconds} s": "Ensuite : {p1} contre {p2} dans {seconds} s",
    "No room selected. Join a room with its invite code (XXXX-XXXX-XXXX):":
        "Aucun salon choisi. Rejoins un salon avec son code d'invitation (XXXX-XXXX-XXXX) :",
    "Password (4-64 characters):": "Mot de passe (4 à 64 caractères) :",
    "Players in the room:": "Joueurs dans le salon :",
    "Players:": "Joueurs :",
    "Playing: {p1} vs {p2}": "En jeu : {p1} contre {p2}",
    "Private (invite code)": "Privé (code d'invitation)",
    "Private (password)": "Privé (mot de passe)",
    "Remove player": "Retirer le joueur",
    "Remove {name} from the room? They cannot come back into it.":
        "Retirer {name} du salon ? Il ne pourra pas revenir.",
    "Removed {name} from the room.": "{name} a été retiré du salon.",
    "Wrong passwords in the last 10 minutes: {count} (networks: {networks})":
        "Mots de passe faux ces 10 dernières minutes : {count} (réseaux : {networks})",
    "Turn away the guessers": "Refouler ceux qui devinent",
    "Networks turned away: {count}. They cannot try passwords on this room any more.":
        "Réseaux refoulés : {count}. Ils ne peuvent plus essayer de mots de passe sur ce salon.",
    "Room created.": "Salon créé.",
    "Room created. Press Copy invite code to see the code you can share.":
        "Salon créé. Appuie sur Copier le code d'invitation pour voir le code à partager.",
    "Room name (optional):": "Nom du salon (facultatif) :",
    "Room password": "Mot de passe du salon",
    "Room passwords are 4-64 characters, with no space at the start or end.":
        "Les mots de passe de salon font 4 à 64 caractères, sans espace au début ni à la fin.",
    "Room settings": "Réglages du salon",
    "Room settings saved.": "Réglages du salon enregistrés.",
    "Room settings...": "Réglages du salon...",
    "Sit out": "Passer mon tour",
    "The invite code is in the field next to the button: select it and press Ctrl+C to copy it.":
        "Le code d'invitation est dans le champ à côté du bouton : sélectionne-le et appuie sur Ctrl+C pour le copier.",
    "The room's invite code (XXXX-XXXX-XXXX):": "Code d'invitation du salon (XXXX-XXXX-XXXX) :",
    "Turns (3 or more players):": "Tours (3 joueurs ou plus) :",
    "Who can join:": "Qui peut entrer :",
    "Winner stays": "Le gagnant reste",
    "You sit out: your turns are skipped until you press Back in line.":
        "Tu passes ton tour : on te saute jusqu'à ce que tu appuies sur Revenir dans la file.",
    "Your room: {name}": "Ton salon : {name}",
    "hidden": "masqué",
    "invites you to the private room “{room}”. Accept to join it without its password.":
        "t'invite dans le salon privé « {room} ». Accepte pour y entrer sans son mot de passe.",
    "private": "privé",
    "private (invite code)": "privé (code d'invitation)",
    "private (password)": "privé (mot de passe)",
    "{count}/{size} players": "{count}/{size} joueurs",
    "{name} (host)": "{name} (hôte)",
    "{name} (sitting out)": "{name} (passe son tour)",
    "{name} ({rank}) invites you to the private room “{room}”":
        "{name} ({rank}) t'invite dans le salon privé « {room} »",
    "“{room}” is private. Its password:": "« {room} » est privé. Son mot de passe :",
    "this server has no private rooms": "ce serveur n'a pas de salons privés",
    # training rooms and the health handicap (1.1.5)
    "My health (casual)": "Ma vie (amical)",
    "TRAINING OVER": "ENTRAÎNEMENT TERMINÉ",
    "TRAINING: endless health, nothing counted; hold SELECT for 1 s to pick again": "ENTRAÎNEMENT : vie infinie, rien ne compte ; maintiens SELECT 1 s pour choisir à nouveau",
    "Training fight over -- nothing is counted": "Combat d'entraînement terminé -- rien ne compte",
    "Training room: endless health, nothing counted": "Salle d'entraînement : vie infinie, rien ne compte",
    "Training vs {name}": "Entraînement contre {name}",
    "health: you {you} %, opponent {opponent} %": "vie : toi {you} %, adversaire {opponent} %",
    "training": "entraînement",
    "training: endless health, nothing counted": "entraînement : vie infinie, rien ne compte",
    "{percent} %": "{percent} %",
    "training rooms need a newer launcher; update it": "les salles d'entraînement demandent un launcher plus récent ; mets-le à jour",
    "training rooms are casual (unranked)": "les salles d'entraînement sont amicales (non classées)",
    "the health handicap needs a newer launcher; update it": "le handicap de vie demande un launcher plus récent ; mets-le à jour",
    "life is 30 to 100 in steps of 10": "la vie va de 30 à 100 par pas de 10",
    "life is 30 to 150 in steps of 10": "la vie va de 30 à 150 par pas de 10",
    "this server has no training rooms": "ce serveur n'a pas de salles d'entraînement",
    "this server has no health handicap": "ce serveur n'a pas de handicap de vie",
    # Settings -> Graphics (patch 0079)
    "Graphics (weak graphics cards)":
        "Graphismes (cartes graphiques faibles)",
    "Shadows":
        "Ombres",
    "Effects":
        "Effets",
    "On (default)":
        "Activé (par défaut)",
    "Off: no shadows of the fighters and the stage. Saves graphics work and some processor time.":
        "Désactivé : pas d'ombres des combattants ni du stage. "
        "Économise du travail graphique et un peu de temps "
        "processeur.",
    "Off: no hit sparks or other hit effects (also the EWGF lightning), flames, smoke, mist, glows or "
    "waterfalls. Saves graphics work (the most on misty stages) and some processor time.":
        "Désactivé : pas d'étincelles ni d'autres effets de "
        "coups (pas non plus l'éclair de l'EWGF), de flammes, de "
        "fumée, de brume, de halos ni de cascades. Économise du "
        "travail graphique (surtout sur les stages brumeux) et "
        "un peu de temps processeur.",
    "Lowest (old graphics cards)":
        "Minimal (anciennes cartes graphiques)",
    "Default":
        "Par défaut",
    "Lowest: Internal resolution Lowest; stage blur / glow and shadows off. Effects stay on: the hit effects show what happens in a fight. Default puts them back. Only your picture changes: online, both players can choose differently.":
        "Minimal : résolution interne Minimale ; flou / halo des stages et ombres désactivés. Les effets restent activés : les effets de coups montrent ce qui se passe dans le combat. Par défaut les rétablit. Seule ton image change : en ligne, chaque joueur peut choisir différemment.",
    # ---- 1.2.1: launcher/problem_check.py old_cpu
    "Your processor is too old for the game":
        "Votre processeur est trop ancien pour le jeu",
    "The game needs a processor with SSE4.1: Intel Core 2 from 2008 on (E7000, E8000, Q8000, Q9000) or any Core i3/i5/i7, AMD FX, A-series from 2012 or Ryzen. This one does not have it, so the game stops at its start.":
        "Le jeu a besoin d’un processeur avec SSE4.1 : Intel Core 2 à partir de 2008 (E7000, E8000, Q8000, Q9000) ou n’importe quel Core i3/i5/i7, AMD FX, série A à partir de 2012 ou Ryzen. Celui-ci ne l’a pas, le jeu s’arrête donc au démarrage.",
    "This PC: no SSE4.1.":
        "Ce PC : pas de SSE4.1.",
    # ---- 1.2.1: Old PC settings (launcher/core.py OLD_PC_PRESET)
    "a processor with {cores} cores":
        "un processeur à {cores} cœurs",
    "an old graphics card ({name}: resource binding tier 1)":
        "une ancienne carte graphique ({name} : resource binding tier 1)",
    "This PC looks like an old PC ({why}), so the launcher chose the Old PC settings: Internal resolution Lowest, no stage blur, no shadows and no effects. Settings -> Graphics -> Default puts the normal look back.":
        "Ce PC ressemble à un ancien PC ({why}), le launcher a donc choisi les réglages pour ancien PC : résolution interne Minimale, pas de flou de stage, pas d’ombres et pas d’effets. Paramètres -> Graphismes -> Par défaut remet l’image normale.",
    "Old PC":
        "Ancien PC",
    "Old PC: like Lowest, and the effects off too -- for a 2-core processor or a graphics card from before ~2013. The launcher chooses it by itself once on such a PC, as long as you have not changed these settings.":
        "Ancien PC : comme Minimale, avec les effets désactivés en plus -- pour un processeur à 2 cœurs ou une carte graphique d’avant ~2013. Le launcher le choisit une fois tout seul sur un tel PC, tant que vous n’avez pas modifié ces réglages.",
    # ---- lobby/t5lobby/tk_casual.py
    "Any side": "Côté au choix",
    "P1 (left)": "P1 (gauche)",
    "P2 (right)": "P2 (droite)",
    "Challenges, invites, rooms:": "Défis, invitations, salons :",
    "Random stage": "Stage aléatoire",
    "wants to be P{n} on {stage}": "veut être P{n} sur {stage}",
    "wants to be P{n}": "veut être P{n}",
    "wants to play on {stage}": "veut jouer sur {stage}",
    "You both wanted P{n}: a coin flip made you P{m}.":
        "Vous vouliez tous les deux être P{n} : à pile ou face, tu es P{m}.",
    "Your opponent wanted another stage: a coin flip chose {stage}.":
        "Ton adversaire voulait un autre stage : à pile ou face, c'est {stage}.",
    "P{n} on {stage}": "P{n} sur {stage}",
    "Rematch: swap sides": "Rematch : changer de côté",
    "with the sides swapped": "en changeant de côté",
    # the fold button right of the Online tab's lists (tk_views.toggle_top)
    "Hide": "Masquer",
    "Show": "Afficher",
    # 1.1.9: several open challenges, input delay, sorted lists, split leaderboard (tk_challenges.py)
    "Casual L": "Amical D",
    "Casual W": "Amical V",
    "Challenge withdrawn: a match started.": "Défi retiré : un match a commencé.",
    "input delays above 2 frames need a newer launcher and server": "un input delay de plus de 2 frames demande un launcher et un serveur plus récents",
    "Delay: auto": "Delay : auto",
    "Delay: {frames}": "Delay : {frames}",
    "Input delay {frames} (auto, from the ping)": "Input delay {frames} (auto, d'après le ping)",
    "Input delay {frames} (chosen by the challenger)": "Input delay {frames} (choisi par le challenger)",
    "Low for {ping} ms (Auto: {auto}): expect heavy rollback and slow loading screens.": "Faible pour {ping} ms (Auto : {auto}) : beaucoup de rollback et des écrans de chargement lents.",
    "Input delay: {delay}.": "Input delay : {delay}.",
    "Unavailable": "Indisponible",
    "Ranked L": "Ranked D",
    "Ranked W": "Ranked V",
    "The challenge from {name} ran out.": "Le défi de {name} a expiré.",
    "The challenge from {name} was withdrawn: a match started.": "Le défi de {name} a été retiré : un match a commencé.",
    "You challenged that player already: your open challenges are under the list.": "Tu as déjà défié ce joueur : tes défis en cours sont sous la liste.",
    "You challenged {name}.": "Tu as défié {name}.",
    "You took back your challenge to {name}.": "Tu as retiré ton défi à {name}.",
    "Your challenge to {name} was not answered in time.": "Ton défi à {name} est resté sans réponse.",
    "Your challenge to {name} was withdrawn: a match started.": "Ton défi à {name} a été retiré : un match a commencé.",
    "Your open challenges": "Tes défis en cours",
    "auto": "auto",
    "input delay {delay}": "input delay {delay}",
    "{name} accepted your challenge.": "{name} a accepté ton défi.",
    "{name} challenges you.": "{name} te défie.",
    "{name} declined your challenge.": "{name} a refusé ton défi.",
    "{name} took back the challenge.": "{name} a retiré son défi.",
    "you challenged that player already": "tu as déjà défié ce joueur",
    "too many challenges at once": "trop de défis à la fois",
    "bad field: delay": "Champ invalide : delay",
    # launcher Settings "Screen side" and the Online tab's casual row ("Always left", 1.1.9, casual matches only;
    # docs/NETPLAY.md)
    "Screen side": "Côté de l'écran",
    "As dealt": "Selon l'attribution",
    "Always left": "Toujours à gauche",
    "Always right": "Toujours à droite",
    "Casual matches only: show your fighter on the chosen side and swap left/right controls when mirrored. The mirrored picture also swaps the fighters' arms and legs: a throw with the left arm looks like one with the right arm, but you still break it with 1. Ranked and Quick matches keep the dealt side. Offline nothing is mirrored.":
        "Matchs amicaux uniquement : affiche ton combattant du côté choisi et inverse les commandes gauche/droite quand l'image est en miroir. L'image en miroir inverse aussi les bras et les jambes des combattants : une projection du bras gauche semble faite du bras droit, mais tu t'en dégages toujours avec 1. Ranked et Quick Match gardent le côté attribué. Hors ligne, rien n'est mis en miroir.",
    "Graphics compatibility warning": "Avertissement de compatibilité graphique",
    "Could not stop the shader warm-up": "Impossible d'arrêter le préchauffage des shaders",
    "This PC lists older Intel graphics ({gpus}). Intel HD 4400-class graphics may lack a working Direct3D 12 driver and may not run the game. Building the game does not add graphics support. If this PC has another graphics card, select it in Windows Graphics settings. Continue building?":
        "Ce PC indique une ancienne puce graphique Intel ({gpus}). Les puces de la classe Intel HD 4400 peuvent ne pas disposer d'un pilote Direct3D 12 fonctionnel et ne pas pouvoir lancer le jeu. Compiler le jeu n'ajoute pas de compatibilité graphique. Si ce PC possède une autre carte graphique, sélectionne-la dans les paramètres graphiques de Windows. Continuer la compilation ?",
    "Launcher button bindings and macros take priority over the game's Controller Setup. Set them in Settings > Set up controllers… in the launcher.":
        "Les affectations de boutons et les macros du lanceur ont priorité sur Controller Setup du jeu. Configure-les dans Paramètres > Configurer les manettes… dans le lanceur.",
    "Casual matches only (challenges, friends' invites, rooms): when you are P2, your screen shows the fight mirrored with you on the left, and your left and right are swapped. Your opponent sees the normal picture. Ranked and Quick matches stay as they are. Offline: Versus fights show the P2 side.":
        "Matchs amicaux uniquement (défis, invitations d'amis, salons) : quand vous êtes P2, votre écran montre le combat en miroir avec vous à gauche, et votre gauche et votre droite sont inversées. Votre adversaire voit l'image normale. Les matchs Ranked et Quick Match restent inchangés. Hors ligne : les combats Versus montrent le côté P2.",
    # Replay folder in Settings (docs/REPLAYS.md)
    "Replay folder":
        "Dossier des replays",
    "Choose an existing folder for new replays. Leave this empty to use the default. Old replays stay where they are unless you choose to move them.":
        "Choisis un dossier existant pour les nouveaux replays. Laisse ce champ vide pour utiliser le dossier par défaut. Les anciens replays restent à leur emplacement, sauf si tu choisis de les déplacer.",
    "Browse...":
        "Parcourir...",
    "Use default folder":
        "Utiliser le dossier par défaut",
    "Apply folder":
        "Appliquer le dossier",
    "Using replay folder: {folder}":
        "Dossier des replays utilisé : {folder}",
    "Move existing replays from {source} to {destination}? Choose No to leave them where they are.":
        "Déplacer les replays existants de {source} vers {destination} ? Choisis Non pour les laisser à leur emplacement.",
    "Moved {moved} replay file(s). {retained} file(s) remain in {source}; existing files were not replaced.":
        "{moved} fichier(s) de replay déplacé(s). {retained} fichier(s) restent dans {source} ; les fichiers existants n’ont pas été remplacés.",
    "Could not move replays: {error}. The original files have been kept.":
        "Impossible de déplacer les replays : {error}. Les fichiers d’origine ont été conservés.",
    "Close the running game before changing the replay folder.":
        "Ferme le jeu avant de changer le dossier des replays.",
    "Replay folder {folder} is missing or is not writable. Using the default folder: {default}.":
        "Le dossier des replays {folder} est introuvable ou inaccessible en écriture. Le dossier par défaut sera utilisé : {default}.",
    "The default replay folder {folder} is not writable. Replays cannot be saved there.":
        "Le dossier des replays par défaut {folder} est inaccessible en écriture. Impossible d’y enregistrer des replays.",
    "Rematch starts in {seconds} s unless you decline.": "La revanche démarre dans {seconds} s sauf si vous refusez.",
    "Draw.": "Égalité.",
    "No rematch. Back to the lobby.": "Pas de revanche. Retour au lobby.",
    "Rematch! Starting...": "Revanche ! C'est parti...",
    "Take it back": "Annuler",
    "Time is up. Back to the lobby.": "Temps écoulé. Retour au lobby.",
    "You want a rematch. Waiting for {name}...": "Tu veux une revanche. En attente de {name}...",
    "{name} does not want a rematch.": "{name} ne veut pas de revanche.",
    "{name} is deciding...": "{name} réfléchit...",
    "{name} wants a rematch!": "{name} veut une revanche !",
    "invalid rematch policy": "Règle de revanche invalide",
    "auto_skip_after_round must be boolean": "L'option de passage doit être activée ou désactivée",
    "rematch rules require an updated launcher": "Les règles de revanche nécessitent un lanceur à jour",
    "rematch rules require a classic casual room": "Les règles de revanche nécessitent un salon amical classique",
    "round skips require an updated launcher": "Le passage des manches nécessite un lanceur à jour",
    "Auto-skip replays and round endings (both players agree)": "Passer les ralentis et fins de manche (accord des deux joueurs)",
    "Round endings": "Fins de manche",
    "Skip replays and round endings automatically (offline)": "Passer automatiquement les ralentis et fins de manche (hors ligne)",
    "Online the skip counts only when both players tick \"Auto-skip replays and round endings\" in the Online tab (casual matches; never ranked).": "En ligne, le passage ne compte que si les deux joueurs cochent « Passer les ralentis et fins de manche (accord des deux joueurs) » dans l'onglet En ligne (matchs libres ; jamais en classé).",
    "Rematch rule:": "Règle de revanche :",
    "Both players confirm": "Les deux joueurs confirment",
    "Start automatically unless declined": "Démarrer automatiquement sauf refus",
    "Skip replays after rounds (both players must agree)": "Passer les ralentis après chaque manche (accord des deux joueurs)",
    "this server has no in-game rematch": "Ce serveur ne propose pas de revanche dans le jeu",
    "this server has no automatic round skips": "Ce serveur ne propose pas de passage automatique après les manches",
    # Server chat-filter notices (1.2.0).
    "Message blocked: hate terms are not allowed.": "Message bloqué : les propos haineux ne sont pas autorisés.",
    "This name is not allowed.": "Ce nom n'est pas autorisé.",
    "This room name is not allowed.": "Ce nom de salon n'est pas autorisé.",
    "Chat is muted for this account.": "Le chat est désactivé pour ce compte.",
    "Cannot load the chat filter. Check T5L_CHAT_FILTER_PATH.": "Impossible de charger le filtre de chat. Vérifie T5L_CHAT_FILTER_PATH.",
    # Personal player mutes (1.2.0).
    "Muted players...": "Joueurs masqués...",
    "Muted players": "Joueurs masqués",
    "Mute": "Masquer",
    "Unmute": "Rétablir",
    "Muted {name}.": "Messages de {name} masqués.",
    "Unmuted {name}.": "Messages de {name} rétablis.",
    "Mute hides their lobby, room and private chat, mentions and invites for you. You can still play together. Block also prevents matches and ends friendship. Accounts remember mutes on this server; guests remember them on this device.": "Masquer cache pour toi ses messages du lobby, des salons et privés, ses mentions et ses invitations. Vous pouvez toujours jouer ensemble. Bloquer empêche aussi les matchs et met fin à l'amitié. Les comptes conservent ce choix sur ce serveur ; les invités, sur cet appareil.",
    "Mute hides this player's chat, mentions and invites for you. Block also prevents matches and private messages.": "Masquer cache pour toi les messages, mentions et invitations de ce joueur. Bloquer empêche aussi les matchs et les messages privés.",

    "Personal mute is unavailable on this server.": "Le masquage personnel est indisponible sur ce serveur.",
    "Chat is muted until {until}.": "Le chat est désactivé jusqu'au {until}.",

    # netext: online feel, connection line, search options, Remove my data
    'Responsive': 'Réactif',
    'Balanced': 'Équilibré',
    'Smooth': 'Fluide',
    'Online feel:': 'Ressenti en ligne :',
    'For Auto. Responsive: the least delay. Balanced: one frame more when a PC cannot keep up with its rollbacks. Smooth: more delay, fewer and smaller rollbacks. Different choices meet at Balanced.': 'Pour Auto. Réactif : le moins de délai. Équilibré : une frame de plus quand un PC ne suit pas ses rollbacks. Fluide : plus de délai, des rollbacks moins nombreux et plus petits. Deux choix différents donnent Équilibré.',
    'Show the connection line in online matches (ping, delay, rollbacks; F3 in the game)': 'Afficher la ligne de connexion en match en ligne (ping, délai, rollbacks ; F3 en jeu)',
    'Show win records in online matches (wins, losses and win rate on the select and VS screens)':
        "Afficher le bilan dans les matchs en ligne (victoires, défaites et taux de victoire à la sélection et sur l'écran VS)",
    "Ranked matches show the ranked record, other matches the record of all matches. Off: neither player's record is shown in your matches.":
        "Les matchs classés affichent le bilan classé, les autres matchs le bilan de tous les matchs. Désactivé : le bilan d'aucun joueur n'est affiché dans tes matchs.",
    'F3 (connection line)': 'F3 (ligne de connexion)',
    'Search options': 'Options de recherche',
    'Search options...': 'Options de recherche...',
    'Search options: {options}.': 'Options de recherche : {options}.',
    "For Quick match and Ranked match. Your opponent's options count too. The more you choose, the longer the search can take.": 'Pour Quick Match et Ranked. Les options de ton adversaire comptent aussi. Plus tu en choisis, plus la recherche peut être longue.',
    'Highest ping': 'Ping maximum',
    'Any': 'Peu importe',
    'No opponents on Wi-Fi': "Pas d'adversaires en Wi-Fi",
    'Only opponents whose PC keeps 60 fps': 'Seulement des adversaires dont le PC tient 60 fps',
    "Wi-Fi and speed come from your opponent's launcher (its last match); a launcher that does not say is not left out.": "Le Wi-Fi et la vitesse viennent du launcher de ton adversaire (son dernier match) ; un launcher qui ne dit rien n'est pas exclu.",
    'Your area': 'Ta région',
    'Auto (the nearest server)': 'Auto (le serveur le plus proche)',
    'Language you speak': 'Langue que tu parles',
    "The launcher's language": 'La langue du launcher',
    'This server has no search options yet: they count once it has.': "Ce serveur n'a pas encore d'options de recherche : elles compteront dès qu'il les aura.",
    'North America': 'Amérique du Nord',
    'South America': 'Amérique du Sud',
    'Europe': 'Europe',
    'Africa': 'Afrique',
    'Asia': 'Asie',
    'Oceania': 'Océanie',
    'ping up to {ms} ms': "ping jusqu'à {ms} ms",
    'no Wi-Fi': 'pas de Wi-Fi',
    'steady 60 fps': '60 fps stables',
    'Remove my data': 'Supprimer mes données',
    'Remove my data...': 'Supprimer mes données...',
    'Choose what goes. Nothing is removed before you confirm twice.': "Choisis ce qui part. Rien n'est supprimé avant que tu confirmes deux fois.",
    'My account {name} on {server}: profile, rating, friends, blocks, saved logins. Your matches stay in other players\' history as "deleted player".': 'Mon compte {name} sur {server} : profil, classement, amis, blocages, connexions enregistrées. Tes matchs restent dans l\'historique des autres joueurs sous "deleted player".',
    'My account on the server: log in with your account first (a guest has nothing on the server).': "Mon compte sur le serveur : connecte-toi d'abord avec ton compte (un invité n'a rien sur le serveur).",
    'On this PC': 'Sur ce PC',
    'Online tab settings and saved logins': "Réglages de l'onglet En ligne et connexions enregistrées",
    'Replays ({count} files)': 'Replays ({count} fichiers)',
    'Game logs ({count} files)': 'Journaux du jeu ({count} fichiers)',
    'The save the game uses online': 'La sauvegarde que le jeu utilise en ligne',
    "This PC's measured rollback cost": 'Le coût de rollback mesuré sur ce PC',
    'Nothing of the online play is stored on this PC.': "Rien du jeu en ligne n'est enregistré sur ce PC.",
    "The game build, your offline save and the launcher's settings stay.": 'Le build du jeu, ta sauvegarde hors ligne et les réglages du launcher restent.',
    'Remove...': 'Supprimer...',
    'Nothing chosen.': 'Rien de choisi.',
    '- your account on the server': '- ton compte sur le serveur',
    'Remove this?\n\n{what}': 'Supprimer ceci ?\n\n{what}',
    'Your password:': 'Ton mot de passe :',
    'This cannot be undone. The server removes your account {name} now: {matches} match(es) and {sets} set(s) keep their result under "deleted player", {friends} friend(s) lose you from their list.\n\nRemove it?': 'C\'est irréversible. Le serveur supprime maintenant ton compte {name} : {matches} match(s) et {sets} set(s) gardent leur résultat sous "deleted player", {friends} ami(s) te perdent de leur liste.\n\nLe supprimer ?',
    'Your account and its data were removed from the server.': 'Ton compte et ses données ont été supprimés du serveur.',
    'This cannot be undone. Remove the chosen files from this PC?': "C'est irréversible. Supprimer les fichiers choisis de ce PC ?",
    'Removed {removed} item(s); {failed} could not be removed (in use?): {first}': "{removed} élément(s) supprimé(s) ; {failed} n'ont pas pu l'être (en cours d'utilisation ?) : {first}",
    'Removed: {what}.': 'Supprimé : {what}.',
    'Not connected. Your account was removed from the server.': 'Non connecté. Ton compte a été supprimé du serveur.',
    'guests have no account on the server: there is nothing to remove': "les invités n'ont pas de compte sur le serveur : il n'y a rien à supprimer",
    'too many requests; wait a minute': 'trop de demandes ; attends une minute',
    'this account no longer exists': "ce compte n'existe plus",
    'you are {status}: finish or leave it first': "tu es {status} : termine ou quitte d'abord",
    'you are in a set: finish or leave it first': "tu es dans un set : termine-le ou quitte-le d'abord",
    'you take part in a tournament that is not over: leave it (or let it end) first': "tu participes à un tournoi qui n'est pas fini : quitte-le (ou laisse-le se terminer) d'abord",
    'this account was removed': 'ce compte a été supprimé',
    'this server cannot remove accounts yet; ask its host': 'ce serveur ne peut pas encore supprimer de comptes ; demande à son hébergeur',
    "EU edition": "Édition EU",
    "US edition": "Édition US",
    "Sound for a challenge:": "Son pour un défi :",
    "New challenger (default)": "Nouveau challenger (par défaut)",
    "Chime": "Carillon",
    "{problem} The chime is used instead.": "{problem} Le carillon est utilisé à la place.",
    "The announcer needs your built game (BUILD GAME): until then the chime plays.": "L'annonceur a besoin de ton jeu construit (BUILD GAME) : d'ici là, le carillon retentit.",
    "For an incoming challenge or invite when you are in another window. The announcer is read from your own game (after BUILD GAME); without it the chime plays. Your own sound: a WAV file of at most 5 seconds and 2 MB, copied into the launcher's folder.": "Pour un défi ou une invitation reçue quand tu es dans une autre fenêtre. L'annonceur est lu dans ton propre jeu (après BUILD GAME) ; sans lui, le carillon retentit. Ton propre son : un fichier WAV de 5 secondes et 2 Mo au plus, copié dans le dossier du launcher.",
    "For a found match or tournament set when you are in another window. The announcer is read from your own game (after BUILD GAME); without it the beep plays. Your own sound: a WAV file of at most 5 seconds and 2 MB, copied into the launcher's folder.": "Pour un match trouvé ou un set de tournoi quand tu es dans une autre fenêtre. L'annonceur est lu dans ton propre jeu (après BUILD GAME) ; sans lui, c'est le bip. Ton propre son : un fichier WAV de 5 secondes et 2 Mo au plus, copié dans le dossier du launcher.",
    'Video clips': 'Clips vid?o',
    'Keep the last 30 seconds': 'Conserver les 30 derni?res secondes',
    'Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 in Videos/T5DR Online. Includes game sound only. Disabled while power saving is on. Windows only.': 'Appuyez sur Ctrl+F10 ou maintenez SELECT + R3 pendant 1 seconde pour enregistrer un MP4 dans Vidéos/T5DR Online. Inclut uniquement le son du jeu. Désactivé en mode économie d’énergie. Windows uniquement.',
}

# Replay viewer and local library.
MESSAGES.update({
    'Back 10 s': 'Reculer de 10 s',
    'Favourite': 'Favori',
    'Favourites only': 'Favoris uniquement',
    'Forward 10 s': 'Avancer de 10 s',
    'Frame step': 'Image suivante',
    'Frame {frame} / {end}': 'Image {frame} / {end}',
    'Pause': 'Pause',
    'Replay over: unverified from frame {frame} (player control).': 'Replay terminé : non vérifié à partir de l’image {frame} (contrôle du joueur).',
    'Resume': 'Reprendre',
    'Round {n}': 'Manche {n}',
    'START (Enter) pauses or resumes; SELECT (Tab) ends playback. Taking control uses the local pad and marks playback unverified from that frame. Older replays may need earlier matches to play first.': 'START (Entrée) met en pause ou reprend ; SELECT (Tab) termine la lecture. Prendre le contrôle utilise la manette locale et marque le replay comme non vérifié à partir de cette image. Les anciens replays peuvent nécessiter la lecture préalable des matchs précédents.',
    'Speed': 'Vitesse',
    'Take P{side}': 'Contrôler P{side}',
    'Unverified: player control': 'Non vérifié : contrôle du joueur',
    'Verified playback': 'Lecture vérifiée',
})

MESSAGES['This replay command is unavailable at the current frame.'] = 'Cette commande de replay est indisponible à l’image actuelle.'

# Practice while searching.
MESSAGES.update({
    "NEW CHALLENGER": "NOUVEAU CHALLENGER",
    "Starting Practice before searching...": "Démarrage de la pratique avant la recherche...",
    "Practice could not start; search was not started.": "Impossible de démarrer la pratique ; la recherche n’a pas commencé.",
})

# 1.2.3: the ranked costume beside the fighter (tk_costume.py)
MESSAGES.update({
    'Costume {n} ({button})': 'Tenue {n} ({button})',
    'Costume (ranked)': 'Tenue (classé)',
    'This server picks ranked costumes in the game.': 'Ce serveur fait choisir la tenue classée dans le jeu.',
    'Ranked: your fighter and costume from here. Quick match and casual: pick your fighter in the game (the confirm button is the costume, Select = random); the fighter here is used when you do not pick in time.':
        "Classé : ton combattant et ta tenue se choisissent ici. Quick match et casual : choisis ton combattant dans le jeu (le bouton qui confirme donne la tenue, Select = au hasard) ; le combattant d'ici sert si tu ne choisis pas à temps.",
})

# ---- profile picture (launcher/t5dr_launcher.pyw Settings, lobby/t5lobby/tk_profile_pic.py)
MESSAGES.update({
    "Profile picture":
        "Image de profil",
    "Show a picture of my customized fighter on my own profile card":
        "Afficher une image de mon combattant personnalisé sur ma propre carte de profil",
    "The launcher takes it by itself with a short hidden game when your fighter's customization changed. It stays on this PC: nothing is sent to the server and no other player sees it.":
        "Le launcher la prend tout seul avec une courte partie cachée quand la personnalisation de votre combattant a changé. Elle reste sur ce PC : rien n’est envoyé au serveur et aucun autre joueur ne la voit.",
    "{fighter}, costume {number}":
        "{fighter}, costume {number}",
    "Profile pictures of your fighters":
        "Images de profil de vos combattants",
})

# ---- battery warning before Play and Build (launcher/core.py battery_warning)
MESSAGES.update({
    "Plug in the charger so the sound does not crackle.":
        "Branchez le chargeur pour que le son ne grésille pas.",
})
# ---- t5-oldhw-019: the SSE2 runtime (tools/build_game.py choose_runtime, launcher core/problem_check)
MESSAGES.update({
    'This processor has no SSE4.1, and the game here was built for one that has it. Click BUILD GAME: it builds the version for this processor. Your saves are kept.':
        "Ce processeur n'a pas SSE4.1, et le jeu ici a été compilé pour un processeur qui l'a. Cliquez sur BUILD GAME : il compile la version pour ce processeur. Vos sauvegardes sont conservées.",
    'The game here was built for processors without SSE4.1; this one has it. Click BUILD GAME for the faster version. Your saves are kept.':
        "Le jeu ici a été compilé pour les processeurs sans SSE4.1 ; celui-ci l'a. Cliquez sur BUILD GAME pour la version plus rapide. Vos sauvegardes sont conservées.",
    'This processor lacks the SSE4.1 instructions, and the game here was built for one that has them. Press BUILD GAME again: it builds the version for this processor.':
        'Il manque à ce processeur les instructions SSE4.1, et le jeu ici a été compilé pour un processeur qui les a. Appuyez de nouveau sur BUILD GAME : il compile la version pour ce processeur.',
    'Your processor has no SSE4.1: the game uses its slower build':
        "Votre processeur n'a pas SSE4.1 : le jeu utilise sa version plus lente",
    'BUILD GAME picks the build for processors without SSE4.1 by itself. It needs about 1.3 times the processor time of the normal build, and these processors are slow for the game: expect well under 60 frames per second in fights (estimates: Phenom II X4/X6 about 35-45, Core 2 Quad about 20-25, Core 2 Duo 10-15 with broken sound). If the game stops at its start because the processor is too old, press BUILD GAME again.':
        "BUILD GAME choisit de lui-même la version pour les processeurs sans SSE4.1. Elle demande environ 1,3 fois le temps processeur de la version normale, et ces processeurs sont lents pour le jeu : attendez-vous à bien moins de 60 images par seconde en combat (estimations : Phenom II X4/X6 environ 35-45, Core 2 Quad environ 20-25, Core 2 Duo 10-15 avec un son haché). Si le jeu s'arrête au démarrage parce que le processeur est trop ancien, appuyez de nouveau sur BUILD GAME.",
    'Copy slot {n} over your offline costumes? Close the offline game first. The current costumes are backed up first.':
        "Copier l'emplacement {n} sur vos costumes hors ligne ? Fermez d'abord le jeu hors ligne. Les costumes actuels sont sauvegardés avant.",
    'Costume slots (online)':
        'Emplacements de costumes (en ligne)',
    'Load slot':
        "Charger l'emplacement",
    'Load this slot into my save':
        'Charger cet emplacement dans ma sauvegarde',
    'Offline save (default)':
        'Sauvegarde hors ligne (par défaut)',
    'Online games now wear this look.':
        'Les parties en ligne portent maintenant ce look.',
    'Pick slot 1 to 3 first; the offline save is not a slot.':
        "Choisissez d'abord l'emplacement 1 à 3 ; la sauvegarde hors ligne n'est pas un emplacement.",
    'Pick the look online games use. Save copies your current offline costumes into the slot; load copies a slot into your offline save (the old save is backed up first). Offline play is not affected.':
        "Choisissez le look porté en ligne. Enregistrer copie vos costumes hors ligne actuels dans l'emplacement ; charger copie un emplacement dans votre sauvegarde hors ligne (l'ancienne est sauvegardée avant). Le jeu hors ligne ne change pas.",
    'Save my costumes to this slot':
        'Enregistrer mes costumes dans cet emplacement',
    'Slot {n}':
        'Emplacement {n}',
    'Slot {n} is now your offline costumes.':
        "L'emplacement {n} est maintenant vos costumes hors ligne.",
    'That did not work: the slot is empty, or the save is missing or damaged.':
        "Échec : l'emplacement est vide, ou la sauvegarde est absente ou endommagée.",
    'Your current costumes are saved in slot {n}.':
        "Vos costumes actuels sont enregistrés dans l'emplacement {n}.",
    'empty':
        'vide',
    "Replace the costumes in slot {n} with your current offline costumes? The slot's old costumes are kept in save-backups first.":
        "Remplacer les costumes de l'emplacement {n} par vos costumes hors ligne actuels ? Les anciens costumes de l'emplacement sont d'abord sauvegardés dans save-backups.",
})
# ---- Play by IP (lobby/t5lobby/tk_direct.py window, tk_views.py card in the login view's side column):
#      two friends play with no lobby server; status / reason / port lines of DESIGN_P1 7
MESSAGES.update({
    "A game is already running. Close it first.":
        "Un jeu tourne déjà. Ferme-le d'abord.",
    "Asking your router to open the ports...":
        "Demande d'ouverture des ports au routeur...",
    "Connected to {name}. Opening the game connection...":
        "Connecté à {name}. Ouverture de la connexion du jeu...",
    "Connecting to the host...":
        "Connexion à l'hôte...",
    "Could not reach the host. Check the address, and that the host pressed Host and opened TCP port {port}.":
        "Impossible de joindre l'hôte. Vérifie l'adresse, et que l'hôte a appuyé sur Héberger et ouvert le port TCP {port}.",
    "Draw against {name}.":
        "Égalité contre {name}.",
    "Host":
        "Héberger",
    "Host a match, or type your friend's address and press Join.":
        "Héberge un match, ou tape l'adresse de ton ami et appuie sur Rejoindre.",
    "Host's address:":
        "Adresse de l'hôte :",
    "Hosting stopped.":
        "Hébergement arrêté.",
    "IPv6 addresses do not work here. Ask the host for an IPv4 address.":
        "Les adresses IPv6 ne marchent pas ici. Demande une adresse IPv4 à l'hôte.",
    "In the same home network your friend types: {lan}":
        "Sur le même réseau à la maison, ton ami tape : {lan}",
    "Join":
        "Rejoindre",
    "Leave the match? Your game closes and the session ends for both of you.":
        "Quitter le match ? Ton jeu se ferme et la session se termine pour vous deux.",
    "Log out of the lobby first. Play by IP works without a server.":
        "Déconnecte-toi d'abord du lobby. Jouer par IP marche sans serveur.",
    "Match over. Waiting for the result...":
        "Match terminé. En attente du résultat...",
    "Measuring the connection to {name}...":
        "Mesure de la connexion avec {name}...",
    "Nobody joined for 30 minutes. Hosting stopped and the ports are closed again.":
        "Personne n'a rejoint en 30 minutes. L'hébergement est arrêté et les ports sont refermés.",
    "Nobody pressed Play again. To play on, press Host and Join again.":
        "Personne n'a appuyé sur Rejouer. Pour continuer, appuyez de nouveau sur Héberger et Rejoindre.",
    "Only the host needs open ports: TCP {tcp} and UDP {udp}. The launcher asks your router to open them when Settings allow it.":
        "Seul l'hôte a besoin de ports ouverts : TCP {tcp} et UDP {udp}. Le launcher demande à ton routeur de les ouvrir si les Paramètres le permettent.",
    "Other connections turned away: {count}":
        "Autres connexions refusées : {count}",
    "Play a friend directly by address. No account and no lobby server.":
        "Joue directement contre un ami avec son adresse. Sans compte ni serveur de lobby.",
    "Play a friend directly, with no account and no lobby server. Casual matches only; nothing is reported anywhere. One of you hosts, the other types the host's address.":
        "Joue directement contre un ami, sans compte ni serveur de lobby. Matchs amicaux uniquement ; rien n'est signalé nulle part. L'un de vous héberge, l'autre tape l'adresse de l'hôte.",
    "Play again":
        "Rejouer",
    "Play by IP":
        "Jouer par IP",
    "Play by IP is not available in this launcher.":
        "Jouer par IP n'est pas disponible dans ce launcher.",
    "Play by IP is running. Leave it first, then log in.":
        "Jouer par IP est en cours. Arrête-le d'abord, puis connecte-toi.",
    "Play by IP stopped. Press Host or Join again.":
        "Jouer par IP s'est arrêté. Appuie de nouveau sur Héberger ou Rejoindre.",
    "Playing against {name}.":
        "Tu joues contre {name}.",
    "Playing against {name}. The launchers lost their connection: the match goes on, but Play again will not be offered.":
        "Tu joues contre {name}. Les launchers ont perdu leur connexion : le match continue, mais Rejouer ne sera pas proposé.",
    "Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in the router.":
        "Les ports du routeur sont désactivés dans les Paramètres. Redirige TCP {tcp} et UDP {udp} vers ce PC ({lan}) dans le routeur.",
    "Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC in the router.":
        "Les ports du routeur sont désactivés dans les Paramètres. Redirige TCP {tcp} et UDP {udp} vers ce PC dans le routeur.",
    "Starting the match against {name}...":
        "Lancement du match contre {name}...",
    "Starting the match against {name}: ping {ms} ms, input delay {delay} frames.":
        "Lancement du match contre {name} : ping {ms} ms, input delay de {delay} frames.",
    "TCP port {port} is in use on this PC. Close the other program and press Host again.":
        "Le port TCP {port} est déjà utilisé sur ce PC. Ferme l'autre programme et appuie de nouveau sur Héberger.",
    "The connection to the other PC was lost.":
        "La connexion à l'autre PC a été perdue.",
    "The game cannot continue this session. To play on, press Host and Join again.":
        "Le jeu ne peut pas continuer cette session. Pour continuer, appuyez de nouveau sur Héberger et Rejoindre.",
    "The game did not start.":
        "Le jeu n'a pas démarré.",
    "The host answered, but its UDP port {port} is not open. The host must open UDP {port} too.":
        "L'hôte a répondu, mais son port UDP {port} n'est pas ouvert. L'hôte doit aussi ouvrir UDP {port}.",
    "The host could not connect to this PC twice. Wait a minute, then try again.":
        "L'hôte n'a pas pu joindre ce PC deux fois. Attends une minute, puis réessaie.",
    "The host is busy with another player. Try again in a moment.":
        "L'hôte est occupé avec un autre joueur. Réessaie dans un instant.",
    "The match against {name} did not count: the connection between the games failed.":
        "Le match contre {name} n'a pas compté : la connexion entre les jeux a échoué.",
    "The match against {name} did not count: the two games did not agree.":
        "Le match contre {name} n'a pas compté : les deux jeux n'étaient plus identiques.",
    "The other PC answered, but not like a T5DR Online host.":
        "L'autre PC a répondu, mais pas comme un hôte T5DR Online.",
    "The other PC sent something this version does not understand. Both players need the same version.":
        "L'autre PC a envoyé quelque chose que cette version ne comprend pas. Les deux joueurs doivent avoir la même version.",
    "The other launcher is a different version. Both players need the same version of T5DR Online.":
        "L'autre launcher est d'une autre version. Les deux joueurs doivent avoir la même version de T5DR Online.",
    "The session is over.":
        "La session est terminée.",
    "The two game builds differ. Both players need the same version of T5DR Online and the same game.":
        "Les deux builds du jeu sont différents. Les deux joueurs doivent avoir la même version de T5DR Online et le même jeu.",
    "Type the host's address in numbers, like 203.0.113.5 or 203.0.113.5:7810.":
        "Tape l'adresse de l'hôte en chiffres, par exemple 203.0.113.5 ou 203.0.113.5:7810.",
    "UDP port {port} is in use on this PC. Close the other program and try again.":
        "Le port UDP {port} est déjà utilisé sur ce PC. Ferme l'autre programme et réessaie.",
    "Waiting for your friend. Tell them your address.":
        "En attente de ton ami. Donne-lui ton adresse.",
    "Waiting for {name} to play again...":
        "On attend que {name} veuille rejouer...",
    "Windows Firewall blocks {program}. Your friend cannot connect until you allow it for this network.":
        "Le pare-feu Windows bloque {program}. Ton ami ne peut pas se connecter tant que tu ne l'autorises pas pour ce réseau.",
    "Windows Firewall will ask about {program}. Choose Allow, or your friend cannot connect.":
        "Le pare-feu Windows va poser une question sur {program}. Choisis Autoriser l'accès, sinon ton ami ne peut pas se connecter.",
    "You are joining (player 2).":
        "Tu rejoins (joueur 2).",
    "You are the host (player 1).":
        "Tu es l'hôte (joueur 1).",
    "You left the match.":
        "Tu as quitté le match.",
    "You left. The session is over.":
        "Tu es parti. La session est terminée.",
    "You lost against {name}.":
        "Tu as perdu contre {name}.",
    "You lost {mine}-{theirs} against {name}.":
        "Tu as perdu {mine}-{theirs} contre {name}.",
    "You won against {name}.":
        "Tu as gagné contre {name}.",
    "You won {mine}-{theirs} against {name}.":
        "Tu as gagné {mine}-{theirs} contre {name}.",
    "Your internet provider gives you no public IPv4 address of your own (DS-Lite or CGNAT). Friends outside your home probably cannot connect to this PC. Let your friend host.":
        "Ton fournisseur d'accès ne te donne pas d'adresse IPv4 publique à toi (DS-Lite ou CGNAT). Les amis hors de chez toi ne peuvent sans doute pas se connecter à ce PC. Laisse ton ami héberger.",
    "Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in the router.":
        "Ton routeur n'a pas ouvert les ports. Redirige TCP {tcp} et UDP {udp} vers ce PC ({lan}) dans le routeur.",
    "Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC in the router.":
        "Ton routeur n'a pas ouvert les ports. Redirige TCP {tcp} et UDP {udp} vers ce PC dans le routeur.",
    "Your router opened the ports. Read your public address from the router's status page.":
        "Ton routeur a ouvert les ports. Lis ton adresse publique sur la page d'état du routeur.",
    "Your router opened the ports. Your friend types: {address}":
        "Ton routeur a ouvert les ports. Ton ami tape : {address}",
    "{name} closed the game. The session is over.":
        "{name} a fermé le jeu. La session est terminée.",
    "{name} is connecting...":
        "{name} se connecte...",
    "{name} left the match.":
        "{name} a quitté le match.",
    "{name} left. The session is over.":
        "{name} est parti. La session est terminée.",
    "{name} reached you, but UDP port {port} did not get through. Check that UDP {port} is forwarded to this PC.":
        "{name} t'a joint, mais le port UDP {port} n'est pas passé. Vérifie que UDP {port} est redirigé vers ce PC.",
    "{name} wants to play again.":
        "{name} veut rejouer.",
})

# Local players on one PC.
MESSAGES.update({
    "One player": "Un joueur",
    "Keyboard and controller": "Clavier et manette",
    "Two on the keyboard": "Deux sur le clavier",
    "Two controllers": "Deux manettes",
    "Your keyboard layouts share these keys: {keys}. Change them below.": "Vos configurations clavier partagent ces touches : {keys}. Modifiez-les ci-dessous.",
    "Players on this PC": "Joueurs sur ce PC",
    "Swap players": "Inverser les joueurs",
    "Custom": "Personnalisé",
    "Player {keyboard}: keyboard. Player {controller}: controller. Swap players to switch sides.": "Joueur {keyboard} : clavier. Joueur {controller} : manette. Inversez les joueurs pour changer de côté.",
    "Player 1: first controller or keyboard. Player 2: second controller.": "Joueur 1 : première manette ou clavier. Joueur 2 : seconde manette.",
    "Player 1: keyboard and first controller, as usual.": "Joueur 1 : clavier et première manette, comme avant.",
    "Custom player assignments. Choose a setup above or edit each controller below.": "Attribution personnalisée des joueurs. Choisissez une configuration en haut ou modifiez chaque manette ci-dessous.",
    "Player setup changed. Save to keep it.": "Configuration des joueurs modifiée. Enregistrez pour la conserver."
})

MESSAGES.update({"No keys bound": "Aucune touche définie"})

# Reviewed local-player controls.
MESSAGES.update({
    "Second keyboard player: choose \"Two on the keyboard\" above.": "Deuxième joueur au clavier : choisissez « Deux au clavier » ci-dessus.",
    "Keyboard, player {n}": "Clavier, joueur {n}",
    "not used in this setup": "inutilisé dans cette configuration",
    "Only the controller assigned to player {n}": "Uniquement la manette du joueur {n}",
    "arrow keys": "touches fléchées",
    "number pad {keys} (Num Lock on)": "pavé numérique {keys} (Verr Num activé)",
    "Space": "Espace",
    "Backspace": "Retour arrière",
    "Up arrow": "Flèche haut",
    "Left arrow": "Flèche gauche",
    "Down arrow": "Flèche bas",
    "Right arrow": "Flèche droite",
    "none": "aucune",
    "Player {n}: {directions} and {attacks}. Start: {start}; Select: {select}.": "Joueur {n} : {directions} et {attacks}. Start : {start} ; Select : {select}.",
    "Controllers are not used in this setup.": "Les manettes sont inutilisées dans cette configuration.",
    "One player gives you your old keys back.": "« Un joueur » rétablit vos anciennes touches.",
    "Xbox controllers": "manettes Xbox",
    "DirectInput controllers": "manettes DirectInput",
    "PlayStation controllers read directly": "manettes PlayStation lues directement",
    "Not read: {controllers}. To enable them, set {setting} = 1 in controls.ini.": "Non lus : {controllers}. Pour les activer, définissez {setting} = 1 dans controls.ini.",
    "A controller assigned to player {player} is now assigned automatically so the first two players can use it.": "Une manette du joueur {player} est désormais attribuée automatiquement pour que les deux premiers joueurs puissent l’utiliser.",
    "Left stick, 8-way d-pad: a hitbox or stick in left-stick mode sends the direction as a stick; the game then reads it as d-pad presses. Left+Right (or Up+Down) at once happens on keyboards and hitboxes; the game cannot take both. These settings follow the controller when you swap players.": "Stick gauche, croix à 8 directions : une hitbox ou un stick en mode stick transmet la direction comme un stick ; le jeu la lit comme des pressions de croix. Gauche+Droite (ou Haut+Bas) simultanés arrivent sur les claviers et hitboxes ; le jeu ne prend pas les deux. Ces réglages suivent la manette quand vous échangez les joueurs.",
})

MESSAGES.update({"number pad {keys}": "pavé numérique {keys}"})

# BUILD GAME: package selection, key refresh and decrypt diagnostics.
MESSAGES.update({
    "Choose your game package (.pkg) and its license (.rap) first. Both come from your own PSN purchase; T5DR Online does not contain the game.":
        "Choisis d'abord le paquet du jeu (.pkg) et sa licence (.rap). Ils proviennent tous deux de ton propre achat sur le PSN ; T5DR Online ne contient pas le jeu.",
    'Decrypting the game program failed (see the log above). The package has the right size. Tick "Redo every step" and press BUILD GAME again. If it fails again, the license file (.rap) or the key data does not fit: press "Report a problem".':
        'Le déchiffrement du programme du jeu a échoué (voir le journal ci-dessus). Le paquet a la bonne taille. Coche « Refaire toutes les étapes » et appuie de nouveau sur BUILD GAME. Si cela échoue encore, la licence (.rap) ou les données de clés ne correspondent pas : appuie sur « Signaler un problème ».',
    "Could not download the public PS3 key data from raw.githubusercontent.com (needed once, a few KB), even after 3 tries. Some internet providers and security programs block this host. Check your internet connection or firewall and press BUILD GAME again.":
        "Impossible de télécharger les données publiques de clés PS3 depuis raw.githubusercontent.com après 3 essais (nécessaires une seule fois, quelques Ko). Certains fournisseurs d'accès et logiciels de sécurité bloquent cet hôte. Vérifie ta connexion ou ton pare-feu, puis appuie à nouveau sur BUILD GAME.",
    "Windows could not verify the certificate of raw.githubusercontent.com: run Windows Update, check the PC's date and time, or turn off HTTPS scanning in the antivirus program, then press BUILD GAME again.":
        "Windows n'a pas pu vérifier le certificat de raw.githubusercontent.com : lance Windows Update, vérifie la date et l'heure du PC ou désactive l'analyse HTTPS de l'antivirus. Puis appuie à nouveau sur BUILD GAME.",
    "Could not update the public PS3 key data; keeping the existing file for this package.":
        "Impossible de mettre à jour les données publiques de clés PS3 ; le fichier existant est conservé pour ce paquet.",
})

MESSAGES.update({"There is no free group of keyboard keys. Change the existing keys below, then try again.": "Aucun groupe de touches n’est libre. Modifiez les touches existantes ci-dessous, puis réessayez."})

# Controller-reader review: player-facing guidance.
MESSAGES.update({
    "Online only one of you can play: the game follows the keys or the controller pressed last. Leave the other one alone during an online match.": "En ligne, un seul de vous peut jouer : le jeu suit les touches ou la manette utilisées en dernier. Ne touchez pas à l'autre pendant un match en ligne.",
    "Your old keys are back: arrow keys and A S Z X. Start: Enter; Select: Tab.": "Vos anciennes touches sont rétablies : flèches et A S Z X. Start : Entrée ; Select : Tab.",
    "Controller navigation is disabled by T5_PAD_NAV=0.": "La navigation à la manette est désactivée par T5_PAD_NAV=0."
})
