#!/bin/bash
# SPDX-License-Identifier: MIT
# Starts this Windows program on Linux and the Steam Deck: finds an installed Proton (or Wine) and uses it.
# Nothing is downloaded or installed. Start it with:  bash play-on-linux.sh        More:  bash play-on-linux.sh --help
# >>> program (these lines are written by linux/play_on_linux.py)
TITLE='Tekken Tag Rollback'
ID='tekken-tag-rollback'
PROGRAM='python/pythonw.exe'
ARGUMENTS=('-I' '-B' '@/launcher/ps2_launcher.pyw')
VARIABLES=('PS2L_GAME=tag1')
RECOVER_IF='.ps2-update/plan.json'
RECOVER_PROGRAM='.ps2-update/python/pythonw.exe'
RECOVER_ARGUMENTS=('-I' '-B' '@/.ps2-update/updater.py' '--recover')
NEEDS='vulkan'
LOGS='logs/launcher'
SETTINGS='launcher'
OPENED='linux-opened'
ICON='launcher/launcher.ico'
# <<< program

# THE ORDER in which an installed tool is taken when the player has not chosen one (--use). Only this line decides.
#   valve: the newest numbered Proton of Steam    experimental, hotfix: Steam's others    cachyos: proton-cachyos
#   ge: GE-Proton    other: any other Proton in compatibilitytools.d    umu: umu-run    wine: Wine 9 or newer
ORDER=(valve experimental cachyos ge umu wine hotfix other)
OLDEST=9                        # Proton and Wine before this number are listed, but never taken by themselves
PROTON_LINK='steam://install/1493710'                                   # Proton Experimental

# ------------------------------------------------------------------ the player's texts
language() {
    case ${LC_ALL:-${LC_MESSAGES:-${LANG:-}}} in
        de*) L=de ;; es*) L=es ;; fr*) L=fr ;; pt*) L=pt ;; ja*) L=ja ;; ko*) L=ko ;; *) L=en ;;
    esac
}

T() {       # T <key> [value] [value]: one text in the player's language
    local a=${2-} b=${3-} s=''
    case $L:$1 in
    en:need) s="$TITLE needs Proton, a free part of Steam. Steam can install it now. When Steam is done, start $TITLE again." ;;
    de:need) s="$TITLE braucht Proton, einen kostenlosen Teil von Steam. Steam kann es jetzt installieren. Starte $TITLE danach noch einmal." ;;
    es:need) s="$TITLE necesita Proton, una parte gratuita de Steam. Steam puede instalarlo ahora. Cuando termine, vuelve a iniciar $TITLE." ;;
    fr:need) s="$TITLE a besoin de Proton, un composant gratuit de Steam. Steam peut l'installer maintenant. Ensuite, relancez $TITLE." ;;
    pt:need) s="$TITLE precisa do Proton, uma parte gratuita do Steam. O Steam pode instalá-lo agora. Quando terminar, abra $TITLE de novo." ;;
    ja:need) s="$TITLE には Steam の無料機能 Proton が必要です。今すぐ Steam でインストールできます。終わったら $TITLE をもう一度起動してください。" ;;
    ko:need) s="$TITLE 실행에는 Steam의 무료 구성 요소인 Proton이 필요합니다. 지금 Steam에서 설치할 수 있습니다. 설치가 끝나면 다시 시작하세요." ;;

    en:needsteam) s="$TITLE needs Steam and its Proton. Steam installs Proton for free. Install Steam with your system's software app and sign in once. Then start $TITLE again." ;;
    de:needsteam) s="$TITLE braucht Steam und dessen Proton. Steam installiert Proton kostenlos. Installiere Steam über die Softwareverwaltung deines Systems und melde dich einmal an. Starte $TITLE danach noch einmal." ;;
    es:needsteam) s="$TITLE necesita Steam y su Proton. Steam instala Proton gratis. Instala Steam con la aplicación de software de tu sistema e inicia sesión una vez. Después vuelve a iniciar $TITLE." ;;
    fr:needsteam) s="$TITLE a besoin de Steam et de son Proton. Steam installe Proton gratuitement. Installez Steam avec la logithèque de votre système et connectez-vous une fois. Ensuite, relancez $TITLE." ;;
    pt:needsteam) s="$TITLE precisa do Steam e do Proton dele. O Steam instala o Proton de graça. Instale o Steam pela loja de programas do seu sistema e entre uma vez. Depois abra $TITLE de novo." ;;
    ja:needsteam) s="$TITLE には Steam とその Proton が必要です。Proton は Steam が無料でインストールします。システムのソフトウェア管理アプリで Steam をインストールし、一度サインインしてから、もう一度起動してください。" ;;
    ko:needsteam) s="$TITLE 실행에는 Steam과 Proton이 필요합니다. Proton은 Steam이 무료로 설치합니다. 시스템의 소프트웨어 앱으로 Steam을 설치하고 한 번 로그인한 다음 다시 시작하세요." ;;

    en:novkd3d) s="Wine is there, but without vkd3d-proton, which $TITLE needs. Proton has it." ;;
    de:novkd3d) s="Wine ist da, aber ohne vkd3d-proton, das $TITLE braucht. Proton bringt es mit." ;;
    es:novkd3d) s="Wine está, pero sin vkd3d-proton, que $TITLE necesita. Proton lo incluye." ;;
    fr:novkd3d) s="Wine est présent, mais sans vkd3d-proton, dont $TITLE a besoin. Proton le contient." ;;
    pt:novkd3d) s="O Wine existe, mas sem o vkd3d-proton, de que $TITLE precisa. O Proton já o inclui." ;;
    ja:novkd3d) s="Wine はありますが、$TITLE に必要な vkd3d-proton がありません。Proton には含まれています。" ;;
    ko:novkd3d) s="Wine은 있지만 $TITLE 에 필요한 vkd3d-proton이 없습니다. Proton에는 들어 있습니다." ;;

    en:install) s="Install with Steam" ;;
    de:install) s="Mit Steam installieren" ;;
    es:install) s="Instalar con Steam" ;;
    fr:install) s="Installer avec Steam" ;;
    pt:install) s="Instalar com o Steam" ;;
    ja:install) s="Steam でインストール" ;;
    ko:install) s="Steam으로 설치" ;;

    en:close) s="Close" ;;
    de:close) s="Schließen" ;;
    es:close) s="Cerrar" ;;
    fr:close) s="Fermer" ;;
    pt:close) s="Fechar" ;;
    ja:close) s="閉じる" ;;
    ko:close) s="닫기" ;;

    en:runtime) s="$TITLE did not start. This Proton needs one more free part of Steam, the Steam Linux Runtime. Steam can install it now. When Steam is done, start $TITLE again." ;;
    de:runtime) s="$TITLE ist nicht gestartet. Dieses Proton braucht noch einen kostenlosen Teil von Steam, die Steam Linux Runtime. Steam kann sie jetzt installieren. Starte $TITLE danach noch einmal." ;;
    es:runtime) s="$TITLE no se inició. Este Proton necesita otra parte gratuita de Steam, Steam Linux Runtime. Steam puede instalarla ahora. Cuando termine, vuelve a iniciar $TITLE." ;;
    fr:runtime) s="$TITLE n'a pas démarré. Ce Proton a besoin d'un autre composant gratuit de Steam, Steam Linux Runtime. Steam peut l'installer maintenant. Ensuite, relancez $TITLE." ;;
    pt:runtime) s="$TITLE não abriu. Este Proton precisa de mais uma parte gratuita do Steam, o Steam Linux Runtime. O Steam pode instalá-lo agora. Quando terminar, abra $TITLE de novo." ;;
    ja:runtime) s="$TITLE は起動しませんでした。この Proton には Steam の無料機能 Steam Linux Runtime も必要です。今すぐ Steam でインストールできます。終わったら、もう一度起動してください。" ;;
    ko:runtime) s="$TITLE 이(가) 시작되지 않았습니다. 이 Proton에는 Steam의 무료 구성 요소인 Steam Linux Runtime도 필요합니다. 지금 Steam에서 설치할 수 있습니다. 설치가 끝나면 다시 시작하세요." ;;

    en:failed) s="$TITLE ended with an error (code $a). Start it again. If that does not help, try another Proton: --list shows what is there, --use NAME takes it. The log for a report is here: $b" ;;
    de:failed) s="$TITLE wurde mit einem Fehler beendet (Code $a). Starte es noch einmal. Wenn das nicht hilft, nimm ein anderes Proton: --list zeigt, was da ist, --use NAME wählt es. Das Protokoll für einen Bericht liegt hier: $b" ;;
    es:failed) s="$TITLE terminó con un error (código $a). Inícialo de nuevo. Si no ayuda, prueba otro Proton: --list muestra los que hay, --use NOMBRE elige uno. El registro para un informe está aquí: $b" ;;
    fr:failed) s="$TITLE s'est arrêté avec une erreur (code $a). Relancez-le. Si cela n'aide pas, essayez un autre Proton : --list montre ceux présents, --use NOM en choisit un. Le journal pour un rapport est ici : $b" ;;
    pt:failed) s="$TITLE terminou com um erro (código $a). Abra de novo. Se não ajudar, tente outro Proton: --list mostra os que existem, --use NOME escolhe um. O registro para um relatório está aqui: $b" ;;
    ja:failed) s="$TITLE はエラーで終了しました（コード $a）。もう一度起動してください。直らない場合は別の Proton を試してください。--list で一覧、--use 名前 で選択できます。報告用のログ: $b" ;;
    ko:failed) s="$TITLE 이(가) 오류로 끝났습니다(코드 $a). 다시 시작하세요. 해결되지 않으면 다른 Proton을 써 보세요. --list 로 목록을 보고 --use 이름 으로 고릅니다. 보고용 로그: $b" ;;

    en:missing) s="This folder is incomplete. Extract the whole zip again to a new folder. Missing: $a" ;;
    de:missing) s="Dieser Ordner ist unvollständig. Entpacke die ganze Zip noch einmal in einen neuen Ordner. Es fehlt: $a" ;;
    es:missing) s="Esta carpeta está incompleta. Extrae otra vez todo el zip en una carpeta nueva. Falta: $a" ;;
    fr:missing) s="Ce dossier est incomplet. Extrayez à nouveau tout le zip dans un nouveau dossier. Il manque : $a" ;;
    pt:missing) s="Esta pasta está incompleta. Extraia o zip inteiro de novo em uma pasta nova. Falta: $a" ;;
    ja:missing) s="このフォルダーは不完全です。zip 全体を新しいフォルダーにもう一度展開してください。ないファイル: $a" ;;
    ko:missing) s="이 폴더는 완전하지 않습니다. zip 전체를 새 폴더에 다시 푸세요. 없는 파일: $a" ;;

    en:badname) s="Windows programs cannot use a folder with $a in its name. Rename this folder, then start again: $b" ;;
    de:badname) s="Windows-Programme können keinen Ordner mit $a im Namen benutzen. Benenne diesen Ordner um und starte noch einmal: $b" ;;
    es:badname) s="Los programas de Windows no pueden usar una carpeta con $a en el nombre. Cambia el nombre de esta carpeta e inicia de nuevo: $b" ;;
    fr:badname) s="Les programmes Windows ne peuvent pas utiliser un dossier dont le nom contient $a. Renommez ce dossier, puis relancez : $b" ;;
    pt:badname) s="Programas do Windows não conseguem usar uma pasta com $a no nome. Mude o nome desta pasta e abra de novo: $b" ;;
    ja:badname) s="Windows のプログラムは、名前に $a を含むフォルダーを使えません。このフォルダーの名前を変えて、もう一度起動してください: $b" ;;
    ko:badname) s="Windows 프로그램은 이름에 $a 이(가) 있는 폴더를 쓸 수 없습니다. 이 폴더의 이름을 바꾼 뒤 다시 시작하세요: $b" ;;

    en:running) s="$TITLE is running. Close it first. If it hangs: bash play-on-linux.sh --stop" ;;
    de:running) s="$TITLE läuft noch. Beende es zuerst. Wenn es hängt: bash play-on-linux.sh --stop" ;;
    es:running) s="$TITLE está abierto. Ciérralo primero. Si no responde: bash play-on-linux.sh --stop" ;;
    fr:running) s="$TITLE est en cours d'exécution. Fermez-le d'abord. S'il est bloqué : bash play-on-linux.sh --stop" ;;
    pt:running) s="$TITLE está aberto. Feche-o primeiro. Se travar: bash play-on-linux.sh --stop" ;;
    ja:running) s="$TITLE は起動中です。先に終了してください。応答しない場合: bash play-on-linux.sh --stop" ;;
    ko:running) s="$TITLE 이(가) 실행 중입니다. 먼저 닫으세요. 응답이 없으면: bash play-on-linux.sh --stop" ;;

    en:stopped) s="$TITLE is closed now." ;;
    de:stopped) s="$TITLE ist jetzt beendet." ;;
    es:stopped) s="$TITLE se ha cerrado." ;;
    fr:stopped) s="$TITLE est maintenant fermé." ;;
    pt:stopped) s="$TITLE foi fechado." ;;
    ja:stopped) s="$TITLE を終了しました。" ;;
    ko:stopped) s="$TITLE 을(를) 종료했습니다." ;;

    en:notrunning) s="$TITLE is not running." ;;
    de:notrunning) s="$TITLE läuft nicht." ;;
    es:notrunning) s="$TITLE no está abierto." ;;
    fr:notrunning) s="$TITLE n'est pas ouvert." ;;
    pt:notrunning) s="$TITLE não está aberto." ;;
    ja:notrunning) s="$TITLE は起動していません。" ;;
    ko:notrunning) s="$TITLE 은(는) 실행 중이 아닙니다." ;;

    en:unknown) s="Not found: $a. --list shows what is there." ;;
    de:unknown) s="Nicht gefunden: $a. --list zeigt, was da ist." ;;
    es:unknown) s="No encontrado: $a. --list muestra lo que hay." ;;
    fr:unknown) s="Introuvable : $a. --list montre ce qui est présent." ;;
    pt:unknown) s="Não encontrado: $a. --list mostra o que existe." ;;
    ja:unknown) s="見つかりません: $a。--list で一覧を表示します。" ;;
    ko:unknown) s="찾을 수 없음: $a. --list 로 목록을 볼 수 있습니다." ;;

    en:chosen) s="$TITLE uses this from now on: $a" ;;
    de:chosen) s="$TITLE benutzt ab jetzt: $a" ;;
    es:chosen) s="A partir de ahora $TITLE usa: $a" ;;
    fr:chosen) s="$TITLE utilise désormais : $a" ;;
    pt:chosen) s="A partir de agora $TITLE usa: $a" ;;
    ja:chosen) s="$TITLE は今後これを使います: $a" ;;
    ko:chosen) s="이제부터 $TITLE 이(가) 사용할 것: $a" ;;

    en:auto) s="$TITLE chooses by itself again." ;;
    de:auto) s="$TITLE wählt wieder selbst." ;;
    es:auto) s="$TITLE vuelve a elegir por sí mismo." ;;
    fr:auto) s="$TITLE choisit de nouveau lui-même." ;;
    pt:auto) s="$TITLE volta a escolher sozinho." ;;
    ja:auto) s="$TITLE は再び自動で選びます。" ;;
    ko:auto) s="$TITLE 이(가) 다시 자동으로 고릅니다." ;;

    en:gone) s="Your choice is not there any more: $a" ;;
    de:gone) s="Deine Wahl ist nicht mehr da: $a" ;;
    es:gone) s="Tu elección ya no está: $a" ;;
    fr:gone) s="Votre choix n'existe plus : $a" ;;
    pt:gone) s="A sua escolha não existe mais: $a" ;;
    ja:gone) s="選んだものはもうありません: $a" ;;
    ko:gone) s="선택한 항목이 더 이상 없습니다: $a" ;;

    en:list) s="Found. The arrow marks what $TITLE uses:" ;;
    de:list) s="Gefunden. Der Pfeil zeigt, was $TITLE benutzt:" ;;
    es:list) s="Encontrado. La flecha marca lo que usa $TITLE:" ;;
    fr:list) s="Trouvé. La flèche indique ce que $TITLE utilise :" ;;
    pt:list) s="Encontrado. A seta marca o que $TITLE usa:" ;;
    ja:list) s="見つかったもの（矢印は $TITLE が使うもの）:" ;;
    ko:list) s="찾은 항목(화살표는 $TITLE 이(가) 사용하는 것):" ;;

    en:none) s="No Proton and no Wine found." ;;
    de:none) s="Weder Proton noch Wine gefunden." ;;
    es:none) s="No se encontró ni Proton ni Wine." ;;
    fr:none) s="Ni Proton ni Wine trouvé." ;;
    pt:none) s="Nem Proton nem Wine encontrado." ;;
    ja:none) s="Proton も Wine も見つかりません。" ;;
    ko:none) s="Proton도 Wine도 찾지 못했습니다." ;;

    en:old) s="too old" ;;
    de:old) s="zu alt" ;;
    es:old) s="demasiado antiguo" ;;
    fr:old) s="trop ancien" ;;
    pt:old) s="antigo demais" ;;
    ja:old) s="古すぎます" ;;
    ko:old) s="너무 오래됨" ;;

    en:shortcut) s="$TITLE is in your menu now." ;;
    de:shortcut) s="$TITLE steht jetzt in deinem Menü." ;;
    es:shortcut) s="$TITLE ya está en tu menú." ;;
    fr:shortcut) s="$TITLE est maintenant dans votre menu." ;;
    pt:shortcut) s="$TITLE agora está no seu menu." ;;
    ja:shortcut) s="$TITLE をメニューに追加しました。" ;;
    ko:shortcut) s="$TITLE 을(를) 메뉴에 추가했습니다." ;;

    en:unshortcut) s="The menu entry is gone." ;;
    de:unshortcut) s="Der Menüeintrag ist weg." ;;
    es:unshortcut) s="La entrada del menú se ha quitado." ;;
    fr:unshortcut) s="L'entrée du menu est supprimée." ;;
    pt:unshortcut) s="O item do menu foi removido." ;;
    ja:unshortcut) s="メニューの項目を削除しました。" ;;
    ko:unshortcut) s="메뉴 항목을 없앴습니다." ;;

    en:cannot) s="Could not write: $a" ;;
    de:cannot) s="Konnte nicht geschrieben werden: $a" ;;
    es:cannot) s="No se pudo escribir: $a" ;;
    fr:cannot) s="Écriture impossible : $a" ;;
    pt:cannot) s="Não foi possível gravar: $a" ;;
    ja:cannot) s="書き込めませんでした: $a" ;;
    ko:cannot) s="쓸 수 없음: $a" ;;

    en:reset) s="Done. The next start sets up Proton's folder again. Nothing was deleted, the old one is here: $a" ;;
    de:reset) s="Fertig. Der nächste Start richtet den Proton-Ordner neu ein. Nichts wurde gelöscht, der alte liegt hier: $a" ;;
    es:reset) s="Listo. El próximo inicio prepara de nuevo la carpeta de Proton. No se borró nada, la anterior está aquí: $a" ;;
    fr:reset) s="Terminé. Le prochain démarrage recrée le dossier de Proton. Rien n'a été supprimé, l'ancien est ici : $a" ;;
    pt:reset) s="Pronto. Na próxima vez a pasta do Proton será refeita. Nada foi apagado, a antiga está aqui: $a" ;;
    ja:reset) s="完了しました。次の起動時に Proton のフォルダーを作り直します。何も削除していません。古いフォルダー: $a" ;;
    ko:reset) s="완료되었습니다. 다음에 시작할 때 Proton 폴더를 다시 만듭니다. 삭제한 것은 없으며 이전 폴더 위치: $a" ;;

    en:noreset) s="There is nothing to set up again." ;;
    de:noreset) s="Es gibt nichts neu einzurichten." ;;
    es:noreset) s="No hay nada que preparar de nuevo." ;;
    fr:noreset) s="Il n'y a rien à recréer." ;;
    pt:noreset) s="Não há nada para refazer." ;;
    ja:noreset) s="作り直すものはありません。" ;;
    ko:noreset) s="다시 만들 것이 없습니다." ;;

    en:help) s="bash play-on-linux.sh             starts $TITLE
  --list                          shows the Proton and Wine versions on this PC and which one is used
  --use NAME or FOLDER            takes this one from now on (--use auto: choose by itself again)
  --shortcut, --remove-shortcut   adds $TITLE to the menu, takes it out again
  --stop                          ends $TITLE if it hangs
  --reset                         sets up Proton's folder again; the old one is kept" ;;
    de:help) s="bash play-on-linux.sh             startet $TITLE
  --list                          zeigt die Proton- und Wine-Versionen auf diesem PC und welche benutzt wird
  --use NAME oder ORDNER          nimmt ab jetzt diese (--use auto: wieder selbst wählen)
  --shortcut, --remove-shortcut   fügt $TITLE zum Menü hinzu, nimmt es wieder heraus
  --stop                          beendet $TITLE, wenn es hängt
  --reset                         richtet den Proton-Ordner neu ein; der alte bleibt erhalten" ;;
    es:help) s="bash play-on-linux.sh             inicia $TITLE
  --list                          muestra las versiones de Proton y Wine de este PC y cuál se usa
  --use NOMBRE o CARPETA          usa esa a partir de ahora (--use auto: volver a elegir solo)
  --shortcut, --remove-shortcut   añade $TITLE al menú, lo quita
  --stop                          cierra $TITLE si no responde
  --reset                         prepara de nuevo la carpeta de Proton; la anterior se conserva" ;;
    fr:help) s="bash play-on-linux.sh             démarre $TITLE
  --list                          montre les versions de Proton et Wine de ce PC et celle utilisée
  --use NOM ou DOSSIER            utilise celle-ci désormais (--use auto : choix automatique)
  --shortcut, --remove-shortcut   ajoute $TITLE au menu, l'en retire
  --stop                          arrête $TITLE s'il est bloqué
  --reset                         recrée le dossier de Proton ; l'ancien est conservé" ;;
    pt:help) s="bash play-on-linux.sh             abre $TITLE
  --list                          mostra as versões do Proton e do Wine neste PC e qual é usada
  --use NOME ou PASTA             usa esta a partir de agora (--use auto: escolher sozinho de novo)
  --shortcut, --remove-shortcut   põe $TITLE no menu, tira do menu
  --stop                          encerra $TITLE se travar
  --reset                         refaz a pasta do Proton; a antiga é mantida" ;;
    ja:help) s="bash play-on-linux.sh             $TITLE を起動
  --list                          この PC の Proton と Wine の一覧と、使うものを表示
  --use 名前 または フォルダー    今後これを使う（--use auto で自動に戻す）
  --shortcut, --remove-shortcut   $TITLE をメニューに追加、メニューから削除
  --stop                          $TITLE が応答しないときに終了する
  --reset                         Proton のフォルダーを作り直す（古いものは残ります）" ;;
    ko:help) s="bash play-on-linux.sh             $TITLE 시작
  --list                          이 PC의 Proton과 Wine 버전과 사용할 항목을 표시
  --use 이름 또는 폴더            앞으로 이것을 사용(--use auto: 다시 자동 선택)
  --shortcut, --remove-shortcut   $TITLE 을(를) 메뉴에 추가, 메뉴에서 제거
  --stop                          $TITLE 이(가) 응답하지 않을 때 종료
  --reset                         Proton 폴더를 다시 만듦(이전 폴더는 보관)" ;;
    esac
    printf '%s\n' "$s"
}

# ------------------------------------------------------------------ small helpers
clean() {       # the text without the home folder and the user's name
    local text=$1 tilde='~' none=/user name=${USER:-${LOGNAME:-}}
    [ -n "$HOME_REAL" ] && [ "$HOME_REAL" != / ] && text=${text//"$HOME_REAL"/$tilde}
    [ "$HOME" != / ] && text=${text//"$HOME"/$tilde}
    if [ -n "$name" ]; then
        text=${text//"/$name/"/$none/}
        [[ $text == *"/$name" ]] && text=${text%"/$name"}$none
    fi
    printf '%s' "$text"
}

log() { [ -z "$LOG" ] || printf '%(%F %T)T %s\n' -1 "$(clean "$*")" >>"$LOG"; }

have() { command -v "$1" >/dev/null 2>&1; }

# Programs of the system (windows, Steam) without what Steam put in front of the system's libraries.
host() { env -u LD_LIBRARY_PATH -u LD_PRELOAD "$@"; }

without_steam_runtime() {       # a list a:b:c without the folders of Steam's own old libraries and tools
    local out='' part rest=$1:
    while [ -n "$rest" ]; do
        part=${rest%%:*} rest=${rest#*:}
        case $part in ''|*/ubuntu12_32*|*/ubuntu12_64*|*/steam-runtime*) ;; *) out=$out:$part ;; esac
    done
    printf '%s' "${out#:}"
}

screen() { [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; }

tell() {        # one window with one text
    log "message: $1"
    printf '%s\n' "$1" >&2
    screen || return 0
    if have zenity; then host zenity --info --no-markup --width=460 --title="$TITLE" --text="$1" >/dev/null 2>&1
    elif have kdialog; then host kdialog --title "$TITLE" --msgbox "$1" >/dev/null 2>&1
    elif have xmessage; then host xmessage -center "$(printf '%s' "$1" | fold -s -w 70)" >/dev/null 2>&1
    fi
    return 0
}

offer() {       # offer <text> <steam link>: a window with a button that lets Steam install something
    log "message: $1"
    printf '%s\n%s: %s\n' "$1" "$(T install)" "$2" >&2
    screen || return 0
    local yes no
    yes=$(T install) no=$(T close)
    if have zenity; then
        host zenity --question --no-markup --width=460 --title="$TITLE" --text="$1" --ok-label="$yes" \
            --cancel-label="$no" >/dev/null 2>&1 || return 0
    elif have kdialog; then
        host kdialog --title "$TITLE" --yes-label "$yes" --no-label "$no" --yesno "$1" >/dev/null 2>&1 || return 0
    elif have xmessage; then
        host xmessage -center -buttons "$yes:10,$no:0" "$(printf '%s' "$1" | fold -s -w 70)" >/dev/null 2>&1
        [ $? = 10 ] || return 0
    else
        return 0
    fi
    log "opening $2"
    if have steam; then (host steam "$2" >/dev/null 2>&1 &)
    elif [[ ${ROOTS[*]} == */.var/app/com.valvesoftware.Steam/* ]] && have flatpak; then
        (host flatpak run com.valvesoftware.Steam "$2" >/dev/null 2>&1 &)
    elif have xdg-open; then (host xdg-open "$2" >/dev/null 2>&1 &)
    fi
    return 0
}

vdf() {         # vdf <file> <key>: every value of this key, one per line; a damaged file gives what is readable
    local line key value pair='^[[:space:]]*"([^"]*)"[[:space:]]+"(([^"\\]|\\.)*)"'
    [ -r "$1" ] || return 0
    while IFS= read -r line || [ -n "$line" ]; do
        [[ $line =~ $pair ]] || continue
        key=${BASH_REMATCH[1]} value=${BASH_REMATCH[2]}
        # before 2021 the libraries were numbered: "1" "/mnt/games"
        [ "${key,,}" = "$2" ] || { [ "$2" = path ] && [[ $key =~ ^[0-9]+$ && $value == /* ]]; } || continue
        value=${value//\\\"/\"} value=${value//\\\\/\\}
        printf '%s\n' "$value"
    done 2>/dev/null <"$1"
}

number() {      # the numbers of a version in a form that sorts as text
    local text=$1 out='' part
    while [[ $text =~ [0-9]+ ]]; do
        part=${BASH_REMATCH[0]}
        printf -v out '%s%012d.' "$out" "$((10#${part:0:12}))"
        text=${text#*"$part"}
    done
    printf '%s' "$out"
}

# ------------------------------------------------------------------ what is installed
ROOTS=() LIBRARIES=() KINDS=() NAMES=() VERSIONS=() PLACES=() CLIENTS=()

real() { (cd -P -- "$1" 2>/dev/null && pwd -P); }

add_once() {    # add_once <ROOTS|LIBRARIES> <folder>: each real folder once
    local -n list=$1
    local known this
    this=$(real "$2")
    [ -n "$this" ] || return 0
    for known in "${list[@]}"; do [ "$known" -ef "$2" ] && return 0; done
    list+=("$2")
}

add_tool() {    # add_tool <kind> <name> <version> <folder or program> <Steam folder>
    local known
    for known in "${PLACES[@]}"; do [ "$known" -ef "$4" ] && return 0; done
    KINDS+=("$1") NAMES+=("$2") VERSIONS+=("$3") PLACES+=("$4") CLIENTS+=("$5")
}

add_proton() {  # add_proton <folder> <Steam folder> <of Valve: yes or no>
    local dir=${1%/} name version='' kind major=''
    [ -f "$dir/proton" ] || return 1
    # A Proton that Steam is still downloading has the script, but not the programs.
    [ -d "$dir/files" ] || [ -d "$dir/dist" ] || [ -f "$dir/proton_dist.tar" ] || return 1
    name=${dir##*/}
    [ -f "$dir/version" ] && read -r _ version <"$dir/version"
    version=${version%$'\r'}
    [ -n "$version" ] || version=$name
    [[ $name =~ [0-9]+ ]] && major=${BASH_REMATCH[0]}
    case $3:${name,,} in
        yes:*experimental*) kind=experimental ;;
        yes:*hotfix*) kind=hotfix ;;
        yes:proton\ [0-9]*) kind=valve ;;       # "(Beta)" stays in the folder's name when a version is stable
        *:*cachyos*) kind=cachyos ;;
        *:ge-proton*|*:proton-ge*) kind=ge ;;
        *) kind=other ;;
    esac
    case $kind in valve|ge) [ -n "$major" ] && [ "$((10#${major:0:6}))" -lt "$OLDEST" ] && kind=old ;; esac
    add_tool "$kind" "$name" "$version" "$dir" "$2"
}

add_wine() {    # add_wine <program>
    local version major kind=wine
    version=$(host "$1" --version 2>/dev/null)
    version=${version%%$'\n'*}
    [[ $version =~ ^wine-([0-9]+) ]] || return 1
    major=${BASH_REMATCH[1]}
    [ "$((10#${major:0:6}))" -lt "$OLDEST" ] && kind=old
    add_tool "$kind" "${1##*/}" "$version" "$1" ''
}

find_all() {
    local root lib dir path first i data=${XDG_DATA_HOME:-$HOME/.local/share}
    local flat=$HOME/.var/app/com.valvesoftware.Steam snap=$HOME/snap/steam/common
    # The system's own folders; the tests name others.
    local extra=${PLAY_ON_LINUX_SYSTEM-/usr/share/steam/compatibilitytools.d:/usr/local/share/steam/compatibilitytools.d}
    local wines=(/opt/wine-stable/bin/wine /opt/wine-staging/bin/wine /opt/wine-devel/bin/wine)
    for root in "$HOME/.steam/steam" "$HOME/.steam/root" "$HOME/.steam/debian-installation" "$data/Steam" \
            "$HOME/.local/share/Steam" "$flat/.local/share/Steam" "$flat/data/Steam" "$flat/.steam/steam" \
            "$snap/.local/share/Steam" "$snap/.steam/steam"; do
        [ -d "$root/steamapps" ] || [ -d "$root/compatibilitytools.d" ] || [ -f "$root/steam.sh" ] || continue
        add_once ROOTS "$root"
    done
    for root in "${ROOTS[@]}"; do
        first=${#LIBRARIES[@]}
        add_once LIBRARIES "$root"
        for path in "$root/steamapps/libraryfolders.vdf" "$root/config/libraryfolders.vdf"; do
            while IFS= read -r lib; do
                [[ $lib == /* ]] && [ -d "$lib/steamapps" ] && add_once LIBRARIES "$lib"
            done < <(vdf "$path" path)
        done
        for ((i = first; i < ${#LIBRARIES[@]}; i++)); do
            for dir in "${LIBRARIES[i]}"/steamapps/common/*/; do add_proton "$dir" "$root" yes; done
        done
        for dir in "$root"/compatibilitytools.d/*/; do add_proton "$dir" "$root" no; done
    done
    extra=${STEAM_EXTRA_COMPAT_TOOLS_PATHS:-}:$extra:
    while [ -n "$extra" ]; do
        path=${extra%%:*} extra=${extra#*:}
        [ -n "$path" ] || continue
        for dir in "$path"/*/; do add_proton "$dir" "${ROOTS[0]:-$HOME/.steam/steam}" no; done
    done
    for path in "$(command -v umu-run 2>/dev/null)" "$HOME/.local/bin/umu-run"; do
        [ -f "$path" ] && [ -x "$path" ] && add_tool umu umu-run umu-run "$path" ''
    done
    for path in wine wine-stable wine-staging wine-devel; do
        path=$(command -v "$path" 2>/dev/null) && add_wine "$path"
    done
    for path in "${wines[@]}"; do [ -x "$path" ] && add_wine "$path"; done
    return 0
}

# ------------------------------------------------------------------ which one
vkd3d_there() {     # Direct3D 12 in the prefix for plain Wine that is not Wine's own (its files carry a mark)
    local file=$DATA/wine/drive_c/windows/system32/d3d12.dll
    [ -f "$file" ] && ! head -c 256 "$file" | grep -qaE 'Wine (builtin|placeholder) DLL'
}

allowed() { [ "${KINDS[$1]}" != wine ] || [ "$NEEDS" != d3d12 ] || vkd3d_there; }

newest() {      # newest <kind>: sets PICK
    local i key best=''
    PICK=-1
    for i in "${!KINDS[@]}"; do
        if [ "${KINDS[i]}" != "$1" ] || ! allowed "$i"; then continue; fi
        key=x$(number "${VERSIONS[i]}")
        if [ "$PICK" -lt 0 ] || [[ $key > $best ]]; then PICK=$i best=$key; fi
    done
    [ "$PICK" -ge 0 ]
}

by_place() {    # by_place <folder or program>: sets PICK; a folder nobody found is added
    local i path=${1%/}
    PICK=-1
    [ -e "$path" ] || return 1
    [[ $path == /* ]] || path=$PWD/$path
    [ -f "$path" ] && [ "${path##*/}" = proton ] && path=${path%/*}
    if [ -d "$path" ]; then
        if [ -f "$path/proton" ]; then add_proton "$path" "${ROOTS[0]:-$HOME/.steam/steam}" no
        elif [ -x "$path/bin/wine" ]; then path=$path/bin/wine; add_wine "$path"
        fi
    elif [ "${path##*/}" = umu-run ]; then add_tool umu umu-run umu-run "$path" ''
    elif [ -x "$path" ]; then add_wine "$path"
    fi
    for i in "${!PLACES[@]}"; do [ "${PLACES[i]}" -ef "$path" ] && PICK=$i && return 0; done
    return 1
}

by_name() {     # by_name <name>: the whole name, else a part of it (the newest of these)
    local i best='' key want=${1,,}
    PICK=-1
    [ -n "$want" ] || return 1
    for i in "${!NAMES[@]}"; do [ "${NAMES[i],,}" = "$want" ] && PICK=$i && return 0; done
    for i in "${!NAMES[@]}"; do
        [[ ${NAMES[i],,} == *"$want"* ]] || continue
        key=x$(number "${VERSIONS[i]}")
        if [ "$PICK" -lt 0 ] || [[ $key > $best ]]; then PICK=$i best=$key; fi
    done
    [ "$PICK" -ge 0 ]
}

read_choice() {
    local file tilde='~/'
    CHOICE=''
    for file in ${SETTINGS:+"$HERE/$SETTINGS/linux-tool.txt"} "$DATA/linux-tool.txt"; do
        [ -f "$file" ] || continue
        IFS= read -r CHOICE <"$file"
        CHOICE=${CHOICE%$'\r'}
        [[ $CHOICE == "$tilde"* ]] && CHOICE=$HOME/${CHOICE:2}
        [ -n "$CHOICE" ] && return 0
    done
    return 1
}

write_choice() {        # write_choice <place, or nothing for "choose by itself">
    local file text=$1 tilde='~/' written=no
    [ "${text#"$HOME"/}" != "$text" ] && text=$tilde${text#"$HOME"/}
    for file in ${SETTINGS:+"$HERE/$SETTINGS/linux-tool.txt"} "$DATA/linux-tool.txt"; do
        if [ -n "$text" ] && [ "$written" = no ]; then
            { printf '%s\n' "$text" >"$file"; } 2>/dev/null && written=yes
        else
            rm -f "$file" 2>/dev/null
            [ -z "$text" ] && [ -e "$file" ] && return 1
        fi
    done
    [ -z "$text" ] || [ "$written" = yes ]
}

choose() {      # sets PICK: the player's choice, else the first of ORDER; GONE when the choice is not there
    local kind name i
    GONE=''
    if read_choice; then
        by_place "$CHOICE" && return 0
        name=${CHOICE##*/}                      # the same version on another disk or in another Steam
        for i in "${!NAMES[@]}"; do [ "${NAMES[i]}" = "$name" ] && PICK=$i && return 0; done
        GONE=$CHOICE CHOICE=''
    fi
    for kind in "${ORDER[@]}"; do newest "$kind" && return 0; done
    PICK=-1
    return 1
}

show_list() {
    local i mark note
    choose
    [ -n "$GONE" ] && T gone "$GONE"
    [ "${#NAMES[@]}" = 0 ] && { T none; return 0; }
    T list
    for i in "${!NAMES[@]}"; do
        mark='  ' note=''
        [ "$i" = "$PICK" ] && mark='->'
        [ "${KINDS[i]}" = old ] && note="  [$(T old)]"
        allowed "$i" || note="  [$(T novkd3d)]"
        printf '%s %s  (%s)%s\n     %s\n' "$mark" "${NAMES[i]}" "${VERSIONS[i]}" "$note" "${PLACES[i]}"
    done
}

# ------------------------------------------------------------------ the menu entry, the reset
quoted() {      # for Exec= in a .desktop file: quoted for the command, then once more for the file
    local s=$1 b='\' out='' c i
    for ((i = 0; i < ${#s}; i++)); do
        c=${s:i:1}
        case $c in
            "$b") out+=$b$b$b$b ;;
            '"'|'`'|'$') out+=$b$b$c ;;
            %) out+=%% ;;
            *) out+=$c ;;
        esac
    done
    printf '"%s"' "$out"
}

menu_file() { printf '%s' "${XDG_DATA_HOME:-$HOME/.local/share}/applications/$ID.desktop"; }

shortcut() {
    local file
    file=$(menu_file)
    mkdir -p "${file%/*}" 2>/dev/null
    { printf '%s\n' '[Desktop Entry]' 'Type=Application' "Name=$TITLE" "Exec=bash $(quoted "$SELF")" \
        "Path=$HERE" "Icon=$HERE/$ICON" 'Terminal=false' 'Categories=Game;' >"$file"
    } 2>/dev/null || { tell "$(T cannot "$file")"; return 1; }
    T shortcut
}

remove_shortcut() {
    local file
    file=$(menu_file)
    rm -f "$file" 2>/dev/null
    [ -e "$file" ] && { tell "$(T cannot "$file")"; return 1; }
    T unshortcut
}

in_use() {      # the numbers of the processes in this program's Windows folder; in_use NAME: only those of that program
    local file pid
    for file in $(grep -lasF -- "WINEPREFIX=$DATA/" /proc/[0-9]*/environ); do
        pid=${file//[!0-9]/}
        [ $# = 0 ] || grep -qasF -- "$1" "/proc/$pid/cmdline" || continue
        printf '%s\n' "$pid"
    done
}

waiting() {     # the number of another start of this script that is alive and waits for the program
    local pid='' name=''
    [ -f "$DATA/running" ] || return 1
    read -r pid name <"$DATA/running"
    [[ $pid =~ ^[0-9]+$ && $pid != "$$" ]] || return 1
    kill -0 "$pid" 2>/dev/null || return 1
    [ ! -r "/proc/$pid/cmdline" ] || grep -qaF -- "$name" "/proc/$pid/cmdline" || return 1      # a stranger with that number
    printf '%s' "$pid"
}

running() {     # a start waits for it, or it is still open from one that is gone (its terminal was closed)
    waiting >/dev/null || [ -n "$(in_use "${PROGRAM//\//\\}")" ]
}

stop() {        # the way out when the program hangs: this one's processes only
    local pid list i
    pid=$(waiting) || pid=''
    list=$(in_use)
    [ -n "$pid$list" ] || { T notrunning; return 0; }
    # shellcheck disable=SC2086
    kill -TERM $pid $list 2>/dev/null
    for ((i = 0; i < 10; i++)); do
        list=$(in_use)
        [ -n "$list" ] || break
        sleep 0.5
    done
    # shellcheck disable=SC2086
    [ -z "$list" ] || kill -KILL $list 2>/dev/null
    T stopped
}

reset() {
    local old name moved=no
    running && { tell "$(T running)"; return 1; }
    printf -v old '%s/old-%(%Y%m%d-%H%M%S)T' "$DATA" -1
    for name in proton wine umu; do
        [ -d "$DATA/$name" ] || continue
        if ! mkdir -p "$old" || ! mv -- "$DATA/$name" "$old/$name"; then tell "$(T cannot "$old")"; return 1; fi
        moved=yes
    done
    if [ "$moved" = yes ]; then T reset "$old"; else T noreset; fi
}

# ------------------------------------------------------------------ the start
open_log() {
    local dir
    LOG='' WRITABLE=no
    for dir in "$HERE/$LOGS" "$DATA"; do
        mkdir -p "$dir" 2>/dev/null
        if { : >>"$dir/linux-start.log"; } 2>/dev/null; then
            LOG=$dir/linux-start.log
            [ "$dir" = "$DATA" ] || WRITABLE=yes
            break
        fi
    done
    [ -n "$LOG" ] || return 0
    if [ "$(wc -c <"$LOG")" -gt 200000 ]; then
        tail -n 500 "$LOG" >"$LOG.new" 2>/dev/null && mv -f "$LOG.new" "$LOG"
    fi
}

release_version() {
    local line pair='"version"[[:space:]]*:[[:space:]]*"([^"]+)"'
    [ -f "$HERE/release.json" ] || return 0
    while IFS= read -r line || [ -n "$line" ]; do
        [[ $line =~ $pair ]] && printf '%s' "${BASH_REMATCH[1]}" && return
    done <"$HERE/release.json"
}

log_system() {
    local name='' line file drivers=''
    [ -r /etc/os-release ] &&
        while IFS= read -r line; do [[ $line == PRETTY_NAME=* ]] && name=${line#*=}; done </etc/os-release
    log "---- $TITLE $(release_version) ----"
    log "system: ${name//\"/}, $(uname -srm), desktop ${XDG_CURRENT_DESKTOP:-unknown}, screen ${XDG_SESSION_TYPE:-unknown}"
    for file in /usr/share/vulkan/icd.d/*.json /etc/vulkan/icd.d/*.json; do
        [ -f "$file" ] && file=${file##*/} && drivers="$drivers ${file%.json}"
    done
    log "vulkan drivers:${drivers:- none seen}"
    [ -n "${SteamGameId:-}${SteamClientLaunch:-}" ] && log "started from Steam"
    [ -d /run/pressure-vessel ] && log "started inside a container of Steam"
    for file in "${ROOTS[@]}"; do log "steam folder: $file"; done
    for file in "${LIBRARIES[@]}"; do log "library: $file"; done
}

find_runtime() {        # the Steam Linux Runtime this Proton asks for: sets RUNTIME_ID and RUNTIME (its folder)
    local lib dir
    RUNTIME='' RUNTIME_ID=$(vdf "$1/toolmanifest.vdf" require_tool_appid)
    RUNTIME_ID=${RUNTIME_ID%%$'\n'*}
    [[ $RUNTIME_ID =~ ^[0-9]+$ ]] || { RUNTIME_ID=''; return 0; }
    for lib in "${LIBRARIES[@]}"; do
        dir=$(vdf "$lib/steamapps/appmanifest_$RUNTIME_ID.acf" installdir)
        dir=${dir%%$'\n'*}
        [ -n "$dir" ] && [ -f "$lib/steamapps/common/$dir/_v2-entry-point" ] || continue
        RUNTIME=$lib/steamapps/common/$dir
        return 0
    done
    case $RUNTIME_ID in         # there, but Steam's note about it is missing or damaged
        1391110) dir=SteamLinuxRuntime_soldier ;; 1628350) dir=SteamLinuxRuntime_sniper ;; 4183110) dir=SteamLinuxRuntime_4 ;; *) return 0 ;;
    esac
    for lib in "${LIBRARIES[@]}"; do
        [ -f "$lib/steamapps/common/$dir/_v2-entry-point" ] && { RUNTIME=$lib/steamapps/common/$dir; return 0; }
    done
    return 0
}

environment() {         # environment <index>: what Steam sets when it starts a Windows program with this Proton
    ABOVE=${HERE%/*}
    [ -n "$ABOVE" ] && [ -d "$ABOVE" ] || ABOVE=$HERE
    local place=${PLACES[$1]} lib mounts='' libs='' dir
    for dir in "$ABOVE" "$DATA" "$place" "$RUNTIME" "${LIBRARIES[@]}" /run/media /media /mnt; do
        [ -d "$dir" ] && [[ $dir/ != "$HOME"/* ]] && mounts=$mounts:$dir
    done
    for lib in "${LIBRARIES[@]}"; do libs=$libs:$lib/steamapps; done
    export STEAM_COMPAT_DATA_PATH=$DATA/proton STEAM_COMPAT_CLIENT_INSTALL_PATH=${CLIENTS[$1]}
    export STEAM_COMPAT_INSTALL_PATH=$ABOVE STEAM_COMPAT_LIBRARY_PATHS=${libs#:}
    export STEAM_COMPAT_TOOL_PATHS=$place${RUNTIME:+:$RUNTIME}
    mounts=${mounts#:}${STEAM_COMPAT_MOUNTS:+:$STEAM_COMPAT_MOUNTS}
    export STEAM_COMPAT_MOUNTS=${mounts#:}
    # GE-Proton looks for the game's number in these; 0 is "no game of Steam". Steam's own values stay.
    export SteamAppId=${SteamAppId:-0} SteamGameId=${SteamGameId:-0} STEAM_COMPAT_APP_ID=${STEAM_COMPAT_APP_ID:-0}
    # GE-Proton and proton-cachyos start the program directly with this one. Without it they need a complete Steam and
    # stop with "Assertion failed ... steamclient_main.c" when its files are not there. Valve's Proton does not read it.
    export UMU_ID=${UMU_ID:-umu-default}
}

words() {       # the program's arguments; @/ is its folder, as a Windows path
    local word
    WORDS=()
    for word in "$@"; do
        [[ $word == @/* ]] && word=Z:$HERE${word:1} && word=${word//\//\\}
        WORDS+=("$word")
    done
}

stop_child() {
    STOPPED=yes
    [ -n "$CHILD" ] && kill -TERM "$CHILD" 2>/dev/null
}

start() {
    local kind place verb=waitforexitandrun exe code began second=no recovering=no output=$DATA/last-output.txt
    local char text line missing='' command from=$HERE
    for char in '"' '\' ':' '*' '?' '<' '>' '|' $'\n'; do
        [[ $HERE == *"$char"* ]] && { tell "$(T badname "$char" "$HERE")"; return 4; }
    done
    if [ -n "$RECOVER_IF" ] && [ -f "$HERE/$RECOVER_IF" ]; then
        # An update was cut off: the updater that waits there puts everything in order first.
        recovering=yes exe=$RECOVER_PROGRAM
        set -- "${RECOVER_ARGUMENTS[@]}"
    else
        exe=$PROGRAM
        set -- "${ARGUMENTS[@]}" "$@"
    fi
    for line in "$@"; do [[ $line == @/* ]] && [ ! -f "$HERE/${line:2}" ] && missing=${line:2}; done
    [ -f "$HERE/$exe" ] || missing=$exe
    [ -z "$missing" ] || { tell "$(T missing "$missing")"; return 4; }
    exe=$HERE/$exe
    words "$@"

    if ! choose; then
        text=''
        for kind in "${KINDS[@]}"; do [ "$kind" = wine ] && text="$(T novkd3d) "; done
        if [ "${#ROOTS[@]}" -gt 0 ] || have steam; then offer "$text$(T need)" "$PROTON_LINK"
        else tell "$text$(T needsteam)"; fi
        return 3
    fi
    [ -n "$GONE" ] && { log "the choice is gone: $GONE"; T gone "$GONE" >&2; }
    kind=${KINDS[PICK]} place=${PLACES[PICK]}

    if running; then
        # In the same prefix, without waiting for the first one: the launcher brings its own window forward and ends.
        second=yes verb=run
    else
        printf '%s %s\n' "$$" "${SELF##*/}" >"$DATA/running"
        trap 'rm -f "$DATA/running"' EXIT
        [ -n "$OPENED" ] && rm -f "$HERE/$LOGS/$OPENED" 2>/dev/null
    fi

    [ "${#VARIABLES[@]}" -gt 0 ] && export "${VARIABLES[@]}"
    export PLAY_ON_LINUX_TOOL="${NAMES[PICK]} (${VERSIONS[PICK]})"
    unset PYTHONHOME PYTHONPATH
    if [ -d "$place" ]; then
        mkdir -p "$DATA/proton"
        find_runtime "$place"
        environment "$PICK"
        command=("$place/proton" "$verb" "$exe")
        # Steam's runtime makes the current folder and the install path drives of their own. An update moves files between
        # the program's folder and the one beside it, so both are the folder above; the program still starts in its own.
        [ -n "$RUNTIME" ] && from=$ABOVE &&
            command=("$RUNTIME/_v2-entry-point" "--verb=$verb" -- /bin/sh -c 'cd "$0" && exec "$@"' "$HERE" "${command[@]}")
    elif [ "$kind" = umu ]; then
        export WINEPREFIX=$DATA/umu GAMEID=${GAMEID:-umu-default} PROTON_VERB=$verb
        mkdir -p "$WINEPREFIX"
        command=("$place" "$exe")
    else
        export WINEPREFIX=$DATA/wine WINEDEBUG=${WINEDEBUG:-fixme-all}
        # no questions about Mono and Gecko, no entries of Wine in the menu
        export WINEDLLOVERRIDES="mscoree,mshtml=;winemenubuilder.exe=d${WINEDLLOVERRIDES:+;$WINEDLLOVERRIDES}"
        mkdir -p "$WINEPREFIX"
        command=("$place" "$exe")
    fi
    command+=("${WORDS[@]}")

    log "tool: ${NAMES[PICK]}, version ${VERSIONS[PICK]}, ${CHOICE:+chosen by the player, }place $place"
    if [ -n "$RUNTIME" ]; then log "runtime: $RUNTIME_ID, place $RUNTIME"
    elif [ -n "$RUNTIME_ID" ]; then log "runtime: $RUNTIME_ID is not installed, Proton is started without it"; fi
    [ "$second" = yes ] && log "a second start: the first one is still running"
    [ "$recovering" = yes ] && log "an interrupted update is put in order"
    [ "$WRITABLE" = yes ] || log "the program's folder cannot be written to"
    log "start: $exe"

    cd -- "$from" 2>/dev/null || cd -- "$HERE" || return 4
    if [ "$second" = yes ]; then
        # Proton keeps this one until the first start has ended, long after its launcher is gone. Nobody waits for it.
        have setsid && command=(setsid "${command[@]}")
        "${command[@]}" </dev/null >/dev/null 2>&1 &
        log "end: left on its own"
        return 0
    fi
    CHILD='' STOPPED=no
    trap stop_child INT TERM HUP
    began=$SECONDS
    "${command[@]}" </dev/null >"$output" 2>&1 &
    CHILD=$!
    wait "$CHILD"; code=$?
    # A signal ends the first wait only: wait on until the program itself has ended.
    while [ "$STOPPED" = yes ] && kill -0 "$CHILD" 2>/dev/null; do wait "$CHILD"; code=$?; done
    trap - INT TERM HUP
    log "end: code $code after $((SECONDS - began)) seconds"
    # Files that a Windows program writes, an update for example, have no execute bit.
    chmod +x "$SELF" 2>/dev/null

    [ "$STOPPED" = yes ] && { log "stopped from outside"; return "$code"; }
    if [ "$code" = 0 ]; then
        # Proton can end with 0 although the program did not come up. The launcher leaves a file when it did.
        [ -n "$OPENED" ] && [ "$recovering$WRITABLE" = noyes ] && [ ! -e "$HERE/$LOGS/$OPENED" ] || return 0
        log "the launcher did not open"
        code=1
    fi
    while IFS= read -r line; do log "| ${line:0:400}"; done < <(tail -n 25 "$output" 2>/dev/null)
    [ "$WRITABLE:$code" = no:1 ] && return 1        # the launcher has said it in a window of its own
    if [ -n "$RUNTIME_ID" ] && [ -z "$RUNTIME" ]; then offer "$(T runtime)" "steam://install/$RUNTIME_ID"
    else tell "$(T failed "$code" "$LOG")"; fi
    return "$code"
}

main() {
    local action=start use=''
    HOME=${HOME:-/}
    [ "$HOME" = / ] || HOME=${HOME%/}
    HOME_REAL=$(real "$HOME")
    language
    SELF=${BASH_SOURCE[0]}
    [ -L "$SELF" ] && SELF=$(readlink -f -- "$SELF")
    HERE=$(cd -- "$(dirname -- "$SELF")" && pwd) || return 4
    # /home can be a link (/var/home): the name below the player's own HOME is the one a container knows.
    [ -n "$HOME_REAL" ] && [[ $HERE/ == "$HOME_REAL"/* ]] && HERE=$HOME${HERE#"$HOME_REAL"}
    SELF=$HERE/${SELF##*/}
    DATA=${XDG_DATA_HOME:-$HOME/.local/share}/$ID
    LOG='' CHOICE='' GONE='' PICK=-1 RUNTIME='' RUNTIME_ID='' WRITABLE=yes
    chmod +x "$SELF" 2>/dev/null

    # Steam puts its own old libraries first for a "Non-Steam Game". Its overlay (LD_PRELOAD) stays for the game.
    PATH=$(without_steam_runtime "$PATH")
    if [ -n "${LD_LIBRARY_PATH:-}" ]; then
        LD_LIBRARY_PATH=$(without_steam_runtime "$LD_LIBRARY_PATH")
        [ -n "$LD_LIBRARY_PATH" ] || unset LD_LIBRARY_PATH
    fi
    # Wine reads file names in the locale's letters: with "C" a folder with an umlaut would not open.
    case ${LC_ALL:-${LC_CTYPE:-${LANG:-}}} in
        *[Uu][Tt][Ff]*) ;;
        *) [ -n "${LC_ALL:-}" ] && { export LANG=$LC_ALL; unset LC_ALL; }
           export LC_CTYPE=C.UTF-8 ;;
    esac

    while [ $# -gt 0 ]; do
        case $1 in
            --help|-h) T help; return 0 ;;
            --list) action=list ;;
            --use) [ -n "${2:-}" ] || { T help >&2; return 2; }
                   use=$2; shift ;;
            --shortcut) action=shortcut ;;
            --remove-shortcut) action=remove_shortcut ;;
            --reset) action=reset ;;
            --stop) action=stop ;;
            --) shift; break ;;
            *) T help >&2; return 2 ;;
        esac
        shift
    done
    case $action in shortcut|remove_shortcut|reset|stop) "$action"; return ;; esac

    mkdir -p "$DATA" 2>/dev/null
    if [ ! -d "$DATA" ] || [ ! -w "$DATA" ]; then tell "$(T cannot "$DATA")"; return 4; fi
    find_all
    if [ -n "$use" ] && [ "$action" = start ] && running; then tell "$(T running)"; return 1; fi
    if [ "${use,,}" = auto ]; then
        write_choice '' || { tell "$(T cannot linux-tool.txt)"; return 4; }
        T auto
    elif [ -n "$use" ]; then
        by_name "$use" || by_place "$use" || { tell "$(T unknown "$use")"; return 2; }
        write_choice "${PLACES[PICK]}" || { tell "$(T cannot linux-tool.txt)"; return 4; }
        T chosen "${NAMES[PICK]}"
    fi
    [ "$action" = list ] && { show_list; return 0; }
    open_log
    log_system
    start "$@"
}

# An update may replace this file while it runs: bash has read everything before main begins.
main "$@"; exit
