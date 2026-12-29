"""Translations of the longer interface text (vi and en live at the call site).

One line per string: English | ja | ko | zh | fr | es | de. `{0}` marks a value.
Anything not listed falls back to English.
"""

from __future__ import annotations

from typing import Dict

_LANGS = ("ja", "ko", "zh", "fr", "es", "de")

_DATA = """
Off|オフ|꺼짐|关|Arrêt|Apagado|Aus
Fizz|炭酸|탄산|气泡|Pétillant|Burbujas|Sprudel
Clones|クローン|분신|分身|Clones|Clones|Klone
QUICK PRESETS|プリセット|빠른 설정|快速预设|PRÉRÉGLAGES|PREAJUSTES|VORLAGEN
━━  CATEGORIES  ━━|━━  カテゴリ  ━━|━━  분류  ━━|━━  分类  ━━|━━  CATÉGORIES  ━━|━━  CATEGORÍAS  ━━|━━  KATEGORIEN  ━━
Movement|移動|이동|移动|Déplacement|Movimiento|Bewegung
Fun|お楽しみ|재미|趣味|Amusement|Diversión|Spaß
Interactions|ふれあい|상호작용|互动|Interactions|Interacciones|Interaktionen
Audio & Music|音声と音楽|소리와 음악|声音与音乐|Audio et musique|Audio y música|Audio & Musik
Achievements|実績|업적|成就|Succès|Logros|Erfolge
System|システム|시스템|系统|Système|Sistema|System
Movement Mode|移動モード|이동 모드|移动模式|Mode de déplacement|Modo de movimiento|Bewegungsmodus
Auto Move|自動で移動|자동 이동|自动移动|Déplacement auto|Movimiento automático|Automatisch bewegen
Turn off to keep pet stationary|オフにするとペットは動きません|끄면 펫이 가만히 있습니다|关闭后宠物保持不动|Désactivez pour immobiliser le compagnon|Desactívalo para que la mascota no se mueva|Ausschalten, damit der Begleiter stehen bleibt
Movement Area|移動範囲|이동 영역|移动区域|Zone de déplacement|Zona de movimiento|Bewegungsbereich
Choose a screen edge, window perch, or free-roam mode|画面の端、ウィンドウの上、自由移動から選択|화면 가장자리, 창 위, 자유 이동 중 선택|选择屏幕边缘、停在窗口上或自由移动|Bord d'écran, perché sur une fenêtre ou libre|Borde de pantalla, sobre una ventana o libre|Bildschirmrand, auf Fenstern oder frei
Slide Direction|移動方向|이동 방향|移动方向|Sens du déplacement|Dirección|Richtung
Direction of movement along the screen edge|画面の端に沿って動く向き|화면 가장자리를 따라 움직이는 방향|沿屏幕边缘移动的方向|Sens le long du bord de l'écran|Sentido a lo largo del borde|Richtung entlang des Bildschirmrands
Speed & Size|速度とサイズ|속도와 크기|速度与大小|Vitesse et taille|Velocidad y tamaño|Tempo & Größe
Slide Speed|移動速度|이동 속도|移动速度|Vitesse|Velocidad|Geschwindigkeit
Character Size|キャラクターのサイズ|캐릭터 크기|角色大小|Taille du personnage|Tamaño del personaje|Figurengröße
Display & Multi-Monitor|表示とマルチモニター|화면 및 다중 모니터|显示与多显示器|Affichage et multi-écran|Pantalla y varios monitores|Anzeige & Mehrere Monitore
Multi-monitor — slide across screens ({0} monitors)|マルチモニター：画面をまたいで移動（{0}台）|다중 모니터: 화면 간 이동 ({0}대)|多显示器：跨屏移动（{0} 台）|Multi-écran : passer d'un écran à l'autre ({0})|Varios monitores: cruzar pantallas ({0})|Mehrere Monitore: über Bildschirme wandern ({0})
Turn off to keep pet on your primary monitor|オフにするとメイン画面にとどまります|끄면 주 모니터에만 머뭅니다|关闭后只留在主显示器|Désactivez pour rester sur l'écran principal|Desactívalo para quedarse en el monitor principal|Ausschalten, um auf dem Hauptbildschirm zu bleiben
Rotate Character to Screen Edge|画面の端に合わせて回転|가장자리에 맞춰 회전|随屏幕边缘旋转|Pivoter selon le bord|Girar según el borde|Am Rand mitdrehen
Automatically rotate when crawling along left, right, or top edges|左右や上の端を移動するとき自動で回転|왼쪽, 오른쪽, 위 가장자리에서 자동 회전|在左、右、上边缘移动时自动旋转|Rotation auto sur les bords gauche, droit et haut|Gira solo en los bordes izquierdo, derecho y superior|Dreht sich am linken, rechten und oberen Rand
Flip Sprite on Reverse|逆向きで反転|방향 바뀌면 뒤집기|反向时翻转|Retourner en sens inverse|Voltear al invertir|Beim Richtungswechsel spiegeln
Mirror character to face the direction of movement|進む向きに合わせて左右反転|이동 방향을 보도록 좌우 반전|镜像角色使其面向移动方向|Le personnage regarde où il va|El personaje mira hacia donde avanza|Figur blickt in Laufrichtung
Clone Army|クローン軍団|분신 부대|分身军团|Armée de clones|Ejército de clones|Klonarmee
Active Clones: {0}|現在のクローン：{0}|현재 분신: {0}|当前分身：{0}|Clones actifs : {0}|Clones activos: {0}|Aktive Klone: {0}
Spawn extra clones for a desktop party|クローンを増やしてデスクトップパーティー|분신을 늘려 바탕화면 파티|生成分身，开个桌面派对|Ajoutez des clones pour faire la fête|Crea clones para una fiesta en el escritorio|Mehr Klone für eine Desktop-Party
Clone Party (Auto Cheers on Meet)|クローンパーティー（出会うと乾杯）|분신 파티 (만나면 건배)|分身派对（相遇自动干杯）|Fête de clones (trinquer en se croisant)|Fiesta de clones (brindan al cruzarse)|Klonparty (Anstoßen bei Begegnung)
Clones clink glasses and cheer whenever they cross paths|すれ違うと乾杯して喜びます|마주치면 건배하며 기뻐합니다|分身相遇时会碰杯欢呼|Les clones trinquent quand ils se croisent|Los clones brindan al encontrarse|Klone stoßen an, wenn sie sich treffen
Fizz Meter|炭酸メーター|탄산 게이지|气泡值|Jauge pétillante|Medidor de burbujas|Sprudelanzeige
Fizz Effects (Current: {0}%)|炭酸エフェクト（現在：{0}%）|탄산 효과 (현재: {0}%)|气泡效果（当前：{0}%）|Effets pétillants (actuel : {0} %)|Efectos de burbujas (ahora: {0} %)|Sprudeleffekte (aktuell: {0} %)
The pet wobbles and gets dizzy when the meter fills up|満タンになるとふらふらして目が回ります|게이지가 차면 비틀거리고 어지러워합니다|气泡值满时宠物会摇晃发晕|Le compagnon tangue et a le tournis quand la jauge est pleine|La mascota se tambalea y se marea al llenarse|Bei voller Anzeige wackelt der Begleiter und wird schwindlig
Quick Fizz Controls|炭酸のクイック操作|탄산 빠른 조절|气泡快速调节|Réglages pétillants rapides|Control rápido de burbujas|Sprudel-Schnellsteuerung
Soda (+25%)|ソーダ (+25%)|탄산음료 (+25%)|汽水 (+25%)|Soda (+25 %)|Refresco (+25 %)|Limo (+25 %)
Water (-25%)|水 (-25%)|물 (-25%)|水 (-25%)|Eau (-25 %)|Agua (-25 %)|Wasser (-25 %)
Reset (0%)|リセット (0%)|초기화 (0%)|重置 (0%)|Remettre à 0 %|Reiniciar (0 %)|Zurücksetzen (0 %)
Break Reminder (Mini Pomodoro)|休憩リマインダー（ミニポモドーロ）|휴식 알림 (미니 뽀모도로)|休息提醒（迷你番茄钟）|Rappel de pause (mini Pomodoro)|Recordatorio de descanso (mini Pomodoro)|Pausenerinnerung (Mini-Pomodoro)
Enable Periodic Break Reminders|定期的な休憩リマインダーを有効化|주기적 휴식 알림 켜기|启用定时休息提醒|Activer les rappels de pause|Activar recordatorios de descanso|Regelmäßige Pausenerinnerung
pet cheers and reminds you to rest your eyes on a timer|一定時間ごとに目を休めるよう知らせます|정해진 시간마다 눈을 쉬라고 알려 줍니다|定时提醒你让眼睛休息|Le compagnon vous rappelle de reposer vos yeux|La mascota te recuerda descansar la vista|Der Begleiter erinnert an Augenpausen
Reminder Interval|通知の間隔|알림 간격|提醒间隔|Intervalle de rappel|Intervalo del aviso|Erinnerungsintervall
1m (Test)|1分（テスト）|1분 (테스트)|1分钟（测试）|1 min (test)|1 min (prueba)|1 Min. (Test)
15m|15分|15분|15分钟|15 min|15 min|15 Min.
25m|25分|25분|25分钟|25 min|25 min|25 Min.
45m|45分|45분|45分钟|45 min|45 min|45 Min.
60m|60分|60분|60分钟|60 min|60 min|60 Min.
Test Break Reminder|休憩通知をテスト|휴식 알림 테스트|测试休息提醒|Tester le rappel|Probar el recordatorio|Erinnerung testen
Remind Now!|今すぐ通知！|지금 알림!|立即提醒！|Rappeler maintenant !|¡Avisar ahora!|Jetzt erinnern!
Reactions & Dialogue|反応とセリフ|반응과 대사|反应与台词|Réactions et dialogues|Reacciones y diálogos|Reaktionen & Dialoge
Hover Reactions ({0} clips)|マウスを重ねた反応（{0}本）|마우스 올림 반응 ({0}개)|悬停反应（{0} 段）|Réactions au survol ({0} clips)|Reacciones al pasar el ratón ({0})|Reaktionen beim Überfahren ({0})
Play a random animation when hovering over pet|マウスを重ねるとランダムに動きます|마우스를 올리면 무작위 애니메이션 재생|鼠标悬停时播放随机动画|Animation aléatoire au survol|Animación aleatoria al pasar el ratón|Zufallsanimation beim Überfahren
Click Reactions ({0} clips)|クリック反応（{0}本）|클릭 반응 ({0}개)|点击反应（{0} 段）|Réactions au clic ({0} clips)|Reacciones al clic ({0})|Klickreaktionen ({0})
Play an animation when clicking the pet|ペットをクリックすると動きます|펫을 클릭하면 애니메이션 재생|点击宠物时播放动画|Animation quand on clique sur le compagnon|Animación al hacer clic en la mascota|Animation beim Anklicken
Show Speech Bubbles|吹き出しを表示|말풍선 표시|显示对话气泡|Afficher les bulles|Mostrar bocadillos|Sprechblasen anzeigen
Comic-style dialogue bubble following pet|ペットを追う漫画風の吹き出し|펫을 따라다니는 만화풍 말풍선|跟随宠物的漫画风气泡|Bulle façon BD qui suit le compagnon|Bocadillo de cómic que sigue a la mascota|Comic-Sprechblase folgt dem Begleiter
Auto-Trigger Glass Roulette on Hover/Click|マウス操作でグラスルーレットを自動表示|마우스 조작 시 컵 룰렛 자동 표시|悬停或点击时自动弹出猜杯游戏|Lancer la roulette des verres au survol ou au clic|Ruleta de vasos automática al pasar o hacer clic|Gläser-Roulette bei Überfahren/Klick starten
Occasionally invites you to a 2-glass mystery shot game|ときどき2杯の当てっこに誘います|가끔 2잔 맞히기 게임에 초대합니다|偶尔邀请你玩两杯猜谜游戏|Propose parfois un jeu à deux verres mystère|A veces te invita a adivinar entre dos vasos|Lädt ab und zu zum Ratespiel mit 2 Gläsern ein
Hold Last Frame Instead of Looping|繰り返さず最後のフレームで停止|반복 대신 마지막 프레임 유지|不循环，停在最后一帧|Garder la dernière image au lieu de boucler|Mantener el último fotograma sin repetir|Letztes Bild halten statt wiederholen
Play each clip once and hold the final frame for the remaining time|1回再生して残り時間は最後の絵を保持|한 번 재생 후 남은 시간은 마지막 장면 유지|每段播放一次，剩余时间停在末帧|Chaque clip joue une fois puis se fige|Cada clip se reproduce una vez y se detiene|Jeder Clip läuft einmal und bleibt stehen
Behaviors & Physics|行動と物理|행동과 물리|行为与物理|Comportements et physique|Comportamiento y física|Verhalten & Physik
Random Idle Animations|ランダムな待機アニメ|무작위 대기 애니메이션|随机待机动画|Animations d'attente aléatoires|Animaciones aleatorias en reposo|Zufällige Ruheanimationen
Idle Frequency|待機アニメの頻度|대기 동작 빈도|待机动作频率|Fréquence d'attente|Frecuencia en reposo|Häufigkeit im Leerlauf
Often (4–9s)|頻繁（4～9秒）|자주 (4~9초)|频繁（4–9秒）|Souvent (4–9 s)|A menudo (4–9 s)|Oft (4–9 s)
Medium (8–18s)|ふつう（8～18秒）|보통 (8~18초)|中等（8–18秒）|Moyen (8–18 s)|Medio (8–18 s)|Mittel (8–18 s)
Rare (20–40s)|まれ（20～40秒）|가끔 (20~40초)|偶尔（20–40秒）|Rare (20–40 s)|Poco (20–40 s)|Selten (20–40 s)
Throw Physics & Shake-to-Dizzy|投げる物理と振って目回し|던지기 물리와 흔들면 어지럼|抛掷物理与摇晃眩晕|Lancer et secouer jusqu'au tournis|Lanzar y agitar hasta marear|Werfen & Schütteln bis schwindlig
Drag and flick to throw the pet, or shake until dizzy|ドラッグして投げる、振ると目が回ります|끌어서 던지거나 흔들어 어지럽게|拖动甩出宠物，或摇到它发晕|Glissez pour lancer ou secouez|Arrastra y suelta para lanzar, o agita|Ziehen und werfen oder schütteln
Throw-to-Perch on Open Windows|開いたウィンドウに着地|열린 창 위에 착지|抛到打开的窗口上停靠|Se percher sur les fenêtres|Posarse sobre ventanas abiertas|Auf offenen Fenstern landen
pet lands cleanly on window titlebars when thrown onto them|投げるとタイトルバーに着地します|던지면 창 제목 표시줄에 착지합니다|抛过去时会落在窗口标题栏上|Le compagnon atterrit sur la barre de titre|La mascota aterriza en la barra de título|Landet sauber auf Titelleisten
Headpat Hearts|なでなでハート|쓰다듬기 하트|摸头爱心|Cœurs de caresses|Corazones al acariciar|Streichel-Herzen
Rub your cursor over the pet's head to spawn hearts and giggles|頭の上でマウスを往復するとハートが出ます|머리 위에서 마우스를 문지르면 하트가 나옵니다|在头顶来回移动鼠标会冒爱心|Frottez le curseur sur sa tête pour des cœurs|Frota el cursor sobre su cabeza para ver corazones|Mit dem Cursor über den Kopf streichen für Herzen
AFK Sleepy Mode (3 min)|離席で居眠り（3分）|자리 비움 시 졸기 (3분)|离开时打盹（3 分钟）|Mode sommeil (3 min d'absence)|Modo siesta (3 min sin usar)|Schlafmodus (3 Min. Leerlauf)
Dozes off with Zzz when you are away|離席中はZzzと眠ります|자리를 비우면 Zzz 하며 잠듭니다|你离开时会打瞌睡|S'endort quand vous êtes absent|Se duerme cuando no estás|Döst ein, wenn du weg bist
Test Sleepy Mode|居眠りをテスト|졸기 테스트|测试打盹|Tester le sommeil|Probar la siesta|Schlafmodus testen
Sleep Now|今すぐ眠る|지금 재우기|立即睡觉|Dormir|Dormir ya|Jetzt schlafen
Wake Up|起こす|깨우기|唤醒|Réveiller|Despertar|Aufwecken
App-Aware Reactions (Code/Music/Chat/Game)|使用中アプリへの反応（コード/音楽/チャット/ゲーム）|앱별 반응 (코드/음악/채팅/게임)|按应用反应（代码/音乐/聊天/游戏）|Réactions selon l'appli (code, musique, chat, jeu)|Reacciones según la app (código, música, chat, juego)|Reaktionen je nach App (Code/Musik/Chat/Spiel)
pet comments as you switch between coding, music, video, chat, or games|作業を切り替えるとコメントします|작업을 바꾸면 한마디 합니다|切换任务时宠物会点评|Commente quand vous changez d'activité|Comenta cuando cambias de actividad|Kommentiert beim Wechsel der Tätigkeit
Dance to Playing Music|再生中の音楽に合わせて踊る|재생 중인 음악에 맞춰 춤|随正在播放的音乐跳舞|Danser sur la musique en cours|Bailar la música que suena|Zur laufenden Musik tanzen
Automatically switches dance clips based on your music volume|音量に応じてダンスを切り替えます|음량에 따라 춤을 바꿉니다|根据音量自动切换舞蹈|Change de danse selon le volume|Cambia de baile según el volumen|Wechselt den Tanz je nach Lautstärke
Typing Cheer Combo|タイピング応援コンボ|타자 응원 콤보|打字助威连击|Combo d'encouragement à la frappe|Combo de ánimo al teclear|Tipp-Combo-Anfeuern
Bounces to your typing cadence and celebrates with confetti & cheers at milestones|打鍵のリズムで弾み、節目で紙吹雪|타자 리듬에 맞춰 뛰고 목표마다 색종이 축하|随打字节奏弹跳，达成里程碑时撒彩纸|Rebondit au rythme de la frappe et fête les paliers|Rebota a tu ritmo y celebra cada meta con confeti|Hüpft im Tipprhythmus und feiert Meilensteine
Occasional Cursor Ambush|ときどきカーソルを捕獲|가끔 커서 잡기|偶尔偷袭光标|Embuscade occasionnelle du curseur|Emboscada ocasional al cursor|Gelegentlicher Cursor-Überfall
The pet grabs and drags your real cursor (keep off while the assistant drives the mouse)|実際のカーソルをつかんで引きずります（アシスタントがマウス操作中はオフに）|실제 커서를 잡아끕니다 (어시스턴트가 마우스를 쓸 때는 끄세요)|会抓住并拖动真实光标（助手操作鼠标时请关闭）|Saisit le vrai curseur (à désactiver quand l'assistant pilote la souris)|Arrastra el cursor real (desactívalo cuando el asistente use el ratón)|Zieht den echten Cursor (aus lassen, wenn der Assistent die Maus steuert)
Time-of-Day Greetings & Late-Night Reminder|時間帯のあいさつと夜更かし通知|시간대 인사와 심야 알림|按时段问候与深夜提醒|Salutations selon l'heure et rappel nocturne|Saludos según la hora y aviso nocturno|Tageszeit-Grüße & Nachterinnerung
Visual Effects|視覚効果|시각 효과|视觉效果|Effets visuels|Efectos visuales|Visuelle Effekte
Confetti & Cheers on DVD Corner Hit|角に当たると紙吹雪と乾杯|모서리에 맞으면 색종이와 건배|撞到角落时撒彩纸干杯|Confettis quand un coin est touché|Confeti al tocar una esquina|Konfetti bei Ecktreffer
Soft Ground Shadow|足元のやわらかい影|부드러운 바닥 그림자|脚下柔和阴影|Ombre douce au sol|Sombra suave en el suelo|Weicher Bodenschatten
Throw Sparkle Trail & Dizzy Stars|投げたときの光の尾と星|던질 때 반짝임과 별|抛掷光迹与眩晕星星|Traînée d'étincelles et étoiles|Estela brillante y estrellas|Funkenspur & Schwindelsterne
Audio Playback Mode|音声再生モード|소리 재생 모드|音频播放模式|Mode de lecture audio|Modo de reproducción|Wiedergabemodus
Quick Audio Mode|クイック音声モード|빠른 소리 모드|快速声音模式|Mode audio rapide|Modo de audio rápido|Audio-Schnellmodus
Choose normal playback, auto-pause when another app plays audio, or mute all|通常、他アプリ再生中は停止、ミュートから選択|보통, 다른 앱 재생 시 정지, 음소거 중 선택|选择正常、其他应用播放时暂停或全部静音|Normal, pause si une autre appli joue, ou muet|Normal, pausar si otra app suena, o silencio|Normal, Pause bei anderem Ton oder stumm
🔊 Normal|🔊 通常|🔊 보통|🔊 正常|🔊 Normal|🔊 Normal|🔊 Normal
⏸ Pause on Other App|⏸ 他アプリ再生中は停止|⏸ 다른 앱 재생 시 정지|⏸ 其他应用播放时暂停|⏸ Pause si autre appli|⏸ Pausa con otra app|⏸ Pause bei anderer App
🔇 Mute All|🔇 ミュート|🔇 음소거|🔇 全部静音|🔇 Muet|🔇 Silenciar todo|🔇 Alles stumm
Audio & Voice|サウンド|소리|声音|Son|Sonido|Ton
Sound Effects|効果音|효과음|音效|Effets sonores|Efectos de sonido|Soundeffekte
Sounds on click, throw and bounce|クリック、投げ、衝突の音|클릭, 던지기, 튕김 소리|点击、抛掷和弹跳的声音|Sons au clic, au lancer et au rebond|Sonidos al hacer clic, lanzar y rebotar|Töne bei Klick, Wurf und Aufprall
Background Music (BGM Loop)|BGM（ループ再生）|배경 음악 (반복)|背景音乐（循环）|Musique de fond en boucle|Música de fondo en bucle|Hintergrundmusik (Schleife)
Selected: {0}|選択中：{0}|선택됨: {0}|已选：{0}|Sélection : {0}|Seleccionado: {0}|Ausgewählt: {0}
None|なし|없음|无|Aucune|Ninguna|Keine
Choose External BGM File|BGMファイルを選ぶ|배경 음악 파일 선택|选择背景音乐文件|Choisir un fichier musical|Elegir archivo de música|Musikdatei wählen
Supports .mp3, .wav, .wma|.mp3、.wav、.wmaに対応|.mp3, .wav, .wma 지원|支持 .mp3、.wav、.wma|Formats .mp3, .wav, .wma|Admite .mp3, .wav, .wma|Unterstützt .mp3, .wav, .wma
Browse...|参照...|찾아보기...|浏览...|Parcourir...|Examinar...|Durchsuchen...
Independent Volume (0% – 100%)|個別音量（0～100%）|개별 음량 (0~100%)|独立音量（0%–100%）|Volumes séparés (0 à 100 %)|Volumen independiente (0–100 %)|Getrennte Lautstärke (0–100 %)
SFX Volume|効果音の音量|효과음 음량|音效音量|Volume des effets|Volumen de efectos|Effektlautstärke
Adjust bonks, glasses, bell, and UI button sounds|衝突、グラス、ベル、ボタン音を調整|충돌, 컵, 종, 버튼 소리 조절|调节碰撞、杯子、铃铛和按钮声|Chocs, verres, clochette et boutons|Golpes, vasos, campana y botones|Aufprall, Gläser, Glocke und Tasten
BGM Volume|BGMの音量|배경 음악 음량|背景音乐音量|Volume de la musique|Volumen de la música|Musiklautstärke
Applies live while background music is playing|再生中すぐに反映されます|재생 중 바로 적용됩니다|播放时即时生效|Appliqué en direct|Se aplica al instante|Wirkt sofort
BGM Jukebox ({0} tracks)|BGMジュークボックス（{0}曲）|음악 목록 ({0}곡)|背景音乐列表（{0} 首）|Juke-box ({0} pistes)|Lista de música ({0} pistas)|Jukebox ({0} Titel)
♪ Playing: |♪ 再生中：|♪ 재생 중: |♪ 正在播放：|♪ Lecture : |♪ Sonando: |♪ Läuft: 
Selected: |選択中：|선택됨: |已选：|Sélection : |Seleccionado: |Ausgewählt: 
⏸ Stop|⏸ 停止|⏸ 정지|⏸ 停止|⏸ Arrêter|⏸ Detener|⏸ Stopp
▶ Play|▶ 再生|▶ 재생|▶ 播放|▶ Lire|▶ Reproducir|▶ Abspielen
🔀 Shuffle|🔀 シャッフル|🔀 랜덤|🔀 随机|🔀 Aléatoire|🔀 Aleatorio|🔀 Zufall
⏭ Next|⏭ 次へ|⏭ 다음|⏭ 下一首|⏭ Suivant|⏭ Siguiente|⏭ Weiter
⏮ Prev|⏮ 前へ|⏮ 이전|⏮ 上一首|⏮ Précédent|⏮ Anterior|⏮ Zurück
Lifetime Stats  ({0}/{1} badges)|累計記録（バッジ {0}/{1}）|누적 기록 (배지 {0}/{1})|累计统计（徽章 {0}/{1}）|Statistiques ({0}/{1} badges)|Estadísticas ({0}/{1} insignias)|Gesamtstatistik ({0}/{1} Abzeichen)
Throws|投げた回数|던진 횟수|抛掷次数|Lancers|Lanzamientos|Würfe
Shakes|振った回数|흔든 횟수|摇晃次数|Secousses|Sacudidas|Schüttler
Roulette Wins|ルーレット勝利|룰렛 승리|猜杯胜场|Victoires|Victorias|Siege
Best Streak|最高連勝|최고 연승|最长连胜|Meilleure série|Mejor racha|Beste Serie
DVD Corners|角ヒット|모서리 명중|撞角次数|Coins touchés|Esquinas|Ecktreffer
Drinks Served|ドリンク数|대접한 음료|招待饮料|Verres servis|Bebidas servidas|Getränke
Clicks|クリック|클릭|点击|Clics|Clics|Klicks
✦ UNLOCKED|✦ 解除済み|✦ 달성|✦ 已解锁|✦ DÉBLOQUÉ|✦ LOGRADO|✦ FREIGESCHALTET
System & Utilities|システムと便利機能|시스템 및 도구|系统与工具|Système et outils|Sistema y utilidades|System & Werkzeuge
Click-Through (Ghost Mode)|クリック透過（ゴーストモード）|클릭 통과 (유령 모드)|鼠标穿透（幽灵模式）|Clic traversant (mode fantôme)|Clic a través (modo fantasma)|Durchklicken (Geistermodus)
Clicks pass right through pet (toggle with Ctrl+Alt+R or Tray icon)|クリックがペットを通り抜けます（Ctrl+Alt+Rかトレイで切替）|클릭이 펫을 통과합니다 (Ctrl+Alt+R 또는 트레이로 전환)|点击会穿过宠物（Ctrl+Alt+R 或托盘图标切换）|Les clics traversent (Ctrl+Alt+R ou icône)|Los clics la atraviesan (Ctrl+Alt+R o bandeja)|Klicks gehen hindurch (Strg+Alt+R oder Tray)
Auto-Hide for Fullscreen Apps & Games|全画面アプリやゲーム中は自動で隠す|전체 화면 앱과 게임에서 자동 숨김|全屏应用和游戏时自动隐藏|Masquer en plein écran|Ocultar en pantalla completa|Bei Vollbild ausblenden
Automatically hides pet during fullscreen videos or games|全画面の動画やゲーム中は隠れます|전체 화면 동영상이나 게임 중 숨습니다|全屏视频或游戏时自动隐藏|Disparaît pendant les vidéos et jeux plein écran|Se oculta durante vídeos o juegos a pantalla completa|Verschwindet bei Vollbildvideos und Spielen
Global Hotkeys|グローバルホットキー|전역 단축키|全局快捷键|Raccourcis globaux|Atajos globales|Globale Tastenkürzel
Ctrl+Alt+R (click-through) • Ctrl+Alt+H (hide/show) • Ctrl+Alt+P (pause) • Ctrl+Alt+D (drop glass)|Ctrl+Alt+R（透過）• H（表示切替）• P（停止）• D（グラス）|Ctrl+Alt+R (통과) • H (숨김) • P (정지) • D (컵)|Ctrl+Alt+R（穿透）• H（显隐）• P（暂停）• D（放杯子）|Ctrl+Alt+R (clic traversant) • H (masquer) • P (pause) • D (verre)|Ctrl+Alt+R (clic a través) • H (ocultar) • P (pausa) • D (vaso)|Strg+Alt+R (durchklicken) • H (ausblenden) • P (Pause) • D (Glas)
Start with Windows|Windows起動時に開始|Windows 시작 시 실행|开机自动启动|Lancer avec Windows|Iniciar con Windows|Mit Windows starten
Launch Jarvis Pet automatically when signing into Windows|サインイン時にJarvis Petを自動起動|로그인하면 Jarvis Pet 자동 실행|登录 Windows 时自动启动 Jarvis Pet|Ouvre Jarvis Pet à la connexion|Abre Jarvis Pet al iniciar sesión|Startet Jarvis Pet bei der Anmeldung
Auto-Remove Sprite Background|画像の背景を自動で削除|이미지 배경 자동 제거|自动去除图像背景|Détourer l'image automatiquement|Quitar el fondo automáticamente|Bildhintergrund entfernen
Enable only for custom PNG/GIF sprites with solid backgrounds|単色背景の自作PNG/GIFのみ有効に|단색 배경의 PNG/GIF에만 사용|仅用于纯色背景的自定义 PNG/GIF|Seulement pour les PNG/GIF à fond uni|Solo para PNG/GIF con fondo liso|Nur für PNG/GIF mit einfarbigem Grund
Data & Reset|データと初期化|데이터 및 초기화|数据与重置|Données et réinitialisation|Datos y restablecimiento|Daten & Zurücksetzen
Reset to Default Settings|初期設定に戻す|기본 설정으로 복원|恢复默认设置|Réglages par défaut|Restablecer ajustes|Standardeinstellungen
Restore all options back to their initial defaults|すべての項目を初期値に戻します|모든 옵션을 처음 값으로 되돌립니다|将所有选项恢复为初始值|Rétablit toutes les options|Devuelve todas las opciones a su valor inicial|Setzt alle Optionen zurück
Reset Defaults|初期化|기본값 복원|恢复默认|Réinitialiser|Restablecer|Zurücksetzen
🪙  Coin Toss|🪙  コイントス|🪙  동전 던지기|🪙  抛硬币|🪙  Pile ou face|🪙  Cara o cruz|🪙  Münzwurf
🔔  Ring Bell|🔔  ベルを鳴らす|🔔  종 울리기|🔔  摇铃|🔔  Clochette|🔔  Campana|🔔  Glocke
🍸  Drop Drink|🍸  グラスを落とす|🍸  컵 떨어뜨리기|🍸  放下杯子|🍸  Lâcher un verre|🍸  Soltar un vaso|🍸  Glas fallen lassen
🥃  Glass Roulette|🥃  グラスルーレット|🥃  컵 룰렛|🥃  猜杯游戏|🥃  Roulette des verres|🥃  Ruleta de vasos|🥃  Gläser-Roulette
Close|閉じる|닫기|关闭|Fermer|Cerrar|Schließen
Defaults|初期値|기본값|默认|Par défaut|Predeterminado|Standard
Snap to Edge|端に戻す|가장자리로|回到边缘|Au bord|Al borde|An den Rand
Bottom (Taskbar)|下（タスクバー）|아래 (작업 표시줄)|底部（任务栏）|Bas (barre des tâches)|Abajo (barra de tareas)|Unten (Taskleiste)
Top|上|위|顶部|Haut|Arriba|Oben
Left|左|왼쪽|左侧|Gauche|Izquierda|Links
Right|右|오른쪽|右侧|Droite|Derecha|Rechts
4-Edge Loop|4辺を周回|네 가장자리 순환|四边循环|Tour des 4 bords|Vuelta por los 4 bordes|Alle 4 Ränder
Window Perch|ウィンドウの上|창 위|停在窗口上|Sur une fenêtre|Sobre ventana|Auf Fenstern
DVD Bounce|DVDバウンド|DVD 튕기기|DVD 弹跳|Rebond DVD|Rebote DVD|DVD-Abpraller
Follow Mouse|マウスを追う|마우스 따라가기|跟随鼠标|Suivre la souris|Seguir el ratón|Maus folgen
Right → Left (CW)|右 → 左（時計回り）|오른쪽 → 왼쪽 (시계)|从右到左（顺时针）|Droite → gauche (horaire)|Derecha → izquierda (horario)|Rechts → links (im Uhrzeigersinn)
Left → Right (CCW)|左 → 右（反時計回り）|왼쪽 → 오른쪽 (반시계)|从左到右（逆时针）|Gauche → droite (antihoraire)|Izquierda → derecha (antihorario)|Links → rechts (gegen den Uhrzeigersinn)
Bounce Back & Forth|往復|왕복|来回移动|Aller-retour|Ida y vuelta|Hin und her
Slow (0.5)|遅い (0.5)|느림 (0.5)|慢 (0.5)|Lent (0,5)|Lento (0,5)|Langsam (0,5)
Normal (1)|ふつう (1)|보통 (1)|正常 (1)|Normal (1)|Normal (1)|Normal (1)
Fast (2)|速い (2)|빠름 (2)|快 (2)|Rapide (2)|Rápido (2)|Schnell (2)
Turbo (4)|ターボ (4)|터보 (4)|极速 (4)|Turbo (4)|Turbo (4)|Turbo (4)
Small (80px)|小 (80px)|작게 (80px)|小 (80px)|Petit (80px)|Pequeño (80px)|Klein (80px)
Default (112px)|標準 (112px)|기본 (112px)|默认 (112px)|Normal (112px)|Normal (112px)|Standard (112px)
Medium (140px)|中 (140px)|중간 (140px)|中 (140px)|Moyen (140px)|Mediano (140px)|Mittel (140px)
Large (200px)|大 (200px)|크게 (200px)|大 (200px)|Grand (200px)|Grande (200px)|Groß (200px)
XL (260px)|特大 (260px)|아주 크게 (260px)|特大 (260px)|Très grand (260px)|Enorme (260px)|Sehr groß (260px)
+1|+1|+1|+1|+1|+1|+1
Clear All|すべて消す|모두 제거|全部清除|Tout supprimer|Quitar todos|Alle entfernen
Heads or tails? Pick one!|表か裏か選んでください！|앞면, 뒷면 중 골라요!|选正面还是反面！|Pile ou face ? Choisissez !|¿Cara o cruz? ¡Elige!|Kopf oder Zahl? Wähle!
HEADS|表|앞|正|FACE|CARA|KOPF
TAILS|裏|뒤|反|PILE|CRUZ|ZAHL
🪙 Heads|🪙 表|🪙 앞면|🪙 正面|🪙 Face|🪙 Cara|🪙 Kopf
✨ Tails|✨ 裏|✨ 뒷면|✨ 反面|✨ Pile|✨ Cruz|✨ Zahl
Flipping the coin...|コインを投げています...|동전을 던지는 중...|正在抛硬币...|Lancer en cours...|Lanzando la moneda...|Münze fliegt...
It's {0}! You WIN! 🎉|{0}！あなたの勝ち！🎉|{0}! 이겼어요! 🎉|是{0}！你赢了！🎉|C'est {0} ! Gagné ! 🎉|¡Salió {0}! ¡Ganaste! 🎉|{0}! Gewonnen! 🎉
It's {0}! You lose~|{0}！はずれ～|{0}! 졌어요~|是{0}！你输了～|C'est {0} ! Perdu~|¡Salió {0}! Perdiste~|{0}! Verloren~
✦  COIN TOSS  ✦|✦  コイントス  ✦|✦  동전 던지기  ✦|✦  抛硬币  ✦|✦  PILE OU FACE  ✦|✦  CARA O CRUZ  ✦|✦  MÜNZWURF  ✦
Close quick bar|バーを閉じる|빠른 도구 닫기|关闭快捷栏|Fermer la barre|Cerrar la barra|Leiste schließen
Could not read any frame from the image.|画像を読み込めませんでした。|이미지에서 프레임을 읽을 수 없습니다.|无法从图像读取任何帧。|Impossible de lire l'image.|No se pudo leer la imagen.|Bild konnte nicht gelesen werden.
Choose a music file|音楽ファイルを選択|음악 파일 선택|选择音乐文件|Choisir une musique|Elegir un archivo de música|Musikdatei auswählen
Could not play music|音楽を再生できません|음악을 재생할 수 없습니다|无法播放音乐|Lecture impossible|No se pudo reproducir|Wiedergabe nicht möglich
Could not open the file:|ファイルを開けません：|파일을 열 수 없습니다:|无法打开文件：|Impossible d'ouvrir le fichier :|No se pudo abrir el archivo:|Datei kann nicht geöffnet werden:
CLICK-THROUGH|クリック透過中|클릭 통과 중|鼠标穿透中|CLIC TRAVERSANT|CLIC A TRAVÉS|DURCHKLICKEN
Normal|通常|보통|正常|Normal|Normal|Normal
Click-through is on. Use the tray icon to turn it off.|クリック透過をオンにしました。トレイから解除できます。|클릭 통과가 켜졌습니다. 트레이에서 끌 수 있습니다.|鼠标穿透已开启，可在托盘图标中关闭。|Clic traversant activé. Désactivez-le via l'icône.|Clic a través activado. Desactívalo desde la bandeja.|Durchklicken ist an. Über das Tray-Symbol ausschalten.
Click-through is off. You can hover, click and drag again.|クリック透過をオフにしました。|클릭 통과가 꺼졌습니다. 다시 클릭할 수 있습니다.|鼠标穿透已关闭，可以正常操作了。|Clic traversant désactivé.|Clic a través desactivado.|Durchklicken ist aus.
New achievement unlocked!|実績を解除しました！|새 업적 달성!|解锁新成就！|Nouveau succès !|¡Nuevo logro!|Neuer Erfolg!
Could not update auto-start|自動起動を設定できません|자동 실행을 변경할 수 없습니다|无法更新开机启动|Impossible de modifier le démarrage auto|No se pudo cambiar el inicio automático|Autostart konnte nicht geändert werden
Windows refused the auto-start registry change.|Windowsがレジストリの変更を拒否しました。|Windows가 레지스트리 변경을 거부했습니다.|Windows 拒绝了注册表更改。|Windows a refusé la modification du registre.|Windows rechazó el cambio en el registro.|Windows hat die Registrierungsänderung abgelehnt.
Auto-start enabled.|自動起動をオンにしました。|자동 실행을 켰습니다.|已开启开机启动。|Démarrage auto activé.|Inicio automático activado.|Autostart aktiviert.
Auto-start disabled.|自動起動をオフにしました。|자동 실행을 껐습니다.|已关闭开机启动。|Démarrage auto désactivé.|Inicio automático desactivado.|Autostart deaktiviert.
Status: off|状態：オフ|상태: 꺼짐|状态：关闭|État : désactivé|Estado: apagado|Status: aus
Time left: {0}|残り：{0}|남은 시간: {0}|剩余：{0}|Restant : {0}|Quedan: {0}|Verbleibend: {0}
First Toss|初めての投げ|첫 던지기|第一次抛掷|Premier lancer|Primer lanzamiento|Erster Wurf
Throw the pet once|ペットを1回投げる|펫을 1번 던지기|抛宠物 1 次|Lancer le compagnon une fois|Lanza la mascota una vez|Einmal werfen
Into Orbit|軌道へ|궤도 진입|送上轨道|En orbite|En órbita|In den Orbit
Throw the pet 25 times|ペットを25回投げる|펫을 25번 던지기|抛宠物 25 次|Lancer 25 fois|Lánzala 25 veces|25-mal werfen
Shaken Up|ゆらゆら|흔들흔들|摇一摇|Secoué|Agitada|Durchgeschüttelt
Make the pet dizzy once|1回目を回させる|1번 어지럽게 하기|让宠物发晕 1 次|Donner le tournis une fois|Maréala una vez|Einmal schwindlig machen
Spin Cycle|ぐるぐる|빙글빙글|天旋地转|Essorage|Centrifugado|Schleudergang
Make the pet dizzy 10 times|10回目を回させる|10번 어지럽게 하기|让宠物发晕 10 次|Donner le tournis 10 fois|Maréala 10 veces|10-mal schwindlig machen
Perfect Corner|完璧な角|완벽한 모서리|完美角落|Coin parfait|Esquina perfecta|Perfekte Ecke
Hit a screen corner in DVD mode|DVDモードで角に当たる|DVD 모드에서 모서리 맞히기|在 DVD 模式撞到角落|Toucher un coin en mode DVD|Toca una esquina en modo DVD|Im DVD-Modus eine Ecke treffen
Lucky Sip|ラッキーな一口|행운의 한 모금|幸运一口|Gorgée chanceuse|Sorbo de suerte|Glücksschluck
Win Glass Roulette 3 times|グラスルーレットに3回勝つ|컵 룰렛 3번 승리|猜杯游戏赢 3 次|Gagner 3 fois à la roulette|Gana 3 veces la ruleta|3-mal beim Roulette gewinnen
Roulette Master|ルーレットの達人|룰렛 달인|猜杯大师|Maître de la roulette|Maestro de la ruleta|Roulette-Meister
Win Glass Roulette 10 times|グラスルーレットに10回勝つ|컵 룰렛 10번 승리|猜杯游戏赢 10 次|Gagner 10 fois à la roulette|Gana 10 veces la ruleta|10-mal beim Roulette gewinnen
Deep Focus|深い集中|깊은 집중|专注时刻|Concentration|Concentración|Tiefer Fokus
Finish one Pomodoro session|ポモドーロを1回完了|뽀모도로 1회 완료|完成 1 个番茄钟|Terminer une session Pomodoro|Completa una sesión Pomodoro|Eine Pomodoro-Sitzung beenden
Thirsty|のどが渇いた|목마름|口渴了|Assoiffé|Sediento|Durstig
Serve 5 drinks|ドリンクを5回出す|음료 5번 대접|招待饮料 5 次|Servir 5 verres|Sirve 5 bebidas|5 Getränke servieren
Bottoms Up|飲み干せ|원샷|一饮而尽|Cul sec|Hasta el fondo|Ex und hopp
Serve 25 drinks|ドリンクを25回出す|음료 25번 대접|招待饮料 25 次|Servir 25 verres|Sirve 25 bebidas|25 Getränke servieren
Poke Master|つつき名人|콕콕 달인|戳戳大师|Roi des chatouilles|Maestro de los toques|Stups-Meister
Poke the pet 50 times|ペットを50回クリック|펫을 50번 클릭|点击宠物 50 次|Cliquer 50 fois|Haz clic 50 veces|50-mal anstupsen
"""


def _parse(data: str) -> Dict[str, Dict[str, str]]:
    table: Dict[str, Dict[str, str]] = {}
    for line in data.splitlines():
        if line:
            english, *rest = line.split("|")
            table[english] = dict(zip(_LANGS, rest, strict=True))
    return table


TABLE = _parse(_DATA)


def text(lang: str, vi: str, en: str, *values: object) -> str:
    """Pick the text for `lang`, falling back to English, and fill in `values`."""
    if lang == "vi":
        chosen = vi
    else:
        chosen = TABLE.get(en, {}).get(lang) or en
    return chosen.format(*values) if values else chosen
