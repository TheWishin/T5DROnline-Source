"""Korean texts for the launcher and the Online tab (t5lobby/i18n.py).

English text -> Korean text. The English text is the key, exactly as written in t("...") / N_("...");
the Korean one keeps the same {placeholders}. Polite, short UI Korean (합니다 / 하세요) with the words
Tekken players use (왼손 / 오른손 / 왼발 / 오른발, 전적, 주캐). Names from the game and the lobby stay as
they are: Quick Match, Ranked, BUILD GAME, Rematch, Rollback, the character and rank names.

Machine-assisted translation: corrections from players are welcome (docs/ONLINE.md "Languages").
Same keys and groups as i18n_de.py; tests/test_i18n.py and tools/i18n_extract.py check every catalog.
"""

MESSAGES = {
    "This is not a defect of T5DR Online.":
        "T5DR Online의 결함이 아닙니다.",
    "This is a connection problem on this PC or its network.":
        "이 PC 또는 네트워크의 연결 문제입니다.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; the package is missing.":
        "BUILD GAME에는 본인이 소유한 게임의 패키지(.pkg)와 라이선스(.rap)가 필요한데 패키지가 없습니다.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; the license is missing.":
        "BUILD GAME에는 본인이 소유한 게임의 패키지(.pkg)와 라이선스(.rap)가 필요한데 라이선스가 없습니다.",
    "BUILD GAME needs the package (.pkg) and its license (.rap) from your own copy; both are missing.":
        "BUILD GAME에는 본인이 소유한 게임의 패키지(.pkg)와 라이선스(.rap)가 필요한데 둘 다 없습니다.",
    "T5DR Online does not include these files and the developer cannot send them.":
        "T5DR Online에는 이 파일들이 포함되어 있지 않으며 개발자도 보내 드릴 수 없습니다.",
    "Choose both files on the Build tab; a report is not needed for this.":
        "문제를 보고할 필요 없이 빌드 탭에서 두 파일을 모두 선택하세요.",
    "The chosen .rap is not a valid 16-byte license file.":
        "선택한 .rap은 올바른 16바이트 라이선스 파일이 아닙니다.",
    "Choose the license (.rap) from your own copy on the Build tab.":
        "빌드 탭에서 본인이 소유한 게임의 라이선스(.rap)를 선택하세요.",
    "The chosen game version or edition cannot be built by this port.":
        "선택한 게임 버전이나 에디션은 이 포트에서 빌드할 수 없습니다.",
    "Check the supported editions on the Build tab and choose a supported copy you own.":
        "빌드 탭에서 지원하는 에디션을 확인하고 본인이 소유한 지원 대상 게임을 선택하세요.",
    "The build could not download key data from raw.githubusercontent.com.":
        "빌드 중 raw.githubusercontent.com에서 키 데이터를 다운로드하지 못했습니다.",
    "Some networks block this host; try again later or on another network.":
        "일부 네트워크에서는 이 호스트를 차단합니다. 나중에 다시 시도하거나 다른 네트워크를 이용하세요.",
    "What happened?": "어떤 일이 있었나요?",
    "Please describe what happened before sending this report.":
        "보고서를 보내기 전에 어떤 일이 있었는지 적어 주세요.",
    "Please write one sentence about what happened, in any language. Press Send again to send it without.":
        "어떤 일이 있었는지 한 문장으로 적어 주세요. 어떤 언어든 괜찮습니다. 내용 없이 보내려면 보내기를 다시 누르세요.",
    "Press Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 to {folder}. "
    "Includes game sound only. Disabled while power saving is on. Windows only.":
        "Ctrl+F10을 누르거나 SELECT + R3를 1초 동안 누르면 {folder}에 MP4를 저장합니다. 게임 소리만 포함합니다. 절전 모드에서는 비활성화됩니다. Windows 전용입니다.",
    "RecompLauncher updates this copy":
        "RecompLauncher에서 이 사본을 업데이트합니다",
    "Use the login saved on this PC for {name} on {server} in this copy?":
        "이 PC에 저장된 {server} 서버의 {name} 로그인 정보를 이 사본에서도 사용할까요?",
    "Save report in the reports folder":
        "reports 폴더에 보고서 저장",
    "The zip with your logs and settings will be saved in {folder}.":
        "로그와 설정이 담긴 ZIP 파일은 {folder}에 저장됩니다.",
    "Arcade Mode with the Tekken 5 stages":
        "Arcade 모드에서 Tekken 5 스테이지 사용",
    "Auto": '자동',
    'Auto: as the game does it (the European version vibrates, the US version does not). Xbox controllers only.':
        '자동: 게임의 원래 동작을 따릅니다 (유럽판은 진동하고 미국판은 진동하지 않습니다). Xbox 컨트롤러만 지원합니다.',
    "Controller vibration": "컨트롤러 진동",
    "Weak": "약하게",
    "Normal": "보통",
    "OpenRecomp-FGC is open: you can be online in one launcher at a time.":
        "OpenRecomp-FGC가 열려 있습니다. 한 번에 하나의 런처에서만 온라인으로 접속할 수 있습니다.",
    "Search stopped because the game is running in another launcher. You are still logged in.":
        "다른 런처에서 게임이 실행 중이므로 검색을 중지했습니다. 로그인은 유지됩니다.",
    "{count} other player(s) are searching with a different build":
        "다른 빌드로 검색 중인 다른 플레이어가 {count}명 있습니다",
    'T5DR Online {latest} is out. Update the launcher (it offers the update when it starts, or press "Check for updates").':
        'T5DR Online {latest} 버전이 출시되었습니다. 런처를 업데이트하세요(시작할 때 업데이트를 안내하며, 또는 "업데이트 확인"을 누르세요).',
    "{gpu}: graphics device lost": "{gpu}: 그래픽 장치 연결 끊김",
    "Game log: {gpu} was selected and the graphics device was lost.":
        "게임 로그: {gpu}이(가) 선택되었고 그래픽 장치 연결이 끊겼습니다.",
    "{gpu} lost the graphics device (exit code 12). Close GPU-heavy programs and overlays, and choose Lowest (0.5x) Internal resolution. If this PC has another GPU, select it for t5dr.exe in Windows Graphics settings. A newer Intel driver does not help: since 2021 Intel's drivers switch DirectX 12 off for this chip. These steps may not fix it. If it still fails, click Report a problem and send the report to the maintainer.":
        "{gpu}의 그래픽 장치 연결이 끊겼습니다(종료 코드 12). GPU 사용량이 많은 프로그램과 오버레이를 닫고 내부 해상도를 최저(0.5x)로 선택하세요. 다른 GPU가 있다면 Windows 그래픽 설정에서 t5dr.exe에 사용하도록 선택하세요. 더 새로운 Intel 드라이버는 도움이 되지 않습니다. 2021년 이후의 Intel 드라이버는 이 칩의 DirectX 12를 끕니다. 이 방법으로 해결되지 않을 수도 있습니다. 계속 실패하면 문제 신고를 눌러 관리자에게 보고서를 보내세요.",
    "private messages are unavailable": "개인 메시지를 사용할 수 없습니다",
    "private messages: slow down": "개인 메시지: 잠시 기다려 주세요",
    "write a private message first": "먼저 개인 메시지를 입력하세요",
    "muted is a boolean": "muted는 참 또는 거짓이어야 합니다",
    "the private mute list is full": "개인 메시지 음소거 목록이 가득 찼습니다",
    "private reports: slow down": "개인 신고: 잠시 기다려 주세요",
    "choose between 1 and 5 private message lines": "개인 메시지 줄을 1개에서 5개까지 선택하세요",
    "these private message lines cannot be verified; reconnect and try new lines":
        "이 개인 메시지 줄을 확인할 수 없습니다. 다시 연결한 후 새 줄로 시도하세요",
    # Private chat.
    "Private messages": "개인 메시지",
    "Private messages ({count})": "개인 메시지 ({count})",
    "Message player": "메시지 보내기",
    "Private messages are relayed, not saved by the server. Only lines you select are sent with a report.":
        "서버는 개인 메시지를 전달하며 저장하지 않습니다. 신고할 때 선택한 줄만 전송됩니다.",
    "Message {name}": "{name}에게 메시지",
    "Report selected lines": "선택한 줄 신고",
    "Select up to {count} lines to report.": "신고할 줄을 최대 {count}개 선택하세요.",
    "Send selected lines to moderators?": "선택한 줄을 운영진에게 보내시겠습니까?",
    "Report sent to moderators.": "운영진에게 신고를 보냈습니다.",
    "Private chat is unavailable on this server.": "이 서버에서는 개인 채팅을 사용할 수 없습니다.",
    "Private messages are kept only until you log out or close the launcher.":
        "개인 메시지는 로그아웃하거나 런처를 닫을 때까지만 유지됩니다.",
    "Block {name}? This also leaves any running match against them.":
        "{name}을(를) 차단하시겠습니까? 이 상대와 진행 중인 대전에서도 나갑니다.",
    "DEV": "DEV",
    "Mention a player with @name; press Tab to complete.": "@name으로 플레이어를 멘션하세요. Tab 키로 이름을 자동 완성할 수 있습니다.",
    # ---- lobby/t5lobby/tk_ranked_chars.py and its profile column headings (1.2.0)
    "Ranked by character": "캐릭터별 Ranked 기록",
    "No ranked games played.": "아직 플레이한 Ranked 게임이 없습니다.",
    "Games": "게임 수",
    "Losses": "패배",
    "Draws": "무승부",
    # Simultaneous room tables (1.2.0)
    "mode is line or tables": "모드는 line 또는 tables입니다",
    "table is 1 to {count}": "대전대는 1부터 {count}까지입니다",
    "simultaneous room tables need a newer launcher; update it": "여러 대전대를 이용하려면 최신 런처가 필요합니다. 업데이트하세요",
    "simultaneous room tables are casual and cannot be training rooms": "여러 대전대는 캐주얼 전용이며 트레이닝 방으로 사용할 수 없습니다",
    "this room does not have simultaneous tables": "이 방에는 동시 진행 대전대가 없습니다",
    "choose two different players for the table": "대전대에 서로 다른 플레이어 두 명을 선택하세요",
    "choose available players and an idle table": "대전 가능한 플레이어와 빈 대전대를 선택하세요",
    "you cannot pair these players": "이 플레이어끼리는 대전할 수 없습니다",
    "One match, taking turns": "한 경기씩 돌아가며 대전",
    "Several matches at once": "여러 경기 동시 진행",
    "Room format:": "방 형식:",
    "Tables...": "대전대...",
    "Room tables": "방의 대전대",
    "Table {table}: {players}": "대전대 {table}: {players}",
    "Empty table": "빈 대전대",
    "Available: {names}": "대전 가능: {names}",
    "Away: {names}": "자리 비움: {names}",
    "Table:": "대전대:",
    "Player 1:": "플레이어 1:",
    "Player 2:": "플레이어 2:",
    "Set pair": "대진 지정",
    "Watch table": "대전대 관전",
    "Select two different available players.": "대전 가능한 서로 다른 플레이어 두 명을 선택하세요.",
    "Select a table.": "대전대를 선택하세요.",
    "Available to play": "대전 참가",
    "You are away until you press Available to play.": "대전 참가를 누를 때까지 자리 비움 상태입니다.",
    "You are available for a free table.": "빈 대전대에서 대전할 수 있습니다.",
    "this server has no simultaneous room tables": "이 서버는 방 안에서 여러 대전대를 동시에 지원하지 않습니다",
    # Casual first-to sets (1.2.0)
    "the casual set goes on by itself": "캐주얼 세트는 자동으로 계속됩니다",
    "FT{wins}": "FT{wins}",
    "Casual sets:": "캐주얼 세트:",
    "First to:": "목표 승수:",
    "Older launchers play single games.": "이전 런처는 단판으로 진행합니다.",
    "Casual set": "캐주얼 세트",
    "Casual set vs {name}": "{name}님과 캐주얼 세트",
    "CASUAL SET · FT{wins}": "캐주얼 세트 · FT{wins}",
    "Leave set": "세트 나가기",
    "Leave the casual set": "캐주얼 세트 나가기",
    "Leave this casual set?\n\nCompleted games keep their results. No set penalty or rating change.": "이 캐주얼 세트에서 나가시겠습니까?\n\n완료된 게임의 결과는 유지됩니다. 세트 페널티나 레이팅 변동은 없습니다.",
    "The casual set ended {mine}-{theirs}. Completed games keep their results; no rating change.": "캐주얼 세트가 {mine}-{theirs}로 종료되었습니다. 완료된 게임의 결과는 유지되며 레이팅은 변하지 않습니다.",
    "first_to: 1, 2, 3, 5 or 10": "first_to: 1, 2, 3, 5 또는 10",
    # ---- launcher/controls_edit.py
    "Removed {sources} from your buttons: that is L2 / R2 at rest on a PlayStation pad, so the game held them all the time. Save to keep this.":
        "버튼에서 {sources}을(를) 뺐습니다: PlayStation 패드에서 L2 / R2를 놓은 상태라 게임이 계속 누른 것으로 처리했습니다. 유지하려면 저장하세요.",
    "Attack buttons": "공격 버튼",
    "Several buttons with one press (macros)": "한 번에 여러 버튼 (매크로)",
    "Start, Select and the other buttons": "Start, Select 및 기타 버튼",
    "Directions": "방향",
    "1 (Left Punch)": "1 (왼손)",
    "2 (Right Punch)": "2 (오른손)",
    "3 (Left Kick)": "3 (왼발)",
    "4 (Right Kick)": "4 (오른발)",
    "Select": "Select",
    "Start / pause": "Start / 일시정지",
    "Down": "아래",
    "Left": "왼쪽",
    "Up": "위",
    "Right": "오른쪽",
    "PlayStation pad, default": "PlayStation 패드, 기본",
    "Xbox pad, default": "Xbox 패드, 기본",
    "X Y A B are 1 2 3 4; bumpers and triggers are L1 R1 L2 R2.":
        "X Y A B가 1 2 3 4, 범퍼와 트리거가 L1 R1 L2 R2입니다.",
    "Square Triangle Cross Circle are 1 2 3 4 (DualShock 4, DualSense and most "
    "PS3/PS4-mode sticks).":
        "네모 세모 엑스 동그라미가 1 2 3 4입니다 (DualShock 4, DualSense, PS3/PS4 모드 스틱 대부분).",
    "Switch pad, default": "Switch 패드, 기본",
    "Y X B A are 1 2 3 4 (Switch Pro controller, sticks in Switch mode).":
        "Y X B A가 1 2 3 4입니다 (Switch Pro 컨트롤러, Switch 모드 스틱).",
    "Xbox-style pad (generic)": "Xbox 스타일 패드 (일반)",
    "A B X Y buttons and LB RB, for Xbox-like pads that Windows does not give to XInput.":
        "A B X Y 버튼과 LB RB. Windows가 XInput으로 넘기지 않는 Xbox 계열 패드용입니다.",
    "8-button stick (Vewlix layout)": "8버튼 스틱 (Vewlix 배열)",
    "Top row 1 2 [1+2] [1+3], bottom row 3 4 [3+4] [2+4]: X Y RB LB over A B RT LT.":
        "윗줄 1 2 [1+2] [1+3], 아랫줄 3 4 [3+4] [2+4]: 위 X Y RB LB, 아래 A B RT LT.",
    "Top row 1 2 [1+2] [1+3], bottom row 3 4 [3+4] [2+4]: B1 B4 B6 B5 over B2 B3 B8 B7.":
        "윗줄 1 2 [1+2] [1+3], 아랫줄 3 4 [3+4] [2+4]: 위 B1 B4 B6 B5, 아래 B2 B3 B8 B7.",
    "6-button stick (Noir / Sega Astro)": "6버튼 스틱 (Noir / Sega Astro)",
    "Top row 1 2 [1+2], bottom row 3 4 [3+4]: X Y RB over A B RT. LB and LT stay L1 and "
    "L2.":
        "윗줄 1 2 [1+2], 아랫줄 3 4 [3+4]: 위 X Y RB, 아래 A B RT. LB와 LT는 L1, L2 그대로입니다.",
    "Top row 1 2 [1+2], bottom row 3 4 [3+4]: B1 B4 B6 over B2 B3 B8. B5 and B7 stay L1 "
    "and L2.":
        "윗줄 1 2 [1+2], 아랫줄 3 4 [3+4]: 위 B1 B4 B6, 아래 B2 B3 B8. B5와 B7은 L1, L2 그대로입니다.",
    "Hitbox": "Hitbox",
    "The 8-button layout above. Directions come from the d-pad or the left stick, which "
    "is read as 8-way d-pad presses; left+right (up+down) at once cancel.":
        "위의 8버튼 배열입니다. 방향은 방향 패드나 왼쪽 스틱에서 오며, 8방향 방향 패드 입력으로 읽힙니다. 왼쪽+오른쪽"
        "(위+아래) 동시 입력은 상쇄됩니다.",
    "The 8-button layout above. Directions come from the hat or the left stick, which is "
    "read as 8-way d-pad presses; left+right (up+down) at once cancel.":
        "위의 8버튼 배열입니다. 방향은 햇 스위치나 왼쪽 스틱에서 오며, 8방향 방향 패드 입력으로 읽힙니다. 왼쪽+오른쪽"
        "(위+아래) 동시 입력은 상쇄됩니다.",
    "The file has {n} settings; the game reads at most {max}.":
        "파일에 설정이 {n}개 있습니다. 게임은 최대 {max}개까지 읽습니다.",
    "The file has {n} sections; the game reads at most {max}.":
        "파일에 섹션이 {n}개 있습니다. 게임은 최대 {max}개까지 읽습니다.",
    "Changed lines of {sections} that would have overridden this ({what}).":
        "이 설정을 덮어썼을 {sections}의 줄을 바꿨습니다 ({what}).",
    "Lines of your file in other sections still change some buttons.":
        "파일의 다른 섹션에 있는 줄이 아직 일부 버튼을 바꿉니다.",
    "Other lines in your file ({sections}) still change this layout.":
        "파일의 다른 줄({sections})이 아직 이 배열을 바꿉니다.",
    "{n} lines removed.": "{n}줄을 삭제했습니다.",
    # ---- launcher/controls_ui.py
    "DirectInput controller": "DirectInput 컨트롤러",
    "Xbox pad (XInput)": "Xbox 패드 (XInput)",
    "PlayStation pad, read directly": "PlayStation 패드 (직접 읽기)",
    "Arrows move; A S on top are 1 2, Z X below are 3 4. Q W are L1 R1, 1 2 are L2 R2, Enter is Start, Tab is Select.": "화살표로 이동. 위의 A S가 1 2, 아래 Z X가 3 4. Q W가 L1 R1, 1 2가 L2 R2, Enter가 Start, Tab이 Select.",
    "Arrows move; number pad 4 5 are 1 2, 1 2 are 3 4, 6 is 1+2, 3 is 3+4 (Num Lock on).": "화살표로 이동. 숫자 패드 4 5가 1 2, 1 2가 3 4, 6이 1+2, 3이 3+4 (Num Lock 켜기).",
    "Esc (leaves the game)": "Esc (게임 종료)",
    "F11 (fullscreen)": "F11 (전체 화면)",
    "F2 (training overlay)": "F2 (트레이닝 표시)",
    "Keyboard, second player": "키보드, 두 번째 플레이어",
    "Keyboard: WASD and U I J K": "키보드: WASD와 U I J K",
    "Keyboard: arrows and A S Z X": "키보드: 화살표와 A S Z X",
    "Keyboard: arrows and number pad": "키보드: 화살표와 숫자 패드",
    'Keyboard: pick a game button, then Set selected (or double-click it) and press the key. Esc stops. The game reads the keyboard while its window has the focus.': '키보드: 게임 버튼을 고른 뒤 "선택한 버튼 설정"(또는 더블 클릭)을 누르고 키를 누르세요. Esc로 중지합니다. 게임은 창에 포커스가 있을 때 키보드를 읽습니다.',
    "Press only that one key. Esc stops.": "그 키 하나만 누르세요. Esc로 중지합니다.",
    "Press the key for {button}...": "{button}에 쓸 키를 누르세요...",
    "W A S D move; U I are 1 2, J K are 3 4, O is 1+2, L is 3+4. Y P are L1 R1, H and ; are L2 R2, Enter is Start, Backspace is Select.": "W A S D로 이동. U I가 1 2, J K가 3 4, O가 1+2, L이 3+4. Y P가 L1 R1, H와 ;가 L2 R2, Enter가 Start, Backspace가 Select.",
    "{key} is the game's own key; press another one.": '{key}은(는) 게임 자체가 쓰는 키입니다. 다른 키를 누르세요.',
    "{source} is also {other} for the second keyboard player.": "{source}은(는) 두 번째 키보드 플레이어에게는 {other}이기도 합니다.",
    "Controls - T5DR Online": "조작 설정 - T5DR Online",
    "Press a button on a controller to pick it, then set its buttons. The game reads the "
    "file when it starts.":
        "컨트롤러의 버튼을 눌러 선택한 다음 버튼을 설정하세요. 게임은 시작할 때 파일을 읽습니다.",
    "Controllers": "컨트롤러",
    "Player": "플레이어",
    "Controller": "컨트롤러",
    "Pressed now": "지금 누름",
    "Move through this window with the controller": "컨트롤러로 이 창 조작",
    "Buttons": "버튼",
    "Game button": "게임 버튼",
    "Controller button": "컨트롤러 버튼",
    "Set up all buttons": "모든 버튼 설정",
    "Set up directions": "방향 설정",
    "Set selected": "선택한 버튼 설정",
    "Clear": "지우기",
    "Layout": "배열",
    "Use this layout": "이 배열 사용",
    "Reset to defaults": "기본값으로 초기화",
    "Your changes apply to": "변경 사항 적용 대상",
    "Player and directions": "플레이어와 방향",
    "Automatic": "자동",
    "Player 1": "플레이어 1",
    "Player 2": "플레이어 2",
    "8-way d-pad": "8방향 방향 패드",
    "Analog stick": "아날로그 스틱",
    "Both cancel (neutral)": "둘 다 상쇄 (중립)",
    "Up wins (Up+Down is Up)": "위 우선 (위+아래는 위)",
    "Last direction wins": "마지막 입력 우선",
    "Pass both through": "둘 다 전달",
    "This controller is": "이 컨트롤러는",
    "Left stick": "왼쪽 스틱",
    "Opposite directions": "반대 방향 동시 입력",
    "Skip": "건너뛰기",
    "Stop": "중지",
    "Save": "저장",
    "Revert": "되돌리기",
    "Close": "닫기",
    "no controller": "컨트롤러 없음",
    "Controllers cannot be read on this PC.": "이 PC에서는 컨트롤러를 읽을 수 없습니다.",
    "No controller found. Plug one in; it shows up here by itself.":
        "컨트롤러가 없습니다. 연결하면 여기에 자동으로 나타납니다.",
    "No controller chosen": "선택한 컨트롤러 없음",
    "This controller model ({vid}:{pid})": "이 컨트롤러 모델 ({vid}:{pid})",
    "This controller model (no USB ID)": "이 컨트롤러 모델 (USB ID 없음)",
    "All DirectInput controllers": "모든 DirectInput 컨트롤러",
    "All Xbox pads (XInput)": "모든 Xbox 패드 (XInput)",
    "no player": "플레이어 없음",
    "player {n}": "플레이어 {n}",
    "yours": "직접 설정",
    "Your own layout": "나만의 배열",
    "Player {n}": "플레이어 {n}",
    "Buttons you set yourself, or a mix. Pick a layout to start from it.":
        "직접 설정한 버튼 또는 혼합입니다. 배열을 고르면 그 배열에서 시작합니다.",
    "On the controller: {up} / {down} choose a button, {accept} sets it, {clear} clears "
    "it, {save} saves, {back} closes. The game reads the file when it starts.":
        "컨트롤러: {up} / {down} 버튼 선택, {accept} 설정, {clear} 지우기, {save} 저장, {back} 닫기. 게임은 시작할 "
        "때 파일을 읽습니다.",
    "(no game button)": "(게임 버튼 없음)",
    "Press a button on a controller first, or pick one in the list.":
        "먼저 컨트롤러의 버튼을 누르거나 목록에서 고르세요.",
    "Press the button for {button}...": "{button}에 쓸 버튼을 누르세요...",
    "Press only that one button on the controller.": "컨트롤러에서 그 버튼 하나만 누르세요.",
    "{n} of {total}.": "{n}/{total}.",
    "Wait a few seconds to skip it.": "건너뛰려면 몇 초 기다리세요.",
    "That was several buttons at once ({sources}). Press one button only.":
        "여러 버튼이 동시에 눌렸습니다 ({sources}). 버튼 하나만 누르세요.",
    "{button}: skipped.": "{button}: 건너뜀.",
    "{button} = {source}.": "{button} = {source}.",
    "{source} was {other}; that one has no button now.": "{source}은(는) {other}였습니다. 이제 그쪽은 버튼이 없습니다.",
    "Stopped.": "중지했습니다.",
    "{button}: cleared.": "{button}: 지움.",
    "Layout: {name}.": "배열: {name}.",
    "Pick a layout in the list first.": "먼저 목록에서 배열을 고르세요.",
    "Put {name} back to the default buttons? Your comments and other settings in "
    "controls.ini stay.":
        "{name}을(를) 기본 버튼으로 되돌릴까요? controls.ini의 주석과 다른 설정은 그대로 남습니다.",
    "The part of the file that is for all {kind} controllers has button lines too. Reset "
    "those as well?":
        "파일에서 모든 {kind} 컨트롤러용 부분에도 버튼 줄이 있습니다. 그것도 초기화할까요?",
    "Reset to the defaults. Save to keep it.": "기본값으로 되돌렸습니다. 유지하려면 저장하세요.",
    "{name} is {player}. Save to keep it.": "{name}은(는) {player}입니다. 유지하려면 저장하세요.",
    "controls.ini changed": "controls.ini 변경됨",
    "controls.ini was changed by something else since this screen opened. Overwrite it "
    "with your settings? (The old file is kept as controls.ini.bak.)":
        "이 화면을 연 뒤 다른 곳에서 controls.ini를 바꿨습니다. 내 설정으로 덮어쓸까요? (이전 파일은 "
        "controls.ini.bak으로 남습니다.)",
    "Could not save: {error}": "저장할 수 없습니다: {error}",
    "Saved {path}. The game reads it when it starts.": "{path}에 저장했습니다. 게임은 시작할 때 읽습니다.",
    "The game that is running keeps its old buttons until you start it again.":
        "실행 중인 게임은 다시 시작할 때까지 이전 버튼을 씁니다.",
    "Changes undone.": "변경 사항을 되돌렸습니다.",
    "There are unsaved changes. Save them first, or close with the mouse.":
        "저장하지 않은 변경 사항이 있습니다. 먼저 저장하거나 마우스로 닫으세요.",
    "Controls": "조작 설정",
    "Save the changes to controls.ini?": "controls.ini에 변경 사항을 저장할까요?",
    # ---- launcher/core.py
    "Auto (laptops, handhelds, integrated graphics)": "자동 (노트북, 휴대용 PC, 내장 그래픽)",
    "On": "켜기",
    "a mobile processor": "모바일 프로세서",
    "battery saver is on": "Windows 배터리 절약 모드가 켜져 있음",
    "the Power saver power plan is on": "전원 관리 옵션 '절전'이 켜져 있음",
    "this PC has a battery (laptop or handheld)": "이 PC에 배터리가 있음 (노트북 또는 휴대용 PC)",
    "Inputs": "입력",
    "Inputs + frame data": "입력 + 프레임 데이터",
    "Auto (Windows language)": "자동 (Windows 언어)",
    "No package chosen.": "선택한 패키지가 없습니다.",
    "File not found.": "파일을 찾을 수 없습니다.",
    "Cannot read the file: {error}": "파일을 읽을 수 없습니다: {error}",
    "This is not a PS3 package (.pkg).": "PS3 패키지(.pkg)가 아닙니다.",
    "{id}  ({size} bytes) -- the supported version": "{id}  ({size}바이트) -- 지원 버전",
    '{id}  ({size} bytes) -- the European version 01.00: it plays offline only and cannot go online (the European Online edition, version 02.00 or 02.01, can).':
        '{id}  ({size} 바이트) -- 유럽판 01.00: 오프라인 전용이며 온라인에 접속할 수 없습니다(유럽판 Online 에디션 02.00 또는 02.01은 가능합니다).',
    "checking the game version inside the package…": "패키지 안의 게임 버전을 확인하는 중…",
    "{id}  ({size} bytes) -- Tekken 5 DR, but not the supported package ({supported}). "
    "The build will most likely refuse it.":
        "{id}  ({size}바이트) -- Tekken 5 DR이지만 지원 패키지({supported})가 아닙니다. 빌드에서 거부될 가능성이 큽니"
        "다.",
    "{id}  ({size} bytes) -- not Tekken 5 DR Online ({title_id}).":
        "{id}  ({size}바이트) -- Tekken 5 DR Online이 아닙니다 ({title_id}).",
    "No license chosen. The .rap is the PSN license of your own purchase (UP0700-NPUB30009_00-...rap): from your PS3's exdata folder or the tool you used to back up your own purchase. The game cannot be built without your own license.":
        '선택한 라이선스가 없습니다. .rap은 직접 구매한 게임의 PSN 라이선스입니다(UP0700-NPUB30009_00-...rap). PS3의 exdata 폴더나 직접 구매한 게임을 백업할 때 쓴 도구에서 얻을 수 있습니다. 본인의 라이선스가 없으면 게임을 빌드할 수 없습니다.',
    "Not a PS3 license: a .rap file is exactly 16 bytes.":
        "PS3 라이선스가 아닙니다. .rap 파일은 정확히 16바이트입니다.",
    "{name} -- matches the supported package": "{name} -- 지원 패키지와 일치",
    "{name} -- matches the package": "{name} -- 패키지와 일치",
    "{name} -- the name does not match the package's content ID; it may be the wrong "
    "license.":
        "{name} -- 이름이 패키지의 콘텐츠 ID와 맞지 않습니다. 잘못된 라이선스일 수 있습니다.",
    "The output folder": "출력 폴더",
    "This folder": "이 폴더",
    "{label} has a long path ({bytes} bytes). Windows allows only {max} characters for a "
    "file path, and the build writes files about {room} characters deeper. Move the "
    "folder to a short path, for example {example}.":
        "{label}의 경로가 깁니다 ({bytes}바이트). Windows는 파일 경로에 {max}자까지만 허용하는데, 빌드는 약 {room}자 "
        "더 깊은 곳에 파일을 씁니다. 폴더를 짧은 경로로 옮기세요. 예: {example}",
    "This folder is inside OneDrive. OneDrive would upload about 1 GB of game data and "
    "can lock files while the game is built. Move the folder out of OneDrive, for "
    "example to {example}.":
        "이 폴더는 OneDrive 안에 있습니다. OneDrive가 게임 데이터 약 1GB를 업로드하고, 게임을 빌드하는 동안 파일을 "
        "잠글 수 있습니다. 폴더를 OneDrive 밖으로 옮기세요. 예: {example}",
    "This folder is in Program Files, where Windows does not let programs write. Move it "
    "to a folder of your own, for example {example}.":
        "이 폴더는 Program Files 안에 있어서 Windows가 프로그램의 쓰기를 막습니다. 내 폴더로 옮기세요. 예: {example}",
    "Windows does not let the launcher write into this folder. Move it to a folder of "
    "your own, for example {example}.":
        "Windows가 런처의 이 폴더 쓰기를 막습니다. 내 폴더로 옮기세요. 예: {example}",
    "This folder is on a network share. Building and playing from there is slow and was "
    "not tested; copy it to a local drive.":
        "이 폴더는 네트워크 공유에 있습니다. 거기서 빌드하고 플레이하면 느리고, 테스트도 되지 않았습니다. 로컬 드라이"
        "브로 복사하세요.",
    "The last build was not finished. Click BUILD GAME: it continues with what is already there.":
        "지난번 빌드가 끝나지 않았습니다. BUILD GAME을 누르면 이미 된 부분부터 이어서 합니다.",
    "The game is not built yet. Open the Build tab, choose your .pkg and .rap, press "
    "BUILD GAME.":
        "게임이 아직 빌드되지 않았습니다. 빌드 탭을 열고 .pkg와 .rap를 고른 뒤 BUILD GAME을 누르세요.",
    "t5dr.exe is there but the game data is missing. Build again.":
        "t5dr.exe는 있지만 게임 데이터가 없습니다. 다시 빌드하세요.",
    "The decrypted program has SHA-1 {sha}..., not the supported version. Build again "
    "from the supported package.":
        "복호화된 프로그램의 SHA-1이 {sha}...로 지원 버전이 아닙니다. 지원 패키지로 다시 빌드하세요.",
    "Build the game once (about 2 minutes): this version of the launcher changes the "
    "game code. Click BUILD GAME. Your unpacked game and saves are kept; only the code "
    "is translated and compiled again.":
        "게임을 한 번 빌드하세요 (약 2분): 이 버전의 런처는 게임 코드를 바꿉니다. BUILD GAME을 클릭하세요. 압축을 푼 "
        "게임과 세이브는 그대로 두고, 코드만 다시 변환하고 컴파일합니다.",
    "Ready: {title_id} v{version}, program SHA-1 {sha}... verified, built {when}.":
        "준비 완료: {title_id} v{version}, 프로그램 SHA-1 {sha}... 확인됨, 빌드 {when}.",
    "Check & decrypt": "확인 및 복호화",
    "Key data": "키 데이터",
    "Recompiler": "리컴파일러",
    "Unpack": "압축 풀기",
    "Compile": "컴파일",
    "Game files": "게임 파일",
    "Sound core": "사운드 코어",
    "Shaders": "셰이더",
    "Translate code": "코드 변환",
    "The translation step has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
    "working. If nothing changes, close other programs, press Cancel and then BUILD GAME again; build.log "
    "has the details.":
        "'코드 변환' 단계가 {minutes}분 동안 아무것도 출력하지 않았습니다. 느리거나 바쁜 PC에서는 아직 작업 중일 수 "
        "있습니다. 변화가 없으면 다른 프로그램을 닫고 취소를 누른 뒤 BUILD GAME을 다시 누르세요. 자세한 내용은 "
        "build.log에 있습니다.",
    "The graphics card stopped working for the game (the driver crashed, was reset or "
    "updated). Start the game again. If it happens again, update the graphics driver.":
        "그래픽 카드가 게임에서 작동을 멈췄습니다 (드라이버가 충돌했거나 재설정 또는 업데이트됨). 게임을 다시 시작하세"
        "요. 또 그러면 그래픽 드라이버를 업데이트하세요.",
    "This PC's graphics card or driver cannot run Direct3D 12. Install the newest "
    "graphics driver from AMD, Intel or NVIDIA.":
        "이 PC의 그래픽 카드나 드라이버가 Direct3D 12를 실행할 수 없습니다. AMD, Intel 또는 NVIDIA의 최신 그래픽 드라"
        "이버를 설치하세요.",
    "This processor is too old for the game: it lacks the SSE4.1 instructions "
    "(processors from about 2008 on have them).":
        "이 프로세서는 게임을 돌리기에 너무 오래되었습니다. SSE4.1 명령어가 없습니다 (대략 2008년 이후 프로세서에는 "
        "있습니다).",
    "The game was built on a PC with a newer processor (AVX2). Press BUILD GAME to build "
    "it again for this PC; your saves are kept.":
        "게임이 더 새로운 프로세서(AVX2)를 가진 PC에서 빌드되었습니다. BUILD GAME을 눌러 이 PC용으로 다시 빌드하세요"
        ". 세이브는 그대로 남습니다.",
    "t5dr_game.dll could not be loaded (missing or blocked). Press BUILD GAME again, and "
    "look in the antivirus quarantine.":
        "t5dr_game.dll을 불러올 수 없습니다 (없거나 차단됨). BUILD GAME을 다시 누르고 백신 프로그램의 격리 목록을 확인"
        "하세요.",
    "The game could not get back to character select after the last match and closed "
    "itself. It starts again for your next match.":
        "지난 매치 후 게임이 캐릭터 선택으로 돌아가지 못해 스스로 종료했습니다. 다음 매치 때 다시 시작합니다.",
    "The game stopped after a crash (exit code {code}). The game log has the details.":
        "게임이 충돌로 종료되었습니다 (종료 코드 {code}). 자세한 내용은 게임 로그에 있습니다.",
    "The game stopped (exit code {code}). The game log has the details.":
        "게임이 종료되었습니다 (종료 코드 {code}). 자세한 내용은 게임 로그에 있습니다.",
    "t5dr.exe is not built yet": "t5dr.exe가 아직 빌드되지 않았습니다",
    "Lowest (0.5x)": "최저 (0.5x)",
    "Lower (0.75x)": "낮음 (0.75x)",
    "Native (720p)": "네이티브 (720p)",
    "1080p (1.5x)": "1080p (1.5x)",
    "1440p (2x)": "1440p (2x)",
    "4K (3x)": "4K (3x)",
    "The 3D scene at half size (a quarter of its pixels); HUD and text stay sharp. "
    "For integrated graphics and old laptops.":
        "3D 장면을 절반 크기로 그립니다 (픽셀 수 1/4). HUD와 글자는 선명하게 유지됩니다. 내장 그래픽과 오래된 노트북용"
        ".",
    "The 3D scene at 3/4 size (about half of its pixels); HUD and text stay sharp. "
    "For weak graphics cards.":
        "3D 장면을 3/4 크기로 그립니다 (픽셀 수 약 절반). HUD와 글자는 선명하게 유지됩니다. 성능이 낮은 그래픽 카드용"
        ".",
    "The PS3's 1280 x 720. Light on any graphics card; the picture is scaled to your window.":
        "PS3와 같은 1280 x 720. 어떤 그래픽 카드에도 가볍고, 화면은 창 크기에 맞게 늘어납니다.",
    "1920 x 1080: 2.25x the pixels of Native. Sharp on Full HD screens. "
    "If fights drop below 60 fps, go one step down.":
        "1920 x 1080: 네이티브의 2.25배 픽셀. Full HD 화면에서 선명합니다. 대전이 60fps 아래로 떨어지면 한 단계 낮추세"
        "요.",
    "2560 x 1440: 4x the pixels of Native. For strong graphics cards. "
    "If fights drop below 60 fps, go one step down.":
        "2560 x 1440: 네이티브의 4배 픽셀. 고성능 그래픽 카드용. 대전이 60fps 아래로 떨어지면 한 단계 낮추세요.",
    "3840 x 2160: 9x the pixels of Native. For very strong graphics cards "
    "(an RTX 3090 needs 1-2 ms of a 16.7 ms frame). If fights drop below 60 fps, go one step down.":
        "3840 x 2160: 네이티브의 9배 픽셀. 매우 강력한 그래픽 카드용 (RTX 3090은 16.7ms 프레임 중 1-2ms 사용). 대전이"
        " 60fps 아래로 떨어지면 한 단계 낮추세요.",
    "Auto (by ping)": "자동 (핑 기준)",
    "Window, 1280 x 720 (native; larger with Windows display scaling)":
        "창, 1280 x 720 (네이티브, Windows 배율에 따라 커짐)",
    "Window, 1920 x 1080": "창, 1920 x 1080",
    "Window, 2560 x 1440": "창, 2560 x 1440",
    "Maximized window": "최대화된 창",
    "Borderless fullscreen (Alt+Enter or F11 switches in the game)":
        "테두리 없는 전체 화면 (게임에서 Alt+Enter 또는 F11로 전환)",
    # Display: own window size, Picture format (ps3recomp patch 0107)
    'pixels': '픽셀',
    'Window, my own size:':
        '창, 직접 정한 크기:',
    'Width {wmin}-{wmax} and height {hmin}-{hmax}, whole numbers. Until then the game uses {w} x {h}.':
        '너비 {wmin}-{wmax}, 높이 {hmin}-{hmax}의 정수로 입력하세요. 그때까지 게임은 {w} x {h}를 사용합니다.',
    'Picture format':
        '화면 비율',
    'Whole picture (16:9, black bars on other screens; default)':
        '전체 화면 표시 (16:9, 다른 화면에서는 검은 띠; 기본)',
    'Fill the screen (no bars; cuts the left and right edges)':
        '화면 채우기 (검은 띠 없음; 왼쪽과 오른쪽 가장자리가 잘림)',
    'Stretch to the screen (no bars; fighters look wider)':
        '화면에 맞게 늘이기 (검은 띠 없음; 캐릭터가 넓어 보임)',
    '4:3 (the middle of the picture; the sides are cut off)':
        '4:3 (화면 가운데, 왼쪽과 오른쪽은 잘림)',
    'Arcade 4:3 (like the arcade machine: a 4:3 picture, life bars at its edges)':
        '아케이드 4:3 (오락실 기기처럼: 4:3 화면, 체력 게이지는 화면 가장자리)',
    'Arcade 4:3 shows the game like the arcade machine did: a 4:3 picture with larger life bars at its edges, offline and online.':
        '아케이드 4:3은 오락실 기기처럼 게임을 보여 줍니다: 4:3 화면에 더 큰 체력 게이지가 가장자리에 놓이며, 오프라인과 온라인 모두에서 쓸 수 있습니다.',
    'Sides of the screen':
        '화면 양옆',
    'Blurred picture':
        '흐린 화면',
    'Black':
        '검정',
    'What is shown beside a 4:3 picture on a wider screen.':
        '넓은 화면에서 4:3 화면 옆에 보이는 것.',
    'For screens that are not 16:9, such as 16:10 and 3:2 laptops. The game draws 16:9, so Fill cuts a little off the sides and Stretch widens everything. Only your picture changes: online, both players can choose differently.':
        '16:10이나 3:2 노트북처럼 16:9가 아닌 화면용입니다. 게임은 16:9로 그리므로 채우기는 양옆이 조금 잘리고 늘이기는 모든 것이 넓어집니다. 내 화면만 바뀌므로 온라인에서 두 플레이어가 서로 다르게 고를 수 있습니다.',
    # ---- launcher/online.py
    "Online play": "온라인 플레이",
    "The lobby files (lobby/t5lobby) are missing from this copy of the launcher, so "
    "online play is not available.\n\n({reason})":
        "이 런처 사본에 로비 파일(lobby/t5lobby)이 없어 온라인 플레이를 할 수 없습니다.\n\n({reason})",
    # ---- launcher/problem_report_ui.py
    # Report a problem: Send to the developer (problem_report_ui.py, report_send.py); one Discord server
    'New launcher':
        '새 런처',
    'Optional launcher with Tekken 5 DR and Tekken 4 in one window; this launcher keeps working.':
        'Tekken 5 DR과 Tekken 4를 한 창에서 쓰는 선택형 런처입니다. 이 런처도 계속 쓸 수 있습니다.',
    'Contact (optional, e.g. your Discord name):':
        '연락처(선택, 예: Discord 이름):',
    'Enough reports from this PC for today. Save the zip and send it yourself.':
        '오늘은 이 PC에서 보낸 보고서가 충분합니다. zip을 저장해서 직접 보내 주세요.',
    'Making the report and sending it...':
        '보고서를 만들어 보내는 중...',
    'OpenRecomp-FGC Discord':
        'OpenRecomp-FGC Discord',
    'Press Send: your logs and settings go straight to the developer. Or save the zip and send it yourself.':
        '보내기를 누르면 로그와 설정이 개발자에게 바로 갑니다. zip을 저장해서 직접 보낼 수도 있습니다.',
    'Questions? Ask the players in the OpenRecomp-FGC Discord: {url}':
        '질문이 있나요? OpenRecomp-FGC Discord에서 플레이어들에게 물어보세요: {url}',
    'Save on the Desktop instead':
        '대신 바탕 화면에 저장',
    'Send to the developer':
        '개발자에게 보내기',
    'Sending... {done} of {total}':
        '보내는 중... {done} / {total}',
    'Sends your logs to the developer with your lobby name. No game files, no keys, no passwords.':
        '로비 이름과 함께 로그를 개발자에게 보냅니다. 게임 파일, 키, 비밀번호는 보내지 않습니다.',
    'Sent, thanks (report #{id})':
        '보냈습니다. 감사합니다(보고서 #{id})',
    'The developer has your report ({size}). If you asked for an answer, it comes to the contact you gave.':
        '개발자가 보고서를 받았습니다({size}). 답변을 원했다면 입력한 연락처로 갑니다.',
    'The report could not be sent: {error}':
        '보고서를 보낼 수 없습니다: {error}',
    'The report is too big to send. Save the zip and send it yourself.':
        '보고서가 너무 커서 보낼 수 없습니다. zip을 저장해서 직접 보내 주세요.',
    'The server cannot take reports yet. Save the zip and send it yourself.':
        '서버가 아직 보고서를 받지 않습니다. zip을 저장해서 직접 보내 주세요.',
    'The server cannot take reports yet. Save the zip and send it yourself: to the person who gave you the game, or attach it to an issue.':
        '서버가 아직 보고서를 받지 않습니다. zip을 저장해서 직접 보내 주세요. 게임을 준 사람에게 보내거나 issue에 첨부하세요.',
    'The server could not be reached. Check the internet connection, or save the zip.':
        '서버에 연결할 수 없습니다. 인터넷 연결을 확인하거나 zip을 저장하세요.',
    "Before the zip is made, your Windows user name in file paths becomes <user>, internet IP addresses become <ip> (addresses of your own network stay), lobby player names (yours and your opponents') become <player>, and passwords, tokens and match keys are left out. Your game files, keys, .pkg and .rap are never included.":
        'zip을 만들기 전에 파일 경로의 Windows 사용자 이름은 <user>로, 인터넷 IP 주소는 <ip>로 바뀌고 (내 네트워크 주소는 그대로), 로비 플레이어 이름(내 이름과 상대 이름)은 <player>로 바뀌며, 비밀번호, 토큰, 매치 키는 빠집니다. 게임 파일, 키, .pkg, .rap는 절대 포함되지 않습니다.',
    "{count} bytes": "{count}바이트",
    "Report a problem": "문제 신고",
    "This makes one zip file on your Desktop with the logs and settings that help to "
    "find the problem. Send the zip to the person who gave you the game, or attach it to "
    "an issue.":
        "문제를 찾는 데 도움이 되는 로그와 설정을 담은 zip 파일 하나를 바탕 화면에 만듭니다. zip을 게임을 준 사람에게"
        " 보내거나 이슈에 첨부하세요.",
    "What happened? (optional)": "무슨 일이 있었나요? (선택)",
    "Include the date and time, online or offline, fighter and stage, what you expected, and what happened instead.":
        "발생한 날짜와 시간, 온라인 또는 오프라인 여부, 캐릭터와 스테이지, 기대했던 동작과 실제로 일어난 일을 적어 주세요.",
    "What goes into the zip": "zip에 들어가는 것",
    "Nothing found yet: no game log, no build log.": "아직 아무것도 없습니다: 게임 로그도, 빌드 로그도 없습니다.",
    "Could not look at the files: {error}": "파일을 확인할 수 없습니다: {error}",
    "Save report on the Desktop": "바탕 화면에 보고서 저장",
    "Cancel": "취소",
    "About {size} before it is packed (a zip is smaller).": "압축 전 약 {size} (zip은 더 작습니다).",
    "About {size}; the limit is {limit}, so the biggest logs are shortened in the "
    "middle.":
        "약 {size}. 한도가 {limit}이라 가장 큰 로그는 가운데를 줄입니다.",
    "Making the report...": "보고서를 만드는 중...",
    "The report could not be made: {error}": "보고서를 만들 수 없습니다: {error}",
    "Report saved": "보고서 저장됨",
    "{size}. Its folder is open.": "{size}. 폴더를 열었습니다.",
    "Send this zip to the person who gave you the game, or attach it to an issue at "
    "{url}.":
        "이 zip을 게임을 준 사람에게 보내거나 {url}의 이슈에 첨부하세요.",
    "Send this zip to the person who gave you the game.": "이 zip을 게임을 준 사람에게 보내세요.",
    "(shortened in the middle)": "(가운데 생략)",
    "{name}   left out: {reason}": "{name}   제외: {reason}",
    "Removed from the text files: {user} user or PC names, {ip} IP addresses, {secret} "
    "passwords, tokens or keys, {email} e-mail addresses.":
        "텍스트 파일에서 제거됨: 사용자 또는 PC 이름 {user}개, IP 주소 {ip}개, 비밀번호·토큰·키 {secret}개, 이메일 "
        "주소 {email}개.",
    "Open folder": "폴더 열기",
    # ---- launcher/t5dr_launcher.pyw
    "Discord": "Discord",
    "Show what I play in my Discord status (Rich Presence)": "Discord 상태에 지금 하는 게임 표시 (Rich Presence)",
    "\"In lobby\", \"Searching ranked\" or your match (fighters, ranked set score) with a timer, through the "
    "Discord app on this PC. Without Discord running nothing happens.":
        "'로비에서 대기 중', 'Ranked 검색 중' 또는 내 매치(캐릭터, Ranked 세트 점수)를 시간과 함께 이 PC의 Discord "
        "앱으로 표시합니다. Discord가 실행 중이 아니면 아무 일도 일어나지 않습니다.",
    "Power saving (laptops, handhelds)": "절전 (노트북, 휴대용 PC)",
    "No busy waiting and fewer worker threads: the processor stays cooler and keeps its speed, so the game "
    "holds 60 fps longer. The game itself is the same, online too.":
        "바쁜 대기 없이 작업 스레드를 줄입니다: 프로세서가 덜 뜨거워지고 속도를 유지해 게임이 60fps를 더 오래 지킵니다"
        ". 게임 자체는 같으며 온라인에서도 마찬가지입니다.",
    "On for this PC.": "이 PC에서 켜짐.",
    "Off.": "꺼짐.",
    "Auto: on for this PC -- {reason}.": "자동: 이 PC에서는 켜짐 -- {reason}.",
    "Auto: off for this PC (no battery, no mobile processor); the game turns it on by itself if it runs on "
    "integrated graphics.":
        "자동: 이 PC에서는 꺼짐 (배터리 없음, 모바일 프로세서 아님). 내장 그래픽으로 실행되면 게임이 스스로 켭니다.",
    "Power saving is on.": "절전이 켜져 있습니다.",
    "A": "A",
    "Left punch (1)": "왼손 (1)",
    "Square": "네모",
    "X": "X",
    "Right punch (2)": "오른손 (2)",
    "S": "S",
    "Triangle": "세모",
    "Y": "Y",
    "Cross": "엑스",
    "Left kick (3)": "왼발 (3)",
    "Z": "Z",
    "B": "B",
    "Circle": "동그라미",
    "Right kick (4)": "오른발 (4)",
    "Arrow keys": "방향키",
    "D-pad, left stick": "방향 패드, 왼쪽 스틱",
    "Move / menus": "이동 / 메뉴",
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
    "Quit the game": "게임 종료",
    "A / B": "A / B",
    "Cross / Circle": "엑스 / 동그라미",
    "Mouse": "마우스",
    "Online tab: accept / decline": "온라인 탭: 수락 / 거절",
    "native Windows build  ·  launcher {version}": "Windows 네이티브 빌드  ·  런처 {version}",
    "Build": "빌드",
    "Play offline": "오프라인 플레이",
    "Settings": "설정",
    "Play online": "온라인 플레이",
    "Output: {folder}": "출력: {folder}",
    "Your game": "내 게임",
    "Package (.pkg)": "패키지 (.pkg)",
    "License (.rap)": "라이선스 (.rap)",
    "Browse…": "찾아보기…",
    "Supported: Tekken 5: Dark Resurrection Online, PS3 PSN (US), NPUB30009 version 01.00 (online and offline); Tekken 5: Dark Resurrection Online, PS3 PSN (Europe), NPEA00019 version 02.00 or 02.01 (offline, and online against US and European Online players); TEKKEN 5 DARK RESURRECTION, PS3 PSN (Europe), NPEA00019 version 01.00 (offline only) -- the package file and the license (.rap) from your own account. Nothing leaves this PC.":
        "지원: Tekken 5: Dark Resurrection Online, PS3 PSN (미국), NPUB30009 버전 01.00 (온라인 및 오프라인); Tekken 5: Dark Resurrection Online, PS3 PSN (유럽), NPEA00019 버전 02.00 또는 02.01 (오프라인, 그리고 미국판 및 유럽 온라인판 플레이어와 온라인); TEKKEN 5 DARK RESURRECTION, PS3 PSN (유럽), NPEA00019 버전 01.00 (오프라인 전용) -- 본인 계정의 패키지 파일과 라이선스(.rap). 아무것도 이 PC 밖으로 나가지 않습니다.",
    "Build tools on this PC": "이 PC의 빌드 도구",
    "Needed": "필요",
    "Found": "확인",
    "Checking…": "확인 중…",
    "Details": "세부 정보",
    "Check again": "다시 확인",
    "Install missing…": "없는 항목 설치…",
    "Press BUILD GAME. It takes a few minutes; the game data stays in this folder.":
        "BUILD GAME을 누르세요. 몇 분 걸리며, 게임 데이터는 이 폴더에 남습니다.",
    "BUILD GAME": "BUILD GAME",
    "Redo every step": "모든 단계 다시 하기",
    "Preparing shaders... (Skip)": "셰이더 준비 중... (건너뛰기)",
    "Your opponent left the match -- back to the lobby": "상대가 대전을 떠났습니다 -- 로비로 돌아갑니다",
    "Match over -- back to the lobby": "대전 종료 -- 로비로 돌아갑니다",
    "Skip warm-up": "워밍업 건너뛰기",
    "Skipping…": "건너뛰는 중…",
    "Keep the PC responsive (slower)": "PC 반응성 유지 (더 느림)",
    "Open build.log": "build.log 열기",
    "Report a problem...": "문제 신고...",
    "Check my problem": "내 문제 확인",
    "Check my problem...": "내 문제 확인...",
    "Looking…": "확인 중…",
    "No known problem found.": "알려진 문제를 찾지 못했습니다.",
    "If something still goes wrong, \"Report a problem...\" makes one zip with your logs to send to whoever helps you.":
        "그래도 문제가 있으면 \"문제 신고...\"로 로그를 담은 zip을 만들어 도와주는 사람에게 보내세요.",
    "Problem": "문제",
    "Note": "참고",
    "Help": "도움말",
    "The launcher looks in this PC's logs and settings for the problems other players had, and says how to fix them. Nothing is changed and nothing is sent.":
        "런처가 이 PC의 로그와 설정에서 다른 플레이어들이 겪었던 문제를 찾아 해결 방법을 알려 줍니다. 아무것도 바꾸지 않고 아무것도 보내지 않습니다.",
    "Your game package is version {version}": "게임 패키지가 버전 {version}입니다",
    'The port works only with version {supported} of the game: TEKKEN 5 DARK RESURRECTION ONLINE, US PSN (NPUB30009), a .pkg of {size} bytes, with its license {rap}; TEKKEN 5 DARK RESURRECTION ONLINE, European PSN (NPEA00019 version 02.00 or 02.01), which also plays online against the US version; or TEKKEN 5 DARK RESURRECTION, European PSN (NPEA00019 version 01.00), a .pkg of {eu_size} bytes, with its license {eu_rap} (offline only). The Japanese release has different game code and cannot be built. Version {version} cannot be used, whatever the license. Choose a {supported} package on the Build tab and press BUILD GAME.':
        '이 포트는 게임 버전 {supported}만 지원합니다: TEKKEN 5 DARK RESURRECTION ONLINE, 미국 PSN(NPUB30009), {size}바이트 .pkg와 라이선스 {rap}; TEKKEN 5 DARK RESURRECTION ONLINE, 유럽 PSN(NPEA00019 버전 02.00 또는 02.01, 미국판과도 온라인 대전 가능); TEKKEN 5 DARK RESURRECTION, 유럽 PSN(NPEA00019 버전 01.00), {eu_size}바이트 .pkg와 라이선스 {eu_rap}(오프라인 전용). 일본판은 게임 코드가 달라 빌드할 수 없습니다. 버전 {version}은(는) 라이선스와 상관없이 사용할 수 없습니다. Build 탭에서 {supported} 패키지를 고르고 BUILD GAME을 누르세요.',
    "build.log: the package says version {version}.": "build.log: 패키지 버전이 {version}입니다.",
    "Unpacking the game ran out of memory": "게임 압축 해제 중 메모리가 부족했습니다",
    "Close other programs (browser, games, launchers) and press BUILD GAME again; since 1.1.5 the launcher unpacks the game in small pieces. If it fails again, check that Windows has a page file (System > About > Advanced system settings > Performance > Virtual memory: automatic).":
        "다른 프로그램(브라우저, 게임, 런처)을 닫고 BUILD GAME을 다시 누르세요. 1.1.5부터 런처는 게임을 작은 조각으로 풉니다. 다시 실패하면 Windows에 페이지 파일이 있는지 확인하세요(시스템 > 정보 > 고급 시스템 설정 > 성능 > 가상 메모리: 자동).",
    "build.log: the computer ran out of memory while the game data was unpacked.":
        "build.log: 게임 데이터를 푸는 동안 메모리가 부족했습니다.",
    "The game package looks damaged or incomplete": "게임 패키지가 손상되었거나 불완전합니다",
    "Download the package again (it must be {size} bytes), choose it on the Build tab, tick \"Redo every step\" and press BUILD GAME.":
        "패키지를 다시 내려받고({size}바이트여야 합니다) 빌드 탭에서 선택한 뒤 \"모든 단계 다시 하기\"를 체크하고 BUILD GAME을 누르세요.",
    "build.log: the package could not be read to the end or not decrypted.": "build.log: 패키지를 끝까지 읽지 못했거나 복호화하지 못했습니다.",
    "The game says its data is damaged": "게임이 데이터 손상을 알립니다",
    "On the Build tab tick \"Redo every step\" and press BUILD GAME: it unpacks the game again. If the message comes back, download the package again (it must be {size} bytes).":
        "빌드 탭에서 \"모든 단계 다시 하기\"를 체크하고 BUILD GAME을 누르면 게임을 다시 풉니다. 메시지가 다시 나오면 패키지를 다시 내려받으세요({size}바이트여야 합니다).",
    "Game log: the game showed the message \"{message}\".": "게임 로그: 게임이 \"{message}\" 메시지를 표시했습니다.",
    "Your graphics card is an older model": "그래픽 카드가 오래된 모델입니다",
    "{gpu} is a Direct3D 12 card of the oldest kind (resource binding tier 1: GeForce cards with a Fermi chip, among them some GT 730 models, and older Intel graphics). The game's graphics take several times longer on it than on later cards, whatever the processor: fights can stay below 30 frames per second, and a lower Internal resolution helps only a little. Later cards (a GT 730 with a Kepler chip, GTX 750, Radeon HD 7000 and newer) run the game at full speed.":
        "{gpu}은(는) 가장 오래된 종류의 Direct3D 12 카드입니다(resource binding tier 1: Fermi 칩의 GeForce, 일부 GT 730 포함, 그리고 오래된 Intel 그래픽). 프로세서와 상관없이 게임 그래픽이 이후 카드보다 몇 배 오래 걸립니다. 대전이 초당 30프레임 아래로 떨어질 수 있고, 내부 해상도를 낮춰도 효과가 적습니다. 이후 카드(Kepler 칩의 GT 730, GTX 750, Radeon HD 7000 이상)는 게임을 최고 속도로 돌립니다.",
    "Game log: {gpu}, resource binding tier {tier}.": "게임 로그: {gpu}, resource binding tier {tier}.",
    "Your processor has {cores} cores": "프로세서 코어가 {cores}개입니다",
    "The game is made for 4 cores; on {cores} it can stay below 60 frames per second in fights (an i3-3240 reached about 20). Close other programs while you play, keep Windows' power plan on Balanced or High performance, and see \"Low frame rate\" in the help.":
        "이 게임은 4코어용입니다. {cores}코어에서는 대전 중 초당 60프레임 아래로 떨어질 수 있습니다(i3-3240은 약 20). 플레이 중에는 다른 프로그램을 닫고, Windows 전원 관리 옵션을 균형 조정 또는 고성능으로 두고, 도움말의 \"Low frame rate\"를 보세요.",
    "This PC: {cores} cores, {logical} logical processors.": "이 PC: 코어 {cores}개, 논리 프로세서 {logical}개.",
    "The launcher runs under Wine or Proton": "런처가 Wine 또는 Proton에서 실행 중입니다",
    "That works, with a few known differences: since 1.1.5 the launcher sets the safe graphics defaults for Wine by itself. A dark blue or black game window (sound playing) means the Proton build does not suit the game: try another one (Proton Experimental, proton-cachyos-slr). See \"Linux and Steam Deck\" in the help.":
        "동작하지만 몇 가지 알려진 차이가 있습니다. 1.1.5부터 런처가 Wine용 안전한 그래픽 기본값을 직접 설정합니다. 게임 창이 짙은 파란색이나 검은색이면(소리는 남) 그 Proton 빌드가 게임과 맞지 않는 것이니 다른 것(Proton Experimental, proton-cachyos-slr)을 써 보세요. 도움말의 \"Linux and Steam Deck\"을 보세요.",
    "This PC: {wine}.": "이 PC: {wine}.",
    "The game's graphics did not start under Wine or Proton": "Wine 또는 Proton에서 게임 그래픽이 시작되지 않았습니다",
    "Try another Proton build first (in Steam: the game's Properties > Compatibility: Proton Experimental, GE-Proton or proton-cachyos). If that does not help, install Microsoft's shader compiler into the game's prefix: protontricks <the game's Steam id> d3dcompiler_47 (plain Wine: winetricks d3dcompiler_47). Plain Wine also needs vkd3d-proton for Direct3D 12. See \"Linux and Steam Deck\" in the help.":
        "먼저 다른 Proton 버전을 사용해 보세요(Steam에서 게임 속성 > 호환성: Proton Experimental, GE-Proton 또는 proton-cachyos). 그래도 안 되면 Microsoft 셰이더 컴파일러를 게임 prefix에 설치하세요: protontricks <게임의 Steam ID> d3dcompiler_47 (Steam 없이 Wine: winetricks d3dcompiler_47). Steam 없이 Wine을 쓰면 Direct3D 12용 vkd3d-proton도 필요합니다. 도움말의 \"Linux and Steam Deck\"을 참고하세요.",
    "Game log: {line}": "게임 로그: {line}",
    "Windows Firewall blocks the game": "Windows 방화벽이 게임을 차단합니다",
    "Online matches then often go through a relay (more lag) or do not connect. Open Windows Security > Firewall & network protection > Allow an app through firewall, and allow t5dr.exe (in {folder}) for private and public networks; or remove the block rule for it there.":
        "그러면 온라인 매치가 자주 릴레이를 거치거나(지연 증가) 연결되지 않습니다. Windows 보안 > 방화벽 및 네트워크 보호 > 방화벽을 통해 앱 허용을 열고 t5dr.exe({folder} 안)를 개인 및 공용 네트워크에서 허용하거나, 그곳의 차단 규칙을 지우세요.",
    "Windows Firewall: a block rule or \"Block all incoming connections\" for t5dr.exe.":
        "Windows 방화벽: t5dr.exe에 대한 차단 규칙 또는 \"들어오는 연결 모두 차단\".",
    "Checking the build…": "빌드 확인 중…",
    "Your name (shown in the game)": "내 이름 (게임에 표시)",
    "PLAY OFFLINE": "오프라인 플레이",
    "Arcade, Versus, Practice and the other modes on this PC. To play against people over the "
    "internet, use the":
        "Arcade, Versus, Practice 등 이 PC에서 하는 모드입니다. 인터넷 대전은 여기로:",
    "Online tab": "온라인 탭",
    "Stop game": "게임 중지",
    "Playtime: {hours} h {minutes} min": "플레이 시간: {hours}시간 {minutes}분",
    "Open newest game log": "최신 게임 로그 열기",
    "Open saves folder": "세이브 폴더 열기",
    "The game opens in its own window (DirectX 12). Keyboard and Xbox-style controllers "
    "both work; see Settings for the keys. Esc closes the game. START skips the intro "
    "movie.":
        "게임은 별도 창(DirectX 12)으로 열립니다. 키보드와 Xbox 스타일 컨트롤러 모두 쓸 수 있으며, 키는 설정에서 확인"
        "하세요. Esc는 게임을 닫고, START는 인트로 영상을 건너뜁니다.",
    "Display": "화면",
    "The picture is scaled to the window; how sharp it is depends on Internal resolution. "
    "You can also drag the window's edges. Alt+Enter or F11 switches borderless fullscreen "
    "in the game.":
        "화면은 창 크기에 맞춰지며, 선명도는 내부 해상도에 따라 달라집니다. 창 가장자리를 끌어 크기를 바꿀 수도 있습니"
        "다. 게임에서 Alt+Enter 또는 F11로 테두리 없는 전체 화면을 전환합니다.",
    "Unlocks": "잠금 해제",
    "Unlock all stages (the Tekken 5 stages, without clearing Arcade)":
        "모든 스테이지 잠금 해제 (Tekken 5 스테이지, Arcade를 클리어하지 않아도)",
    "Unlock Jinpachi and Random select (without clearing Arcade)":
        "Jinpachi와 Random 선택 잠금 해제 (Arcade를 클리어하지 않아도)",
    "Unlock all customization items (free in the item shop)":
        "모든 커스터마이즈 아이템 잠금 해제 (ITEM SHOP에서 무료)",
    "Offline only (Arcade, VS, Practice and the rest). Your save is not changed; items you take for free "
    "stay yours (the save is backed up first, in save-backups). Online, both players always get the "
    "same stages; Jinpachi and Random are there in casual matches and rooms, not in ranked.":
        "오프라인 전용입니다 (Arcade, VS, Practice 등). 세이브는 바뀌지 않습니다. 무료로 받은 아이템은 계속 내 것이 됩니다 (세이브를 먼저 save-backups에 "
        "백업합니다). 온라인에서는 두 플레이어가 항상 같은 스테이지를 씁니다. Jinpachi와 Random은 캐주얼 매치와 방에서 쓸 수 있고, Ranked에서는 쓸 수 없습니다.",
    "Sound and start": "소리 및 시작",
    "Mute sound": "소리 끄기",
    "Sound and taskbar flash for lobby notifications": "로비 알림 시 소리 및 작업 표시줄 깜박임",
    "Sound when a match is found:": "매치를 찾았을 때 사운드:",
    'Announcer ("Get ready for the next battle")': '게임 아나운서 ("Get ready for the next battle")',
    "Beep": "샐 소리",
    "Your own WAV file": "내 WAV 파일",
    "Choose WAV file…": "WAV 파일 선택…",
    "Play": "재생",
    "That file is not a WAV sound the launcher can play (plain PCM WAV only).": "런처에서 재생할 수 있는 WAV 사운드가 아닙니다 (일반 PCM WAV만 가능).",
    "That sound is longer than 5 seconds.": "사운드가 5초보다 깁니다.",
    "That file is larger than 2 MB.": "파일이 2MB보다 큽니다.",
    "That file could not be read or copied.": "파일을 읽거나 복사할 수 없습니다.",
    "Your WAV file is gone.": "WAV 파일이 없습니다.",
    "{problem} The beep is used instead.": "{problem} 대신 샐 소리를 사용합니다.",
    "Your sound: {name}": "내 사운드: {name}",
    "The announcer needs your built game (BUILD GAME): until then the beep plays.": "아나운서 음성에는 빌드한 게임이 필요합니다 (BUILD GAME). 그때까지는 샐 소리가 납니다.",
    "Choose a WAV sound": "WAV 사운드 선택",
    "WAV sound": "WAV 사운드",
    "Start minimized, without taking focus (for testing)": "최소화 상태로 포커스 없이 시작 (테스트용)",
    "Advanced: extra settings, one NAME=VALUE per line": "고급: 추가 설정, 한 줄에 하나씩 NAME=VALUE",
    "Internal resolution": "내부 해상도",
    "VSync": "VSync",
    "On (smooth, default)": "켜기 (부드러움, 기본)",
    "Off (lowest latency, may tear)": "끄기 (최소 지연, 화면 찢김 가능)",
    "The game always runs at 60 fps, like on the PS3.": "게임은 PS3처럼 항상 60fps로 동작합니다.",
    "Stage blur / glow": "스테이지 블러 / 빛 번짐",
    "Off (default)": "끄기 (기본)",
    "Off": "끄기",
    "Some stages blur the picture (the misty swamp) or let the sun glow. Off shows them sharp, "
    "without the glow. Only your picture changes: online, both players can choose differently.":
        "일부 스테이지는 화면을 흐리게 하거나(안개 낀 늪) 햇빛을 번지게 합니다. 끄면 번짐 없이 선명하게 보입니다. 내 "
        "화면만 바뀌므로 온라인에서 두 플레이어가 서로 다르게 골라도 됩니다.",
    "Training overlay": "트레이닝 오버레이",
    "Also in the other offline modes (Arcade, Versus, ...)": "다른 오프라인 모드에서도 (Arcade, Versus, ...)",
    "Input display in offline Versus": "오프라인 Versus에서 입력 표시",
    "Offline Versus: both players' inputs, with your own button names from controls.ini ([names]). "
    "Never online. F2 in the game switches it.":
        "오프라인 Versus: 두 플레이어의 입력을 controls.ini([names])에 정한 내 버튼 이름으로 표시합니다. 온라인에서는 표시되지 않습니다. 게임에서 F2로 "
        "전환합니다.",
    "Position:": "위치:",
    "Top": "위",
    "Bottom": "아래",
    "Practice tools": "연습 도구",
    "SELECT combos in Practice (offline only)": "Practice에서 SELECT 조합 (오프라인 전용)",
    "Dummy:": "더미:",
    "As set in the game's Practice menu": "게임의 Practice 메뉴 설정대로",
    "Blocks after the first hit": "첫 히트 후 가드",
    "Crouches": "앉기",
    "Walks forward and back": "앞뒤로 걷기",
    "Sidesteps": "횡이동",
    "Dashes in": "앞 대시",
    "Backdashes": "백대시",
    "Backdash cancels": "백대시 캔슬",
    "Wavedashes": "초풍 스텝",
    "Does not guard": "가드 안 함",
    "Guards standing": "서서 가드",
    "Guards crouching": "앉아서 가드",
    "Guards against all attacks": "모든 공격 가드",
    "Standard auto guard": "표준 오토 가드",
    "No tech roll": "낙법 안 함",
    "Quick roll (foreground)": "빠른 낙법 (앞쪽)",
    "Quick roll (background)": "빠른 낙법 (안쪽)",
    "Quick recovery": "빠른 기상",
    "Backward roll": "뒤구르기",
    "Wake-up:": "기상:",
    "Wake-up: what the dummy does when it is knocked down. Once it stands it guards or moves as chosen above.":
        "기상: 더미가 다운됐을 때 하는 행동. 일어서면 위에서 고른 대로 가드하거나 움직입니다.",
    "In Practice, START opens the practice menu: the dummy's behaviour, wake-up and counter-attack, "
    "recordings (8 slots per character, kept for next time), restart position, input delay. Hold SELECT and "
    "press: 3 restart; f+3 / b+3 the dummy against the wall in front of / behind you; df+3 / db+3 you "
    "against the wall; d+3 / u+3 the dummy's wake-up; START remembers the position. 1 records the dummy (you "
    "play it), 2 plays once, 4 in a loop; tap up / down for the slot, forward / back for the behaviour.":
        "Practice에서 START로 연습 메뉴를 엽니다: 더미의 동작, 기상과 반격, 녹화(캐릭터"
        "마다 8슬롯, 다음에도 유지), 시작 위치, 입력 지연. SELECT를 누른 채: 3 다시 시"
        "작; f+3 / b+3 더미를 앞 / 뒤 벽으로; df+3 / db+3 나를 벽으로; d+3 "
        "/ u+3 더미의 기상; START로 위치 기억. 1 더미 녹화(직접 조작), 2 한 번 재생"
        ", 4 반복 재생; 위 / 아래를 짧게 눌러 슬롯, 앞 / 뒤로 동작 선택.",
    "Also online (only your own inputs, no frame data)": "온라인에서도 (내 입력만, 프레임 데이터 없음)",
    "In Practice: your last inputs with how many frames each was held, and after each exchange the "
    "startup of the move and who can act first (+3, -12). F2 in the game switches it.":
        "Practice에서: 최근 입력과 각 입력을 유지한 프레임 수, 그리고 공방이 끝날 때마다 기술의 발생 프레임과 누가 "
        "먼저 움직일 수 있는지(+3, -12)를 표시합니다. 게임에서 F2로 켜고 끕니다.",
    "Your screen: {width} x {height}. In fullscreen, {step} matches it.":
        "내 화면: {width} x {height}. 전체 화면에서는 {step}이(가) 맞습니다.",
    "Online input delay": "온라인 입력 지연",
    "Frames. Auto: 1 up to about 60 ms ping, 2 above. 0/1/2 count only when your "
    "opponent picked the same, otherwise Auto. Ranked matches always use 2.":
        "프레임 단위. 자동: 핑 약 60ms까지 1, 그 이상 2. 0/1/2는 상대도 같은 값을 골랐을 때만 적용되고, 아니면 자동입"
        "니다. Ranked 매치는 항상 2입니다.",
    "Open the game's port on my router during online matches (UPnP / NAT-PMP / PCP)":
        "온라인 매치 중 공유기에서 게임 포트 열기 (UPnP / NAT-PMP / PCP)",
    "Helps the direct connection when your opponent's router is strict. The port is open only while "
    "you play and is closed again afterwards.":
        "상대의 공유기가 엄격할 때 직접 연결에 도움이 됩니다. 포트는 플레이하는 동안에만 열리고 끝나면 다시 닫힙니다.",
    "Set up controllers…": "컨트롤러 설정…",
    "Pick a pad, stick or hitbox, press the buttons you want for 1 2 3 4 and the rest, "
    "or start from a layout.":
        "패드, 스틱, Hitbox를 고르고 1 2 3 4와 나머지에 쓸 버튼을 누르거나, 배열에서 시작하세요.",
    "(needs the lobby files, which are missing)": "(로비 파일이 필요하지만 없습니다)",
    "Action (Tekken default)": "동작 (Tekken 기본)",
    "PS3 button": "PS3 버튼",
    "Keyboard": "키보드",
    "Xbox controller": "Xbox 컨트롤러",
    "Keyboard and the first XInput controller both drive player 1 (they are combined). "
    "The keyboard only counts while the game window has focus. The game's own Options menu can change "
    "the button layout for offline play; online games use the launcher's buttons only.":
        "키보드와 첫 번째 XInput 컨트롤러는 둘 다 플레이어 1을 조작합니다 (합쳐짐). 키보드는 게임 창에 포커스가 있을 "
        "때만 적용됩니다. 게임 자체의 Options 메뉴에서 오프라인 플레이용 버튼 배치를 바꿀 수 있습니다. 온라인 "
        "게임은 런처의 버튼 설정만 사용합니다.",
    "In this window, on the Online tab, a controller or arcade stick works without mouse "
    "or keyboard: Cross / A accepts a match or rematch and starts a search, Circle / B "
    "declines, leaves or stops the search. It only counts while this window is in front, "
    "and only after the button was let go for a moment. Which stick button is Cross "
    "follows your controls.ini.":
        "이 창의 온라인 탭은 마우스나 키보드 없이 컨트롤러나 아케이드 스틱으로도 쓸 수 있습니다: 엑스 / A는 매치나 "
        "Rematch를 수락하고 검색을 시작하며, 동그라미 / B는 거절, 나가기 또는 검색 중지입니다. 이 창이 맨 앞에 있을 "
        "때만, 그리고 버튼을 잠깐 뗀 뒤에만 적용됩니다. 스틱의 어느 버튼이 엑스인지는 controls.ini를 따릅니다.",
    "Language": "언어",
    "Restart now": "지금 다시 시작",
    "The language changes when the launcher starts again.": "언어는 런처를 다시 시작하면 바뀝니다.",
    "A build is running. Stop it first, or restart the launcher by hand when it is done.":
        "빌드가 진행 중입니다. 먼저 중지하거나, 끝난 뒤 런처를 직접 다시 시작하세요.",
    "Close the game first.": "먼저 게임을 닫으세요.",
    "Choose your Tekken 5 DR Online package": "Tekken 5 DR Online 패키지 선택",
    "All files": "모든 파일",
    "PS3 package": "PS3 패키지",
    "Choose your license (.rap)": "라이선스 선택 (.rap)",
    "PS3 license": "PS3 라이선스",
    "Checking build tools…": "빌드 도구 확인 중…",
    "missing": "없음",
    "ok": "ok",
    "Missing: {names}": "없음: {names}",
    "Everything the build needs is installed.": "빌드에 필요한 것이 모두 설치되어 있습니다.",
    "All build tools found.": "모든 빌드 도구를 찾았습니다.",
    "{count} build tool(s) missing -- click 'Install missing…'.":
        "빌드 도구 {count}개가 없습니다 -- '없는 항목 설치…'를 클릭하세요.",
    "Hide details": "세부 정보 숨기기",
    "Microsoft Visual Studio 2022 Build Tools: the C++ compiler parts only (MSVC x64, "
    "Windows SDK, CMake, Clang). Download about 2.5 GB, about 7 GB on disk, 10-20 "
    "minutes. You accept Microsoft's license terms for the Build Tools "
    "(visualstudio.microsoft.com/license-terms).":
        "Microsoft Visual Studio 2022 Build Tools: C++ 컴파일러 부분만 (MSVC x64, Windows SDK, CMake, Clang). 다운로드"
        " 약 2.5GB, 디스크 약 7GB, 10-20분. Build Tools에 대한 Microsoft 라이선스 조건"
        "(visualstudio.microsoft.com/license-terms)에 동의하게 됩니다.",
    "Git for Windows (about 70 MB download).": "Git for Windows (다운로드 약 70MB).",
    "Install build tools": "빌드 도구 설치",
    "The build needs these free tools from their makers, installed with Windows' own "
    "installer (winget):\n\n{tools}\n\nWindows will ask for administrator permission. A "
    "console window shows the progress.\n\nInstall now?":
        "빌드에는 제작사가 제공하는 다음 무료 도구가 필요하며, Windows 자체 설치 프로그램(winget)으로 설치합니다"
        ":\n\n{tools}\n\nWindows가 관리자 권한을 요청합니다. 콘솔 창에 진행 상황이 표시됩니다.\n\n지금 설치할까요?",
    "Could not start the installer:\n{error}\n\nIs winget (App Installer) available? On "
    "Windows 10 install 'App Installer' from the Microsoft Store.":
        "설치 프로그램을 시작할 수 없습니다:\n{error}\n\nwinget(앱 설치 관리자)이 있나요? Windows 10에서는 Microsoft "
        "Store에서 '앱 설치 관리자'를 설치하세요.",
    "Install failed": "설치 실패",
    "Installer running in its own window…": "설치 프로그램이 별도 창에서 실행 중…",
    "Could not start the build: {error}": "빌드를 시작할 수 없습니다: {error}",
    "Building…": "빌드 중…",
    "Step {n} of {total}: {title}  —  {elapsed}": "{total}단계 중 {n}단계: {title}  —  {elapsed}",
    "Done in {elapsed}. Open the Play tab.": "{elapsed} 만에 완료. 오프라인 플레이 탭을 여세요.",
    "Build finished.": "빌드 완료.",
    "Cancelled. BUILD GAME continues where it stopped.": "취소했습니다. BUILD GAME은 멈춘 곳부터 이어서 합니다.",
    "The build stopped. The message below says why; build.log has the details.":
        "빌드가 중단되었습니다. 아래 메시지에 이유가 있고, build.log에 자세한 내용이 있습니다.",
    "The build failed. See the log above and build.log.": "빌드에 실패했습니다. 위의 로그와 build.log를 확인하세요.",
    "Build stopped.": "빌드 중단됨.",
    "Could not start the game:\n{error}": "게임을 시작할 수 없습니다:\n{error}",
    "Game started (process {pid}). Log: {log}": "게임 시작됨 (프로세스 {pid}). 로그: {log}",
    "starting…": "시작 중…",
    "Running — {elapsed} — {fps}": "실행 중 — {elapsed} — {fps}",
    "Click Report a problem.": "'문제 신고...'를 클릭하세요.",
    "The game closed.": "게임이 종료되었습니다.",
    "A build is running. Wait until it has finished, then start the game.":
        "빌드 중입니다. 완료된 뒤 게임을 시작하세요.",
    "A build is running. Stop it and quit?": "빌드가 진행 중입니다. 중지하고 종료할까요?",
    # ---- launcher/updater.py
    "The download timed out or the connection was interrupted. The file is not damaged. "
    "Check your internet connection, VPN, or a firewall that may block the launcher, then press 'Try again'.":
        "다운로드 시간이 초과되었거나 연결이 끊어졌습니다. 파일이 손상된 것은 아닙니다. "
        "인터넷 연결, VPN 또는 런처를 차단할 수 있는 방화벽을 확인한 후 '다시 시도'를 누르세요.",
    "Connection problem, trying again...": "연결 문제로 다시 시도하는 중...",
    "Check for updates": "업데이트 확인",
    "Could not open a browser. The address: {url}": "브라우저를 열 수 없습니다. 주소: {url}",
    "Updated from {old} to {new}.": "{old}에서 {new}(으)로 업데이트했습니다.",
    "the new version": "새 버전",
    "The update to {version} failed and could not be undone completely: {error}.\n\nThe "
    "old program files are in\n{folder}\nYour game, saves and settings (the native "
    "folder) were not touched. Download the zip from the releases page and extract it "
    "over this folder.":
        "{version} 업데이트에 실패했고 완전히 되돌리지 못했습니다: {error}.\n\n이전 프로그램 파일은 다음 위치에 있습니"
        "다:\n{folder}\n게임, 세이브, 설정(native 폴더)은 건드리지 않았습니다. 릴리스 페이지에서 zip을 받아 이 폴더 "
        "위에 압축을 푸세요.",
    "The update to {version} did not work: {error}.\n\nNothing was changed; this is "
    "still version {current}. Try again later, or download the zip from the releases "
    "page.":
        "{version} 업데이트가 되지 않았습니다: {error}.\n\n바뀐 것은 없으며 여전히 버전 {current}입니다. 나중에 다시 "
        "시도하거나 릴리스 페이지에서 zip을 받으세요.",
    "Update": "업데이트",
    "Updates": "업데이트",
    "This is a development checkout (no release.json and bundled Python), so it does not "
    "update itself. Use git, or a release zip from\n{page}":
        "개발용 체크아웃입니다 (release.json과 내장 Python 없음). 그래서 스스로 업데이트하지 않습니다. git을 쓰거나 "
        "다음에서 릴리스 zip을 받으세요:\n{page}",
    "Update to {version}…": "{version}(으)로 업데이트…",
    "Could not check for updates.\n\n{problem}": "업데이트를 확인할 수 없습니다.\n\n{problem}",
    "Version {version} is available: click 'Update to {version}' at the top.":
        "버전 {version}이(가) 나왔습니다: 위쪽의 '{version}(으)로 업데이트'를 클릭하세요.",
    "You have the newest version ({version}).": "최신 버전({version})을 쓰고 있습니다.",
    "Update available": "업데이트 있음",
    "T5DR Online {version} is available": "T5DR Online {version}이(가) 나왔습니다",
    "Download: {size}, published {date}.": "다운로드: {size}, {date} 공개.",
    "Download: {size}.": "다운로드: {size}.",
    "You have {version}.": "현재 버전은 {version}입니다.",
    "The launcher downloads it, checks it, replaces its program files and starts again. "
    "Your game, saves and settings (the native folder) stay as they are.":
        "런처가 내려받아 확인하고, 프로그램 파일을 바꾼 뒤 다시 시작합니다. 게임, 세이브, 설정(native 폴더)은 그대로 "
        "남습니다.",
    "After this update the game is built once more (about 2 minutes): the Play tab "
    "offers BUILD GAME. Only the code is rebuilt; the unpacked game and saves are kept.":
        "이 업데이트 후 게임을 한 번 더 빌드합니다 (약 2분): 오프라인 플레이 탭에 BUILD GAME이 나타납니다. 코드만 다시"
        " 빌드하며, 압축을 푼 게임과 세이브는 그대로입니다.",
    "The game itself does not need to be built again.": "게임 자체는 다시 빌드할 필요가 없습니다.",
    "If this update changes the game code, the Play tab asks you to build the game once "
    "(about 2 minutes).":
        "이 업데이트가 게임 코드를 바꾸면, 오프라인 플레이 탭에서 게임을 한 번 빌드하라고 안내합니다 (약 2분).",
    "(no release notes)": "(릴리스 노트 없음)",
    "Update now": "지금 업데이트",
    "Later": "나중에",
    "Release page": "릴리스 페이지",
    "Cancelling…": "취소 중…",
    "Downloading…": "다운로드 중…",
    "Unexpected error: {error}": "예기치 않은 오류: {error}",
    "Downloading… {done} of {total}": "다운로드 중… {done} / {total}",
    "Downloading… {done}": "다운로드 중… {done}",
    "Checking the download (SHA-256)…": "다운로드 확인 중 (SHA-256)…",
    "Unpacking… {percent}%": "압축 푸는 중… {percent}%",
    "Preparing the restart…": "다시 시작 준비 중…",
    "Try again": "다시 시도",
    "Could not start the update step: {error}": "업데이트 단계를 시작할 수 없습니다: {error}",
    "Installing {version}: the launcher restarts in a few seconds…":
        "{version} 설치 중: 런처가 몇 초 후 다시 시작합니다…",
    "Updating to {version}…": "{version}(으)로 업데이트 중…",
    # ---- lobby/t5lobby/client.py
    "Contacting the lobby server over UDP...": "UDP로 로비 서버에 연결하는 중...",
    "UDP to the lobby server is blocked (firewall?)": "로비 서버로 가는 UDP가 막혀 있습니다 (방화벽?)",
    "Connecting to your opponent...": "상대에게 연결하는 중...",
    "Measuring the connection...": "연결 상태 측정 중...",
    "Direct connection not possible; using the lobby server's relay...":
        "직접 연결이 불가능합니다. 로비 서버의 릴레이를 사용하는 중...",
    "Direct connection found: the match no longer goes through the lobby server.":
        "직접 연결을 찾았습니다: 이제 매치가 로비 서버를 거치지 않습니다.",
    "The direct connection was lost; back on the lobby server's relay.":
        "직접 연결이 끊겼습니다. 다시 로비 서버의 릴레이를 사용합니다.",
    "Direct connection not possible; using the relay server {name}...":
        "직접 연결이 불가능합니다. 릴레이 서버 {name}을(를) 사용하는 중...",
    "Direct connection found: the match no longer goes through the relay server {name}.":
        "직접 연결을 찾았습니다: 이제 매치가 릴레이 서버 {name}을(를) 거치지 않습니다.",
    "The direct connection was lost; back on the relay server {name}.":
        "직접 연결이 끊겼습니다. 다시 릴레이 서버 {name}을(를) 사용합니다.",
    # ---- lobby/t5lobby/dialogs.py
    "No": "아니요",
    "Yes": "예",
    "OK": "확인",
    # ---- lobby/t5lobby/fighters.py
    "Random": "랜덤",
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
    "Stage {number}": "스테이지 {number}",
    "Tekken 5 stage {number}": "Tekken 5 스테이지 {number}",
    # ---- lobby/t5lobby/handover.py
    "direct connection": "직접 연결",
    "local network": "로컬 네트워크",
    "through the lobby server": "로비 서버 경유",
    "through the relay server {name}": "릴레이 서버 {name} 경유",
    "{name} -- {how}, ping {ms} ms, input delay {delay}": "{name} -- {how}, 핑 {ms}ms, 입력 지연 {delay}",
    # ---- lobby/t5lobby/i18n_known.py
    "login timeout": "로그인 시간 초과",
    "idle timeout": "오래 활동이 없어 시간 초과",
    "banned from this server": "이 서버에서 차단됨",
    "too many connections": "연결이 너무 많습니다",
    "server full": "서버가 가득 찼습니다",
    "slow down": "너무 빠릅니다",
    "bad request": "잘못된 요청",
    "the server is busy; try again in a few seconds": "서버가 바쁩니다. 몇 초 후 다시 시도하세요",
    "the chat is busy; try again in a moment": "채팅이 바쁩니다. 잠시 후 다시 시도하세요",
    "that name looks too much like the account {other}": "그 이름은 계정 {other}와(과) 너무 비슷합니다",
    "that name looks too much like {name}, who is online": "그 이름은 접속 중인 {name}와(과) 너무 비슷합니다",
    "flooding: disconnected": "메시지 도배: 연결 끊김",
    "this server speaks lobby protocol {version}; update the launcher":
        "이 서버는 로비 프로토콜 {version}을(를) 씁니다. 런처를 업데이트하세요",
    "build {build} is not accepted by this server; update the launcher and rebuild the "
    "game":
        "이 서버는 빌드 {build}을(를) 받지 않습니다. 런처를 업데이트하고 게임을 다시 빌드하세요",
    "already logged in": "이미 로그인되어 있습니다",
    "this server has no accounts": "이 서버에는 계정이 없습니다",
    "this server has no guest logins": "이 서버는 게스트 로그인을 허용하지 않습니다",
    "too many failed logins; wait a few minutes": "로그인 실패가 너무 많습니다. 몇 분 기다리세요",
    "too many failed attempts; wait a few minutes": "실패한 시도가 너무 많습니다. 몇 분 기다리세요",
    "too many password changes; wait a minute": "비밀번호 변경이 너무 많습니다. 1분 기다리세요",
    "too many requests for new codes; wait a minute": "새 코드 요청이 너무 많습니다. 1분 기다리세요",
    "too many new accounts from this address": "이 주소에서 만든 새 계정이 너무 많습니다",
    "the saved login has expired; log in with your password": "저장된 로그인이 만료되었습니다. 비밀번호로 로그인하세요",
    "session expired; log in again": "세션이 만료되었습니다. 다시 로그인하세요",
    "names are 2-16 letters, digits, spaces or _-.[]()!?": "이름은 2-16자의 글자, 숫자, 공백 또는 _-.[]()!?입니다",
    "that name is reserved": "그 이름은 예약되어 있습니다",
    "that name is not allowed here": "그 이름은 여기서 쓸 수 없습니다",
    "that name belongs to an account": "그 이름은 계정에 등록된 이름입니다",
    "that name is taken": "그 이름은 이미 사용 중입니다",
    "someone with that name is online": "그 이름으로 접속 중인 사람이 있습니다",
    "wrong name or password": "이름 또는 비밀번호가 틀렸습니다",
    "wrong password": "비밀번호가 틀렸습니다",
    "the current password is wrong": "현재 비밀번호가 틀렸습니다",
    "passwords are 6-128 characters": "비밀번호는 6-128자입니다",
    "guests have no password": "게스트는 비밀번호가 없습니다",
    "guests have no account": "게스트는 계정이 없습니다",
    "wrong name or recovery code (each code works once)":
        "이름 또는 복구 코드가 틀렸습니다 (코드는 한 번만 쓸 수 있습니다)",
    "logged in from another place": "다른 곳에서 로그인했습니다",
    "this account is banned for good": "이 계정은 영구 정지되었습니다",
    "this account is banned for good: {reason}": "이 계정은 영구 정지되었습니다: {reason}",
    "this account is banned until {time}": "이 계정은 {time}까지 정지되었습니다",
    "this account is banned until {time}: {reason}": "이 계정은 {time}까지 정지되었습니다: {reason}",
    "you are {status}": "지금은 할 수 없습니다 (상태: {status})",
    "ranked needs an account": "Ranked는 계정이 필요합니다",
    "ranked matches come from the ranked queue on this server": "이 서버의 Ranked 매치는 Ranked 대기열에서만 잡힙니다",
    "your character is locked until this ranked set ends": "이 Ranked 세트가 끝날 때까지 캐릭터가 고정됩니다",
    "the ranked set goes on by itself": "Ranked 세트는 자동으로 이어집니다",
    "you are in a ranked set ({mine}-{theirs}); leave it first (that counts as a loss)":
        "Ranked 세트 중입니다 ({mine}-{theirs}). 먼저 나가세요 (패배로 처리됩니다)",
    "that player is in a ranked set": "그 플레이어는 Ranked 세트 중입니다",
    "you are not in a ranked set": "Ranked 세트 중이 아닙니다",
    "finish your running match with the same game build first": "먼저 같은 게임 빌드로 진행 중인 매치를 끝내세요",
    "this PC ran its last match at {fps} fps; ranked needs at least {min_fps} (both "
    "games run at the slower PC's speed). Close other programs or lower the resolution "
    "scale, then play a casual match to measure again":
        "이 PC는 지난 매치를 {fps}fps로 플레이했습니다. Ranked는 최소 {min_fps}가 필요합니다 (두 게임 모두 느린 PC의 "
        "속도로 돌아갑니다). 다른 프로그램을 닫거나 내부 해상도를 낮춘 뒤, 일반 매치를 한 판 해서 다시 측정하세요",
    "chat: slow down": "채팅: 너무 빠릅니다",
    "history is kept for accounts only": "기록은 계정만 저장됩니다",
    "no such player": "그런 플레이어가 없습니다",
    "no such room": "그런 방이 없습니다",
    "room is full": "방이 가득 찼습니다",
    "you cannot join this room": "이 방에 들어갈 수 없습니다",
    "not in a room": "방에 있지 않습니다",
    "no opponent in the room": "방에 상대가 없습니다",
    "that player runs a different build of the game": "그 플레이어는 다른 게임 빌드를 쓰고 있습니다",
    "finish the match first": "먼저 매치를 끝내세요",
    "finish or leave the running match first": "먼저 진행 중인 매치를 끝내거나 나가세요",
    "that match is over; find a new opponent": "그 매치는 끝났습니다. 새 상대를 찾으세요",
    "your opponent is no longer available": "상대가 더 이상 없습니다",
    "that player is not available": "그 플레이어는 지금 대전할 수 없습니다",
    "busy": "바쁨",
    "one challenge at a time": "도전은 한 번에 하나만",
    "that player has challenges pending": "그 플레이어에게 대기 중인 도전이 있습니다",
    "no such challenge": "그런 도전이 없습니다",
    "challenge no longer possible": "더 이상 도전할 수 없습니다",
    "no such match": "그런 매치가 없습니다",
    "match is {state}": "매치 상태: {state}",
    "you cannot block yourself": "자기 자신은 차단할 수 없습니다",
    "the block list is full ({max})": "차단 목록이 가득 찼습니다 ({max})",
    "that player is not on your block list": "그 플레이어는 차단 목록에 없습니다",
    "you are not in a set": "세트 중이 아닙니다",
    "no such finished match": "그런 종료된 매치가 없습니다",
    "guests cannot have friends; create an account (free)":
        "게스트는 친구를 추가할 수 없습니다. (무료) 계정을 만드세요",
    "there is no account with that name": "그 이름의 계정이 없습니다",
    "you cannot add yourself": "자기 자신은 추가할 수 없습니다",
    "you blocked that player; unblock them first": "그 플레이어를 차단했습니다. 먼저 차단을 해제하세요",
    "your friends list is full ({max})": "친구 목록이 가득 찼습니다 ({max})",
    "your last invite to that friend ended a moment ago; try again in {seconds} s":
        "이 친구에게 보낸 마지막 초대가 방금 끝났습니다. {seconds}초 후에 다시 시도하세요",
    "your last challenge to that player ended a moment ago; try again in {seconds} s":
        "이 플레이어에게 보낸 마지막 도전이 방금 끝났습니다. {seconds}초 후에 다시 시도하세요",
    "too many friend requests from this internet address today; try again tomorrow":
        "오늘 이 인터넷 주소에서 보낸 친구 요청이 너무 많습니다. 내일 다시 시도하세요",
    "you can send {count} friend requests a day; try again tomorrow":
        "친구 요청은 하루에 {count}개까지 보낼 수 있습니다. 내일 다시 시도하세요",
    "{count} of your friend requests are waiting for an answer; cancel some first":
        "보낸 친구 요청 {count}개가 응답을 기다리고 있습니다. 먼저 몇 개를 취소하세요",
    "{name} declined your last request; you can ask again in {days} day(s)":
        "{name}님이 지난 요청을 거절했습니다. {days}일 후 다시 요청할 수 있습니다",
    "that player has too many friend requests waiting": "그 플레이어에게 대기 중인 친구 요청이 너무 많습니다",
    "that player's friends list is full": "그 플레이어의 친구 목록이 가득 찼습니다",
    "no friend request from that player": "그 플레이어의 친구 요청이 없습니다",
    "no friend request to that player": "그 플레이어에게 보낸 친구 요청이 없습니다",
    "that player is not on your friends list": "그 플레이어는 친구 목록에 없습니다",
    "that friend is not online": "그 친구는 접속 중이 아닙니다",
    "that friend's launcher is too old for invites (it needs 1.1.2 or newer)":
        "그 친구의 런처가 너무 오래되어 초대를 받을 수 없습니다 (1.1.2 이상 필요)",
    "create a room first, then invite": "먼저 방을 만든 뒤 초대하세요",
    "that friend is busy right now": "그 친구는 지금 바쁩니다",
    "one invite at a time": "초대는 한 번에 하나만",
    "wait a moment before inviting again": "잠시 기다린 뒤 다시 초대하세요",
    "that player has invites pending": "그 플레이어에게 대기 중인 초대가 있습니다",
    "that invite is over": "그 초대는 끝났습니다",
    "the invite is no longer possible": "더 이상 초대할 수 없습니다",
    "{name} is back in the lobby": "{name}님이 로비로 돌아왔습니다",
    "{name} lost the lobby connection; waiting {seconds} s for them to return":
        "{name}님의 로비 연결이 끊겼습니다. 돌아올 때까지 {seconds}초 기다립니다",
    "your PC ran its last match at {fps} fps": "내 PC는 지난 매치를 {fps}fps로 플레이했습니다",
    "your opponent's PC ran its last match at {fps} fps": "상대 PC는 지난 매치를 {fps}fps로 플레이했습니다",
    "{name}'s PC ran its last match at {fps} fps": "{name}님의 PC는 지난 매치를 {fps}fps로 플레이했습니다",
    "{parts} -- this match runs at the slower PC's speed": "{parts} -- 이 매치는 느린 PC의 속도로 진행됩니다",
    "you two played {count} ranked matches in the last 24 hours; this one is unranked "
    "(limit {max})":
        "두 사람은 최근 24시간 동안 Ranked 매치를 {count}판 했습니다. 이번 매치는 랭크에 반영되지 않습니다 (한도 "
        "{max})",
    "your PC's UDP packets did not reach the lobby server; check the firewall":
        "내 PC의 UDP 패킷이 로비 서버에 닿지 않았습니다. 방화벽을 확인하세요",
    "your opponent reported the result; please report yours": "상대가 결과를 보고했습니다. 내 결과도 보고해 주세요",
    "opponent runs a different build": "상대가 다른 빌드를 쓰고 있습니다",
    "not connected to the lobby": "로비에 연결되어 있지 않습니다",
    "the lobby server did not answer": "로비 서버가 응답하지 않았습니다",
    "no answer to {type}": "{type}에 대한 응답 없음",
    "cannot reach {host}:{port} ({error})": "{host}:{port}에 연결할 수 없습니다 ({error})",
    "the server's certificate does not match the pinned one": "서버 인증서가 고정된 인증서와 다릅니다",
    "this server has no encryption (TLS): a password would cross the internet readable. "
    "Play as a guest, or ask the server's host to set up TLS and give you its "
    "fingerprint.":
        "이 서버는 암호화(TLS)가 없습니다: 비밀번호가 인터넷에서 그대로 보입니다. 게스트로 플레이하거나, 서버 운영자에"
        "게 TLS를 설정하고 지문(fingerprint)을 알려 달라고 하세요.",
    "connection closed": "연결이 닫혔습니다",
    "the server sent a malformed match id": "서버가 잘못된 매치 ID를 보냈습니다",
    "message too long": "메시지가 너무 깁니다",
    "closed": "닫힘",
    "Choose your game package (.pkg) first.": "먼저 게임 패키지(.pkg)를 고르세요.",
    "The package file does not exist: {file}": "패키지 파일이 없습니다: {file}",
    "{file} is not a PS3 package (.pkg).": "{file}은(는) PS3 패키지(.pkg)가 아닙니다.",
    "Choose your license file (.rap) first. The .rap is the PSN license of your own purchase (UP0700-NPUB30009_00-...rap, or EP...rap for the European release): it comes from your PS3's exdata folder or from the tool you used to back up your own purchase. The game cannot be built without your own license.":
        '먼저 라이선스 파일(.rap)을 고르세요. .rap은 직접 구매한 게임의 PSN 라이선스입니다(UP0700-NPUB30009_00-...rap, 유럽판은 EP...rap). PS3의 exdata 폴더나 직접 구매한 게임을 백업할 때 쓴 도구에서 얻을 수 있습니다. 본인의 라이선스가 없으면 게임을 빌드할 수 없습니다.',
    "This package is the Japanese release ({id}). It has different game code and can't be built. The port builds: {supported}.":
        '이 패키지는 일본판({id})입니다. 게임 코드가 달라 빌드할 수 없습니다. 이 포트가 빌드하는 것: {supported}.',
    "{file} is not a PS3 license: a .rap file is exactly 16 bytes.":
        "{file}은(는) PS3 라이선스가 아닙니다. .rap 파일은 정확히 16바이트입니다.",
    "This package has no USRDIR/EBOOT.BIN -- it is not a game package (an add-on or "
    "theme?). The port needs {game}.":
        "이 패키지에는 USRDIR/EBOOT.BIN이 없습니다 -- 게임 패키지가 아닙니다 (추가 콘텐츠나 테마?). 이 포트에는 "
        "{game}이(가) 필요합니다.",
    "This package is \"{title}\" ({id}). The port needs {game}.":
        "이 패키지는 '{title}' ({id})입니다. 이 포트에는 {game}이(가) 필요합니다.",
    "This copy is a different version of the game: \"{title}\" version {version}, content "
    "ID {id} (program SHA-1 {sha}...). The port supports only {game}, content ID "
    "{supported}.":
        "이 사본은 다른 버전의 게임입니다: '{title}' 버전 {version}, 콘텐츠 ID {id} (프로그램 SHA-1 {sha}...). 이 포트"
        "는 {game}, 콘텐츠 ID {supported}만 지원합니다.",
    # 1.2.1: the build names the edition and every edition it builds (tools/build_game.py, docs/EU.md)
    "This package is {edition} (program content ID {id}). The port cannot build this edition, whatever "
    "the license (.rap): it is another build of the game. The port builds: {supported}.":
        "이 패키지는 {edition}입니다 (프로그램 콘텐츠 ID {id}). 라이선스(.rap)와 상관없이 이 포트는 이 에디션을 빌드할 수 없습니다: 게임의 다른 빌드입니다. 빌드할 "
        "수 있는 것: {supported}.",
    "This package is version {version} of the game (program content ID {id}). The port cannot build this "
    "version, whatever the license (.rap). The port builds: {supported}.":
        "이 패키지는 게임의 버전 {version}입니다 (프로그램 콘텐츠 ID {id}). 라이선스(.rap)와 상관없이 이 포트는 이 버전을 빌드할 수 없습니다. 빌드할 수 있는 것: "
        "{supported}.",
    "This copy's program is not one the port knows: \"{title}\" version {version}, content ID {id} (program "
    "SHA-1 {sha}...). The port builds: {supported}.":
        "이 사본의 프로그램은 이 포트가 모르는 것입니다: '{title}' 버전 {version}, 콘텐츠 ID {id} (프로그램 SHA-1 {sha}...). 빌드할 수 있는 것: "
        "{supported}.",
    # 1.1.5: the package's version, read before the build (tools/build_game.py, launcher/core.py)
    "This package is version {version} of the game (program content ID {id}). The port supports only version "
    "{supported}: {game}, content ID {cid}, {size} bytes. This version cannot be used, whatever the license "
    "(.rap).":
        "이 패키지는 게임 버전 {version}입니다 (프로그램 콘텐츠 ID {id}). 이 포트는 버전 {supported}만 "
        "지원합니다: {game}, 콘텐츠 ID {cid}, {size}바이트. 이 버전은 어떤 라이선스(.rap)로도 쓸 수 없습니다.",
    "{id}  ({size} bytes) -- version {version} of the game. The port supports only version {supported}; the "
    "build will refuse this package.":
        "{id}  ({size}바이트) -- 게임 버전 {version}입니다. 이 포트는 버전 {supported}만 지원하므로 빌드에서 이 "
        "패키지는 거부됩니다.",
    "{id}  ({size} bytes) -- its program has content ID {program}, not the supported one ({supported}). The "
    "build will most likely refuse it.":
        "{id}  ({size}바이트) -- 프로그램의 콘텐츠 ID가 {program}로, 지원되는 ID({supported})가 아닙니다. "
        "빌드에서 거부될 가능성이 큽니다.",
    # 1.1.5: the game's own message boxes (launcher/core.py dialog_info, dialog_message)
    "The game shows: \"{text}\" {advice}": "게임 메시지: '{text}' {advice}",
    "Your built game data is probably damaged. Open the Build tab, tick \"Redo every step\" and press BUILD "
    "GAME. If the message comes back, download the package again: it must be exactly {size} bytes.":
        "빌드한 게임 데이터가 손상된 것 같습니다. 빌드 탭을 열고 '모든 단계 다시 하기'를 체크한 뒤 BUILD GAME을 "
        "누르세요. 메시지가 다시 나오면 패키지를 다시 다운로드하세요: 정확히 {size}바이트여야 합니다.",
    "The game could not write its save, so progress may be lost. Check that the disk is not full and that no "
    "antivirus blocks the folder native\\gamedata.":
        "게임이 세이브를 쓰지 못해 진행 상황이 사라질 수 있습니다. 디스크가 가득 차지 않았는지, 백신이 "
        "native\\gamedata 폴더를 막고 있지 않은지 확인하세요.",
    "The game could not read its save. If it happens every time, click Report a problem.":
        "게임이 세이브를 읽지 못했습니다. 매번 이러면 '문제 신고...'를 클릭하세요.",
    "If the game does not go on, click Report a problem.": "게임이 진행되지 않으면 '문제 신고...'를 클릭하세요.",
    # 1.1.5: the launcher's --search ranked|casual (lobby/t5lobby/tk_tab.py search_on_start)
    "Build the game first (Build tab); then the search starts by itself next time.":
        "먼저 게임을 빌드하세요 (빌드 탭). 다음부터는 검색이 자동으로 시작됩니다.",
    "Log in to start the search. Tick \"Remember me\" when you log in with your account: next time --search "
    "logs in and starts searching by itself.":
        "검색을 시작하려면 로그인하세요. 계정으로 로그인할 때 '로그인 유지'를 체크하면 다음부터 --search가 "
        "자동으로 로그인하고 검색을 시작합니다.",
    "Ranked matches need an account: log in with your name and password.":
        "Ranked 매치는 계정이 필요합니다: 이름과 비밀번호로 로그인하세요.",
    # 1.1.5: a build step that prints nothing for long (launcher/core.py step_quiet_hint)
    "The step \"{title}\" has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
    "working. If nothing changes, press Cancel and then BUILD GAME again; build.log has the details.":
        "'{title}' 단계가 {minutes}분 동안 아무것도 출력하지 않았습니다. 느리거나 바쁜 PC에서는 아직 작업 중일 "
        "수 있습니다. 변화가 없으면 취소를 누른 뒤 BUILD GAME을 다시 누르세요. 자세한 내용은 build.log에 "
        "있습니다.",
    "Last program started: {tool}.": "마지막으로 시작된 프로그램: {tool}",
    # 1.2.4: the compile step's progress (launcher/core.py CompileProgress)
    "Compiling: {done} of {total} files done":
        "컴파일 중: {total}개 중 {done}개 파일 완료",
    "Compiling: {done} of {total} files done, less than a minute left":
        "컴파일 중: {total}개 중 {done}개 파일 완료, 1분 미만 남음",
    "Compiling: {done} of {total} files done, about {minutes} min left":
        "컴파일 중: {total}개 중 {done}개 파일 완료, 약 {minutes}분 남음",
    "Compiling {jobs} at a time because only {free} GB of memory are free; closing other programs "
    "makes it faster.":
        "사용 가능한 메모리가 {free} GB뿐이라 한 번에 {jobs}개씩 컴파일합니다. 다른 프로그램을 닫으면 더 빨라집니다.",
    "The license (.rap) does not belong to this package. Use the .rap whose name matches "
    "the package's content ID ({id}).":
        "라이선스(.rap)가 이 패키지의 것이 아닙니다. 이름이 패키지의 콘텐츠 ID({id})와 맞는 .rap를 쓰세요.",
    "The decrypted game program is missing or not a supported version. Tick \"Redo every step\" and press BUILD GAME again.":
        "복호화된 게임 프로그램이 없거나 지원되는 버전이 아닙니다. \"모든 단계 다시 하기\"를 체크하고 BUILD GAME을 다시 누르세요.",
    "Decrypting the game program failed (see the log above). Tick \"Redo every step\" and press BUILD GAME "
    "again; if it fails again, check that the package is {size} bytes.":
        "게임 프로그램 복호화에 실패했습니다 (위 로그 참고). '모든 단계 다시 하기'를 체크하고 BUILD GAME을 다시 누르세"
        "요. 또 실패하면 패키지가 {size}바이트인지 확인하세요.",
    "The package is {size} bytes, the supported one is {supported} bytes: the download is incomplete or it is "
    "a different file. Download it again.":
        "패키지는 {size}바이트인데 지원 패키지는 {supported}바이트입니다: 다운로드가 덜 됐거나 다른 파일입니다. 다시 "
        "다운로드하세요.",
    "The ps3recomp copy in this folder does not match this version of the port. Download "
    "the release again and extract it into an empty folder.":
        "이 폴더의 ps3recomp 사본이 이 버전의 포트와 맞지 않습니다. 릴리스를 다시 받아 빈 폴더에 압축을 푸세요.",
    "Git is needed to download ps3recomp (the recompiler). Install Git, or use a release "
    "zip, which already contains it.":
        "ps3recomp(리컴파일러)를 받으려면 Git이 필요합니다. Git을 설치하거나, 이미 포함된 릴리스 zip을 쓰세요.",
    "This package's Python is missing pycryptodome. Download the release again.":
        "이 패키지의 Python에 pycryptodome이 없습니다. 릴리스를 다시 받으세요.",
    "The C++ build tools (Visual Studio 2022 Build Tools, x64 C++ toolset) are not "
    "installed. Open the launcher's Build tab and click Install next to them.":
        "C++ 빌드 도구(Visual Studio 2022 Build Tools, x64 C++ 도구 세트)가 설치되어 있지 않습니다. 런처의 빌드 탭을 "
        "열고 '없는 항목 설치…'를 클릭하세요.",
    "clang-cl.exe and lld-link.exe were not found in toolchain\\llvm\\bin. Download the "
    "release again.":
        "toolchain\\llvm\\bin에서 clang-cl.exe와 lld-link.exe를 찾을 수 없습니다. 릴리스를 다시 받으세요.",
    "The Windows SDK is missing (needed for Direct3D 12). Install it with the C++ build "
    "tools.":
        "Windows SDK가 없습니다 (Direct3D 12에 필요). C++ 빌드 도구와 함께 설치하세요.",
    "clang-cl (LLVM 16 or newer) was not found. Install LLVM or the Visual Studio "
    "component 'C++ Clang tools for Windows'.":
        "clang-cl(LLVM 16 이상)을 찾을 수 없습니다. LLVM 또는 Visual Studio 구성 요소 'C++ Clang tools for "
        "Windows'를 설치하세요.",
    "CMake and Ninja were not found. Install the Visual Studio component 'C++ CMake "
    "tools for Windows'.":
        "CMake와 Ninja를 찾을 수 없습니다. Visual Studio 구성 요소 'C++ CMake tools for Windows'를 설치하세요.",
    "CMake and Ninja were not found. On macOS: brew install cmake ninja sdl2 glslang spirv-cross":
        "CMake와 Ninja를 찾을 수 없습니다. macOS에서는 다음을 실행하세요: brew install cmake ninja sdl2 glslang spirv-cross",
    "glslang and spirv-cross were not found; the game's shaders need them. "
    "On macOS: brew install glslang spirv-cross":
        "glslang과 spirv-cross를 찾을 수 없습니다. 게임의 셰이더에 필요합니다. macOS에서는 다음을 실행하세요: brew install glslang spirv-cross",
    "Building the game is supported on Windows and macOS only.":
        "게임 빌드는 Windows와 macOS에서만 지원됩니다.",
    "This Python refuses pip install (PEP 668; Homebrew's does). Use a virtual environment: python3 -m venv .venv && .venv/bin/pip install pycryptodome, then run the tools with .venv/bin/python.":
        "이 Python은 pip install을 거부합니다(PEP 668, Homebrew의 Python이 그렇습니다). 가상 환경을 사용하세요: python3 -m venv .venv && .venv/bin/pip install pycryptodome 를 실행한 뒤 도구를 .venv/bin/python 으로 실행하세요.",
    "expected 1 SPU image, found {count}": "SPU 이미지 1개를 기대했지만 {count}개를 찾았습니다",
    "step '{step}' failed: a tool exited with code {code} -- the lines above say why.":
        "'{step}' 단계 실패: 도구가 코드 {code}로 종료했습니다 -- 위 줄에 이유가 있습니다.",
    "cancelled": "취소됨",
    "step '{step}' could not read or write a file: {reason} ({file}). The folder path is "
    "too long for Windows: move the folder to a short path such as C:\\Games\\T5DR.":
        "'{step}' 단계에서 파일을 읽거나 쓸 수 없습니다: {reason} ({file}). 폴더 경로가 Windows에서 쓰기엔 너무 깁니다"
        ": C:\\Games\\T5DR 같은 짧은 경로로 폴더를 옮기세요.",
    "step '{step}' could not read or write a file: {reason} ({file}). Is the disk full, "
    "or does another program (antivirus, OneDrive) hold the file?":
        "'{step}' 단계에서 파일을 읽거나 쓸 수 없습니다: {reason} ({file}). 디스크가 가득 찼거나, 다른 프로그램(백신"
        ", OneDrive)이 파일을 잡고 있나요?",
    "Python 3.10+": "Python 3.10+",
    "pycryptodome (Python AES)": "pycryptodome (Python AES)",
    "ps3recomp source": "ps3recomp 소스",
    "Game runtime (t5dr.exe)": "게임 런타임 (t5dr.exe)",
    "clang-cl + lld-link": "clang-cl + lld-link",
    "C++ build tools (MSVC x64)": "C++ 빌드 도구 (MSVC x64)",
    "Windows SDK (Direct3D 12)": "Windows SDK (Direct3D 12)",
    "clang-cl 16+ (LLVM)": "clang-cl 16+ (LLVM)",
    "CMake + Ninja": "CMake + Ninja",
    "Xcode command line tools (clang)": "Xcode 명령줄 도구 (clang)",
    "not found -- xcode-select --install": "찾을 수 없음 -- xcode-select --install",
    "missing -- brew install cmake ninja": "없음 -- brew install cmake ninja",
    "glslang + spirv-cross (Metal shaders)": "glslang + spirv-cross (Metal 셰이더)",
    "missing -- brew install glslang spirv-cross": "없음 -- brew install glslang spirv-cross",
    "{version} at {path}": "{version} ({path})",
    "installed": "설치됨",
    "missing -- pip install pycryptodome": "없음 -- pip install pycryptodome",
    "included in this package": "이 패키지에 포함됨",
    "git checkout in deps/": "deps/의 git 체크아웃",
    "not present -- will be downloaded with Git": "없음 -- Git으로 다운로드합니다",
    "not present and Git is missing": "없고 Git도 없음",
    "precompiled, included in this package": "미리 컴파일됨, 이 패키지에 포함",
    "missing from toolchain\\llvm -- extract the release zip again": "toolchain\\llvm에 없음 -- 릴리스 zip을 다시 압축 해제하세요",
    "missing from this folder -- extract the release zip again": "이 폴더에 없음 -- 릴리스 zip을 다시 압축 해제하세요",
    "This folder is incomplete ({folders} missing). Extract the release zip again with \"Extract All\" into a short path such as {example}, then start T5DR Online.exe from there -- not from inside the zip.":
        "이 폴더는 불완전합니다({folders} 없음). 릴리스 zip을 \"모두 압축 풀기\"로 {example} 같은 짧은 경로에 다시 풀고, 거기서 T5DR Online.exe를 실행하세요. zip 안에서 실행하지 마세요.",
    "This folder is incomplete: extract the release zip again (see the Build tab).": "이 폴더는 불완전합니다: 릴리스 zip을 다시 압축 해제하세요(빌드 탭 참고).",
    "not found": "찾을 수 없음",
    "missing {tools}": "없음: {tools}",
    "System information and the settings you use": "시스템 정보와 사용 중인 설정",
    "What happened (what you wrote)": "무슨 일이 있었는지 (내가 쓴 내용)",
    "Launcher log": "런처 로그",
    "Game log (the newest one)": "게임 로그 (최신)",
    "Game log (the newest {count})": "게임 로그 (최신 {count}개)",
    "Build log": "빌드 로그",
    "Build log (the last build went fine)": "빌드 로그 (마지막 빌드는 정상)",
    "Online: the files of the last match": "온라인: 지난 매치의 파일",
    "controls.ini (your button settings)": "controls.ini (버튼 설정)",
    "Desync dumps (game state numbers, binary)": "디싱크 덤프 (게임 상태 수치, 바이너리)",
    "The last replay (the inputs of the last online session, without names)":
        "최신 리플레이(마지막 온라인 세션의 입력, 이름 없음)",
    "could not be cleaned of private data": "개인 정보를 지울 수 없음",
    "no room left in the size limit": "크기 한도에 남은 공간 없음",
    "could not be read": "읽을 수 없음",
    "The launcher cannot write next to its folder or into it, so it cannot update "
    "itself. Download the zip from the releases page instead.":
        "런처가 자기 폴더 옆이나 안에 쓸 수 없어 스스로 업데이트할 수 없습니다. 대신 릴리스 페이지에서 zip을 받으세요"
        ".",
    "Refused to download from {host}: not this project's GitHub releases.":
        "{host}에서의 다운로드를 거부했습니다: 이 프로젝트의 GitHub 릴리스가 아닙니다.",
    "The download came from {host}. Nothing was changed.":
        "다운로드가 {host}에서 왔습니다. 아무것도 바뀌지 않았습니다.",
    "GitHub did not return a published release.": "GitHub가 공개된 릴리스를 돌려주지 않았습니다.",
    "The latest release has an unexpected version ({tag}).": "최신 릴리스의 버전이 예상과 다릅니다 ({tag}).",
    "Release {version} has no {name} with SHA256SUMS yet.":
        "릴리스 {version}에 아직 SHA256SUMS와 함께 {name}이(가) 없습니다.",
    "The downloaded release does not say it is version {version}. Nothing was changed.":
        "받은 릴리스가 버전 {version}이라고 표시하지 않습니다. 아무것도 바뀌지 않았습니다.",
    "The downloaded release has no launcher. Nothing was changed.":
        "받은 릴리스에 런처가 없습니다. 아무것도 바뀌지 않았습니다.",
    "This folder has no python\\pythonw.exe, so the launcher cannot update itself (a "
    "development checkout?). Download the zip from the releases page instead.":
        "이 폴더에 python\\pythonw.exe가 없어 런처가 스스로 업데이트할 수 없습니다 (개발용 체크아웃?). 대신 릴리스 "
        "페이지에서 zip을 받으세요.",
    "The download was sent to {host}, which is not GitHub's storage for this project. "
    "Nothing was changed.":
        "다운로드가 이 프로젝트의 GitHub 저장소가 아닌 {host}(으)로 보내졌습니다. 아무것도 바뀌지 않았습니다.",
    "Release {version}: {name} is not on this project's GitHub releases.":
        "릴리스 {version}: {name}이(가) 이 프로젝트의 GitHub 릴리스에 없습니다.",
    "Release {version}: {name} is still being uploaded.": "릴리스 {version}: {name}을(를) 아직 업로드하는 중입니다.",
    "The download stopped early ({done} of {total} bytes). Try again.":
        "다운로드가 일찍 멈췄습니다 ({done} / {total}바이트). 다시 시도하세요.",
    "The download is not a readable zip ({error}). Nothing was changed.":
        "다운로드한 파일이 읽을 수 있는 zip이 아닙니다 ({error}). 아무것도 바뀌지 않았습니다.",
    "The download unpacks to far more than a release should. Nothing was changed.":
        "다운로드를 풀면 릴리스보다 훨씬 커집니다. 아무것도 바뀌지 않았습니다.",
    "Not enough free disk space: the update needs about {need} MB next to the folder, "
    "{free} MB are free.":
        "디스크 공간이 부족합니다: 업데이트에 폴더 옆 약 {need}MB가 필요한데, {free}MB만 남아 있습니다.",
    "SHA256SUMS of release {version} has no line for {name}. Nothing was changed.":
        "릴리스 {version}의 SHA256SUMS에 {name} 줄이 없습니다. 아무것도 바뀌지 않았습니다.",
    "SHA256SUMS and GitHub disagree about the download's checksum. Nothing was changed.":
        "SHA256SUMS와 GitHub의 다운로드 체크섬이 다릅니다. 아무것도 바뀌지 않았습니다.",
    "The download is damaged or not the published file: its SHA-256 is {got}..., "
    "SHA256SUMS says {want}.... Nothing was changed.":
        "다운로드가 손상되었거나 공개된 파일이 아닙니다: SHA-256이 {got}...인데 SHA256SUMS는 {want}...입니다. 아무것도"
        " 바뀌지 않았습니다.",
    "The downloaded release has no python\\pythonw.exe. Nothing was changed.":
        "받은 릴리스에 python\\pythonw.exe가 없습니다. 아무것도 바뀌지 않았습니다.",
    "The download is far bigger than a release should be. Nothing was changed.":
        "다운로드가 릴리스로서는 너무 큽니다. 아무것도 바뀌지 않았습니다.",
    "The download contains an unexpected path ({name}: {why}). Nothing was changed.":
        "다운로드에 예상치 못한 경로가 있습니다 ({name}: {why}). 아무것도 바뀌지 않았습니다.",
    "The download contains an unexpected path ({name}). Nothing was changed.":
        "다운로드에 예상치 못한 경로가 있습니다 ({name}). 아무것도 바뀌지 않았습니다.",
    "Cancelled.": "취소했습니다.",
    "Could not download or unpack the update ({error}). Nothing was changed.":
        "업데이트를 다운로드하거나 압축을 풀 수 없습니다 ({error}). 아무것도 바뀌지 않았습니다.",
    "The download is damaged ({error}). Nothing was changed.":
        "다운로드가 손상되었습니다 ({error}). 아무것도 바뀌지 않았습니다.",
    "the new release contains {names} (the player's files)":
        "새 릴리스에 {names}이(가) 들어 있습니다 (플레이어의 파일)",
    "release.json does not say {version} after the swap": "교체 후 release.json에 {version}이(가) 없습니다",
    "launcher\\t5dr_launcher.pyw is missing after the swap": "교체 후 launcher\\t5dr_launcher.pyw가 없습니다",
    "python\\pythonw.exe is missing after the swap": "교체 후 python\\pythonw.exe가 없습니다",
    "the update plan is incomplete": "업데이트 계획이 불완전합니다",
    "the launcher did not close": "런처가 닫히지 않았습니다",
    "programs from the folder were still running ({names}); close them and try again":
        "폴더의 프로그램이 아직 실행 중이었습니다 ({names}). 닫고 다시 시도하세요",
    "the new launcher {version} did not start": "새 런처 {version}이(가) 시작되지 않았습니다",
    "the new launcher did not confirm startup before the timeout":
        "새 런처가 제한 시간 내에 시작을 확인하지 않았습니다",
    "could not replace the program files: {error}": "프로그램 파일을 바꿀 수 없습니다: {error}",
    "unexpected error: {error}": "예기치 않은 오류: {error}",
    "GitHub asks to wait with update checks until {time}.": "GitHub가 {time}까지 업데이트 확인을 기다려 달라고 합니다.",
    "GitHub limits update checks right now. Try again later.":
        "GitHub가 지금 업데이트 확인을 제한하고 있습니다. 나중에 다시 시도하세요.",
    "GitHub answered with error {code}. Try again later.":
        "GitHub가 오류 {code}로 응답했습니다. 나중에 다시 시도하세요.",
    "No connection to GitHub. Check the internet connection and try again.":
        "GitHub에 연결할 수 없습니다. 인터넷 연결을 확인하고 다시 시도하세요.",
    "A build is running. Update when it is finished.": "빌드가 진행 중입니다. 끝난 뒤 업데이트하세요.",
    "The game is running. Close it first, then update.": "게임이 실행 중입니다. 먼저 닫은 뒤 업데이트하세요.",
    "'Host for friends' is running. Stop hosting first, then update.":
        "'친구용 호스트'가 실행 중입니다. 먼저 호스트를 멈춘 뒤 업데이트하세요.",
    "An online match was found. Update after the match.": "온라인 매치가 잡혔습니다. 매치가 끝난 뒤 업데이트하세요.",
    "An online match is running. Update after the match.":
        "온라인 매치가 진행 중입니다. 매치가 끝난 뒤 업데이트하세요.",
    "You are searching for or playing an online match. Update afterwards.":
        "온라인 매치를 찾거나 플레이하는 중입니다. 끝난 뒤 업데이트하세요.",
    "Other programs from this folder are still running ({names}): another launcher "
    "window, the game or a lobby server. Close them, then update.":
        "이 폴더의 다른 프로그램이 아직 실행 중입니다 ({names}): 다른 런처 창, 게임 또는 로비 서버. 닫은 뒤 업데이트하"
        "세요.",
    "not a plain relative path": "단순 상대 경로가 아님",
    "'.', '..' or an empty part": "'.', '..' 또는 빈 부분",
    "outside the folder {folder}": "{folder} 폴더 바깥",
    "named like the player's own files": "플레이어 파일과 같은 이름",
    "a name Windows does not keep as written": "Windows가 쓴 그대로 저장하지 않는 이름",
    "Release {version} is a test version; it is not installed automatically.":
        "릴리스 {version}은(는) 테스트 버전이라 자동으로 설치되지 않습니다.",
    "Release {version} is not signed with the project's release key (no SHA256SUMS.sig). It was not made by "
    "the project's release process; nothing was changed.":
        "릴리스 {version}은(는) 프로젝트의 릴리스 키로 서명되지 않았습니다 (SHA256SUMS.sig 없음). 프로젝트의 릴리스 "
        "과정에서 만들어진 것이 아닙니다. 아무것도 바뀌지 않았습니다.",
    "Release {version} failed the signature check ({error}). It was not made by the project's release "
    "process; nothing was changed.":
        "릴리스 {version}이(가) 서명 확인을 통과하지 못했습니다 ({error}). 프로젝트의 릴리스 과정에서 만들어진 것이 "
        "아닙니다. 아무것도 바뀌지 않았습니다.",
    "idle": "대기 중",
    "room": "방에 있음",
    "queue": "검색 중",
    "match": "매치 중",
    "playing": "플레이 중",
    # ---- lobby/t5lobby/discord_rpc.py
    "In lobby": "로비에서 대기 중",
    "Searching ranked": "Ranked 검색 중",
    "Searching quick match": "Quick Match 검색 중",
    "Ranked, Set {mine}-{theirs}": "Ranked, 세트 {mine}-{theirs}",
    "Ranked": "Ranked",
    "Casual": "일반",
    "In match: {mine} vs {theirs} ({what})": "대전 중: {mine} vs {theirs} ({what})",
    "In match ({what})": "대전 중 ({what})",
    # ---- lobby/t5lobby/lag.py
    "Ping {ping} ms should mean about {frames} frames behind.":
        "핑 {ping}ms라면 약 {frames}프레임 뒤처지는 것이 정상입니다.",
    "The games did not report how it went, so there is nothing to compare.":
        "게임들이 결과를 알려 주지 않아 비교할 것이 없습니다.",
    "It was {observed}.": "실제로는 {observed}였습니다.",
    "That is what the ping explains.": "핑으로 설명되는 수준입니다.",
    "That is more than the ping explains.": "핑으로 설명되는 것보다 많습니다.",
    "Both PCs ran below full speed.": "두 PC 모두 최고 속도보다 느리게 돌았습니다.",
    "Your PC was the slow one ({fps} fps).": "내 PC가 느렸습니다 ({fps}fps).",
    "Your PC was the slow one.": "내 PC가 느렸습니다.",
    "Your opponent's PC was the slow one ({fps} fps).": "상대 PC가 느렸습니다 ({fps}fps).",
    "Your opponent's PC was the slow one.": "상대 PC가 느렸습니다.",
    "Both PCs kept up, so the connection stalled now and then (jitter or lost packets).":
        "두 PC 모두 속도를 따라갔으니, 연결이 가끔 멈췄던 것입니다 (지터 또는 패킷 손실).",
    "This match lagged: the games waited {secs} s for each other's inputs.":
        "이 대전은 랙이 있었습니다. 게임들이 서로의 입력을 {secs}초 기다렸습니다.",
    "A wired connection and no uploads during matches help.":
        "유선 연결을 쓰고 대전 중에는 업로드를 하지 않으면 도움이 됩니다.",
    # ---- lobby/t5lobby/match_driver.py
    "Your opponent closed the game.": "상대가 게임을 닫았습니다.",
    "The connection to your opponent's game was lost.": "상대 게임과의 연결이 끊겼습니다.",
    "Your opponent's game stopped responding.": "상대 게임이 응답하지 않습니다.",
    "Your opponent's game did not get to the fight.": "상대 게임이 대전까지 가지 못했습니다.",
    "Your opponent's game was restarted; the match cannot go on.":
        "상대 게임이 다시 시작되어 매치를 계속할 수 없습니다.",
    "Loading the fight took too long on this PC (slow disk or a busy PC?); the match was stopped.":
        "이 PC에서 대전 로딩이 너무 오래 걸렸습니다 (느린 디스크 또는 바쁜 PC?). 대전이 중단되었습니다.",
    "Loading the fight took too long on your opponent's PC; the match was stopped.":
        "상대 PC에서 대전 로딩이 너무 오래 걸렸습니다. 대전이 중단되었습니다.",
    "Your opponent's game could not be reached (firewall or router?).":
        "상대 게임에 연결할 수 없습니다 (방화벽 또는 공유기?).",
    "Your opponent's game is a different build.": "상대 게임의 빌드가 다릅니다.",
    "Your opponent's game is in another match.": "상대 게임이 다른 매치 중입니다.",
    "The game could not open its network port (another program uses it?).":
        "게임이 네트워크 포트를 열 수 없습니다 (다른 프로그램이 쓰는 중?).",
    "You closed the game during the match: it counts as a loss.": "매치 중에 게임을 닫았습니다: 패배로 처리됩니다.",
    "The game could not get back to character select and closed itself; it starts again for your next match.":
        "게임이 캐릭터 선택으로 돌아가지 못해 스스로 종료했습니다. 다음 매치 때 다시 시작합니다.",
    "Your opponent does not want a rematch.": "상대가 Rematch를 원하지 않습니다.",
    "The game is not running any more; leaving the rematch.": "게임이 더 이상 실행 중이 아니어서 Rematch에서 나갑니다.",
    "Rematch against {name}: same connection, the game stays open.":
        "{name}님과 Rematch: 같은 연결, 게임은 열린 채로 둡니다.",
    "The game could not start; leaving the match.": "게임을 시작할 수 없어 매치에서 나갑니다.",
    "Playing against {summary}": "대전 상대: {summary}",
    "The game did not answer its control channel; it is restarted for every opponent "
    "from now on.":
        "게임이 제어 채널에 응답하지 않았습니다. 이제부터 상대마다 게임을 다시 시작합니다.",
    "Character select...": "캐릭터 선택...",
    "Character select: the fighters come from the launcher, nothing to pick in the game...":
        "캐릭터 선택: 런처에서 설정한 캐릭터를 사용합니다. 게임에서 고를 필요가 없습니다...",
    "The game is starting...": "게임 시작 중...",
    "Fight!": "Fight!",
    "Loading the fight...": "대전 불러오는 중...",
    "Stage select...": "스테이지 선택...",
    "At character select, waiting for the next match.": "캐릭터 선택 화면에서 다음 매치를 기다리는 중.",
    "Match over.": "매치 종료.",
    "Ignored a result the game wrote for an earlier match.": "게임이 이전 매치에 대해 기록한 결과를 무시했습니다.",
    "The match could not be finished ({reason}).": "매치를 끝낼 수 없었습니다 ({reason}).",
    "The match could not be played ({reason}).": "매치를 할 수 없었습니다 ({reason}).",
    "The game stopped unexpectedly; the match does not count (repeated crashes do).":
        "게임이 예기치 않게 종료되었습니다. 이 매치는 집계되지 않습니다 (반복되는 충돌은 집계됨).",
    "Result sent (the games went out of sync on {frames} frames); waiting for the "
    "lobby...":
        "결과를 보냈습니다 ({frames}프레임에서 게임 동기화가 어긋남). 로비를 기다리는 중...",
    "Result sent; waiting for the lobby...": "결과를 보냈습니다. 로비를 기다리는 중...",
    "Lobby: {message}": "로비: {message}",
    # ---- lobby/t5lobby/padnav.py
    "(+{count} more)": "(+{count}개 더)",
    # ---- lobby/t5lobby/ranks.py
    "{wins}W {losses}L": "{wins}승 {losses}패",
    "{draws}D": "{draws}무",
    "{rank} (placement {done}/{total})": "{rank} (배치 {done}/{total})",
    # ---- lobby/t5lobby/sets.py
    "a game was too short to count": "경기가 너무 짧아 집계되지 않았습니다",
    "a fight ended without a winner": "승자 없이 끝난 대전이 있었습니다",
    "too many games without a winner": "승자 없는 경기가 너무 많았습니다",
    "left after the lag check": "랙 체크 후 나감",
    "the lobby server restarted": "로비 서버가 다시 시작되었습니다",
    "a player left right away": "한 플레이어가 바로 나갔습니다",
    "the next game could not start": "다음 경기를 시작할 수 없었습니다",
    "a player left before a game counted": "경기가 집계되기 전에 한 플레이어가 나갔습니다",
    "a player lost the lobby connection": "한 플레이어의 로비 연결이 끊겼습니다",
    "set won": "세트 승리",
    "set lost": "세트 패배",
    "Set {mine}-{theirs}": "세트 {mine}-{theirs}",
    "game {number} of {best}": "{best}판 중 {number}경기",
    "game {number} of {best} again (no winner)": "{best}판 중 {number}경기 다시 (승자 없음)",
    "starts in {seconds} s": "{seconds}초 후 시작",
    "The set does not count ({why}); no rating change": "이 세트는 집계되지 않습니다 ({why}). 레이팅 변동 없음",
    "The set does not count; no rating change": "이 세트는 집계되지 않습니다. 레이팅 변동 없음",
    "You won the set (your opponent left it)": "세트 승리 (상대가 나감)",
    "You won the set": "세트 승리",
    "You lost the set (you left it)": "세트 패배 (내가 나감)",
    "You lost the set": "세트 패배",
    "You won the set {mine}-{theirs}": "세트 {mine}-{theirs} 승리",
    "You lost the set {mine}-{theirs}": "세트 {mine}-{theirs} 패배",
    "set game {number}": "세트 {number}경기",
    # 1.1.9: who left a ranked set, and how; a player away from the set (sets.py, tk_tab.py, the server)
    "You won the set ({how})":
        "세트 승리 ({how})",
    "You lost the set ({how})":
        "세트 패배 ({how})",
    "you left the set":
        "내가 세트를 나감",
    "your opponent left the set":
        "상대가 세트를 나감",
    "you did not come back within {seconds} s":
        "내가 {seconds}초 안에 돌아오지 않음",
    "your opponent did not come back within {seconds} s":
        "상대가 {seconds}초 안에 돌아오지 않음",
    "you quit a game":
        "내가 경기를 그만둠",
    "your opponent quit a game":
        "상대가 경기를 그만둠",
    "you lost the connection":
        "내 연결이 끊김",
    "your opponent lost the connection":
        "상대의 연결이 끊김",
    "your side could not connect":
        "내 쪽이 연결하지 못함",
    "your opponent's side could not connect":
        '상대 쪽이 연결하지 못함',
    "a player did not come back in time":
        "한 플레이어가 제시간에 돌아오지 않았습니다",
    "played again: a player was away":
        "다시 진행: 한 플레이어가 자리에 없었음",
    "A player was away; the set's game starts again.":
        '한 플레이어가 자리에 없었습니다. 세트 경기를 다시 시작합니다.',
    "{name} is reconnecting -- {seconds} s left":
        "{name}님이 다시 연결 중 -- {seconds}초 남음",
    "{name} is back; the set goes on":
        "{name}님이 돌아왔습니다. 세트를 계속합니다",
    "you are back in the ranked set ({mine}-{theirs}); the next game starts soon":
        "랭크 세트로 돌아왔습니다 ({mine}-{theirs}). 다음 경기가 곧 시작됩니다",
    # ---- lobby/t5lobby/tk_tour.py, tour_text.py (tournaments)
    "A set is played like a casual set with the in-game select; results come from the games. Players who do not accept a called set in time are out.": "세트는 게임 안 캐릭터 선택이 있는 일반 세트처럼 진행되고, 결과는 게임에서 가져옵니다. 호출된 세트를 제때 수락하지 않으면 탈락합니다.",
    "Accepted. Waiting for {name}...": "수락했습니다. {name}님을 기다리는 중...",
    "Bracket": "대진표",
    "CALLED": "호출됨",
    "Cancel tournament": "토너먼트 취소",
    "Cancel {name}? Nobody can play it any more.": "{name}을(를) 취소할까요? 더 이상 아무도 진행할 수 없습니다.",
    "Cancelled": "취소됨",
    "Champion: {name}": "우승: {name}",
    "Check in": "체크인",
    "Check-in": "체크인",
    "Check-in 10 minutes before": "10분 전 체크인",
    "Check-in 15 minutes before": "15분 전 체크인",
    "Check-in 30 minutes before": "30분 전 체크인",
    "Check-in 5 minutes before": "5분 전 체크인",
    "Check-in 60 minutes before": "60분 전 체크인",
    "Check-in for {name} is open: check in on the Tournaments page, or you are not in the bracket.": "{name}의 체크인이 열렸습니다: 토너먼트 페이지에서 체크인하지 않으면 대진표에 들어가지 못합니다.",
    "Checked in.": "체크인 완료.",
    "Click a set in the bracket.": "대진표에서 세트를 클릭하세요.",
    "Create": "만들기",
    "Create tournament": "토너먼트 만들기",
    "Create...": "만들기...",
    "Disqualify": "실격 처리",
    "Disqualify which player (name)?": "실격 처리할 플레이어 (이름)?",
    "Disqualify...": "실격 처리...",
    "Double elimination": "더블 엘리미네이션",
    "Final": "결승",
    "Finished": "종료",
    "First to 2 games (best of 3)": "2승 선승 (3판 승부)",
    "First to 3 games (best of 5)": "3승 선승 (5판 승부)",
    "Format": "방식",
    "Grand final": "그랜드 파이널",
    "Grand final reset": "그랜드 파이널 (리셋)",
    "LIVE": "진행 중",
    "Leave the tournament set": "토너먼트 세트 나가기",
    "Leave this tournament set?\n\nYou lose the set.": "이 토너먼트 세트에서 나갈까요?\n\n세트 패배로 처리됩니다.",
    "Losers final": "루저스 결승",
    "Losers round {number}": "루저스 {number}라운드",
    "Losers semi-final": "루저스 준결승",
    "NEEDS THE ORGANIZER": "주최자 확인 필요",
    "No check-in": "체크인 없음",
    "No tournament selected": "선택한 토너먼트 없음",
    "Only tournament hosts can create tournaments. Ask the server's owner for a host slot.":
        "토너먼트 호스트만 토너먼트를 만들 수 있습니다. 서버 운영자에게 호스트 자리를 요청하세요.",
    "Pick a tournament to see its bracket.": "토너먼트를 고르면 대진표가 보입니다.",
    "Pick one in the list, or create one.": "목록에서 고르거나 새로 만드세요.",
    "Players": "인원",
    "Players at most": "최대 인원",
    "Players: {list}": "참가자: {list}",
    "Quarter-final": "8강",
    "Random seeding": "무작위 시드",
    "Report a result": "결과 입력",
    "Reset set": "세트 초기화",
    "Reset set {set}? It is played again from 0-0.": "{set} 세트를 초기화할까요? 0-0부터 다시 진행합니다.",
    "Round {number}": "{number}라운드",
    "Running": "진행 중",
    "Seeded by rating": "레이팅 순 시드",
    "Seeding": "시드 배정",
    "Semi-final": "준결승",
    "Sets": "세트",
    "Side 1 wins": "1번 측 승리",
    "Side 2 wins": "2번 측 승리",
    "Sign up": "참가 신청",
    "Sign-up": "참가 신청 중",
    "Single elimination": "싱글 엘리미네이션",
    "Start now": "지금 시작",
    "Start {name} now, with the players who are in?": "참가 중인 플레이어로 {name}을(를) 지금 시작할까요?",
    "Starts": "시작",
    "TOURNAMENT": "토너먼트",
    "TOURNAMENT SET · BEST OF {best}": "토너먼트 세트 · {best}판 승부",
    "The bracket is drawn when the tournament starts.": "대진표는 토너먼트가 시작될 때 만들어집니다.",
    "The name needs 3 characters or more.": "이름은 3자 이상이어야 합니다.",
    "The organizer decided your tournament set.": "주최자가 토너먼트 세트를 결정했습니다.",
    "The organizer reset your tournament set; it is called again.": "주최자가 토너먼트 세트를 초기화했습니다. 다시 호출됩니다.",
    "The set goes on at {mine}-{theirs}.": "세트가 {mine}-{theirs}에서 이어집니다.",
    "The set has no result; the tournament calls it again or its organizer decides": "세트에 결과가 없습니다. 토너먼트가 다시 호출하거나 주최자가 결정합니다",
    "The set is called again.": "세트가 다시 호출되었습니다.",
    "The tournament was cancelled.": "토너먼트가 취소되었습니다.",
    "The tournament {name} has started: you are seed {seed} of {players}. Your sets are called here.": "토너먼트 {name}이(가) 시작되었습니다: {players}명 중 {seed}번 시드입니다. 세트는 여기서 호출됩니다.",
    "The tournament {name} is over: {champion} won it.": "토너먼트 {name}이(가) 끝났습니다: 우승은 {champion}님.",
    "The tournament {name} is over: {champion} won it. You finished {place}.": "토너먼트 {name}이(가) 끝났습니다: 우승은 {champion}님. 최종 {place}입니다.",
    "The tournament {name} was cancelled by its organizer.": "주최자가 토너먼트 {name}을(를) 취소했습니다.",
    "The tournament {name} was cancelled: not enough players.": "토너먼트 {name}이(가) 취소되었습니다: 인원 부족.",
    "This tournament had no bracket.": "이 토너먼트는 대진표가 없었습니다.",
    "This tournament is for another build of the game.": "이 토너먼트는 다른 빌드의 게임용입니다.",
    "Tournament": "토너먼트",
    "Tournament set": "토너먼트 세트",
    "Tournament set vs {name}": "{name}님과 토너먼트 세트",
    "Tournament {name} created.": "토너먼트 {name}을(를) 만들었습니다.",
    "Tournament {name}: set {set} needs you ({why}). Report the result or reset it.": "토너먼트 {name}: {set} 세트에 확인이 필요합니다 ({why}). 결과를 입력하거나 초기화하세요.",
    "Tournament {name}: {code}": "토너먼트 {name}: {code}",
    "Tournaments": "토너먼트",
    "Winners final": "위너스 결승",
    "Winners round {number}": "위너스 {number}라운드",
    "Winners semi-final": "위너스 준결승",
    "Withdraw": "기권",
    "Withdraw from {name}? You are out of the tournament.": "{name}에서 기권할까요? 토너먼트에서 탈락합니다.",
    "Write the start time as HH:MM, e.g. 20:30.": "시작 시각은 HH:MM 형식으로 쓰세요. 예: 20:30.",
    "You are checked in.": "체크인했습니다.",
    "You are in. Your next set is called here when its players are known.": "참가 중입니다. 다음 세트는 상대가 정해지면 여기서 호출됩니다.",
    "You are out of {name}.": "{name}에서 탈락했습니다.",
    "You are out of {name}: {place}.": "{name}에서 탈락했습니다: {place}.",
    "You are out of {name}: {why}.": "{name}에서 탈락했습니다: {why}.",
    "You are out: {why}.": "탈락했습니다: {why}.",
    "You are signed up.": "참가 신청했습니다.",
    "You are signed up. Check in now, or you are not in the bracket.": "참가 신청했습니다. 지금 체크인하지 않으면 대진표에 들어가지 못합니다.",
    "You did not check in for {name}; the tournament started without you.": "{name}에 체크인하지 않아 토너먼트가 나 없이 시작되었습니다.",
    "You finished {place}.": "최종 {place}입니다.",
    "You left the tournament.": "토너먼트에서 나갔습니다.",
    "You won the tournament {name}!": "토너먼트 {name}에서 우승했습니다!",
    "Your next set: {set}.": "다음 세트: {set}.",
    "Your opponent did not show up: you win the set.": "상대가 오지 않았습니다: 세트 승리입니다.",
    "Your opponent is out of the tournament: you win the set.": "상대가 토너먼트에서 탈락했습니다: 세트 승리입니다.",
    "Your tournament set has no result; the organizer decides how it goes on.": "토너먼트 세트에 결과가 없습니다. 주최자가 진행 방법을 결정합니다.",
    "Your tournament set is ready": "토너먼트 세트가 준비되었습니다",
    "accept within {seconds} s": "{seconds}초 안에 수락",
    "accepted -- waiting for {name}...": "수락함 -- {name}님을 기다리는 중...",
    "best of {best}": "{best}판 승부",
    "bye": "부전승",
    "check-in from {time}": "{time}부터 체크인",
    "decided by the organizer": "주최자 결정",
    "did not show up": "불참",
    "disqualified": "실격",
    "disqualified by the organizer": "주최자에 의한 실격",
    "ended {time}": "{time}에 종료",
    "in 1 hour": "1시간 후",
    "in 10 minutes": "10분 후",
    "in 12 hours": "12시간 후",
    "in 15 minutes": "15분 후",
    "in 2 hours": "2시간 후",
    "in 24 hours": "24시간 후",
    "in 3 hours": "3시간 후",
    "in 30 minutes": "30분 후",
    "in 5 minutes": "5분 후",
    "in 6 hours": "6시간 후",
    "no-show": "불참",
    "nobody": "없음",
    "none yet": "아직 없음",
    "not needed": "필요 없음",
    "or at (HH:MM)": "또는 시각 (HH:MM)",
    "organizer {name}": "주최자 {name}",
    "place {place}": "{place}위",
    "rated": "레이팅 반영",
    "results disputed": "결과 이의",
    "started {time}": "{time}에 시작함",
    "starts {time}": "{time} 시작",
    "waiting": "미정",
    "withdrew": "기권",
    "{format}, best of {best}": "{format}, {best}판 승부",
    "{name} has accepted.": "{name}님이 수락했습니다.",
    "{name} is not online yet.": "{name}님은 아직 접속하지 않았습니다.",
    "{name} wins": "{name} 승리",
    "{name} wins set {set}?": "{set} 세트를 {name}님의 승리로 할까요?",
    "{name}'s tournament": "{name}님의 토너먼트",
    "{players} of {max} players": "{max}명 중 {players}명",
    "The organizer decided the set.": "주최자가 세트를 결정했습니다.",
    # ---- lobby/t5lobby/i18n_known.py: lobby/t5lobby/server/tournaments.py
    "tournaments need an account": "토너먼트는 계정이 필요합니다",
    "no such tournament": "그런 토너먼트가 없습니다",
    "only the server's organizers can create tournaments here": "이 서버에서는 지정된 주최자만 토너먼트를 만들 수 있습니다",
    "a tournament name is 3-40 characters": "토너먼트 이름은 3~40자입니다",
    "the format is single or double elimination": "방식은 싱글 또는 더블 엘리미네이션입니다",
    "a set is first to 2 or first to 3 games": "세트는 2승 또는 3승 선승제입니다",
    "the player limit is 8, 16, 32 or 64": "최대 인원은 8, 16, 32, 64명 중 하나입니다",
    "the check-in window is 0, 5, 10, 15, 30 or 60 minutes": "체크인 시간은 0, 5, 10, 15, 30, 60분 중 하나입니다",
    "seeding is random or by rating": "시드 배정은 무작위 또는 레이팅 순입니다",
    "that start time has passed": "그 시작 시간은 이미 지났습니다",
    "a tournament starts within {days} days": "토너먼트는 {days}일 안에 시작해야 합니다",
    "this server has as many tournaments as it takes; try again later": "이 서버는 이미 받을 수 있는 만큼 토너먼트가 있습니다. 나중에 다시 시도하세요",
    "you already run {count} tournaments; finish or cancel one first": "이미 토너먼트 {count}개를 주최 중입니다. 먼저 하나를 끝내거나 취소하세요",
    "update the launcher to play in tournaments": "토너먼트에 참가하려면 런처를 업데이트하세요",
    "sign-up for that tournament is closed": "그 토너먼트는 참가 신청이 마감되었습니다",
    "that tournament is played with another build of the game": "그 토너먼트는 다른 빌드의 게임으로 진행됩니다",
    "that tournament is full": "그 토너먼트는 정원이 찼습니다",
    "you are not in that tournament": "그 토너먼트에 참가하고 있지 않습니다",
    "that tournament is over": "그 토너먼트는 끝났습니다",
    "check-in is not open": "체크인이 열려 있지 않습니다",
    "that tournament is not running": "그 토너먼트는 진행 중이 아닙니다",
    "that set is not yours to play": "내 세트가 아닙니다",
    "that set is not waiting for you": "그 세트는 나를 기다리고 있지 않습니다",
    "only the organizer can do that": "주최자만 할 수 있습니다",
    "that tournament name is not allowed here":
        "그 대회 이름은 여기서 사용할 수 없습니다",
    "this internet address runs as many tournaments as one organizer may; finish or cancel one first":
        "이 인터넷 주소에서 이미 주최자 한 명이 열 수 있는 만큼의 대회가 열려 있습니다. 먼저 하나를 끝내거나 취소하세요",
    "the organizer took you off this tournament":
        "주최자가 당신을 이 대회에서 제외했습니다",
    "you play in that set yourself: a server tournament admin decides it (or cancel the tournament)":
        "이 세트는 당신이 직접 경기합니다. 서버의 대회 관리자가 결정합니다(또는 대회를 취소하세요)",
    "that tournament has started already": "그 토너먼트는 이미 시작되었습니다",
    "a tournament needs at least 2 players": "토너먼트에는 최소 2명이 필요합니다",
    "no such player in that tournament": "그 토너먼트에 그런 플레이어가 없습니다",
    "that player is out already": "그 플레이어는 이미 탈락했습니다",
    "no such set": "그런 세트가 없습니다",
    "that set is decided; override it instead": "이미 결정된 세트입니다. 대신 결과를 수정하세요",
    "only a played set can be overridden": "진행된 세트만 결과를 수정할 수 있습니다",
    "that set has not been played": "아직 진행되지 않은 세트입니다",
    "that set was a walkover": "부전승으로 끝난 세트입니다",
    "set {set} was already played from this result; reset it first": "이 결과로 {set} 세트가 이미 진행되었습니다. 먼저 그 세트를 초기화하세요",
    "finish your match first, then accept the tournament set": "먼저 매치를 끝낸 뒤 토너먼트 세트를 수락하세요",
    "finish your set first, then accept the tournament set": "먼저 세트를 끝낸 뒤 토너먼트 세트를 수락하세요",
    "you are in a tournament set; finish it first": "토너먼트 세트 중입니다. 먼저 끝내세요",
    "that player is playing a tournament set": "그 플레이어는 토너먼트 세트 중입니다",
    "your tournament set is ready; accept it first": "토너먼트 세트가 준비되었습니다. 먼저 수락하세요",
    "that player has a tournament set to play": "그 플레이어는 진행할 토너먼트 세트가 있습니다",
    # ---- lobby/t5lobby/theme.py
    "Good connection": "좋은 연결",
    "Laggy connection": "랙 있는 연결",
    "OK connection": "보통 연결",
    "Ping not known yet": "핑 아직 모름",
    "sec": "초",
    # ---- lobby/t5lobby/tk_tab.py
    "Leave set (counts as a loss)": "세트 나가기 (패배로 처리)",
    "Leave the ranked set": "Ranked 세트 나가기",
    "Leave this ranked set?\n\nLeaving a ranked set counts as losing it.":
        "이 Ranked 세트에서 나갈까요?\n\nRanked 세트에서 나가면 패배로 처리됩니다.",
    "Rematch? (a new set)": "Rematch? (새 세트)",
    "in a room": "방에 있음",
    "in lobby": "로비에 있음",
    "matching": "매치 준비 중",
    "searching": "검색 중",
    "full": "가득 참",
    "open": "열림",
    "Result confirmed": "결과 확정",
    "Result recorded (your opponent did not report)": "결과 기록됨 (상대가 보고하지 않음)",
    "Match decided by forfeit": "기권으로 결정된 매치",
    "Result decided by the games' state": "게임 상태로 결정된 결과",
    "You and your opponent reported different results -- not counted":
        "나와 상대가 서로 다른 결과를 보고했습니다 -- 집계 안 됨",
    "No result": "결과 없음",
    "confirmed": "확정",
    "forfeit": "기권",
    "one-sided": "한쪽 보고",
    "disputed": "이의 있음",
    "resolved": "해결됨",
    "void": "무효",
    "draw": "무승부",
    "loss": "패배",
    "win": "승리",
    "the two games went out of sync": "두 게임의 동기화가 어긋났습니다",
    "too short to count": "너무 짧아 집계 안 됨",
    "a game crashed": "게임 하나가 충돌했습니다",
    "the reports disagreed": "보고 내용이 서로 달랐습니다",
    "left right away": "바로 나감",
    "a player left": "한 플레이어가 나갔습니다",
    "a player lost the connection": "한 플레이어의 연결이 끊겼습니다",
    "a player did not report": "한 플레이어가 보고하지 않았습니다",
    "the connection between the games failed": "게임 간 연결이 실패했습니다",
    "both players left": "두 플레이어 모두 나갔습니다",
    "no result in time": "제시간에 결과 없음",
    "repeated crashes count as losses": "반복되는 충돌은 패배로 처리됩니다",
    "repeated early quits": "반복된 조기 이탈",
    "repeated missing reports": "반복된 결과 미보고",
    "scores differed": "점수가 서로 달랐습니다",
    "the fight ended without a winner": "대전이 승자 없이 끝났습니다",
    "Match declined.": "매치를 거절했습니다.",
    "Nobody accepted in time.": "제시간에 아무도 수락하지 않았습니다.",
    "Your opponent left.": "상대가 나갔습니다.",
    "No UDP connection to the lobby server (firewall?).": "로비 서버와 UDP 연결이 없습니다 (방화벽?).",
    "Could not connect the two PCs, not even through the relay.": "두 PC를 연결할 수 없었습니다. 릴레이로도 안 됩니다.",
    "The lobby server's relay is full; try again in a moment.":
        "로비 서버의 릴레이가 가득 찼습니다. 잠시 후 다시 시도하세요.",
    "Challenge cancelled.": "도전이 취소되었습니다.",
    "Challenge declined.": "도전이 거절되었습니다.",
    "Challenge expired.": "도전이 만료되었습니다.",
    "direct": "직접",
    "via the lobby server's relay": "로비 서버의 릴레이 경유",
    "via the relay server {name}": "릴레이 서버 {name} 경유",
    "Lobby error: {error}": "로비 오류: {error}",
    "guest": "게스트",
    "Not connected. Ranked needs an account; guests play casual matches.":
        "연결되지 않음. Ranked는 계정이 필요하며, 게스트는 일반 매치를 합니다.",
    "Passwords are only sent to servers on this PC / your network, or over an encrypted "
    "(TLS) connection.":
        "비밀번호는 이 PC나 내 네트워크의 서버, 또는 암호화된(TLS) 연결로만 보냅니다.",
    "Select a player and choose Profile, or double-click a player in the leaderboard.":
        "플레이어를 고르고 프로필을 누르거나, 순위표에서 플레이어를 더블클릭하세요.",
    "{name} (guest, casual matches only)": "{name} (게스트, 일반 매치만)",
    "{record} this session": "이번 세션 {record}",
    "rating {rating}": "레이팅 {rating}",
    "main {character}": "주캐 {character}",
    "server ping {ms} ms": "서버 핑 {ms}ms",
    "encrypted": "암호화됨",
    "[Server: {notice}]": "[서버: {notice}]",
    "Server notice: {notice}": "서버 공지: {notice}",
    "The game is not built.": "게임이 빌드되지 않았습니다.",
    "This game is the European version ({title_id}): it plays offline only. Online play needs the US version (NPUB30009) or the European Online edition.":
        "이 게임은 유럽 버전({title_id})입니다: 오프라인으로만 플레이할 수 있습니다. 온라인 플레이에는 북미 버전(NPUB30009) 또는 유럽 온라인판이 필요합니다.",
    'Your game is the European version 01.00: offline only':
        '사용 중인 게임은 유럽판 01.00입니다: 오프라인 전용',
    "The European version ({title_id}) plays its offline modes but cannot go online. Online play needs the US version (NPUB30009) or the European Online edition, which play each other in 1.2.1.":
        "유럽 버전({title_id})은 오프라인 모드를 플레이할 수 있지만 온라인으로는 플레이할 수 없습니다. 온라인 플레이에는 북미 버전(NPUB30009) 또는 유럽 온라인판이 필요하며, 이 둘은 1.2.1부터 서로 대전할 수 있습니다.",
    "Build stamp: the game is {title_id}.":
        "빌드 스탬프: 게임은 {title_id}입니다.",
    "{id}  ({size} bytes) -- the European Online edition: it plays offline, and online against US and European Online players (1.2.1 crossplay).":
        "{id}  ({size} 바이트) -- 유럽 온라인판: 오프라인으로, 그리고 미국판 및 유럽 온라인판 플레이어와 온라인으로 플레이합니다(1.2.1부터 크로스플레이).",
    "Your package is the European Online edition (version {version})":
        "패키지가 유럽 온라인판입니다 (버전 {version})",
    "Earlier versions of the launcher did not build it. This one does: choose the package and its license on the Build tab and press BUILD GAME. It plays offline, and online against US and European Online players.":
        "이전 버전의 런처는 이것을 빌드하지 않았습니다. 이 버전은 빌드합니다: Build 탭에서 패키지와 라이선스를 고르고 BUILD GAME을 누르세요. 오프라인으로, 그리고 미국판 및 유럽 온라인판 플레이어와 온라인으로 플레이합니다.",
    "build.log: an earlier build refused the European Online edition (version {version}).":
        "build.log: 이전 빌드가 유럽 온라인판(버전 {version})을 거부했습니다.",
    "Your game is the European Online edition":
        "게임이 유럽 온라인판입니다",
    "The European Online edition ({title_id} version {version}) plays its offline modes, and online against players who have the US version or the European Online edition (1.2.1 crossplay).":
        "유럽 온라인판({title_id} 버전 {version})은 오프라인 모드를 플레이하고, 미국판 또는 유럽 온라인판을 가진 플레이어와 온라인으로 대전합니다(1.2.1부터 크로스플레이).",
    "Build stamp: the game is {title_id} version {version}.":
        "빌드 스탬프: 게임은 {title_id} 버전 {version}입니다.",
    "This Mac build has no online play. For a test match: tools/build_game.py --macos-online (docs/MACOS_ONLINE_TEST.md).":
        "이 Mac 빌드에는 온라인 플레이가 없습니다. 테스트 대전: tools/build_game.py --macos-online (docs/MACOS_ONLINE_TEST.md).",
    "Cannot read the build's identity: {error}": "빌드 식별 정보를 읽을 수 없습니다: {error}",
    "Enter a password (6 characters or more), or play as a guest.":
        "비밀번호를 입력하거나 (6자 이상), 게스트로 플레이하세요.",
    "Connecting to {server}...": "{server}에 연결하는 중...",
    "Pick a character, then Ranked match (accounts) or Quick match.":
        "캐릭터를 고른 뒤 Ranked 매치(계정 필요) 또는 Quick Match를 누르세요.",
    "Encrypted connection (TLS).": "암호화된 연결 (TLS).",
    "(logged in with your saved login)": "(저장된 로그인으로 로그인함)",
    "In the lobby.": "로비에 있습니다.",
    "Your saved login has expired; log in with your password.":
        "저장된 로그인이 만료되었습니다. 비밀번호로 로그인하세요.",
    "Create account": "계정 만들기",
    "Type the password again:": "비밀번호를 한 번 더 입력하세요:",
    "The two passwords differ.": "두 비밀번호가 다릅니다.",
    "Closing the running game for the online match...": "온라인 매치를 위해 실행 중인 게임을 닫는 중...",
    "Also forget the saved login on this PC?\n\n(No = you are logged in automatically "
    "next time.)":
        "이 PC에 저장된 로그인도 지울까요?\n\n(아니요 = 다음에 자동으로 로그인됩니다.)",
    "Log out": "로그아웃",
    "Not connected.": "연결되지 않음.",
    "Change password": "비밀번호 변경",
    "Current password:": "현재 비밀번호:",
    "New password (6 characters or more):": "새 비밀번호 (6자 이상):",
    "New password again:": "새 비밀번호 다시 입력:",
    "The two new passwords differ.": "두 새 비밀번호가 다릅니다.",
    "Password changed. Saved logins on other PCs have ended.":
        "비밀번호를 바꿨습니다. 다른 PC의 저장된 로그인은 종료되었습니다.",
    "Recovery codes": "복구 코드",
    "Your password (the old codes stop working):": "비밀번호 (이전 코드는 더 이상 쓸 수 없게 됩니다):",
    "Save recovery codes": "복구 코드 저장",
    "T5DR Online recovery codes for {name} on {server}": "{server}의 {name} 계정 T5DR Online 복구 코드",
    "Forgot password": "비밀번호 찾기",
    "Account name:": "계정 이름:",
    "One of your recovery codes (XXXX-XXXX-XXXX):": "복구 코드 중 하나 (XXXX-XXXX-XXXX):",
    "Password reset. {count} recovery code(s) left. Log in with the new password.":
        "비밀번호를 재설정했습니다. 남은 복구 코드 {count}개. 새 비밀번호로 로그인하세요.",
    "Server certificate": "서버 인증서",
    "For a server with its own (self-signed) certificate: its SHA-256 fingerprint, from "
    "whoever runs it.\nEmpty = no pinning (use tls://host:port for a server with a "
    "normal certificate).":
        "자체(자체 서명) 인증서를 쓰는 서버용: 서버 운영자에게 받은 SHA-256 지문.\n비워 두면 고정하지 않습니다 (일반 "
        "인증서를 쓰는 서버는 tls://host:port 사용).",
    "Searching for an opponent...": "상대를 찾는 중...",
    "Searching for an opponent (ranked: similar rank and a good connection, strict: "
    "within 150 rating points -- this can take a while)...":
        "상대를 찾는 중 (Ranked: 비슷한 랭크와 좋은 연결, 엄격: 레이팅 150점 이내 -- 시간이 걸릴 수 있습니다)...",
    "Searching for an opponent (ranked: similar rank and a good connection)...":
        "상대를 찾는 중 (Ranked: 비슷한 랭크와 좋은 연결)...",
    "Select a room first.": "먼저 방을 고르세요.",
    "Select an opponent in the list first.": "먼저 목록에서 상대를 고르세요.",
    "Challenge sent.": "도전을 보냈습니다.",
    "Challenge sent": "도전을 보냈습니다",
    "Blocked players": "차단한 플레이어",
    "You are never matched with these players (ranked, quick matches, rooms, challenges, "
    "rematches). They are not told. Accounts stay blocked; a guest is blocked until you "
    "log out.":
        "이 플레이어들과는 절대 매칭되지 않습니다 (Ranked, Quick Match, 방, 도전, Rematch). 상대에게는 알리지 않습니다"
        ". 계정은 계속 차단되며, 게스트는 로그아웃할 때까지 차단됩니다.",
    "Unblocked {name}.": "{name}님의 차단을 해제했습니다.",
    "Unblock": "차단 해제",
    "Block player": "플레이어 차단",
    "Block {name}?\n\nYou will not be matched with them again. They are not told. You "
    "can unblock them under \"Blocked players...\".":
        "{name}님을 차단할까요?\n\n다시는 매칭되지 않으며, 상대에게는 알리지 않습니다. '차단한 플레이어...'에서 해제할"
        " 수 있습니다.",
    "Blocked {name}. You will not be matched again.": "{name}님을 차단했습니다. 다시는 매칭되지 않습니다.",
    "you": "나",
    "{name} -- {rank}": "{name} -- {rank}",
    "Rating {rating} +/- {rd}": "레이팅 {rating} +/- {rd}",
    "(provisional)": "(임시)",
    "#{place} on the leaderboard": "순위표 {place}위",
    "Record {record}": "전적 {record}",
    "Played {games}: {wins} won, {losses} lost, win rate {rate} %": "플레이 {games}: {wins}승 {losses}패, 승률 {rate} %",
    "Ranked {games}, {rate} % won": "Ranked {games}, 승률 {rate} %",
    "Casual {games}, {rate} % won": "일반 {games}, 승률 {rate} %",
    "Stats": "통계",
    "Community stats": "커뮤니티 통계",
    "Accounts": "계정",
    "Matches": "매치",
    "Ranked matches": "Ranked 매치",
    "Last 24 hours": "최근 24시간",
    "{matches} matches, {players} players": "매치 {matches}, 플레이어 {players}명",
    "as of {when}": "{when} 기준",
    "All": "전체",
    "Fighter": "캐릭터",
    "Wins": "승리",
    "Win rate": "승률",
    "Picked": "선택률",
    "No numbers yet.": "아직 데이터가 없습니다.",
    "This lobby server has no stats page yet (it comes with server 1.1.5).": "이 로비 서버에는 아직 통계가 없습니다(서버 1.1.5부터 제공).",
    "Win rate per match; a mirror match counts as one win and one loss. Grey: fewer than {count} matches, not much to go on yet. Click a column to sort.":
        "승률은 매치 기준이며, 동캐 대전은 1승 1패로 셉니다. 회색: 매치가 {count}회 미만이라 아직 참고용입니다. 열을 클릭하면 정렬됩니다.",
    "ranked matches {count}": "Ranked 매치 {count}",
    "highest rank {rank}": "최고 랭크 {rank}",
    "Characters: {list}": "캐릭터: {list}",
    "Matches without result caused in the last 24 h: {count}": "최근 24시간 동안 내가 일으킨 결과 없는 매치: {count}",
    "Recovery codes left: {count}": "남은 복구 코드: {count}",
    "{you} vs {opponent}": "{you} vs {opponent}",
    "casual": "일반",
    "Opponent: {name} ({rank}, {rating})": "상대: {name} ({rank}, {rating})",
    "RANKED": "RANKED",
    "rematch": "Rematch",
    "{name} ({rank}) challenges you": "{name} ({rank})님이 도전했습니다",
    "Accept": "수락",
    "Decline": "거절",
    "Challenge {state}.": "도전: {state}.",
    "connecting...": "연결 중...",
    "Your opponent accepted.": "상대가 수락했습니다.",
    "Match cancelled ({reason}).": "매치 취소됨 ({reason}).",
    "Ranked match vs {name}": "{name}님과 Ranked 매치",
    "Casual match vs {name}": "{name}님과 일반 매치",
    "{p1} vs {p2}": "{p1} vs {p2}",
    "ping {ms} ms ({how}), input delay {frames} frames ({delay_ms} ms)":
        "핑 {ms}ms ({how}), 입력 지연 {frames}프레임 ({delay_ms}ms)",
    "Lost the lobby connection -- reconnecting (your match goes on)...":
        "로비 연결이 끊겼습니다 -- 다시 연결하는 중 (매치는 계속됩니다)...",
    "Reconnected to the lobby.": "로비에 다시 연결했습니다.",
    "Lost the lobby connection: {reason}": "로비 연결이 끊겼습니다: {reason}",
    "Lost the connection to the lobby server.": "로비 서버와의 연결이 끊겼습니다.",
    "Removed from the lobby: {reason}": "로비에서 제거됨: {reason}",
    "The game closed. How did the match against {opponent} end?":
        "게임이 종료되었습니다. {opponent}님과의 매치 결과는?",
    "I won": "이겼음",
    "I lost": "졌음",
    "Draw": "무승부",
    "I quit": "기권했음",
    "{opponent} wants a rematch": "{opponent}님이 Rematch를 원합니다",
    "Rematch": "Rematch",
    "No thanks": "괜찮습니다",
    "Result sent; waiting for your opponent's report...": "결과를 보냈습니다. 상대의 보고를 기다리는 중...",
    "Rematch offered; waiting for your opponent...": "Rematch를 신청했습니다. 상대를 기다리는 중...",
    "(other version)": "(다른 버전)",
    "other version": "다른 버전",
    "ranked": "Ranked",
    "Searching... ({ranked} in the ranked queue, {quick} quick)":
        "검색 중... (Ranked 대기 {ranked}명, Quick Match {quick}명)",
    "ping about {ms} ms (estimated; measured directly once you both accept)":
        "핑 약 {ms}ms (추정치, 둘 다 수락하면 직접 측정)",
    "ping not known yet": "핑 아직 모름",
    "Opponent found": "상대를 찾았습니다",
    "accept within {seconds} s?": "{seconds}초 안에 수락할까요?",
    "waiting for the opponent...": "상대를 기다리는 중...",
    "Lag check: {text}": "랙 체크: {text}",
    "You left after the lag check. No penalty, no rating change.":
        "랙 체크 후 나갔습니다. 페널티도, 레이팅 변동도 없습니다.",
    "Your opponent left after the lag check. No penalty for anyone.":
        "상대가 랙 체크 후 나갔습니다. 아무도 페널티를 받지 않습니다.",
    "Your opponent left. The set is over.": "상대가 나갔습니다. 세트가 끝났습니다.",
    "Rematch {name}": "{name}님과 Rematch",
    "Next game": "다음 경기",
    "Leave": "나가기",
    "Block {name}": "{name} 차단",
    "Leave: too laggy": "나가기: 랙이 심함",
    "You lost.": "패배했습니다.",
    "You won.": "승리했습니다.",
    "rating {rating} ({delta})": "레이팅 {rating} ({delta})",
    "PROMOTED to {rank}!": "{rank}(으)로 승급!",
    "demoted to {rank}": "{rank}(으)로 강등",
    "placed at {rank}": "{rank}에 배치됨",
    "placement {done}/{total}": "배치 {done}/{total}",
    "your opponent": "상대",
    "Rematch?": "Rematch?",
    "Controller off.": "컨트롤러 꺼짐.",
    "No controller found.": "컨트롤러가 없습니다.",
    "Controller: {summary}": "컨트롤러: {summary}",
    "Cannot start the lobby server: {error}": "로비 서버를 시작할 수 없습니다: {error}",
    "Stop hosting": "호스트 중지",
    "Starting a lobby server on this PC and asking the router to forward its ports...":
        "이 PC에서 로비 서버를 시작하고 공유기에 포트 포워딩을 요청하는 중...",
    "Starting a lobby server on this PC...": "이 PC에서 로비 서버를 시작하는 중...",
    "<your public IP>": "<내 공인 IP>",
    "Hosting. Friends paste this as their Server (copied to the clipboard):\n  {share}":
        "호스트 중입니다. 친구들은 이것을 서버 칸에 붙여 넣으면 됩니다 (클립보드에 복사됨):\n  {share}",
    "\n  same network: {lan}": "\n  같은 네트워크: {lan}",
    "\n  Forward TCP+UDP 7781 and UDP 7782 on your router (or tick 'Open router ports').":
        "\n  공유기에서 TCP+UDP 7781과 UDP 7782를 포워딩하세요 (또는 '공유기 포트 열기'를 체크).",
    "Hosting a lobby on this PC. Log in to join it yourself.":
        "이 PC에서 로비를 호스트하고 있습니다. 직접 들어가려면 로그인하세요.",
    "Hosting failed: {message}": "호스트 실패: {message}",
    "Host for friends": "친구용 호스트",
    "The lobby server stopped (exit code {code}); see its log in {folder}.":
        "로비 서버가 종료되었습니다 (종료 코드 {code}). 로그는 {folder}에 있습니다.",
    "Stopped hosting.": "호스트를 중지했습니다.",
    # in-game character select (branch ingame-select)
    "Pick your fighter in the game ({secs} s; Select = random; no pick = the character set here).":
        "게임에서 캐릭터를 고르세요 ({secs}초, Select = 랜덤, 안 고르면 여기서 정한 캐릭터).",
    "Waiting for your opponent to pick...": "상대가 고르기를 기다리는 중...",
    "Ranked match (accounts) or Quick match; then pick your fighter in the game (Select = random). The character here is used when you do not pick in time.":
        "Ranked 매치(계정) 또는 Quick Match를 고른 뒤, 게임에서 캐릭터를 고르세요 (Select = 랜덤). 제시간에 안 고르면"
        " 여기 캐릭터를 씁니다.",
    "pick your fighter in the game ({secs} s)": "게임에서 캐릭터 선택 ({secs}초)",
    "(locked for this ranked set)": "(이 Ranked 세트 동안 고정)",
    "Pick your fighter in the game": "게임에서 캐릭터를 고르세요",
    "Your opponent is picking": "상대가 고르는 중",
    # ---- lobby/t5lobby/tk_views.py
    "Rank": "랭크",
    "Rating": "레이팅",
    "Record": "전적",
    "Main": "주캐",
    "Ping": "핑",
    "Room": "방",
    "Status": "상태",
    "Owner": "방장",
    "Place": "순위",
    "State": "상태",
    "When": "시간",
    "Characters": "캐릭터",
    "Opponent": "상대",
    "Result": "결과",
    "Score": "라운드",
    "Check the server address and your internet connection, then try again.":
        "서버 주소와 인터넷 연결을 확인한 뒤 다시 시도하세요.",
    "Check your internet connection, then try again.": "인터넷 연결을 확인한 뒤 다시 시도하세요.",
    "The server is slow or gone; try again in a minute.": "서버가 느리거나 꺼졌습니다. 1분 뒤 다시 시도하세요.",
    "Log in again.": "다시 로그인하세요.",
    "Ask whoever runs the server for its current fingerprint (\"Server certificate...\").":
        "서버 운영자에게 현재 지문을 물어보세요 ('서버 인증서...').",
    "Check the spelling, or use \"Forgot password...\".": "철자를 확인하거나 '비밀번호 찾기...'를 사용하세요.",
    "Check the name and the code; each code works once.": "이름과 코드를 확인하세요. 코드는 한 번만 쓸 수 있습니다.",
    "Pick another name, or wait a minute if that was you.": "다른 이름을 고르거나, 본인이었다면 1분 기다리세요.",
    "Log in with that account's password, or pick another name.":
        "그 계정의 비밀번호로 로그인하거나 다른 이름을 고르세요.",
    "Pick another name.": "다른 이름을 고르세요.",
    "Update the game to the release this server asks for.": "이 서버가 요구하는 릴리스로 게임을 업데이트하세요.",
    "You both need the same release of the game.": "두 사람 모두 같은 릴리스의 게임이 필요합니다.",
    "Update the launcher to the newest release.": "런처를 최신 릴리스로 업데이트하세요.",
    "Create an account (free) to play ranked.": "Ranked를 하려면 (무료) 계정을 만드세요.",
    "Pick another room or create your own.": "다른 방을 고르거나 직접 만드세요.",
    "Log in with your password.": "비밀번호로 로그인하세요.",
    "Build the game on the Build tab first.": "먼저 빌드 탭에서 게임을 빌드하세요.",
    "Allow T5DR Online through the Windows firewall, then search again.":
        "Windows 방화벽에서 T5DR Online을 허용한 뒤 다시 검색하세요.",
    "Try again; if it keeps failing, check your firewall or router.":
        "다시 시도하세요. 계속 실패하면 방화벽이나 공유기를 확인하세요.",
    "Log in again; your settings are kept.": "다시 로그인하세요. 설정은 그대로 유지됩니다.",
    "Type the same password twice.": "같은 비밀번호를 두 번 입력하세요.",
    "Find a new opponent.": "새 상대를 찾으세요.",
    "Check the Play offline tab: does the game start there?":
        "오프라인 플레이 탭을 확인하세요: 거기서는 게임이 시작되나요?",
    "Against other players over the internet. Log in or play as a guest; the game starts "
    "by itself, straight into the fight, and the result comes back here.":
        "인터넷으로 다른 플레이어와 대전합니다. 로그인하거나 게스트로 플레이하세요. 게임이 자동으로 바로 대전 화면에서"
        " 시작하고, 결과는 여기로 돌아옵니다.",
    "Server": "서버",
    "Server certificate...": "서버 인증서...",
    "Name": "이름",
    "Log in": "로그인",
    "Password": "비밀번호",
    "Password again": "비밀번호 확인",
    "Name: 2 to 16 letters, digits, spaces or _-.[]()!?": "이름: 2-16자의 글자, 숫자, 공백 또는 _-.[]()!?",
    "Password: 6 to 128 characters": "비밀번호: 6-128자",
    "Both passwords the same": "두 비밀번호 일치",
    "You get recovery codes once: the only way back in if you forget the password":
        "복구 코드는 한 번만 받습니다: 비밀번호를 잊었을 때 다시 들어올 유일한 방법입니다",
    "Remember me": "로그인 유지",
    "Forgot password...": "비밀번호 찾기...",
    "Casual matches with the name above, no account and no password. Ranked matches, the "
    "leaderboard and your match history need an account.":
        "위의 이름으로 계정과 비밀번호 없이 일반 매치를 합니다. Ranked 매치, 순위표, 매치 기록은 계정이 필요합니다.",
    "Play as guest": "게스트로 플레이",
    "Runs a lobby on this PC. Your friends type the address it shows into their Server "
    "box.":
        "이 PC에서 로비를 실행합니다. 친구들은 표시된 주소를 서버 칸에 입력합니다.",
    "Open router ports (UPnP)": "공유기 포트 열기 (UPnP)",
    "How it works": "이용 방법",
    "Quick match (casual) or Ranked match (account).": "Quick Match(일반) 또는 Ranked 매치(계정).",
    "An opponent is found: accept within 15 seconds.": "상대가 잡히면 15초 안에 수락하세요.",
    "The game opens straight into the fight.": "게임이 바로 대전 화면으로 열립니다.",
    "The result comes back here: rematch or next game.": "결과는 여기로 돌아옵니다: Rematch 또는 다음 경기.",
    "With a controller: A accepts, B declines.": "컨트롤러: A 수락, B 거절.",
    "Online nobody can pause the fight: Start does not open the pause menu.":
        "온라인에서는 누구도 대전을 일시정지할 수 없습니다. Start로 일시정지 메뉴가 열리지 않습니다.",
    "Intros are skipped by themselves; the replay after a round once both players have pressed Start.":
        "인트로는 자동으로 건너뜁니다. 라운드 후 리플레이는 두 플레이어가 모두 Start를 누르면 건너뜁니다.",
    "Lobby": "로비",
    "Leaderboard": "순위표",
    "Profile": "프로필",
    "My profile": "내 프로필",
    "Find an opponent online": "온라인 상대 찾기",
    "Character": "캐릭터",
    "Choose your fighter": "캐릭터 선택",
    "{star} your main: {character}": "{star} 메인: {character}",
    "Arrow keys move, Enter picks, Esc closes. With a controller: Cross / A picks, Circle / B closes.":
        "방향키로 이동, Enter로 선택, Esc로 닫기. 컨트롤러: × / A 선택, ○ / B 닫기.",
    "Locked for this ranked set": "이 Ranked 세트 동안 고정",
    "Ranked match": "Ranked 매치",
    "Quick match": "Quick Match",
    "Casual: the lowest ping first": "일반: 핑이 가장 낮은 상대부터",
    "Strict (ranked: +-150 rating)": "엄격 (Ranked: 레이팅 +-150)",
    "Searching": "검색 중",
    "Looking for an opponent": "상대를 찾고 있습니다",
    "Searching for": "검색 시간",
    "Stop searching": "검색 중지",
    "In match": "매치 중",
    "CASUAL": "일반",
    "Input delay": "입력 지연",
    "Connection": "연결",
    "Players online": "접속 중인 플레이어",
    "Challenge": "도전",
    "Rooms": "방",
    "Create room": "방 만들기",
    "Join room": "방 참가",
    "Leave room": "방 나가기",
    "Chat": "채팅",
    "Send": "보내기",
    "Still sending the last message...": "아직 이전 메시지를 보내는 중입니다...",
    "Not confirmed: the line may already be in the chat. Send it again only if it is missing.": "확인되지 않음: 이 줄은 이미 채팅에 올라갔을 수 있습니다. 보이지 않을 때만 다시 보내세요.",
    "Refresh": "새로고침",
    "Order: rating minus twice its uncertainty (a few matches are needed to climb). '?' "
    "= provisional.":
        "정렬: 레이팅에서 불확실도의 두 배를 뺀 값 (올라가려면 몇 판이 필요합니다). '?' = 임시.",
    "Your account": "내 계정",
    "Blocked players...": "차단한 플레이어...",
    "Change password...": "비밀번호 변경...",
    "New recovery codes...": "새 복구 코드...",
    "Dismiss": "숨기기",
    "Use a controller here": "여기서 컨트롤러 사용",
    "none open": "열린 방 없음",
    "Nobody else is online right now. Ranked match and Quick match keep looking until someone comes.":
        "지금은 다른 사람이 온라인에 없습니다. Ranked 매치와 Quick Match는 누군가 올 때까지 계속 찾습니다.",
    "No rooms open. Create one: friends can join it and play in turn.":
        "열린 방이 없습니다. 방을 만들면 친구가 들어와 번갈아 플레이할 수 있습니다.",
    "Nobody has a ranked result yet. Win a ranked set to be the first.":
        "아직 Ranked 결과가 있는 사람이 없습니다. Ranked 세트에서 이겨 첫 번째가 되세요.",
    "In your room “{name}”. Waiting for a second player...": "내 방 '{name}'. 두 번째 플레이어를 기다리는 중...",
    "In the room “{name}”. The match starts when you are both ready.": "방 '{name}'. 둘 다 준비되면 매치가 시작됩니다.",
    "Hosting. Friends type this as their Server:\n{share}":
        "호스트 중입니다. 친구들은 이것을 서버 칸에 입력합니다:\n{share}",
    "Same network: {lan}": "같은 네트워크: {lan}",
    "Guest · casual matches": "게스트 · 일반 매치",
    "Rating {rating}  ·  {record}": "레이팅 {rating}  ·  {record}",
    "Main: {character}": "주캐: {character}",
    "Server ping {ms} ms": "서버 핑 {ms}ms",
    "Create an account to play ranked": "Ranked를 하려면 계정을 만드세요",
    "Rated: close to your rank, good connection": "랭크 반영: 비슷한 랭크, 좋은 연결",
    "Similar rank and a good connection, strict: within 150 rating points (this can take "
    "a while).":
        "비슷한 랭크와 좋은 연결, 엄격: 레이팅 150점 이내 (시간이 걸릴 수 있습니다).",
    "Similar rank and a good connection.": "비슷한 랭크와 좋은 연결.",
    "You play {fighter}, costume {n}: chosen here, not in the game.":
        "사용 캐릭터: {fighter}, 코스튬 {n}. 게임이 아닌 여기서 선택합니다.",
    "You play a random fighter: chosen here, not in the game.":
        "사용 캐릭터: 랜덤. 게임이 아닌 여기서 선택합니다.",
    "The opponent with the lowest ping first.": "핑이 가장 낮은 상대부터.",
    "{ranked} in the ranked queue  ·  {quick} in quick match": "Ranked 대기 {ranked}명  ·  Quick Match {quick}명",
    "Character select": "캐릭터 선택",
    "Stage select": "스테이지 선택",
    "Match over": "매치 종료",
    "Waiting for the next match": "다음 매치를 기다리는 중",
    "Your game is running": "게임 실행 중",
    "Starting the game...": "게임 시작 중...",
    "Waiting for the game...": "게임을 기다리는 중...",
    "vs your opponent": "vs 상대",
    "vs {name}": "vs {name}",
    "{count} frame  ({ms} ms)": "{count}프레임  ({ms}ms)",
    "{count} frames  ({ms} ms)": "{count}프레임  ({ms}ms)",
    "Direct": "직접",
    "Local network": "로컬 네트워크",
    "Relay (lobby server)": "릴레이 (로비 서버)",
    "Relay ({name})": "릴레이 ({name})",
    "Guest": "게스트",
    "{rank}  ·  rating {rating}": "{rank}  ·  레이팅 {rating}",
    "SET · GAME {game}": "세트 · {game}경기",
    "Opponent hidden": "상대 비공개",
    "Name and side are shown once you both accept.": "둘 다 수락하면 이름과 위치가 공개됩니다.",
    "(estimated before you connect)": "(연결 전 추정치)",
    "(measured in your last match together)": "(지난 대전에서 측정)",
    "ping {ms} ms (measured in your last match together)": "핑 {ms}ms (지난 대전에서 측정)",
    "probably a direct connection": "아마 직접 연결",
    "probably over the local network": "아마 로컬 네트워크 경유",
    "probably through a relay server": "아마 릴레이 서버 경유",
    "Accepted. Waiting for your opponent...": "수락했습니다. 상대를 기다리는 중...",
    "Match ready": "매치 준비 완료",
    "Connecting the two games...": "두 게임을 연결하는 중...",
    "wants to play you. Accept to start the match.": "님이 대전을 신청했습니다. 수락하면 매치가 시작됩니다.",
    "YOU WIN": "승리",
    "YOU LOSE": "패배",
    "DRAW": "무승부",
    "MATCH OVER": "매치 종료",
    "NO CONTEST": "무효 경기",
    "Casual match": "일반 매치",
    "ROUNDS  (P1 – P2)": "라운드  (P1 – P2)",
    "ROUNDS  (YOU – THEM)": "라운드  (나 – 상대)",
    "GAMES  (YOU – THEM)": "경기  (나 – 상대)",
    "SET WON": "세트 승리",
    "The game waits here for your next match: Rematch, Next game or Leave.":
        "게임은 여기서 다음 매치를 기다립니다: Rematch, 다음 경기 또는 나가기.",
    "SET LOST": "세트 패배",
    "Ranked set": "Ranked 세트",
    "Ranked set vs {name}": "{name}님과 Ranked 세트",
    "RANKED SET · BEST OF {best}": "RANKED 세트 · {best}판 승부",
    "Game {number} of {best} starts in": "{best}판 중 {number}경기 시작까지",
    "Game {number} of {best} again (no winner), starts in": "{best}판 중 {number}경기 다시 (승자 없음), 시작까지",
    "Rating {rating}": "레이팅 {rating}",
    "PROMOTED": "승급",
    "DEMOTED": "강등",
    "PLACED": "배치 완료",
    "Placement match {done} of {total}": "배치 매치 {done}/{total}",
    "Lag check": "랙 체크",
    "Rematch offered. Waiting for {opp}...": "Rematch를 신청했습니다. {opp}님을 기다리는 중...",
    "Back to the lobby": "로비로 돌아가기",
    "New recovery codes": "새 복구 코드",
    "Your account is ready": "계정이 준비되었습니다",
    "These codes are the only way back into your account if you forget the password "
    "(there is no e-mail). Each code works once. Write them down or save them somewhere "
    "safe -- they are not shown again.":
        "이 코드는 비밀번호를 잊었을 때 계정으로 돌아올 유일한 방법입니다 (이메일 없음). 코드는 각각 한 번만 쓸 수 "
        "있습니다. 적어 두거나 안전한 곳에 저장하세요 -- 다시는 표시되지 않습니다.",
    "Save to a file...": "파일로 저장...",
    "I have saved them": "저장했습니다",
    # ---- friends (tk_tab.py, tk_views.py)
    "Request": "요청",
    "Friends": "친구",
    "Invite to a match": "매치에 초대",
    "Invite to my room": "내 방에 초대",
    "Invite in {seconds} s": "{seconds}초 후 초대",
    "Remove": "삭제",
    "Invite a friend who is online: one click on their side starts a casual match, or brings them into your room.":
        "접속 중인 친구를 초대하세요: 상대가 한 번 클릭하면 일반 매치가 시작되거나 내 방으로 들어옵니다.",
    "Add a friend": "친구 추가",
    "Send request": "요청 보내기",
    "Their account name. They become your friend when they accept.": "상대의 계정 이름. 상대가 수락하면 친구가 됩니다.",
    "Requests": "요청",
    "Take back": "취소",
    "Invite from a friend": "친구의 초대",
    "invites you to the room “{room}”. Accept to join it; the match starts at once.":
        "님이 방 '{room}'(으)로 초대했습니다. 수락하면 들어가고 매치가 바로 시작됩니다.",
    "invites you to a casual match. Accept to start it.": "님이 일반 매치에 초대했습니다. 수락하면 시작됩니다.",
    "Check the spelling: friends are added by their account name.":
        "철자를 확인하세요: 친구는 계정 이름으로 추가합니다.",
    "in a match": "매치 중",
    "offline": "오프라인",
    "older launcher: no invites": "구버전 런처: 초대 불가",
    "Friends ({count})": "친구 ({count})",
    "offline, last seen {when}": "오프라인 ({when})",
    "Friends need an account. Log in with one to add friends and invite them.":
        "친구 기능은 계정이 필요합니다. 계정으로 로그인하면 친구를 추가하고 초대할 수 있습니다.",
    "This lobby server has no friends list (it needs version 1.1.2 or newer).":
        "이 로비 서버에는 친구 목록이 없습니다 (버전 1.1.2 이상 필요).",
    "wants to be your friend": "친구 요청을 보냈습니다",
    "asked: waiting for an answer": "응답 대기 중",
    "{online} online · {count} of {max}": "접속 {online}명 · {count}/{max}",
    "Your friends see when you are online. Invite one who is online to play.":
        "친구들은 내가 접속 중인지 볼 수 있습니다. 접속 중인 친구를 초대해 함께 플레이하세요.",
    "No friends yet. Add one by account name: they become your friend when they accept.":
        "아직 친구가 없습니다. 계정 이름으로 추가하세요: 상대가 수락하면 친구가 됩니다.",
    "Cancel the invite": "초대 취소",
    "You and {name} are friends now.": "이제 {name}님과 친구입니다.",
    "Friend request sent to {name}. They become your friend when they accept.":
        "{name}님에게 친구 요청을 보냈습니다. 상대가 수락하면 친구가 됩니다.",
    "Request from {name} declined.": "{name}님의 요청을 거절했습니다.",
    "Request to {name} taken back.": "{name}님에게 보낸 요청을 취소했습니다.",
    "Remove friend": "친구 삭제",
    "Remove {name} from your friends?\n\nYou can ask again later; they have to accept again.":
        "{name}님을 친구에서 삭제할까요?\n\n나중에 다시 요청할 수 있지만, 상대가 다시 수락해야 합니다.",
    "{name} is no longer your friend.": "{name}님은 더 이상 친구가 아닙니다.",
    "Select a friend in the list first.": "먼저 목록에서 친구를 고르세요.",
    "Invite sent to {name}; waiting for an answer ({seconds} s)...":
        "{name}님에게 초대를 보냈습니다. 응답 대기 중 ({seconds}초)...",
    "{name} ({rank}) invites you to the room “{room}”": "{name} ({rank})님이 방 '{room}'(으)로 초대했습니다",
    "{name} ({rank}) invites you to a casual match": "{name} ({rank})님이 일반 매치에 초대했습니다",
    "The invite from {name} ran out.": "{name}님의 초대가 만료되었습니다.",
    "The invite from {name} ended.": "{name}님의 초대가 끝났습니다.",
    "{name} declined your invite.": "{name}님이 초대를 거절했습니다.",
    "{name} did not answer your invite.": "{name}님이 초대에 응답하지 않았습니다.",
    "The invite to {name} ended.": "{name}님에게 보낸 초대가 끝났습니다.",
    "{name} wants to be your friend: see the Friends tab.": "{name}님이 친구 요청을 보냈습니다: 친구 탭을 확인하세요.",
    "{name} accepted your friend request.": "{name}님이 친구 요청을 수락했습니다.",
    "{name} declined your friend request.": "{name}님이 친구 요청을 거절했습니다.",

    # ---- launcher/replays_ui.py, launcher/t5dr_launcher.pyw (Replays tab), problem_report.py
    "Replays":
        "리플레이",
    "Every online match is saved here. Watch plays it back in the game exactly as it was played: the same inputs frame by frame, checked against the live match while it plays.":
        "모든 온라인 대전이 여기에 저장됩니다. 보기를 누르면 플레이했던 그대로 게임에서 재생합니다: 같은 입력을 프레임 단위로 재현하고, 재생하는 동안 실제 대전과 대조합니다.",
    "Date":
        "날짜",
    "Fighters":
        "캐릭터",
    "Netcode":
        "넷코드",
    "WATCH":
        "보기",
    "Stop replay":
        "리플레이 중지",
    "Delete":
        "삭제",
    "Open replays folder":
        "리플레이 폴더 열기",
    "Save online matches as replays":
        "온라인 대전을 리플레이로 저장",
    "Watch replay": "리플레이 보기",
    "{count} of these matches have a replay on this PC ({mark}). Select one to watch it.":
        "이 중 {count}개의 매치는 이 PC에 리플레이가 있습니다({mark}). 선택하면 볼 수 있습니다.",
    "None of these matches has a replay on this PC (replays are saved on the PC that played, while \"Save online matches as replays\" is on).":
        "이 PC에는 이 매치들의 리플레이가 없습니다(리플레이는 \"온라인 대전을 리플레이로 저장\"이 켜져 있을 때 플레이한 PC에 저장됩니다).",
    "No replay of this match on this PC.": "이 PC에 이 매치의 리플레이가 없습니다.",
    "{fighters}, saved on this PC.": "{fighters}, 이 PC에 저장됨.",
    "This replay is no longer on this PC.": "이 리플레이는 더 이상 이 PC에 없습니다.",
    "Keep the players' names in replays":
        "리플레이에 플레이어 이름 남기기",
    "Rollback":
        "Rollback",
    "Lockstep":
        "Lockstep",
    "(name not saved)":
        "(이름 저장 안 됨)",
    "{matches} match(es) in {files} file(s) in {folder}":
        "{folder}에 파일 {files}개, 대전 {matches}개",
    "No replays yet. Play an online match: it is saved here.":
        "아직 리플레이가 없습니다. 온라인 대전을 하면 여기에 저장됩니다.",
    "not finished":
        "끝나지 않음",
    "won {mine}-{theirs}":
        "승리 {mine}-{theirs}",
    "lost {mine}-{theirs}":
        "패배 {mine}-{theirs}",
    "Close the running game first (Stop game on the Play tab).":
        "먼저 실행 중인 게임을 닫으세요(오프라인 플레이 탭의 게임 중지).",
    "Build the game first (Build tab).":
        "먼저 게임을 빌드하세요(빌드 탭).",
    "This replay cannot be played: {why}":
        "이 리플레이는 재생할 수 없습니다: {why}",
    "Recorded with another version of the game: it may not play back the same.":
        "다른 버전의 게임으로 녹화되었습니다: 똑같이 재생되지 않을 수 있습니다.",
    "Playing {fighters} ({when})...":
        "{fighters} 재생 중({when})...",
    "The replay ended before the end of the match.":
        "대전이 끝나기 전에 리플레이가 끝났습니다.",
    "Replay over: identical to the live match ({checks} checks, same result).":
        "리플레이 종료: 실제 대전과 똑같습니다(대조 {checks}회, 같은 결과).",
    "Replay over, but it went a different way from frame {frame} on (the game or its version differs from the one that played it).":
        "리플레이 종료, 하지만 {frame} 프레임부터 다르게 진행되었습니다(게임 또는 그 버전이 대전한 것과 다릅니다).",
    "Replay over.":
        "리플레이 종료.",
    "Delete this replay file? It holds {n} match(es) against the same opponent.":
        "이 리플레이 파일을 삭제할까요? 같은 상대와의 대전 {n}개가 들어 있습니다.",
    # ---- lobby/t5lobby/tk_spectate.py, server/spectating.py, launcher Settings (spectating live matches)
    "Spectators":
        "관전",
    "Friends and room visitors may watch my online matches":
        "친구와 내 방 방문자가 내 온라인 매치를 관전할 수 있음",
    "Automatically watch":
        "자동 관전",
    "Automatically watch the match at my room's table while I wait for my turn":
        "내 차례를 기다리는 동안 방의 내 테이블 매치를 자동으로 관전",
    "Not while the game is being built.":
        "게임을 빌드하는 동안에는 관전하지 않습니다.",
    "Not while your own game is open: it stays ready so your next match starts quickly.":
        "내 게임이 열려 있는 동안에는 관전하지 않습니다. 다음 매치가 빨리 시작되도록 대기 중입니다.",
    "Your room's matches are shown automatically while you wait.":
        "기다리는 동안 방의 매치가 자동으로 표시됩니다.",
    "Your room's matches are no longer shown automatically.":
        "방의 매치가 더 이상 자동으로 표시되지 않습니다.",
    "Automatically watch matches while idle":
        "대기 중 자동으로 매치 관전",
    "Also my ranked matches":
        "Ranked 매치도 허용",
    "They see the match a few seconds late, in their own game. Only when both players allow it; a "
    "ranked match only when both allow ranked too.":
        "관전자는 자기 게임에서 몇 초 늦게 매치를 봅니다. 두 플레이어가 모두 허용할 때만 가능하며, Ranked 매치는 둘 다 Ranked도 허용해야 합니다.",
    "Watch":
        "관전",
    "Spectating":
        "관전 중",
    "Stop watching":
        "관전 그만두기",
    "Watching":
        "관전 중",
    "Waiting for the match data...":
        "매치 데이터를 기다리는 중...",
    "About {seconds} s behind the live match.":
        "라이브 매치보다 약 {seconds}초 늦음.",
    "It plays from the start of the players' session, a few seconds behind.":
        "플레이어들의 세션 시작부터, 몇 초 늦게 재생됩니다.",
    "Watching {p1} vs {p2}.":
        "{p1} vs {p2} 관전 중.",
    "Spectators watching your match: {count}":
        "내 매치를 관전하는 사람: {count}",
    "The live match is over.":
        "라이브 매치가 끝났습니다.",
    "The players turned spectators off.":
        "플레이어들이 관전을 껐습니다.",
    "The match data stopped coming.":
        "매치 데이터가 더 이상 오지 않습니다.",
    "This session is too long to watch from its start.":
        "이 세션은 너무 길어서 처음부터 관전할 수 없습니다.",
    "Your own match is starting.":
        "내 매치가 시작됩니다.",
    "The match data was damaged.":
        "매치 데이터가 손상되었습니다.",
    "You stopped watching.":
        "관전을 그만두었습니다.",
    "A friend of the players took your place: the match has as many spectators as it can take.":
        "플레이어의 친구가 당신의 자리를 차지했습니다. 이 매치는 관전자 수가 가득 찼습니다.",
    "this launcher cannot watch matches; update it":
        "이 런처는 매치를 관전할 수 없습니다. 업데이트하세요",
    "that match is not being played right now":
        "그 매치는 지금 진행 중이 아닙니다",
    "you are playing in that match":
        "그 매치의 플레이어입니다",
    "you are in a match yourself":
        "이미 매치 중입니다",
    "only friends of a player can watch this match":
        "플레이어의 친구만 이 매치를 관전할 수 있습니다",
    "the players do not allow spectators":
        "플레이어들이 관전을 허용하지 않습니다",
    "neither player can send the match right now":
        "지금은 어느 플레이어도 매치를 보낼 수 없습니다",
    "this match cannot be watched any more":
        "이 매치는 더 이상 관전할 수 없습니다",
    "this match has {count} spectators already":
        "이 매치에는 이미 관전자가 {count}명 있습니다",
    "the server cannot show more matches right now":
        "서버가 지금은 더 많은 매치를 보여줄 수 없습니다",
    "too many matches are watched from your network; stop watching one first":
        "당신의 네트워크에서 관전 중인 매치가 너무 많습니다. 먼저 하나를 그만 보세요",
    "the places for guests at this match are taken; log in with an account to watch":
        "이 매치의 게스트 관전 자리가 찼습니다. 관전하려면 계정으로 로그인하세요",
    "the server cannot show guests more matches right now; log in with an account to watch":
        "서버가 지금은 게스트에게 더 많은 매치를 보여줄 수 없습니다. 관전하려면 계정으로 로그인하세요",
    # firewall hint on the Online tab (t5lobby.fwcheck, tk_tab.fw_hint_text)
    "Firewall":
        "방화벽",
    "How to fix":
        "해결 방법",
    "Windows Firewall blocks {program} on this network. Matches still connect, but some only "
    "through a relay, with more lag.":
        "Windows 방화벽이 이 네트워크에서 {program}을(를) 차단하고 있습니다. 매치는 연결되지만, 일부는 릴레이를 거쳐서만 연결되어 렉이 더 큽니다.",
    "A firewall seems to block T5DR Online's network traffic on this PC.":
        "방화벽이 이 PC에서 T5DR Online의 네트워크 통신을 차단하는 것 같습니다.",
    # patch 0063 (igpu-4k-stall): Internal resolution Auto, integrated-graphics and GPU-bound hints
    "Auto (matches the screen)":
        "자동 (화면에 맞춤)",
    "The game picks the step that matches your screen when it starts, at most 1080p on integrated graphics (they share the processor's memory and power).":
        "게임이 시작할 때 화면에 맞는 단계를 고릅니다. 내장 그래픽에서는 최대 1080p (프로세서와 메모리, 전력을 함께 쓰기 때문).",
    "On this PC: {step}.":
        "이 PC에서: {step}.",
    "{step} on integrated graphics: a busy built-in GPU slows the processor too (they share its power and memory). For 60 fps choose Auto in Settings -> Internal resolution: {better} here.":
        "내장 그래픽에서 {step}: 내장 GPU가 바쁘면 프로세서도 느려집니다 (전력과 메모리를 함께 씁니다). 60 fps를 위해 설정 -> 내부 해상도에서 자동을 고르세요: 여기서는 {better}.",
    "Auto is the default on integrated graphics.":
        "내장 그래픽에서는 자동이 기본입니다.",
    "Your processor ran at {ghz} GHz ({percent} % of its normal speed): set Windows power mode to Best performance.":
        "프로세서가 {ghz} GHz (정상 속도의 {percent} %)로 동작했습니다: Windows 전원 모드를 최고 성능으로 설정하세요.",
    "Extra settings below set {setting}: that wins over this choice.":
        "아래 추가 설정이 {setting}을(를) 정합니다: 이 선택보다 우선합니다.",
    "Fights were slower than 60 fps because of the graphics (GPU-bound): choose a lower Internal resolution in Settings.":
        "그래픽 때문에 대전이 60 fps보다 느렸습니다 (GPU 한계): 설정에서 내부 해상도를 낮추세요.",
    "Fights were slower than 60 fps: the integrated graphics were busy and slowed the processor too. A lower Internal resolution in Settings helps.":
        "대전이 60 fps보다 느렸습니다: 내장 그래픽이 바빠서 프로세서도 느려졌습니다. 설정에서 내부 해상도를 낮추면 도움이 됩니다.",
    "Fights were slower than 60 fps because of the graphics card: it is too slow for this game. Internal resolution Lowest helps a little at most.":
        "그래픽 카드 때문에 대전이 60 fps보다 느렸습니다: 이 게임에는 너무 느립니다. 내부 해상도를 최저로 해도 조금 나아지는 정도입니다.",
    "Fights were slower than 60 fps because of the processor: close other programs while you play. A lower Internal resolution does not help.":
        "프로세서 때문에 대전이 60 fps보다 느렸습니다: 플레이하는 동안 다른 프로그램을 닫으세요. 내부 해상도를 낮춰도 도움이 되지 않습니다.",
    # patch 0123: frames held by the driver or the display (core.speed_hint)
    "Fights were slower than 60 fps: the graphics card waited for its driver or the screen and was mostly idle. Try VSync Off in Settings. A lower Internal resolution does not help.":
        "대전이 60 fps보다 느렸습니다: 그래픽 카드가 드라이버나 화면을 기다리느라 대부분 쉬고 있었습니다. 설정에서 VSync를 끄기로 해 보세요. 내부 해상도를 낮춰도 도움이 되지 않습니다.",
    # ---- private and community rooms (lobby/t5lobby/tk_rooms.py; the server's messages: i18n_known.py)
    "private rooms need a newer launcher; update it": "비공개 방은 더 새로운 런처가 필요합니다. 런처를 업데이트하세요",
    "only the room's host can do that": "방장만 할 수 있습니다",
    "too many wrong room passwords; try again in {seconds} s": "방 비밀번호가 너무 많이 틀렸습니다. {seconds}초 후에 다시 시도하세요",
    "wrong room password": "방 비밀번호가 틀렸습니다",
    "the room's password changed; try again": "방 비밀번호가 바뀌었습니다. 다시 시도하세요",
    "no room has that invite code": "그 초대 코드를 가진 방이 없습니다",
    "rooms hold 2 to {count} players": "방 인원은 2명에서 {count}명까지입니다",
    "room passwords are 4-64 characters, no space at either end": "방 비밀번호는 4-64자이며 앞뒤에 공백을 넣을 수 없습니다",
    "private and community rooms are casual (unranked)": "비공개 방과 커뮤니티 방은 일반 매치입니다 (Ranked 아님)",
    "you are in that room": "이미 그 방에 있습니다",
    "the room's host removed you from this room": "방장이 당신을 이 방에서 내보냈습니다",
    "the room's host turned away password guesses from your network; ask the host for an invite":
        "방장이 당신의 네트워크에서 오는 비밀번호 시도를 차단했습니다. 방장에게 초대를 요청하세요",
    "only a room with a password counts wrong guesses": "틀린 시도는 비밀번호가 있는 방에서만 집계됩니다",
    "that player is not in your room": "그 플레이어는 내 방에 없습니다",
    "you cannot remove yourself; leave the room instead": "자기 자신은 내보낼 수 없습니다. 대신 방을 나가세요",
    "you can remove that player after their match": "그 플레이어는 매치가 끝난 뒤에 내보낼 수 있습니다",
    "only rooms for 3 or more players take turns": "3명 이상인 방만 차례대로 플레이합니다",
    "you sit out in the room; press Back in line to play again": "방에서 쉬는 중입니다. 다시 하려면 다시 줄 서기를 누르세요",
    "the room picks the next match by itself": "다음 매치는 방이 알아서 정합니다",
    "the room's host removed that player from this room": "방장이 그 플레이어를 이 방에서 내보냈습니다",
    "only the room's players can watch its match": "그 방의 플레이어만 매치를 관전할 수 있습니다",
    "Anybody": "누구나",
    "Back in line": "다시 줄 서기",
    "Back in line: you play when it is your turn.": "다시 줄을 섰습니다. 차례가 되면 플레이합니다.",
    "Copy invite code": "초대 코드 복사",
    "Create a room": "방 만들기",
    "Everyone in turn": "모두 차례대로",
    "Hide the room from the room list": "방 목록에서 방 숨기기",
    "In the room “{name}”: {count}/{size} players, taking turns.": "방 '{name}': {count}/{size}명, 차례대로 플레이합니다.",
    "Invite code": "초대 코드",
    "Line: {names}": "순서: {names}",
    "New invite code": "새 초대 코드",
    "Next: {p1} vs {p2} in {seconds} s": "다음: {p1} vs {p2}, {seconds}초 후",
    "No room selected. Join a room with its invite code (XXXX-XXXX-XXXX):":
        "선택한 방이 없습니다. 초대 코드로 방에 참가하세요 (XXXX-XXXX-XXXX):",
    "Password (4-64 characters):": "비밀번호 (4-64자):",
    "Players in the room:": "방에 있는 플레이어:",
    "Players:": "인원:",
    "Playing: {p1} vs {p2}": "플레이 중: {p1} vs {p2}",
    "Private (invite code)": "비공개 (초대 코드)",
    "Private (password)": "비공개 (비밀번호)",
    "Remove player": "플레이어 내보내기",
    "Remove {name} from the room? They cannot come back into it.": "{name}님을 방에서 내보낼까요? 다시 들어올 수 없습니다.",
    "Removed {name} from the room.": "{name}님을 방에서 내보냈습니다.",
    "Wrong passwords in the last 10 minutes: {count} (networks: {networks})":
        "최근 10분간 틀린 비밀번호: {count}번 (네트워크: {networks})",
    "Turn away the guessers": "추측하는 사람 차단",
    "Networks turned away: {count}. They cannot try passwords on this room any more.":
        "차단한 네트워크: {count}. 그곳에서는 이 방의 비밀번호를 더 이상 시도할 수 없습니다.",
    "Room created.": "방을 만들었습니다.",
    "Room created. Press Copy invite code to see the code you can share.": "방을 만들었습니다. 공유할 코드를 보려면 초대 코드 복사를 누르세요.",
    "Room name (optional):": "방 이름 (선택):",
    "Room password": "방 비밀번호",
    "Room passwords are 4-64 characters, with no space at the start or end.": "방 비밀번호는 4-64자이며 앞뒤에 공백을 넣을 수 없습니다.",
    "Room settings": "방 설정",
    "Room settings saved.": "방 설정을 저장했습니다.",
    "Room settings...": "방 설정...",
    "Sit out": "쉬기",
    "The invite code is in the field next to the button: select it and press Ctrl+C to copy it.":
        "초대 코드는 버튼 옆 칸에 있습니다. 선택한 뒤 Ctrl+C를 눌러 복사하세요.",
    "The room's invite code (XXXX-XXXX-XXXX):": "방의 초대 코드 (XXXX-XXXX-XXXX):",
    "Turns (3 or more players):": "순서 (3명 이상):",
    "Who can join:": "참가 가능:",
    "Winner stays": "이긴 사람 계속",
    "You sit out: your turns are skipped until you press Back in line.": "쉬는 중입니다. 다시 줄 서기를 누를 때까지 차례를 건너뜁니다.",
    "Your room: {name}": "내 방: {name}",
    "hidden": "숨김",
    "invites you to the private room “{room}”. Accept to join it without its password.":
        "님이 비공개 방 '{room}'(으)로 초대했습니다. 수락하면 비밀번호 없이 들어갑니다.",
    "private": "비공개",
    "private (invite code)": "비공개 (초대 코드)",
    "private (password)": "비공개 (비밀번호)",
    "{count}/{size} players": "{count}/{size}명",
    "{name} (host)": "{name} (방장)",
    "{name} (sitting out)": "{name} (쉬는 중)",
    "{name} ({rank}) invites you to the private room “{room}”": "{name} ({rank})님이 비공개 방 '{room}'(으)로 초대했습니다",
    "“{room}” is private. Its password:": "'{room}'은(는) 비공개 방입니다. 비밀번호:",
    "this server has no private rooms": "이 서버에는 비공개 방이 없습니다",
    # training rooms and the health handicap (1.1.5)
    "My health (casual)": "내 체력 (캐주얼)",
    "TRAINING OVER": "트레이닝 종료",
    "TRAINING: endless health, nothing counted; hold SELECT for 1 s to pick again": "트레이닝: 체력 무한, 기록 없음. SELECT를 1초 누르면 다시 선택",
    "Training fight over -- nothing is counted": "트레이닝 대전 종료 -- 아무것도 기록되지 않습니다",
    "Training room: endless health, nothing counted": "트레이닝 방: 체력 무한, 기록 없음",
    "Training vs {name}": "{name}와(과) 트레이닝",
    "health: you {you} %, opponent {opponent} %": "체력: 나 {you} %, 상대 {opponent} %",
    "training": "트레이닝",
    "training: endless health, nothing counted": "트레이닝: 체력 무한, 기록 없음",
    "{percent} %": "{percent} %",
    "training rooms need a newer launcher; update it": "트레이닝 방은 더 새로운 런처가 필요합니다. 런처를 업데이트하세요",
    "training rooms are casual (unranked)": "트레이닝 방은 캐주얼(랭크 없음)입니다",
    "the health handicap needs a newer launcher; update it": "체력 핸디캡은 더 새로운 런처가 필요합니다. 런처를 업데이트하세요",
    "life is 30 to 100 in steps of 10": "체력은 30~100, 10 단위입니다",
    "life is 30 to 150 in steps of 10": "체력은 30~150, 10 단위입니다",
    "this server has no training rooms": "이 서버에는 트레이닝 방이 없습니다",
    "this server has no health handicap": "이 서버에는 체력 핸디캡이 없습니다",
    # Settings -> Graphics (patch 0079)
    "Graphics (weak graphics cards)":
        "그래픽 (성능이 낮은 그래픽 카드)",
    "Shadows":
        "그림자",
    "Effects":
        "이펙트",
    "On (default)":
        "켜기 (기본)",
    "Off: no shadows of the fighters and the stage. Saves graphics work and some processor time.":
        "끄기: 캐릭터와 스테이지의 그림자를 그리지 않습니다. 그래픽 작업과 약간의 프로세서 시간을 줄입니다.",
    "Off: no hit sparks or other hit effects (also the EWGF lightning), flames, smoke, mist, glows or "
    "waterfalls. Saves graphics work (the most on misty stages) and some processor time.":
        "끄기: 타격 불꽃 등 타격 이펙트(풍신권의 번개도), 불길, 연기, 안개, 빛 번짐, 폭포를 그리지 "
        "않습니다. 그래픽 작업(안개 낀 스테이지에서 가장 많이)과 약간의 프로세서 시간을 줄입니다.",
    "Lowest (old graphics cards)":
        "최저 (오래된 그래픽 카드)",
    "Default":
        "기본",
    "Lowest: Internal resolution Lowest; stage blur / glow and shadows off. Effects stay on: the hit effects show what happens in a fight. Default puts them back. Only your picture changes: online, both players can choose differently.":
        "최저: 내부 해상도 최저, 스테이지 블러 / 빛 번짐과 그림자 끄기. 이펙트는 켜진 채로 둡니다(타격 이펙트로 대전 상황을 알 수 있음). '기본'으로 되돌립니다. 내 화면만 바뀌므로 온라인에서 두 플레이어가 서로 다르게 골라도 됩니다.",
    # ---- 1.2.1: launcher/problem_check.py old_cpu
    "Your processor is too old for the game":
        "프로세서가 너무 오래되어 게임을 실행할 수 없습니다",
    "The game needs a processor with SSE4.1: Intel Core 2 from 2008 on (E7000, E8000, Q8000, Q9000) or any Core i3/i5/i7, AMD FX, A-series from 2012 or Ryzen. This one does not have it, so the game stops at its start.":
        "이 게임에는 SSE4.1을 지원하는 프로세서가 필요합니다: 2008년 이후의 Intel Core 2(E7000, E8000, Q8000, Q9000) 또는 모든 Core i3/i5/i7, AMD FX, 2012년 이후의 A 시리즈, Ryzen. 이 프로세서는 지원하지 않으므로 게임이 시작할 때 멈춥니다.",
    "This PC: no SSE4.1.":
        "이 PC: SSE4.1 없음.",
    # ---- 1.2.1: Old PC settings (launcher/core.py OLD_PC_PRESET)
    "a processor with {cores} cores":
        "{cores}코어 프로세서",
    "an old graphics card ({name}: resource binding tier 1)":
        "오래된 그래픽 카드({name}: resource binding tier 1)",
    "This PC looks like an old PC ({why}), so the launcher chose the Old PC settings: Internal resolution Lowest, no stage blur, no shadows and no effects. Settings -> Graphics -> Default puts the normal look back.":
        "이 PC는 오래된 PC로 보입니다({why}). 그래서 런처가 오래된 PC용 설정을 골랐습니다: 내부 해상도 최저, 스테이지 블러 없음, 그림자 없음, 이펙트 없음. 설정 -> 그래픽 -> 기본값으로 원래 화면을 되돌릴 수 있습니다.",
    "Old PC":
        "오래된 PC",
    "Old PC: like Lowest, and the effects off too -- for a 2-core processor or a graphics card from before ~2013. The launcher chooses it by itself once on such a PC, as long as you have not changed these settings.":
        "오래된 PC: 최저와 같고 이펙트도 끕니다 -- 2코어 프로세서나 2013년쯤 이전의 그래픽 카드용. 이 설정을 바꾸지 않았다면 그런 PC에서 런처가 한 번 자동으로 고릅니다.",
    # ---- lobby/t5lobby/tk_casual.py
    "Any side": "아무 쪽이나",
    "P1 (left)": "P1 (왼쪽)",
    "P2 (right)": "P2 (오른쪽)",
    "Challenges, invites, rooms:": "도전, 초대, 방:",
    "Random stage": "랜덤 스테이지",
    "wants to be P{n} on {stage}": "P{n}, {stage} 희망",
    "wants to be P{n}": "P{n} 희망",
    "wants to play on {stage}": "{stage} 희망",
    "You both wanted P{n}: a coin flip made you P{m}.": "둘 다 P{n}을(를) 원해서 동전 던지기로 P{m}이(가) 되었습니다.",
    "Your opponent wanted another stage: a coin flip chose {stage}.": "상대가 다른 스테이지를 원해서 동전 던지기로 {stage}(으)로 정해졌습니다.",
    "P{n} on {stage}": "P{n}, {stage}",
    "Rematch: swap sides": "Rematch: 사이드 교체",
    "with the sides swapped": "사이드를 바꿔서",
    # the fold button right of the Online tab's lists (tk_views.toggle_top)
    "Hide": "숨기기",
    "Show": "보이기",
    # 1.1.9: several open challenges, input delay, sorted lists, split leaderboard (tk_challenges.py)
    "Casual L": "일반 패",
    "Casual W": "일반 승",
    "Challenge withdrawn: a match started.": "도전이 철회되었습니다: 매치가 시작되었습니다.",
    "input delays above 2 frames need a newer launcher and server": "2프레임을 넘는 입력 지연은 더 새로운 런처와 서버가 필요합니다",
    "Delay: auto": "지연: 자동",
    "Delay: {frames}": "지연: {frames}",
    "Input delay {frames} (auto, from the ping)": "입력 지연 {frames} (자동, Ping 기준)",
    "Input delay {frames} (chosen by the challenger)": "입력 지연 {frames} (도전한 사람이 선택)",
    "Low for {ping} ms (Auto: {auto}): expect heavy rollback and slow loading screens.": "{ping} ms에는 낮습니다 (Auto: {auto}): 롤백이 잦고 로딩 화면이 느려집니다.",
    "Input delay: {delay}.": "입력 지연: {delay}.",
    "Unavailable": "불가",
    "Ranked L": "Ranked 패",
    "Ranked W": "Ranked 승",
    "The challenge from {name} ran out.": "{name}님의 도전이 만료되었습니다.",
    "The challenge from {name} was withdrawn: a match started.": "{name}님의 도전이 철회되었습니다: 매치가 시작되었습니다.",
    "You challenged that player already: your open challenges are under the list.": "이미 그 플레이어에게 도전했습니다: 진행 중인 도전은 목록 아래에 있습니다.",
    "You challenged {name}.": "{name}님에게 도전했습니다.",
    "You took back your challenge to {name}.": "{name}님에게 보낸 도전을 취소했습니다.",
    "Your challenge to {name} was not answered in time.": "{name}님에게 보낸 도전에 제때 응답이 없었습니다.",
    "Your challenge to {name} was withdrawn: a match started.": "{name}님에게 보낸 도전이 철회되었습니다: 매치가 시작되었습니다.",
    "Your open challenges": "진행 중인 도전",
    "auto": "자동",
    "input delay {delay}": "입력 지연 {delay}",
    "{name} accepted your challenge.": "{name}님이 도전을 수락했습니다.",
    "{name} challenges you.": "{name}님이 도전했습니다.",
    "{name} declined your challenge.": "{name}님이 도전을 거절했습니다.",
    "{name} took back the challenge.": "{name}님이 도전을 취소했습니다.",
    "you challenged that player already": "이미 그 플레이어에게 도전했습니다",
    "too many challenges at once": "한 번에 너무 많은 도전을 보냈습니다",
    "bad field: delay": "잘못된 항목: delay",
    # launcher Settings "Screen side" and the Online tab's casual row ("Always left", 1.1.9, casual matches only;
    # docs/NETPLAY.md)
    "Screen side": '화면 방향',
    "As dealt": "배정된 대로",
    "Always left": "항상 왼쪽",
    "Always right": "항상 오른쪽",
    "Casual matches only: show your fighter on the chosen side and swap left/right controls when mirrored. The mirrored picture also swaps the fighters' arms and legs: a throw with the left arm looks like one with the right arm, but you still break it with 1. Ranked and Quick matches keep the dealt side. Offline nothing is mirrored.":
        "일반 매치 전용: 선택한 쪽에 내 캐릭터를 표시하고 화면 반전 시 좌우 조작도 바꿉니다. 반전된 화면에서는 캐릭터의 팔다리도 좌우가 바뀌어 보입니다. 왼팔 잡기가 오른팔 잡기처럼 보이지만 잡기 풀기는 그대로 1입니다. Ranked와 Quick Match는 배정된 쪽을 유지합니다. 오프라인에서는 반전되지 않습니다.",
    "Graphics compatibility warning": "그래픽 호환성 경고",
    "Could not stop the shader warm-up": "셰이더 워밍업을 중지하지 못했습니다",
    "This PC lists older Intel graphics ({gpus}). Intel HD 4400-class graphics may lack a working Direct3D 12 driver and may not run the game. Building the game does not add graphics support. If this PC has another graphics card, select it in Windows Graphics settings. Continue building?":
        "이 PC에서 구형 Intel 그래픽({gpus})이 감지되었습니다. Intel HD 4400급 그래픽은 정상 작동하는 Direct3D 12 드라이버가 없어 게임을 실행하지 못할 수 있습니다. 게임을 빌드해도 그래픽 지원이 추가되지는 않습니다. 다른 그래픽 카드가 있다면 Windows 그래픽 설정에서 선택하세요. 빌드를 계속할까요?",
    "Launcher button bindings and macros take priority over the game's Controller Setup. Set them in Settings > Set up controllers… in the launcher.":
        "런처의 버튼 배정과 매크로가 게임의 Controller Setup보다 우선합니다. 런처의 설정 > 컨트롤러 설정…에서 변경하세요.",
    "Casual matches only (challenges, friends' invites, rooms): when you are P2, your screen shows the fight mirrored with you on the left, and your left and right are swapped. Your opponent sees the normal picture. Ranked and Quick matches stay as they are. Offline: Versus fights show the P2 side.":
        '일반 매치에서만 (도전, 친구 초대, 방): P2일 때 내 화면에서 대전이 좌우 반전되어 내가 왼쪽에 보이고, 좌우 입력도 바뀝니다. 상대는 평소 화면을 봅니다. Ranked 매치와 Quick Match는 그대로입니다. 오프라인: Versus 대전은 P2 쪽 화면으로 보입니다.',
    # Replay folder in Settings (docs/REPLAYS.md)
    "Replay folder":
        "리플레이 폴더",
    "Choose an existing folder for new replays. Leave this empty to use the default. Old replays stay where they are unless you choose to move them.":
        "새 리플레이를 저장할 기존 폴더를 선택하세요. 비워 두면 기본 폴더를 사용합니다. 옮기기를 선택하지 않으면 기존 리플레이는 원래 위치에 남습니다.",
    "Browse...":
        "찾아보기...",
    "Use default folder":
        "기본 폴더 사용",
    "Apply folder":
        "폴더 적용",
    "Using replay folder: {folder}":
        "사용 중인 리플레이 폴더: {folder}",
    "Move existing replays from {source} to {destination}? Choose No to leave them where they are.":
        "기존 리플레이를 {source}에서 {destination}(으)로 옮길까요? 원래 위치에 두려면 아니요를 선택하세요.",
    "Moved {moved} replay file(s). {retained} file(s) remain in {source}; existing files were not replaced.":
        "리플레이 파일 {moved}개를 옮겼습니다. 파일 {retained}개는 {source}에 남아 있습니다. 기존 파일은 덮어쓰지 않았습니다.",
    "Could not move replays: {error}. The original files have been kept.":
        "리플레이를 옮길 수 없습니다: {error}. 원본 파일은 보존되었습니다.",
    "Close the running game before changing the replay folder.":
        "리플레이 폴더를 변경하기 전에 실행 중인 게임을 종료하세요.",
    "Replay folder {folder} is missing or is not writable. Using the default folder: {default}.":
        "리플레이 폴더 {folder}가 없거나 쓸 수 없습니다. 기본 폴더를 사용합니다: {default}.",
    "The default replay folder {folder} is not writable. Replays cannot be saved there.":
        "기본 리플레이 폴더 {folder}에 쓸 수 없습니다. 이 폴더에는 리플레이를 저장할 수 없습니다.",
    "Rematch starts in {seconds} s unless you decline.": "거절하지 않으면 {seconds}초 후 재대결합니다.",
    "Draw.": "무승부.",
    "No rematch. Back to the lobby.": "재대결 없음. 로비로 돌아갑니다.",
    "Rematch! Starting...": "재대결! 시작합니다...",
    "Take it back": "취소",
    "Time is up. Back to the lobby.": "시간 초과. 로비로 돌아갑니다.",
    "You want a rematch. Waiting for {name}...": "재대결을 원합니다. {name}님을 기다리는 중...",
    "{name} does not want a rematch.": "{name}님은 재대결을 원하지 않습니다.",
    "{name} is deciding...": "{name}님이 고민 중...",
    "{name} wants a rematch!": "{name}님이 재대결을 원합니다!",
    "invalid rematch policy": "잘못된 재대결 규칙입니다",
    "auto_skip_after_round must be boolean": "건너뛰기 옵션은 켜기 또는 끄기로 지정해야 합니다",
    "rematch rules require an updated launcher": "재대결 규칙을 사용하려면 런처를 업데이트하세요",
    "rematch rules require a classic casual room": "재대결 규칙은 일반 캐주얼 방에서 사용할 수 있습니다",
    "round skips require an updated launcher": "라운드를 건너뛰려면 런처를 업데이트하세요",
    "Auto-skip replays and round endings (both players agree)": "리플레이와 라운드 종료 연출 자동 건너뛰기 (양쪽 동의)",
    "Round endings": "라운드 종료",
    "Skip replays and round endings automatically (offline)": "리플레이와 라운드 종료 연출 자동 건너뛰기 (오프라인)",
    "Online the skip counts only when both players tick \"Auto-skip replays and round endings\" in the Online tab (casual matches; never ranked).": "온라인에서는 두 플레이어가 모두 온라인 탭에서 \"리플레이와 라운드 종료 연출 자동 건너뛰기 (양쪽 동의)\"에 체크한 경우에만 건너뜁니다 (캐주얼 매치만, 랭크전은 제외).",
    "Rematch rule:": "재대결 규칙:",
    "Both players confirm": "두 플레이어 모두 확인",
    "Start automatically unless declined": "거절하지 않으면 자동 시작",
    "Skip replays after rounds (both players must agree)": "라운드 후 리플레이 건너뛰기 (양쪽 동의 필요)",
    "this server has no in-game rematch": "이 서버는 게임 내 재대결을 지원하지 않습니다",
    "this server has no automatic round skips": "이 서버는 라운드 후 자동 건너뛰기를 지원하지 않습니다",
    # Server chat-filter notices (1.2.0).
    "Message blocked: hate terms are not allowed.": "메시지가 차단되었습니다. 혐오 표현은 허용되지 않습니다.",
    "This name is not allowed.": "이 이름은 사용할 수 없습니다.",
    "This room name is not allowed.": "이 방 이름은 사용할 수 없습니다.",
    "Chat is muted for this account.": "이 계정의 채팅은 음소거되었습니다.",
    "Cannot load the chat filter. Check T5L_CHAT_FILTER_PATH.": "채팅 필터를 불러올 수 없습니다. T5L_CHAT_FILTER_PATH를 확인하세요.",
    # Personal player mutes (1.2.0).
    "Muted players...": "음소거한 플레이어...",
    "Muted players": "음소거한 플레이어",
    "Mute": "음소거",
    "Unmute": "음소거 해제",
    "Muted {name}.": "{name} 님을 음소거했습니다.",
    "Unmuted {name}.": "{name} 님의 음소거를 해제했습니다.",
    "Mute hides their lobby, room and private chat, mentions and invites for you. You can still play together. Block also prevents matches and ends friendship. Accounts remember mutes on this server; guests remember them on this device.": "음소거하면 해당 플레이어의 로비, 방 및 개인 채팅, 멘션과 초대가 내게 표시되지 않습니다. 함께 대전할 수는 있습니다. 차단하면 대전도 막고 친구 관계도 해제합니다. 계정의 음소거 설정은 이 서버에, 게스트의 설정은 이 기기에 저장됩니다.",
    "Mute hides this player's chat, mentions and invites for you. Block also prevents matches and private messages.": "음소거하면 이 플레이어의 채팅, 멘션과 초대가 내게 표시되지 않습니다. 차단하면 대전과 개인 메시지도 막습니다.",

    "Personal mute is unavailable on this server.": "이 서버에서는 개인 음소거를 사용할 수 없습니다.",
    "Chat is muted until {until}.": "채팅이 {until}까지 음소거됩니다.",

    # netext: online feel, connection line, search options, Remove my data
    'Responsive': '반응 우선',
    'Balanced': '균형',
    'Smooth': '부드럽게',
    'Online feel:': '온라인 느낌:',
    'For Auto. Responsive: the least delay. Balanced: one frame more when a PC cannot keep up with its rollbacks. Smooth: more delay, fewer and smaller rollbacks. Different choices meet at Balanced.': 'Auto일 때. 반응 우선: 지연을 가장 적게. 균형: PC가 롤백을 따라가지 못하면 1프레임 추가. 부드럽게: 지연을 늘려 롤백을 더 적고 작게. 서로 다르게 고르면 균형이 됩니다.',
    'Show the connection line in online matches (ping, delay, rollbacks; F3 in the game)': '온라인 매치에서 연결 줄 표시 (Ping, 지연, 롤백; 게임 중 F3)',
    'Show win records in online matches (wins, losses and win rate on the select and VS screens)':
        '온라인 매치에서 전적 표시 (캐릭터 선택과 VS 화면에 승, 패, 승률)',
    "Ranked matches show the ranked record, other matches the record of all matches. Off: neither player's record is shown in your matches.":
        '랭크 매치는 랭크 전적을, 다른 매치는 모든 매치의 전적을 보여 줍니다. 끄면: 내 매치에서는 어느 플레이어의 전적도 표시되지 않습니다.',
    'F3 (connection line)': 'F3 (연결 줄)',
    'Search options': '검색 옵션',
    'Search options...': '검색 옵션...',
    'Search options: {options}.': '검색 옵션: {options}.',
    "For Quick match and Ranked match. Your opponent's options count too. The more you choose, the longer the search can take.": 'Quick Match와 Ranked용. 상대의 옵션도 적용됩니다. 많이 고를수록 검색이 오래 걸릴 수 있습니다.',
    'Highest ping': '최대 Ping',
    'Any': '제한 없음',
    'No opponents on Wi-Fi': 'Wi-Fi 상대 제외',
    'Only opponents whose PC keeps 60 fps': '60 fps를 유지하는 PC의 상대만',
    "Wi-Fi and speed come from your opponent's launcher (its last match); a launcher that does not say is not left out.": 'Wi-Fi와 속도는 상대 런처가 알려 줍니다 (지난 매치). 알려 주지 않는 런처는 제외되지 않습니다.',
    'Your area': '내 지역',
    'Auto (the nearest server)': '자동 (가장 가까운 서버)',
    'Language you speak': '사용 언어',
    "The launcher's language": '런처 언어',
    'This server has no search options yet: they count once it has.': '이 서버에는 아직 검색 옵션이 없습니다. 지원되면 적용됩니다.',
    'North America': '북미',
    'South America': '남미',
    'Europe': '유럽',
    'Africa': '아프리카',
    'Asia': '아시아',
    'Oceania': '오세아니아',
    'ping up to {ms} ms': 'Ping {ms} ms까지',
    'no Wi-Fi': 'Wi-Fi 제외',
    'steady 60 fps': '안정적인 60 fps',
    'Remove my data': '내 데이터 삭제',
    'Remove my data...': '내 데이터 삭제...',
    'Choose what goes. Nothing is removed before you confirm twice.': '삭제할 항목을 고르세요. 두 번 확인하기 전에는 아무것도 삭제되지 않습니다.',
    'My account {name} on {server}: profile, rating, friends, blocks, saved logins. Your matches stay in other players\' history as "deleted player".': '{server}의 계정 {name}: 프로필, 레이팅, 친구, 차단, 저장된 로그인. 내 매치는 다른 플레이어의 기록에 "deleted player"로 남습니다.',
    'My account on the server: log in with your account first (a guest has nothing on the server).': '서버의 계정: 먼저 계정으로 로그인하세요 (게스트는 서버에 아무것도 없습니다).',
    'On this PC': '이 PC',
    'Online tab settings and saved logins': '온라인 탭 설정과 저장된 로그인',
    'Replays ({count} files)': '리플레이 ({count}개 파일)',
    'Game logs ({count} files)': '게임 로그 ({count}개 파일)',
    'The save the game uses online': '게임이 온라인에서 쓰는 세이브',
    "This PC's measured rollback cost": '이 PC에서 측정한 롤백 부하',
    'Nothing of the online play is stored on this PC.': '이 PC에는 온라인 플레이 데이터가 없습니다.',
    "The game build, your offline save and the launcher's settings stay.": '게임 빌드, 오프라인 세이브, 런처 설정은 그대로 남습니다.',
    'Remove...': '삭제...',
    'Nothing chosen.': '선택한 항목이 없습니다.',
    '- your account on the server': '- 서버의 계정',
    'Remove this?\n\n{what}': '이것을 삭제할까요?\n\n{what}',
    'Your password:': '비밀번호:',
    'This cannot be undone. The server removes your account {name} now: {matches} match(es) and {sets} set(s) keep their result under "deleted player", {friends} friend(s) lose you from their list.\n\nRemove it?': '되돌릴 수 없습니다. 서버가 지금 계정 {name}을(를) 삭제합니다: 매치 {matches}개와 세트 {sets}개는 "deleted player"로 결과가 남고, 친구 {friends}명의 목록에서 사라집니다.\n\n삭제할까요?',
    'Your account and its data were removed from the server.': '계정과 그 데이터가 서버에서 삭제되었습니다.',
    'This cannot be undone. Remove the chosen files from this PC?': '되돌릴 수 없습니다. 선택한 파일을 이 PC에서 삭제할까요?',
    'Removed {removed} item(s); {failed} could not be removed (in use?): {first}': '{removed}개 항목을 삭제했습니다. {failed}개는 삭제하지 못했습니다 (사용 중?): {first}',
    'Removed: {what}.': '삭제됨: {what}.',
    'Not connected. Your account was removed from the server.': '연결되지 않음. 계정이 서버에서 삭제되었습니다.',
    'guests have no account on the server: there is nothing to remove': '게스트는 서버에 계정이 없습니다. 삭제할 것이 없습니다',
    'too many requests; wait a minute': '요청이 너무 많습니다. 1분 기다리세요',
    'this account no longer exists': '이 계정은 더 이상 없습니다',
    'you are {status}: finish or leave it first': '현재 {status} 상태입니다. 먼저 끝내거나 나가세요',
    'you are in a set: finish or leave it first': '세트 중입니다. 먼저 끝내거나 나가세요',
    'you take part in a tournament that is not over: leave it (or let it end) first': '끝나지 않은 토너먼트에 참가 중입니다. 먼저 나가세요 (또는 끝날 때까지 기다리세요)',
    'this account was removed': '이 계정은 삭제되었습니다',
    'this server cannot remove accounts yet; ask its host': '이 서버는 아직 계정을 삭제할 수 없습니다. 운영자에게 문의하세요',
    "EU edition": "EU 에디션",
    "US edition": "US 에디션",
    "Sound for a challenge:": "도전 수신 사운드:",
    "New challenger (default)": "새로운 도전자 (기본값)",
    "Chime": "차임",
    "{problem} The chime is used instead.": "{problem} 대신 차임이 울립니다.",
    "The announcer needs your built game (BUILD GAME): until then the chime plays.": "아나운서 음성에는 빌드한 게임이 필요합니다 (BUILD GAME). 그때까지는 차임이 울립니다.",
    "For an incoming challenge or invite when you are in another window. The announcer is read from your own game (after BUILD GAME); without it the chime plays. Your own sound: a WAV file of at most 5 seconds and 2 MB, copied into the launcher's folder.": "다른 창을 보고 있을 때 도전이나 초대를 받으면 울립니다. 아나운서 음성은 내 게임(BUILD GAME 이후)에서 읽으며, 없으면 차임이 울립니다. 내 사운드: 최대 5초, 2MB의 WAV 파일이며 런처 폴더에 복사됩니다.",
    "For a found match or tournament set when you are in another window. The announcer is read from your own game (after BUILD GAME); without it the beep plays. Your own sound: a WAV file of at most 5 seconds and 2 MB, copied into the launcher's folder.": "다른 창을 보고 있을 때 매치를 찾거나 토너먼트 세트가 준비되면 울립니다. 아나운서 음성은 내 게임(BUILD GAME 이후)에서 읽으며, 없으면 비프음이 납니다. 내 사운드: 최대 5초, 2MB의 WAV 파일이며 런처 폴더에 복사됩니다.",
    'Video clips': '??? ??',
    'Keep the last 30 seconds': '?? 30? ??',
    'Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 in Videos/T5DR Online. Includes game sound only. Disabled while power saving is on. Windows only.': 'Ctrl+F10을 누르거나 SELECT + R3를 1초 동안 누르면 동영상/T5DR Online에 MP4를 저장합니다. 게임 소리만 포함합니다. 절전 모드에서는 비활성화됩니다. Windows 전용입니다.',
}

# Replay viewer and local library.
MESSAGES.update({
    'Back 10 s': '10초 뒤로',
    'Favourite': '즐겨찾기',
    'Favourites only': '즐겨찾기만',
    'Forward 10 s': '10초 앞으로',
    'Frame step': '한 프레임 이동',
    'Frame {frame} / {end}': '프레임 {frame} / {end}',
    'Pause': '일시 정지',
    'Replay over: unverified from frame {frame} (player control).': '리플레이 종료: {frame} 프레임부터 미검증 (플레이어 조작).',
    'Resume': '재개',
    'Round {n}': '라운드 {n}',
    'START (Enter) pauses or resumes; SELECT (Tab) ends playback. Taking control uses the local pad and marks playback unverified from that frame. Older replays may need earlier matches to play first.': 'START (Enter)로 일시 정지하거나 재개하고 SELECT (Tab)으로 재생을 종료합니다. 조작을 넘겨받으면 로컬 컨트롤러를 사용하며 해당 프레임부터 미검증으로 표시됩니다. 이전 리플레이는 앞선 경기를 먼저 재생해야 할 수 있습니다.',
    'Speed': '속도',
    'Take P{side}': 'P{side} 조작',
    'Unverified: player control': '미검증: 플레이어 조작',
    'Verified playback': '검증된 재생',
})

MESSAGES['This replay command is unavailable at the current frame.'] = '현재 프레임에서는 이 리플레이 명령을 사용할 수 없습니다.'

# Practice while searching.
MESSAGES.update({
    "NEW CHALLENGER": "새로운 도전자",
    "Starting Practice before searching...": "검색 전에 연습 모드를 시작하는 중...",
    "Practice could not start; search was not started.": "연습 모드를 시작하지 못해 검색을 시작하지 않았습니다.",
})

# 1.2.3: the ranked costume beside the fighter (tk_costume.py)
MESSAGES.update({
    'Costume {n} ({button})': '코스튬 {n} ({button})',
    'Costume (ranked)': '코스튬 (랭크)',
    'This server picks ranked costumes in the game.': '이 서버에서는 랭크 코스튬을 게임 안에서 고릅니다.',
    'Ranked: your fighter and costume from here. Quick match and casual: pick your fighter in the game (the confirm button is the costume, Select = random); the fighter here is used when you do not pick in time.':
        '랭크: 캐릭터와 코스튬을 여기서 고릅니다. 퀵 매치와 캐주얼: 게임 안에서 캐릭터를 고릅니다(결정 버튼이 코스튬, Select = 랜덤). 제시간에 고르지 않으면 여기 캐릭터가 쓰입니다.',
})

# ---- profile picture (launcher/t5dr_launcher.pyw Settings, lobby/t5lobby/tk_profile_pic.py)
MESSAGES.update({
    "Profile picture":
        "프로필 사진",
    "Show a picture of my customized fighter on my own profile card":
        "커스터마이즈한 내 캐릭터의 사진을 내 프로필 카드에 표시",
    "The launcher takes it by itself with a short hidden game when your fighter's customization changed. It stays on this PC: nothing is sent to the server and no other player sees it.":
        "캐릭터의 커스터마이즈가 바뀌면 런처가 짧은 숨겨진 게임으로 직접 촬영합니다. 사진은 이 PC에만 남습니다. 서버로 아무것도 전송되지 않으며 다른 플레이어는 볼 수 없습니다.",
    "{fighter}, costume {number}":
        "{fighter}, 코스튬 {number}",
    "Profile pictures of your fighters":
        "내 캐릭터의 프로필 사진",
})

# ---- battery warning before Play and Build (launcher/core.py battery_warning)
MESSAGES.update({
    "Plug in the charger so the sound does not crackle.":
        "소리가 끊기지 않도록 충전기를 연결하세요.",
})
# ---- t5-oldhw-019: the SSE2 runtime (tools/build_game.py choose_runtime, launcher core/problem_check)
MESSAGES.update({
    'This processor has no SSE4.1, and the game here was built for one that has it. Click BUILD GAME: it builds the version for this processor. Your saves are kept.':
        '이 프로세서에는 SSE4.1이 없는데, 여기 있는 게임은 SSE4.1이 있는 프로세서용으로 빌드되었습니다. BUILD GAME을 클릭하면 이 프로세서용 버전을 빌드합니다. 세이브는 유지됩니다.',
    'The game here was built for processors without SSE4.1; this one has it. Click BUILD GAME for the faster version. Your saves are kept.':
        '여기 있는 게임은 SSE4.1이 없는 프로세서용으로 빌드되었지만, 이 프로세서에는 SSE4.1이 있습니다. 더 빠른 버전을 위해 BUILD GAME을 클릭하세요. 세이브는 유지됩니다.',
    'This processor lacks the SSE4.1 instructions, and the game here was built for one that has them. Press BUILD GAME again: it builds the version for this processor.':
        '이 프로세서에는 SSE4.1 명령어가 없는데, 여기 있는 게임은 그 명령어가 있는 프로세서용으로 빌드되었습니다. BUILD GAME을 다시 누르면 이 프로세서용 버전을 빌드합니다.',
    'Your processor has no SSE4.1: the game uses its slower build':
        '프로세서에 SSE4.1이 없습니다: 게임은 더 느린 버전을 사용합니다',
    'BUILD GAME picks the build for processors without SSE4.1 by itself. It needs about 1.3 times the processor time of the normal build, and these processors are slow for the game: expect well under 60 frames per second in fights (estimates: Phenom II X4/X6 about 35-45, Core 2 Quad about 20-25, Core 2 Duo 10-15 with broken sound). If the game stops at its start because the processor is too old, press BUILD GAME again.':
        'BUILD GAME은 SSE4.1이 없는 프로세서용 버전을 자동으로 고릅니다. 일반 버전보다 프로세서 시간이 약 1.3배 필요하고, 이런 프로세서는 이 게임에 느립니다: 대전 중 초당 60프레임보다 훨씬 낮을 것입니다(추정: Phenom II X4/X6 약 35-45, Core 2 Quad 약 20-25, Core 2 Duo 10-15이며 소리가 끊깁니다). 프로세서가 너무 오래되어 게임이 시작할 때 멈추면 BUILD GAME을 다시 누르세요.',
    'Copy slot {n} over your offline costumes? Close the offline game first. The current costumes are backed up first.':
        '오프라인 의상에 슬롯 {n}을(를) 덮어쓸까요? 먼저 오프라인 게임을 닫으세요. 현재 의상은 먼저 백업됩니다.',
    'Costume slots (online)':
        '의상 슬롯 (온라인)',
    'Load slot':
        '슬롯 불러오기',
    'Load this slot into my save':
        '이 슬롯을 내 저장 데이터에 불러오기',
    'Offline save (default)':
        '오프라인 저장 데이터 (기본)',
    'Online games now wear this look.':
        '온라인 대전에서 이제 이 외형을 씁니다.',
    'Pick slot 1 to 3 first; the offline save is not a slot.':
        '먼저 슬롯 1~3을 고르세요. 오프라인 저장 데이터는 슬롯이 아닙니다.',
    'Pick the look online games use. Save copies your current offline costumes into the slot; load copies a slot into your offline save (the old save is backed up first). Offline play is not affected.':
        '온라인 대전에서 쓸 외형을 고르세요. 저장은 현재 오프라인 의상을 슬롯에 복사하고, 불러오기는 슬롯을 오프라인 저장 데이터에 복사합니다(기존 저장 데이터는 먼저 백업). 오프라인 플레이에는 영향이 없습니다.',
    'Save my costumes to this slot':
        '내 의상을 이 슬롯에 저장',
    'Slot {n}':
        '슬롯 {n}',
    'Slot {n} is now your offline costumes.':
        '슬롯 {n}이(가) 이제 오프라인 의상입니다.',
    'That did not work: the slot is empty, or the save is missing or damaged.':
        '실패했습니다: 슬롯이 비어 있거나 저장 데이터가 없거나 손상되었습니다.',
    'Your current costumes are saved in slot {n}.':
        '현재 의상을 슬롯 {n}에 저장했습니다.',
    'empty':
        '비어 있음',
    "Replace the costumes in slot {n} with your current offline costumes? The slot's old costumes are kept in save-backups first.":
        '슬롯 {n}의 의상을 지금의 오프라인 의상으로 바꿀까요? 슬롯의 이전 의상은 먼저 save-backups에 백업됩니다.',
})
# ---- Play by IP (lobby/t5lobby/tk_direct.py window, tk_views.py card in the login view's side column):
#      two friends play with no lobby server; status / reason / port lines of DESIGN_P1 7
MESSAGES.update({
    "A game is already running. Close it first.":
        "이미 게임이 실행 중입니다. 먼저 닫으세요.",
    "Asking your router to open the ports...":
        "공유기에 포트를 열도록 요청하는 중...",
    "Connected to {name}. Opening the game connection...":
        "{name}님과 연결되었습니다. 게임 연결을 여는 중...",
    "Connecting to the host...":
        "호스트에 연결하는 중...",
    "Could not reach the host. Check the address, and that the host pressed Host and opened TCP port {port}.":
        "호스트에 연결할 수 없습니다. 주소를 확인하고, 호스트가 호스트 버튼을 눌러 TCP 포트 {port}을(를) 열었는지 확인하세요.",
    "Draw against {name}.":
        "{name}님과 무승부입니다.",
    "Host":
        "호스트",
    "Host a match, or type your friend's address and press Join.":
        "매치를 호스트하거나, 친구의 주소를 입력하고 참가를 누르세요.",
    "Host's address:":
        "호스트 주소:",
    "Hosting stopped.":
        "호스트를 중지했습니다.",
    "IPv6 addresses do not work here. Ask the host for an IPv4 address.":
        "IPv6 주소는 여기서 쓸 수 없습니다. 호스트에게 IPv4 주소를 물어보세요.",
    "In the same home network your friend types: {lan}":
        "같은 집 네트워크라면 친구는 이 주소를 입력합니다: {lan}",
    "Join":
        "참가",
    "Leave the match? Your game closes and the session ends for both of you.":
        "매치를 나갈까요? 게임이 닫히고 두 사람 모두 세션이 끝납니다.",
    "Log out of the lobby first. Play by IP works without a server.":
        "먼저 로비에서 로그아웃하세요. IP로 대전은 서버 없이 작동합니다.",
    "Match over. Waiting for the result...":
        "매치가 끝났습니다. 결과를 기다리는 중...",
    "Measuring the connection to {name}...":
        "{name}님과의 연결을 측정하는 중...",
    "Nobody joined for 30 minutes. Hosting stopped and the ports are closed again.":
        "30분 동안 아무도 참가하지 않았습니다. 호스트를 중지하고 포트를 다시 닫았습니다.",
    "Nobody pressed Play again. To play on, press Host and Join again.":
        "아무도 다시 대전을 누르지 않았습니다. 계속하려면 호스트와 참가를 다시 누르세요.",
    "Only the host needs open ports: TCP {tcp} and UDP {udp}. The launcher asks your router to open them when Settings allow it.":
        "포트를 열어야 하는 것은 호스트뿐입니다: TCP {tcp}와 UDP {udp}. 설정에서 허용하면 런처가 공유기에 포트를 열도록 요청합니다.",
    "Other connections turned away: {count}":
        "거부한 다른 연결: {count}",
    "Play a friend directly by address. No account and no lobby server.":
        "친구와 주소로 직접 대전합니다. 계정도 로비 서버도 필요 없습니다.",
    "Play a friend directly, with no account and no lobby server. Casual matches only; nothing is reported anywhere. One of you hosts, the other types the host's address.":
        "친구와 직접 대전합니다. 계정도 로비 서버도 필요 없습니다. 일반 매치만 가능하며 어디에도 기록되지 않습니다. 한 명이 호스트하고, 다른 한 명이 호스트의 주소를 입력합니다.",
    "Play again":
        "다시 대전",
    "Play by IP":
        "IP로 대전",
    "Play by IP is not available in this launcher.":
        "이 런처에서는 IP로 대전을 쓸 수 없습니다.",
    "Play by IP is running. Leave it first, then log in.":
        "IP로 대전이 실행 중입니다. 먼저 끝낸 뒤 로그인하세요.",
    "Play by IP stopped. Press Host or Join again.":
        "IP로 대전이 중지되었습니다. 호스트 또는 참가를 다시 누르세요.",
    "Playing against {name}.":
        "{name}님과 대전 중입니다.",
    "Playing against {name}. The launchers lost their connection: the match goes on, but Play again will not be offered.":
        "{name}님과 대전 중입니다. 런처끼리의 연결이 끊겼습니다: 매치는 계속되지만 다시 대전은 제공되지 않습니다.",
    "Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in the router.":
        "설정에서 공유기 포트가 꺼져 있습니다. 공유기에서 TCP {tcp}와 UDP {udp}를 이 PC({lan})로 포워딩하세요.",
    "Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC in the router.":
        "설정에서 공유기 포트가 꺼져 있습니다. 공유기에서 TCP {tcp}와 UDP {udp}를 이 PC로 포워딩하세요.",
    "Starting the match against {name}...":
        "{name}님과의 매치를 시작하는 중...",
    "Starting the match against {name}: ping {ms} ms, input delay {delay} frames.":
        "{name}님과의 매치를 시작하는 중: 핑 {ms}ms, 입력 지연 {delay}프레임.",
    "TCP port {port} is in use on this PC. Close the other program and press Host again.":
        "이 PC에서 TCP 포트 {port}을(를) 이미 사용 중입니다. 다른 프로그램을 닫고 호스트를 다시 누르세요.",
    "The connection to the other PC was lost.":
        "다른 PC와의 연결이 끊겼습니다.",
    "The game cannot continue this session. To play on, press Host and Join again.":
        "게임이 이 세션을 이어갈 수 없습니다. 계속하려면 호스트와 참가를 다시 누르세요.",
    "The game did not start.":
        "게임이 시작되지 않았습니다.",
    "The host answered, but its UDP port {port} is not open. The host must open UDP {port} too.":
        "호스트가 응답했지만 UDP 포트 {port}이(가) 열려 있지 않습니다. 호스트가 UDP {port}도 열어야 합니다.",
    "The host could not connect to this PC twice. Wait a minute, then try again.":
        "호스트가 이 PC에 두 번 연결하지 못했습니다. 1분 기다린 뒤 다시 시도하세요.",
    "The host is busy with another player. Try again in a moment.":
        "호스트가 다른 플레이어와 연결 중입니다. 잠시 후 다시 시도하세요.",
    "The match against {name} did not count: the connection between the games failed.":
        "{name}님과의 매치는 무효입니다: 게임 간 연결에 실패했습니다.",
    "The match against {name} did not count: the two games did not agree.":
        "{name}님과의 매치는 무효입니다: 두 게임의 상태가 일치하지 않았습니다.",
    "The other PC answered, but not like a T5DR Online host.":
        "다른 PC가 응답했지만 T5DR Online 호스트의 응답이 아니었습니다.",
    "The other PC sent something this version does not understand. Both players need the same version.":
        "다른 PC가 이 버전이 이해하지 못하는 내용을 보냈습니다. 두 플레이어 모두 같은 버전이어야 합니다.",
    "The other launcher is a different version. Both players need the same version of T5DR Online.":
        "상대 런처의 버전이 다릅니다. 두 플레이어 모두 같은 버전의 T5DR Online이 필요합니다.",
    "The session is over.":
        "세션이 끝났습니다.",
    "The two game builds differ. Both players need the same version of T5DR Online and the same game.":
        "두 게임의 빌드가 다릅니다. 두 플레이어 모두 같은 버전의 T5DR Online과 같은 게임이 필요합니다.",
    "Type the host's address in numbers, like 203.0.113.5 or 203.0.113.5:7810.":
        "호스트 주소를 숫자로 입력하세요. 예: 203.0.113.5 또는 203.0.113.5:7810.",
    "UDP port {port} is in use on this PC. Close the other program and try again.":
        "이 PC에서 UDP 포트 {port}을(를) 이미 사용 중입니다. 다른 프로그램을 닫고 다시 시도하세요.",
    "Waiting for your friend. Tell them your address.":
        "친구를 기다리는 중입니다. 친구에게 주소를 알려 주세요.",
    "Waiting for {name} to play again...":
        "{name}님이 다시 대전하기를 기다리는 중...",
    "Windows Firewall blocks {program}. Your friend cannot connect until you allow it for this network.":
        "Windows 방화벽이 {program}을(를) 차단하고 있습니다. 이 네트워크에서 허용하기 전에는 친구가 연결할 수 없습니다.",
    "Windows Firewall will ask about {program}. Choose Allow, or your friend cannot connect.":
        "Windows 방화벽이 {program}에 대해 물어봅니다. 액세스 허용을 선택하세요. 그렇지 않으면 친구가 연결할 수 없습니다.",
    "You are joining (player 2).":
        "참가하는 쪽입니다 (플레이어 2).",
    "You are the host (player 1).":
        "호스트입니다 (플레이어 1).",
    "You left the match.":
        "매치에서 나갔습니다.",
    "You left. The session is over.":
        "나갔습니다. 세션이 끝났습니다.",
    "You lost against {name}.":
        "{name}님에게 패배했습니다.",
    "You lost {mine}-{theirs} against {name}.":
        "{name}님에게 {mine}-{theirs}로 패배했습니다.",
    "You won against {name}.":
        "{name}님에게 승리했습니다.",
    "You won {mine}-{theirs} against {name}.":
        "{name}님에게 {mine}-{theirs}로 승리했습니다.",
    "Your internet provider gives you no public IPv4 address of your own (DS-Lite or CGNAT). Friends outside your home probably cannot connect to this PC. Let your friend host.":
        "인터넷 회사가 이 집만의 공인 IPv4 주소를 주지 않습니다 (DS-Lite 또는 CGNAT). 집 밖의 친구는 이 PC에 접속하지 못할 가능성이 큽니다. 친구가 호스트하게 하세요.",
    "Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in the router.":
        "공유기가 포트를 열지 않았습니다. 공유기에서 TCP {tcp}와 UDP {udp}를 이 PC({lan})로 포워딩하세요.",
    "Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC in the router.":
        "공유기가 포트를 열지 않았습니다. 공유기에서 TCP {tcp}와 UDP {udp}를 이 PC로 포워딩하세요.",
    "Your router opened the ports. Read your public address from the router's status page.":
        "공유기가 포트를 열었습니다. 공인 주소는 공유기의 상태 페이지에서 확인하세요.",
    "Your router opened the ports. Your friend types: {address}":
        "공유기가 포트를 열었습니다. 친구가 입력할 주소: {address}",
    "{name} closed the game. The session is over.":
        "{name}님이 게임을 닫았습니다. 세션이 끝났습니다.",
    "{name} is connecting...":
        "{name}님이 연결하는 중...",
    "{name} left the match.":
        "{name}님이 매치에서 나갔습니다.",
    "{name} left. The session is over.":
        "{name}님이 나갔습니다. 세션이 끝났습니다.",
    "{name} reached you, but UDP port {port} did not get through. Check that UDP {port} is forwarded to this PC.":
        "{name}님이 연결해 왔지만 UDP 포트 {port}이(가) 통과하지 못했습니다. UDP {port}이(가) 이 PC로 포워딩되어 있는지 확인하세요.",
    "{name} wants to play again.":
        "{name}님이 다시 대전하고 싶어 합니다.",
})

# Local players on one PC.
MESSAGES.update({
    "One player": "1인",
    "Keyboard and controller": "키보드와 컨트롤러",
    "Two on the keyboard": "키보드로 2인",
    "Two controllers": "컨트롤러 2개",
    "Your keyboard layouts share these keys: {keys}. Change them below.": "키보드 설정에서 다음 키가 겹칩니다: {keys}. 아래에서 변경하세요.",
    "Players on this PC": "이 PC의 플레이어",
    "Swap players": "플레이어 교체",
    "Custom": "사용자 지정",
    "Player {keyboard}: keyboard. Player {controller}: controller. Swap players to switch sides.": "플레이어 {keyboard}: 키보드. 플레이어 {controller}: 컨트롤러. 플레이어 교체로 좌우를 바꿀 수 있습니다.",
    "Player 1: first controller or keyboard. Player 2: second controller.": "플레이어 1: 첫 번째 컨트롤러 또는 키보드. 플레이어 2: 두 번째 컨트롤러.",
    "Player 1: keyboard and first controller, as usual.": "플레이어 1: 이전처럼 키보드와 첫 번째 컨트롤러.",
    "Custom player assignments. Choose a setup above or edit each controller below.": "사용자 지정 플레이어 배정입니다. 위에서 구성을 선택하거나 아래에서 각 컨트롤러를 편집하세요.",
    "Player setup changed. Save to keep it.": "플레이어 구성이 변경되었습니다. 유지하려면 저장하세요."
})

MESSAGES.update({"No keys bound": "키 설정 없음"})

# Reviewed local-player controls.
MESSAGES.update({
    "Second keyboard player: choose \"Two on the keyboard\" above.": "두 번째 키보드 플레이어: 위에서 “키보드로 두 명”을 선택하세요.",
    "Keyboard, player {n}": "키보드, 플레이어 {n}",
    "not used in this setup": "이 설정에서 사용하지 않음",
    "Only the controller assigned to player {n}": "플레이어 {n}의 컨트롤러만",
    "arrow keys": "방향키",
    "number pad {keys} (Num Lock on)": "숫자 키패드 {keys} (Num Lock 켜기)",
    "Space": "스페이스",
    "Backspace": "백스페이스",
    "Up arrow": "위쪽 방향키",
    "Left arrow": "왼쪽 방향키",
    "Down arrow": "아래쪽 방향키",
    "Right arrow": "오른쪽 방향키",
    "none": "없음",
    "Player {n}: {directions} and {attacks}. Start: {start}; Select: {select}.": "플레이어 {n}: {directions} 및 {attacks}. Start: {start}; Select: {select}.",
    "Controllers are not used in this setup.": "이 설정에서는 컨트롤러를 사용하지 않습니다.",
    "One player gives you your old keys back.": "“한 명”으로 돌아가면 이전 키가 복원됩니다.",
    "Xbox controllers": "Xbox 컨트롤러",
    "DirectInput controllers": "DirectInput 컨트롤러",
    "PlayStation controllers read directly": "직접 읽는 PlayStation 컨트롤러",
    "Not read: {controllers}. To enable them, set {setting} = 1 in controls.ini.": "읽지 않음: {controllers}. 사용하려면 controls.ini에서 {setting} = 1로 설정하세요.",
    "A controller assigned to player {player} is now assigned automatically so the first two players can use it.": "플레이어 {player}의 컨트롤러를 자동 할당으로 변경하여 처음 두 플레이어가 사용할 수 있게 했습니다.",
    "Left stick, 8-way d-pad: a hitbox or stick in left-stick mode sends the direction as a stick; the game then reads it as d-pad presses. Left+Right (or Up+Down) at once happens on keyboards and hitboxes; the game cannot take both. These settings follow the controller when you swap players.": "왼쪽 스틱, 8방향 십자키: 왼쪽 스틱 모드의 hitbox나 아케이드 스틱은 방향을 스틱으로 보내며 게임은 십자키 입력으로 읽습니다. 키보드와 hitbox에서는 좌+우(또는 상+하)가 동시에 눌릴 수 있지만 게임은 둘 다 받을 수 없습니다. 플레이어를 바꾸면 이 설정도 컨트롤러와 함께 이동합니다.",
})

MESSAGES.update({"number pad {keys}": "숫자 키패드 {keys}"})

# BUILD GAME: package selection, key refresh and decrypt diagnostics.
MESSAGES.update({
    "Choose your game package (.pkg) and its license (.rap) first. Both come from your own PSN purchase; T5DR Online does not contain the game.":
        "먼저 게임 패키지(.pkg)와 라이선스(.rap)를 선택하세요. 둘 다 본인이 PSN에서 구매한 자료여야 합니다. T5DR Online에는 게임이 포함되어 있지 않습니다.",
    'Decrypting the game program failed (see the log above). The package has the right size. Tick "Redo every step" and press BUILD GAME again. If it fails again, the license file (.rap) or the key data does not fit: press "Report a problem".':
        '게임 프로그램 복호화에 실패했습니다(위 로그 참조). 패키지 크기는 맞습니다. "모든 단계 다시 하기"를 체크하고 BUILD GAME을 다시 누르세요. 또 실패하면 라이선스 파일(.rap) 또는 키 데이터가 맞지 않는 것입니다. "문제 신고"를 누르세요.',
    "Could not download the public PS3 key data from raw.githubusercontent.com (needed once, a few KB), even after 3 tries. Some internet providers and security programs block this host. Check your internet connection or firewall and press BUILD GAME again.":
        "raw.githubusercontent.com에서 공개 PS3 키 데이터를 3번 시도해도 받지 못했습니다(처음 한 번만 필요, 몇 KB). 일부 인터넷 제공업체와 보안 프로그램이 이 호스트를 차단합니다. 인터넷 연결이나 방화벽을 확인하고 BUILD GAME을 다시 누르세요.",
    "Windows could not verify the certificate of raw.githubusercontent.com: run Windows Update, check the PC's date and time, or turn off HTTPS scanning in the antivirus program, then press BUILD GAME again.":
        "Windows에서 raw.githubusercontent.com의 인증서를 확인하지 못했습니다. Windows Update를 실행하고 PC의 날짜와 시간을 확인하거나 백신의 HTTPS 검사를 끈 다음 BUILD GAME을 다시 누르세요.",
    "Could not update the public PS3 key data; keeping the existing file for this package.":
        "공개 PS3 키 데이터를 업데이트하지 못했습니다. 이 패키지에는 기존 파일을 사용합니다.",
})

MESSAGES.update({"There is no free group of keyboard keys. Change the existing keys below, then try again.": "사용 가능한 키 묶음이 없습니다. 아래에서 기존 키를 변경한 후 다시 시도하세요."})

# Controller-reader review: player-facing guidance.
MESSAGES.update({
    "Online only one of you can play: the game follows the keys or the controller pressed last. Leave the other one alone during an online match.": "온라인에서는 두 사람 중 한 명만 플레이할 수 있습니다. 게임은 마지막으로 누른 키나 컨트롤러를 따릅니다. 온라인 경기 중에는 다른 쪽을 건드리지 마세요.",
    "Your old keys are back: arrow keys and A S Z X. Start: Enter; Select: Tab.": "기존 키가 복원되었습니다: 방향키와 A S Z X. Start: Enter; Select: Tab.",
    "Controller navigation is disabled by T5_PAD_NAV=0.": "T5_PAD_NAV=0으로 컨트롤러 탐색이 꺼져 있습니다."
})
