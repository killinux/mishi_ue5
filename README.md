# 蜜室 Mishi — Unreal Engine 5 版

把《Rise of Eros》蜜室（eros mode）的一个场景在 UE5 里重做：游戏自己的模型、动作、声音和房间，
但灯光、材质、镜头按 UE5 的能力重新设计（Lumen 全局光照、虚拟阴影、次表面皮肤、真实镜头景深）。
Unity 版在 `E:\code\othercode\mishi`（GitHub killinux/mishi），它负责把一个场景（体位 × 房间）导出成"切片"。

**只提交代码。** `Import/`（游戏导出物）、`Content/`（导入后的资产）、`out/`、`Saved/` 都不进 git，仅供个人使用。

截至 2027-01-02，本机 Windows 版有 11 个角色、87 个密室和 11 场战斗，含奥莉拉娜的 14 个密室。
可用 `python Tools/check_menu.py --embedded` 核对菜单和关卡配置。剩余工作见 [待办 E 节](docs/todo.md#e-还没做的密室12-27-盘点)。

[蜜室关卡导入与打包原理](docs/room_pipeline.md) 整理了 Unity 导出、历史批处理、UE 关卡构建、菜单注册和 Windows 版验收。只导入角色数据表或衣柜网格不会新增蜜室。

下面列出部分切片和启动方式。

- **Ines（伊娜丝）eros15 × 房间 07**（`eros15_07`）—— 蜜室的一个场景（15 号姿势 = 噬界者的"亲密3"）。
- **伊娜丝 eros06 × 房间 10**（`eros06_10`）—— 蜜室的第二个场景：6 号姿势（时御者的，床上后入），10 号房间是四周书架、地球仪、
  书桌的圆形书房（游戏里叫"场景 11"）。启动：`powershell -File Tools\ue.ps1 play -Slice eros06_10`。
- **伊娜丝 eros04 × 房间 10**（`eros04_10`）—— 4 号姿势（圣誓者的，站立后入：她扶着床头弯腰，他站在身后），同一间书房。
  启动：`powershell -File Tools\ue.ps1 play -Slice eros04_10`。
- **伊娜丝 eros28 × 房间 07**（`eros28_07`）—— 28 号姿势（狱恋者 a12 的；游戏把它放在编号 a14 的蜜室包里）：她弯腰卡在一扇带洞的木墙里，头和胸在墙这边，
  他站在墙那边；木墙是这个姿势自带的道具（见"再加一个蜜室切片"里的"姿势自带的道具"）。
  启动：`powershell -File Tools\ue.ps1 play -Slice eros28_07`。
- **伊娜丝 · 圣狩者 eros11 × 房间 10**（`eros11_10`）—— 最新的服装圣狩者（a13，游戏 12-11 更新）的 11 号姿势：站着，他扶着她的腰，
  她向后仰、双手反握脚踝。它的数据 12-11 才下发，装在 a06 的蜜室包里（`eros_naked_pc_a06`），而且只在下载缓存里（见下面
  "再加一个蜜室切片"）。启动：`powershell -File Tools\ue.ps1 play -Slice eros11_10`。
- **伊娜丝 a08 × 战斗舞台 s01**（`a08_s01`）—— 不是蜜室：金甲巨剑的 a08 站在城堡屋顶的战斗舞台上，
  按钮是她的战斗动作（按游戏的技能时间线复现），为的是把高清盔甲看清楚。见下面"展示切片"一节。
- **伊娜丝 · 审音者 a06 × s01**（`a06_s01`）—— 同样的战斗场面：红旗袍和她的古琴（武器），三个技能是抛琴、踢击、抚琴。
  启动：`powershell -File Tools\ue.ps1 play -Slice a06_s01`。
- **伊娜丝 · 圣狩者 a13 × s01**（`a13_s01`）—— 最新的服装（游戏 12-11 更新，`suit_Ines_13`）：红色圣诞战衣、白毛边长袖、白丝袜，
  一把红金大刀；三个技能都是冰（技能 2 "寒锋破雪"、大招"寒锋制裁"：地面炸出一簇冰晶）。换装：审音者、嫉妒女神、无。
  启动：`powershell -File Tools\ue.ps1 play -Slice a13_s01`。
- **露妃 · 丰收圣女 g05 × s01**（`g05_s01`）—— 悬空坐着的女神：月桂光环、披帛、及地长发；技能是光球、麦苗、麦穗。
  启动：`powershell -File Tools\ue.ps1 play -Slice g05_s01`。
- **琳恩 · 赤血霸王 j08 × s01**（`j08_s01`）—— 蕾丝黑衣、白披布、两件红黑长兵；大招旋身跃起再砸地。
  启动：`powershell -File Tools\ue.ps1 play -Slice j08_s01`。
- **露妃 · 皎绫丽装 g08 × s01**（`g08_s01`）—— 夏日海边：宽檐遮阳帽、蕾丝泳装、披肩、游泳圈；三个技能都是水
  （普攻冲到敌人面前一个水球、技能 2 "汹涌水幕"在敌人那边升起水幕和水球、大招"亮丽谢幕"脚下涌起大片水花）。
  启动：`powershell -File Tools\ue.ps1 play -Slice g08_s01`。
- **天乃宫妃 · 寂静之冕 m02 × s01**（`m02_s01`）—— 身上缠着黑色液体、背后发光的翼膜、头顶一圈黑色触手；技能是黑色液体
  （秽液残舞、畸肉突涌：大招从地上涌出一大团黑液和几条巨大的触手）。启动：`powershell -File Tools\ue.ps1 play -Slice m02_s01`。

## 目录

| 路径 | 内容 |
|---|---|
| `Source/MishiUE/` | C++ 游戏模块（见下表） |
| `Tools/ue.ps1` | 一键：找引擎、编译、导入、运行、出检查图、录巡游片 |
| `Tools/ue_remote.py` | 在**开着的编辑器**里跑一个 Python 脚本（Python Remote Execution） |
| `Tools/import_character.py` | [按角色导入](#按角色导入) Unity 条目数据和本地着装模型 |
| `Tools/import_slice.py` | 导入一个切片：贴图 / 音频 / 身体 + 动作 / 房间 / 材质 / 特效 / 关卡，可只跑其中几步 |
| `Tools/mishi_anim.py` | 动作：Unity 逐帧轨道 → AnimSequence |
| `Tools/mishi_materials.py` | 用代码生成母材质（皮肤 / 眼睛 / 头发 / 睫毛 / 泪 / 房间…）和每个游戏材质的实例 |
| `Tools/mishi_look.py` | 关卡：摆房间、灯光设计、天空、雾、后期；所有"观感"数字都在 `LOOK` 表里 |
| `Tools/shots_lookdev.json` / `tour.json` / `shots_stills.json` | eros15_07 的检查图机位表 / 巡游片分镜表 / 路径追踪定格图机位表 |
| `Tools/shots_<切片>.json` / `tour_<切片>.json` / `stills_<切片>.json` | 某个切片自己的三张表（有就用它，现在有 `a08_s01` 的） |
| `Tools/sheet.py` / `tour_audio.py` | 检查图拼版 / 巡游片的音轨合成 |
| `Tools/install_dlss.py` | 把 NVIDIA 的 DLSS 插件从它的 zip 装进本工程的 `Plugins/`（可选，见"画质选项"） |
| `Tools/hair_upscale.py` | 头发发片贴图 AI 放大 4 倍 -> `Import/_local/hair_x4/`（本地，不进仓库；见"头发"） |
| `Tools/helper_table.py` / `weight_transfer.py` | 换身体：从身体自己的动作学辅助骨怎么跟关节走 / 把另一具身体手肘一带的蒙皮权重搬到一个副本上（见"第五种不同"） |
| `Tools/make_sky_assets.py` | 动态天空的两个素材（云的材质实例、星空）：在开着的编辑器里跑；建关卡时也会建（见"动态天空"） |
| `Tools/bench_table.py` / `shots_bench.json` | 各档画质的帧率：`ue.ps1 bench` 在**同一次运行**里轮流切换并计时；显卡被别的程序分走时也读得出可信的数（见"画质选项"） |
| `Tools/still_noise.py` / `shots_noise.json` | 定住一个姿势连拍 N 帧，量画面自己的闪动和细节（比较抗锯齿 / 降噪方案用） |
| `Tools/check_tracks.py` / `check_parents.py` | 体检：动作轨道里的阶梯、镜像骨骼、手腕错位（导入前，系统 Python）/ 丢了父级的材质实例（编辑器里跑） |
| `Tools/film_scan.py` / `film_jitter.py` / `film_sheet.py` | 成片检查：被挡住的帧 / 帧间跳变 / 拼版 |
| `Tools/package.ps1` | **打包成 exe**：选人菜单 + 所有已导入的场景，输出 `out\package\Windows\MishiUE.exe`（见"打包成 exe"） |
| `Tools/make_menu.py` / `import_menu.py` | 菜单的列表和图片（每个场景一张自己拍的静帧）/ 在编辑器里做菜单关卡 `/Game/Mishi/Maps/Menu` |
| `Tools/fx_deblock.py` | 特效贴图里游戏压缩留下的 4×4 方块：给这样的贴图做一份平滑、放大一倍的副本（`fx\textures_smooth`），导入时用它；`make_showcase.py` 会自动跑 |
| `Tools/film.py` / `film.cmd` | **自己做多机位视频**：选服装和动作，一条命令从分镜到成片（见"自己做一个动作的多机位视频"） |
| `Tools/make_angles_tour.py` / `tour_captions.py` / `film_check.py` | 一个动作的多机位影片：写分镜表（每个机位把动作完整放一遍）/ 把每个镜头的标题写进成片 / 查镜头擦到舞台的帧 |
| `Tools/make_showcase.py` / `mishi_sky.py` | 展示切片：Unity 导出的原始数据 → `slice.json`（含骨骼布料的配置、特效索引）/ 把舞台的天空盒烘焙成一张经纬图 |
| `Tools/mishi_fx.py` | 技能特效的材质：游戏四个粒子着色器的母材质（代码生成）+ 每个游戏材质一个实例 |
| `Config/` | 硬件光追 Lumen + 虚拟阴影、路径追踪、无烘焙光照、手动曝光、TSR 100%、SM6；默认地图和 GameMode；传统 FBX 导入；动画默认 60 fps；Python 远程执行 |

| C++ 类 | 作用 |
|---|---|
| `AMishiCouple` | 一对角色（展示切片里只有她）：部位（part）状态机 = 游戏 Animator 的规则，自动模式，语音 / 部位音效循环 / BGM，旁白，形态键轨道，皮肤的潮红和出汗（随阶段推进），男性三种画法（皮肤 / 游戏的剪影 / 隐藏）；展示切片的**时间线提示**（cues：到某一秒放音效 / 语音 / 震镜头 / 单位冲刺 / 切技能镜头 / 放技能特效） |
| `UMishiAnimInstance` | 不用动画蓝图的双槽播放器：当前片段 + 渐出片段，在 proxy 的 `Evaluate` 里混合；混合完交给骨骼布料 |
| `FMishiSprings` | **骨骼布料**：头发、锁链、裙摆的骨骼链在动画姿势上做弹簧模拟（Magica Cloth 的 Bone Cloth 思路），在动画线程里跑 |
| `FMishiFx` | **技能特效回放**：读 Unity 逐帧烘焙的粒子几何，画进一个程序化网格（每批一个网格段），粒子自带的灯变成真的点光源 |
| `AMishiCameraPawn` | 游戏 Cinemachine 自由视角的复刻（三条轨道、偏航、缩放、目标盒内平移）+ 真实镜头景深（自动对焦到她的眼睛、近距离自动收光圈）+ 不穿墙 + 挡住角色的细物体淡出；展示切片：跟着她的胯走、震动、游戏的技能镜头、跟机补光 |
| `AMishiPlayerController` | 鼠标键盘、Slate 面板；`-MishiShots` 检查图 / `-MishiTour` 逐帧录片 |
| `SMishiHud` | 面板：切片有几个阶段就有几个按钮（蜜室是阶段 1-4，展示切片是带名字的动作）、自动、语音、男性显示 / 画法、音效、潮红、出汗、技能镜头、物理、特效、镜头预设、旁白 |
| `FMishiSlice` | 读 slice.json |
| `AMishiSky` | **动态天空**（战斗展示）：运行时生成天空大气、体积云、太阳 / 月亮、星空，替下场景自己的天空图和太阳，五个时段；见"动态天空" |

## 前提

- **Unreal Engine 5.8**（Epic 启动器安装，`D:\Program Files\Epic Games\UE_5.8`）。
- **VS 2022 Build Tools**：`D:\VS\BuildTools`（MSVC 14.44、Windows 11 SDK 22621、**.NET Framework 4.8 SDK** —— 没有它 UBT 报 "Could not find NetFxSDK"）。
- ffmpeg：`D:\Program Files\ffmpeg\bin\ffmpeg.exe`；系统 Python 带 Pillow（拼版用；UE 自带的 Python 没有 numpy / Pillow）。
- 角色材质数据来自 ripper_tpose 的 HQ 材质缓存 `E:\game_export\RiseOfEros\_meta\_hq_materials`（游戏材质的全部贴图和数值）。

## 按角色导入

在项目根目录运行。中文名、英文名和字母代号都可以。首次使用新代码时先运行 `powershell -File Tools\ue.ps1 build`，让编辑器识别 `FMishiCharacterRow`。

```powershell
python Tools/import_character.py --list
python Tools/import_character.py 奥莉拉娜 --dry-run
python Tools/import_character.py 奥莉拉娜
```

脚本默认做两件事。

1. 从 `../mishi/Assets/Mishi/Generated` 读取该角色的条目标识、服装和场景编号，按完整 ID 关联本地切片及关卡。写入 UE 数据表 `/Game/Mishi/Characters/DT_<代号>`。例如 `Rana` 和 `f` 都对应 `DT_f`，普通和 FM 的同号条目分开保存。来源位置不同可加 `--generated "D:\路径\Assets\Mishi\Generated"`。
2. 检查 `Import/wardrobe_<服装编号>/` 里该角色的着装模型。检查材质缓存后，只为待办项调用 `import_slice.py` 的贴图、骨骼网格和材质步骤。模型已保存且报告有效的会跳过。失败后可重跑同一命令。若主动替换了 FBX，可加 `--force` 重导该角色的服装。

只要数据表可加 `--catalog-only`。只要着装模型可加 `--outfits-only`，此时无需 Unity 目录。`--dry-run` 不启动 UE。正式导入使用无窗口的独立 UE 进程，项目已打开时会停止并提示。失败详情见 `Saved/Logs/MishiUE.log` 和各切片的 `ue_import_report.json`。

数据表分别列出来源、已有切片和已保存的地图。只有来源记录的条目不会成为可玩关卡。此命令不会导出场景、修改关卡或菜单、截图或打包。

## 工作循环

编辑器一直开着（可以随时自己看），脚本通过远程 Python 在里面跑；出图另起一个 `-game` 进程，不占编辑器。

```powershell
cd E:\code\othercode\mishi_ue5
powershell -File Tools\ue.ps1 editor                       # 打开编辑器
python Tools\ue_remote.py Tools\import_slice.py eros15_07 materials level    # 在编辑器里重跑其中几步（全部步骤见下）
powershell -File Tools\ue.ps1 shots -Tag v9                # 检查图 -> Saved\MishiShots\eros15_07_v9\*.png
python Tools\sheet.py Saved\MishiShots\eros15_07_v9        # 拼成 _sheet.jpg
powershell -File Tools\ue.ps1 cpp                          # 改了 C++：存盘关编辑器 -> 编译 -> 重开编辑器
powershell -File Tools\ue.ps1 play                         # 窗口运行，自己操作
powershell -File Tools\ue.ps1 tour -ResX 1920 -ResY 1080   # 巡游片 -> out\eros15_07_tour.mp4（带语音、音效、BGM）；加 -KeepFrames 保留逐帧 BMP（约 16 GB）
powershell -File Tools\ue.ps1 stills                       # 路径追踪定格图 -> out\stills\eros15_07\*.png（2560×1440，每张约 2 分钟）
```

导入步骤：`textures audio bodies room materials level`（不写 = 全部；`--force` 重导）。改了 `mishi_look.py` 的 `LOOK`
只需 `level`，改了母材质（`mishi_materials.py` 的 `VERSION` 加一）只需 `materials level`。

从零开始：先在 Unity 端导出切片（角色和房间分两次跑 —— FBX SDK 在一次运行里建第三个管理器会崩）：

```powershell
cd E:\code\othercode\mishi
.\tools\unity_batch.ps1 -Method Mishi.EditorTools.MishiUeExport.ExportSlice -Name ue_actors -Graphics `
    -Extra '-mishiPosture','suit_Ines_posture_15','-mishiRoom','07','-mishiOut','E:\code\othercode\mishi_ue5\Import','-mishiWhat','actors'
.\tools\unity_batch.ps1 -Method Mishi.EditorTools.MishiUeExport.ExportSlice -Name ue_room -Graphics `
    -Extra '-mishiPosture','suit_Ines_posture_15','-mishiRoom','07','-mishiOut','E:\code\othercode\mishi_ue5\Import','-mishiWhat','room'
cd E:\code\othercode\mishi_ue5
powershell -File Tools\ue.ps1 build ; powershell -File Tools\ue.ps1 import
```

**再加一个蜜室切片**（另一个姿势 × 另一个房间）是同一条路，不用改代码：上面两条命令换成那个姿势和房间
（`suit_<角色>_posture_<N>`：Unity 工程 `Assets/ROE/<服装>/eros_data/<服装>.json` 里列着每套服装的姿势；房间 `01`-`12`、`premium`），
切片的名字是 `eros<N>_<房间>`；然后编辑器开着跑 `python Tools\ue_remote.py Tools\import_slice.py <切片>`（全部步骤，约 2 分钟），
`ue.ps1 shots -Slice <切片>` 出一组检查图，`ue.ps1 play -Slice <切片>` 运行。`eros06_10`、`eros04_10` 就是这样加的
（Unity 导出各 10 分钟；第二个用的是调过灯的房间，除了机位表什么都没改）。
**哪个姿势是哪套服装的**（12-12 查清）：游戏文本表 `ItemName` 的 `suit_<角色>_posture_<N>_name` 是"<服装名> 亲密3"
（文本在 `%USERPROFILE%\AppData\LocalLow\Pinkcore\Rise of Eros\anvil\LOCALIZATION_DATASET`，msgpack）。**蜜室包的编号和服装编号
对不上**：`eros_naked_pc_a14` 装的是 28 号 = 狱恋者（a12），`eros_naked_pc_a08` 装的是 15 号 = 噬界者（a11），圣狩者（a13）的 11 号
在 `eros_naked_pc_a06` 里。伊娜丝：1 智谕者 · 2 逐理者 · 3 福音者 · 4 圣誓者 · 5 洁律者 · 6 时御者 · 7 窜影者 · 8 审音者 · 11 圣狩者 ·
15 噬界者 · 19 夺心者 · 20 嫉妒女神 · 21 探秘者 · 28 狱恋者。姿势放在房间的哪儿看它自己的 `anchor_id`（11 号是家族通用的
`Anchor_a01_0002`，哪个房间都能放；房间里的 `Anchor_a01_statue11` 不是它的）。
**游戏更新后的新包在下载缓存**（`%USERPROFILE%\AppData\LocalLow\Pinkcore\Rise of Eros\AssetBundles`，不在安装目录）：mishi 的
`cab_index.py`（`newest_copies()`）、`stage_bundles.py`、`stage_eros.py`、`ar_load.py` 都取两个目录里**最新的那份**；游戏更新过就重建
索引（`python tools\cab_index.py build _work\cab_index.json`）。新姿势的音效在 `sfx_erosmode_pc_a01_nk_update_2.ab` 这类单独的包里，
`stage_eros.py` 按 `sfx_erosmode_pc_<字母>01_nk*.ab` 收。新姿势的整条路（拆包 → 导入 → `eros_data.py` → Unity `BuildAll` →
导出）：本地脚本 `python _work\scratch\rip_eros_chain.py a06 suit_Ines_posture_11 10`（12-12 跑一遍约 20 分钟；`BuildAll` 要把这个
家族所有的蜜室包一起建——一次构建会先清空这个家族的姿势表，只建一个包，家族就只剩那一个姿势）。
**一个角色有哪些姿势、各是什么样**：Unity 工程的 `python -I tools\pose_survey.py <家族字母>`（a = 伊娜丝）直接从游戏的动作数据里
算每个姿势每一段里她怎么躺、他在她的哪一侧——游戏自带镜头的截图常常只拍到他的背，旁白表又是按序号而不是按姿势号对的，
两样都靠不住。伊娜丝的背后位：4（站立）、5（背后抱起）、6（跪趴）、8（手推车）、28（卡在木墙里，带道具）、
15 和 21（她在上面背对他）。
**姿势自带的道具**（12-12 加的，28 号的木墙 `pc_a01_e28_toy06`：两块不动的网格——门板和她趴着的黑色垫子）：Unity 导出把
**不动的**道具（游戏里没有动作片段的）按游戏的摆法放好——房间里这个姿势的锚点上、和两个人同一个原点——跟房间一起写进
`room.fbx` / `room_instances.json`（摆放的 `path` 以道具名开头），`slice.json` 的 `props` 列出它们。UE 导入把它们放进
`Mishi/Props` 文件夹、打上 `MishiProp` 标签，**相机不躲它们**，和不躲两个人一样：游戏的开场镜头正对她的脸，木墙就在她身后，
而镜头的目标点在墙的另一侧（他那边，离门板中线约 27 cm）——躲墙的话相机会退到他那一侧，开场只看见房间的墙。（StaticMeshActor
默认用网格资源自带的碰撞，要先关掉 `use_default_collision` 再改相机通道，否则存下来读回还是"阻挡"。）会动的道具（有动作片段的）
暂不导出，日志里会说。
要自己动手的只有两处：机位表（`Tools/shots_<切片>.json`——通用那张是给仰卧的姿势配的，趴着的姿势有的机位会钻到床下），
和**房间的灯**（`mishi_look.py` 的 `LOOK_ROOMS`，见"灯光"一节：每个房间烘焙时用的灯不一样）。皮肤包的烘焙图按材质名自动带上。

## 切片里有什么（`Import/<场景>_<房间>/`）

| 文件 | 内容 |
|---|---|
| `female.fbx` / `male.fbx` | 游戏自己的裸身模型，**只有模型**（带形态键），不带动作 |
| `female_anim.json` + `.bin` / `male_anim.*` | 每个片段逐帧（60 fps）每根骨骼的局部位置 / 旋转 / 缩放 |
| `room_meshes.fbx` + `room_instances.json` | 房间里每个不同的网格一次 + 683 处摆放（变换、材质、阴影属性） |
| `room.fbx` | 整个房间（世界坐标），只用来检查坐标换算 |
| `materials.json` | 房间每个材质的全部属性（贴图、平铺、数值、颜色、关键字） |
| `slice.json` | 部位、阶段规则、镜头、形态键轨道、语音、音效、旁白、灯光（含烘焙类型）、渲染设置、后期 |
| `eros_pp.json` | 游戏这个房间的后期体积 |
| `textures/`、`audio/` | 房间贴图、语音（日 / 英）、部位音效、BGM |

## 动作为什么走"轨道"

UE 的两个 FBX 导入器（传统和 Interchange）读 Unity FBX Exporter 写的动作时，**位移全是零**。所以 FBX 只带模型，
动作由 Unity 逐帧采样写成 `<who>_anim.json/.bin`，`mishi_anim.py` 用 `anim.controller` 的 `set_bone_track_keys`
在 UE 里建 AnimSequence。几个要点：

- FBX 里**不能**带 take：否则 UE 会从第一个 take 的第一帧取绑定姿势里没有的骨骼的参考姿势，网格被拉长。
- 片段的根曲线（模型根上绕 X 270°）是 root motion，不应用；Unity 每次采样后把模型根复位。
- 项目设置 `DefaultFrameRate=60`，而且动作资产总是删了重建：按 30 fps 建出来的序列装 60 fps 的奇数帧数据，压缩时断言失败、编辑器崩溃。
- UE 的骨架只能有一个根：Unity 端 `CompleteSkeleton` 把游离的辅助节点挂成最大那个 SMR 的骨骼。
- 形态键不在游戏的片段里（全是 0），来自 `slice.json` 的 `shape_tracks`，`AMishiCouple::ApplyShapes` 每帧设 morph target。

## 坐标换算

Unity 点 `(x, y, z)` 米 → UE `(-x, z, y) × 100` 厘米；四元数 `(x, y, z, w)` → `(-x, z, y, w)`；缩放 `(sx, sz, sy)`。
骨骼局部：位置 `(-x, -y, z) × 100`，四元数 `(-x, -y, z, w)`。UE 把骨骼名里的空格换成 `-`（`Bip001-Head`）；
她的骨架是 `Bip001`，他的是 `Bip000`。头骨的轴：**-Y 朝脸外，+X 朝头顶**。
每次建关卡都拿摆好的房间和整体导入的 `room.fbx` 比包围盒（`space_check`）；现在 6 个面里 5 个差 < 0.1 cm，
剩下一个面差 57 cm 是 `room.fbx` 里少一个物体，不是换算问题。

## 材质（`mishi_materials.py`，母材质用代码生成）

| 母材质 | 要点 |
|---|---|
| `M_Mishi_Skin` | Subsurface Profile（Burley，双高光叶）；游戏的 MGAC：G 光泽、B AO；自己画的细纹 + 毛孔（见下"皮肤和头发的近景"）；`MPC_Mishi` 的 Wet / Flush 驱动出汗（汗膜 + 汗珠）和潮红 |
| `M_Mishi_Eye` | 按游戏 Pinkcore/Heros/Eye 的公式重建：巩膜 / 虹膜、视差、角膜缘、眼睑遮蔽；Clear Coat 做角膜高光。男性的眼球（槽 `MaleEyes`）也用它 |
| `M_Mishi_Hair` | 发片：Default Lit + 各向异性（高光横跨发丝成一条带，游戏的偏移噪声图让每缕头发的带子高低不一），时间抖动的软边（TSR 解成半透明），阴影只由发束的实心部分投 |
| `M_Mishi_Lash` / `M_Mishi_Tears` | 睫毛眉毛（逐像素受光的半透明）/ 下眼睑的泪线（只有高光） |
| `M_Mishi_Lit` / `_Masked` / `_Glass` | 房间：平铺、MGA、自发光；都带逐物体的"镜头淡出"（见下）；一律双面（光追需要，见"踩过的坑"） |
| `M_Mishi_Flat` / `_Hidden` | 游戏的剪影 / 还没移植的 Effect 层 |

Unity 材质颜色是 sRGB，转成线性；HDR 自发光保持线性。法线贴图翻转绿色通道；遮罩贴图线性。

**游戏里半透明的衣物**（12-12 用户："智谕者的衣服太黑了"）：游戏把渔网、丝袜、蕾丝、头纱、镜片画成 alpha 混合（材质的
`_Surface` 1），不做 alpha 测试。盔甲母材质原来只在 alpha 测试打开时才按 alpha 挖空——这些层就成了实心的，智谕者整件渔网衣变成
黑亮的一片（网眼里本来就是深色）。衣柜里的服装（Blender 导出）同样：blend 把它们存成 "hashed"，`wardrobe_export.py` 当成按一半裁切，
新娘的白丝袜成了实心。现在两个母材质（`M_Mishi_Armor`、`M_Mishi_Masked`）都有 `Dither`：每帧按 alpha 和一张随帧移动的噪声保留像素
（和头发的软边一样），抗锯齿把几帧平均成半透明；阴影那一遍按一半裁切（不闪）。打开与否只看游戏自己的材质数据
（`mishi_materials.game_surface`：去掉衣柜的 `@<服装>` 后缀按名字查 `_hq_materials`），新导入的自动设置；已经导入的用
`python Tools\ue_remote.py Tools\armor_dither.py` 一次补上（12-12：33 个半透明、236 个实心）。
母材质必须勾上 SkeletalMesh + MorphTargets 的 usage，否则 `-game` 里画成灰色默认材质。

### 皮肤和头发的近景（`mishi_materials.py` 的 `SKIN_LOOK` / `HAIR_LOOK`）

样张：`out\skin_hair_samples\`（四张前后对比）。数值都在这两个字典里，改完 `import_slice.py <切片> materials` 重建实例即可
（动了母材质的图才需要改 `VERSION`）。

- **细纹和毛孔**。游戏只有一张 256 px 的细节法线（`pc_common_detailskin`，一张细胞网），裸体的身体（平铺 120）和脸（平铺 70）用，
  穿盔甲的那套皮肤和男性身体没有；它只在掠射的高光里看得见，脸上比身上细一倍。现在所有皮肤统一用自己画的
  `Tools/textures/skin_detail.png`（`python Tools/make_skin_detail.py`，1024 px 无缝：R G = 细纹的法线 xy——皮肤是一张细沟围着
  小块的网；B A = 毛孔的法线 xy）。平铺数 = 这块材质 1 个 UV 单位在身上是多少厘米 ÷ `tile_cm`：`Tools/mishi_fbx.py` 直接读 FBX
  算（纯 Python，UE 的 Python 也能跑；身体 150 cm、脸 41 cm），所以脸上和大腿上的毛孔一样大。脸以毛孔为主、身体以细纹为主
  （`lines` / `pores`）；沟和孔的壁让高光变暗变糙（`cavity`）、颜色略深（`shade`）；强弱在身上不均匀（`patches`）。
  **尺寸是放大过的**：真实的皮肤小块只有半毫米，镜头在半米外时一个像素就是 0.2 mm，按真实尺寸画只会让整片高光变暗、什么也看不出，
  所以一格是 1.25 mm（`tile_cm` 6）。柔光下本来就含蓄，阳光、高光和出汗时明显。
- **换成真实皮肤的微法线（本地，可选）**。别的游戏的皮肤包（比如给 HoneySelect 2 做的 Hanmen NEXT-GEN：8K 的身体微法线、4K 的脸）
  是按那个游戏的身体 / 脸的 UV 画的，**不能直接贴到 ROE 的身体上**（`out\skin_hair_samples\06_*.jpg`：两套 UV 排法完全不同），
  但它的微细节本身可以借来：`Tools/make_skin_tile.py` 从法线贴图上均匀的一块（背、脸颊）裁一个方块，只留细的部分
  （身体的起伏在低频里），首尾交叉淡化成无缝平铺块，写到 `Import/_local/skin_detail.png`（R G = 身体，B A = 脸）和
  `skin_detail.json`（每个区域一格是多少厘米、用哪一层）。`Import/_local/` 里有这一对时导入脚本用它代替程序画的那张
  （日志 `T_Mishi_SkinDetail: the local ...`），删掉再跑一次 materials 就换回来。**这类贴图是别人的作品（多半是付费的）：只在本机用，
  `Import/` 不进仓库。** 源图用 UnityPy 从 zipmod 的 .unity3d 里导成 PNG（`Texture2D.image.save`）；Unity 的 DXT5nm 法线 x 在 A、y 在 G
  （`--body-layout ag`），普通的在 R G。

  ```powershell
  python Tools\make_skin_tile.py --body cf_nextgen_body_base_n.png --body-box 2304,1280,1536 --body-layout ag --body-mm 0.2 `
      --face cf_nextgen_head_00_00_n.png --face-box 2440,1900,768 --face-layout rg --face-mm 0.087 --face-repeat 2 --scale 2
  python Tools\ue_remote.py Tools\import_slice.py eros15_07 materials
  ```

  `--*-mm` 是源图一个像素在它自己的身体上是多少毫米（8K 身体图约 0.2，4K 脸图约 0.087），`--scale 2` 是比真实尺寸放大一倍——
  真实尺寸的纹理比画面分辨率还细，和程序版一样要放大才看得见。对比见 `05_*.jpg`：阳光下的高光里是不规则的真实纹理，
  不再是蜂窝格；柔光下三种几乎没有差别（法线层面的细节在柔光里本来就看不出）。
  包里另外还有按 HS2 身体画的整身出汗图（汗流 + 汗珠）、血管图、厚度图、8K 肤色——这些要先把两个身体的表面对应起来、
  把贴图烘到 ROE 的 UV 上才能用（没做）。
- **整身搬运：把别的身体的皮肤包烘进 ROE 的 UV（v0.2，`Tools/skin_transfer/`，本地，可选）**。平铺块只借到"纹理的样子"，
  皮肤包真正的内容——跟着身体走向的微法线、整身的汗流和水珠、血管、厚度、肤色里的细腻色斑——都钉在它自己身体的 UV 上。
  做法是把那个身体"贴"到 ROE 的身体上，然后对 ROE 贴图的每个像素问一句"你在那个身体的哪一点"：

  ```powershell
  # 0. 源：HS2 的底模（ripper_tpose 的 scripts\honeyselect2）和皮肤包的贴图（Hanmen NEXT-GEN：两个下载的 zip）
  python E:\code\othercode\ripper_tpose\scripts\honeyselect2\export_model.py --body female --head 0 --no-preview --out _work\hs2
  python -I Tools\skin_transfer\pack_export.py "<Skin Textures v1.2.zip>" "<Shaders 415 Beta.zip>"          # -> _work\hs2\pack\*.png
  $B = "D:\Program Files\blender-3.6.15-windows-x64\blender.exe"
  & $B -b --factory-startup _work\hs2\bodies\body_female\body_female.blend --python Tools\skin_transfer\hs2_dump.py -- _work\hs2\body_female.npz
  # 1. 配准：HS2 的身体和头贴到目标身体上（--skin：目标里算皮肤的材质）
  & $B -b --factory-startup --python Tools\skin_transfer\fit.py -- _work\hs2\body_female.npz Import\a08_s01\female.fbx _work\hs2\fit_a08.npz --skin pc_a08_hd_skin,pc_a_nk_face
  # 2. 对应：目标材质贴图的每个像素 -> 皮肤包身体上的 UV（身体 8K，脸 4K）
  & $B -b --factory-startup --python Tools\skin_transfer\correspond.py -- _work\hs2\body_female.npz _work\hs2\fit_a08.npz Import\a08_s01\female.fbx pc_a08_hd_skin 8192 _work\hs2\corr_a08_pc_a08_hd_skin_8192.npz
  & $B -b --factory-startup --python Tools\skin_transfer\correspond.py -- _work\hs2\body_female.npz _work\hs2\fit_a08.npz Import\a08_s01\female.fbx pc_a_nk_face 4096 _work\hs2\corr_a08_pc_a_nk_face_4096.npz
  # 3. 烘焙 -> Import\_local\skin\<材质>_hm_{n,c,w,wn}.png；4. 导入（编辑器开着）
  python Tools\skin_transfer\bake.py _work\hs2\corr_a08_pc_a08_hd_skin_8192.npz pc_a08_hd_skin
  python Tools\skin_transfer\bake.py _work\hs2\corr_a08_pc_a_nk_face_4096.npz pc_a_nk_face
  python Tools\ue_remote.py Tools\import_slice.py a08_s01 materials
  # 蜜室切片的裸体身体：同样三步（fit 不写 --skin 就是 pc_a01_nk_body + pc_a_nk_face），身体烘焙带 --own；
  # 脸要用这个身体自己的配准再烘一套，放进 on_<身体的材质>\（见下"一个身体一次配准"）
  & $B -b --factory-startup --python Tools\skin_transfer\fit.py -- _work\hs2\body_female.npz Import\eros15_07\female.fbx _work\hs2\fit_nude.npz
  & $B -b --factory-startup --python Tools\skin_transfer\correspond.py -- _work\hs2\body_female.npz _work\hs2\fit_nude.npz Import\eros15_07\female.fbx pc_a01_nk_body 8192 _work\hs2\corr_nude_pc_a01_nk_body_8192.npz
  & $B -b --factory-startup --python Tools\skin_transfer\correspond.py -- _work\hs2\body_female.npz _work\hs2\fit_nude.npz Import\eros15_07\female.fbx pc_a_nk_face 4096 _work\hs2\corr_nude_pc_a_nk_face_4096.npz
  python Tools\skin_transfer\bake.py _work\hs2\corr_nude_pc_a01_nk_body_8192.npz pc_a01_nk_body --own E:\game_export\RiseOfEros\_meta\_hq_materials\textures\pc_a01_nk_body_rgbx_Albedo.png --uv-cm 150.5
  python Tools\skin_transfer\bake.py _work\hs2\corr_nude_pc_a_nk_face_4096.npz pc_a_nk_face --out Import\_local\skin\on_pc_a01_nk_body
  python Tools\ue_remote.py Tools\import_slice.py eros15_07 materials
  # 男性身体（材质槽 MaleBody = 游戏的 pc_a00_nk_body，头和身体在同一张图上）：HS2 的男性底模，fit 带 --pose，bake 带 --set male
  python E:\code\othercode\ripper_tpose\scripts\honeyselect2\export_model.py --body male --head 0 --no-preview --out _work\hs2
  & $B -b --factory-startup _work\hs2\bodies\body_male\body_male.blend --python Tools\skin_transfer\hs2_dump.py -- _work\hs2\body_male.npz
  & $B -b --factory-startup --python Tools\skin_transfer\fit.py -- _work\hs2\body_male.npz Import\eros04_10\male.fbx _work\hs2\fit_male.npz --skin MaleBody --pose --iterations 14
  & $B -b --factory-startup --python Tools\skin_transfer\correspond.py -- _work\hs2\body_male.npz _work\hs2\fit_male.npz Import\eros04_10\male.fbx MaleBody 8192 _work\hs2\corr_male_MaleBody_8192.npz
  python Tools\skin_transfer\bake.py _work\hs2\corr_male_MaleBody_8192.npz pc_a00_nk_body --set male --own E:\game_export\RiseOfEros\_meta\_hq_materials\textures\pc_a00_nk_body_rgbx_Albedo.png --uv-cm 180.8
  python Tools\ue_remote.py Tools\import_slice.py eros04_10 materials        # 每个有他的切片各跑一次（图是同一套）
  # 审音者（a06_s01）：皮肤材质 pc_a06_hd_skin（和旗袍共用一张图集，只烘皮肤的三角面），脸按这个身体的配准另烘一套。
  # 五步合计约 9 分钟：配准 37 秒，两次对应 2 + 2.5 分钟，两次烘焙 3 分钟
  & $B -b --factory-startup --python Tools\skin_transfer\fit.py -- _work\hs2\body_female.npz Import\a06_s01\female.fbx _work\hs2\fit_a06.npz --skin pc_a06_hd_skin,pc_a_nk_face
  & $B -b --factory-startup --python Tools\skin_transfer\correspond.py -- _work\hs2\body_female.npz _work\hs2\fit_a06.npz Import\a06_s01\female.fbx pc_a06_hd_skin 8192 _work\hs2\corr_a06_pc_a06_hd_skin_8192.npz
  & $B -b --factory-startup --python Tools\skin_transfer\correspond.py -- _work\hs2\body_female.npz _work\hs2\fit_a06.npz Import\a06_s01\female.fbx pc_a_nk_face 4096 _work\hs2\corr_a06_pc_a_nk_face_4096.npz
  python Tools\skin_transfer\bake.py _work\hs2\corr_a06_pc_a06_hd_skin_8192.npz pc_a06_hd_skin
  python Tools\skin_transfer\bake.py _work\hs2\corr_a06_pc_a_nk_face_4096.npz pc_a_nk_face --out Import\_local\skin\on_pc_a06_hd_skin
  python Tools\ue_remote.py Tools\import_slice.py a06_s01 materials
  ```

  **一个身体一次配准。** 脸的材质 `pc_a_nk_face` 每个身体都用，但它的烘焙图取决于"整个身体那次配准"：同一张脸换一个身体就是
  另一次配准，拿错了在脖子接缝两侧读到的是皮肤包上相距 3.5 mm 的两点（水珠在接缝处被切成两半）。所以某个身体专用的图放在
  `Import\_local\skin\on_<那个身体的材质>\`，导入时优先于公共的那套，并且得到自己的实例 `MI_<材质>_on_<身体>`
  （现在：`pc_a_nk_face` 公共那套来自 a08 的配准，`on_pc_a01_nk_body\` 那套来自裸体身体的配准，接缝两侧相差 0.57 mm）。

  - **配准**（`fit.py`）：两个身体都是 T 姿、朝向相同。先用两套骨架里"同一个地方"的骨骼做地标（髋、膝、肩、肘、每个指节；
    以及长在特征上的骨骼：乳头、嘴角、上下唇、鼻翼、眼球、眉头眉尾），求一个把每个地标送到对应位置、其余地方尽量平滑的
    空间变形（径向基函数）；**脊柱的关节不用**——两套骨架切脊柱的高度不一样，用了肚子会整体错位 11 cm。然后让表面贴上去：
    每个顶点找目标上朝向相同的最近点，位移在网格上平滑后再走，十轮，平滑逐轮减弱。目标只露出一部分皮肤（盔甲）时，
    落在碎片边缘上的最近点不算（否则边缘外的皮肤会被挤到边上）。结果：两层皮肤相距中位数 0.2 mm。
  - **对应**（`correspond.py`）：把目标的三角形画进它的 UV 方格（像素 -> 空间里的一点和朝向），再用 Blender 的 BVH 查贴好的
    源网格上朝向相同的最近点，换成源的 UV。8K 有 3350 万个皮肤像素，约 3.5 分钟。
  - **烘焙**（`bake.py`）：`_n` 微法线——源法线图减去它平滑的部分（身体的大起伏留给 ROE 自己的法线图），x、y 从源 UV 的方向
    **转到**目标 UV 的方向（两套 UV 在皮肤上的走向不同；转角取"源 UV 沿目标 UV 怎么变"最近的旋转，一边是另一边的镜像时取镜像）；
    `_c` RGB 肤色的细节（源肤色除以它自己的模糊：毛孔、细色斑；嘴唇、鼻孔这类"它的身体的特征"按中尺度对比度去掉，
    幅度限制在 ±12 %），A 光泽的细节；`_w` R 汗流、G 水珠 / 湿斑、B 血管、A 厚度；`_wn` 汗流和水珠的法线。
    两层皮肤相距超过 1.2 cm 的像素（耳朵里面、指甲）保持中性。每块 UV 岛的内容向外补 64 像素（`pad`）——否则贴图过滤和 mip
    在岛的边界上读到的是外面的中性值：水面的高度在边界上"掉下去"，在水的法线图里就是一圈斜坡，出汗时沿每条 UV 接缝一条亮线。
    `--own <目标材质自己的肤色图>`：目标自己画了特征的地方（乳晕、肚脐、阴毛、私处）不套皮肤包的微法线、肤色、光泽和血管，
    边缘柔和过渡：那里的皮肤是给另一个身体的特征画的，会偏开几毫米；皮肤包自己画了特征的地方，身体的微法线同样不取。汗照常。
    "特征"的判定是**比周围几厘米的皮肤**更红或更暗（`--uv-cm` 给出贴图一个单位在身上是多少厘米，用来定"周围"3.5 cm 和
    边缘 7 mm），小于 0.2 cm² 的碎点丢掉；整块都红的岛（身体内侧，周围没有皮肤可比）按红度本身算。膝盖、脚底的红晕是缓变的，
    不算特征。同时写出 `<材质>_hm_m.png`（这些部位的遮罩）：皮肤材质在这里**保留游戏自己的细节法线、不铺平铺纹理**——
    平铺纹理是"哪儿都不是"的皮肤，铺在乳晕上被拉成一排梳齿，游戏自己的细节图在那里是乳晕的颗粒。`--only-own` 只重写这张遮罩。
    裸体身体要带这个参数烘（a08 露出的皮肤没有这些部位，脸不带——嘴唇的纹理对得上，留着）。
  - **材质**（`SKIN_LOOK["baked"]`）：微法线按源的 2 倍强度叠在 ROE 法线上（按 1 倍在半米外和没有一样——比像素细的起伏会被
    平均掉），平铺块留 0.7 作为"放大的颗粒"；肤色细节 ×1.5、光泽细节 ×1.0、血管 0.3、厚度让薄的地方多透一点光；出汗时
    水珠从最湿的地方先出现，湿度过 0.55 后汗流才出来，原来均匀的小汗珠减半。
  - **坑**：包里默认的身体肤色图带痣，第一次烘出来她胯上多了一颗——肤色细节改用包里的 NoMoles 那张；Blender 3.6 的 FBX 导入器读不了
    Unity 导出的带蒙皮的 FBX（`link_hierarchy` 里 KeyError），所以 `mishi_fbx.meshes()` 自己读网格、UV、蒙皮和绑定姿势；
    Unity 导出的 cluster `Transform` 是"网格到骨骼"，网格的绑定位置是 `Transform × TransformLink`；8K 的 BC7 贴图编辑器要压一两分钟，
    期间 Python 里查到的尺寸是 32×32 的占位图。
    "特征"第一版的判定是"比全身肤色的中位数红多少"：这个身体的乳晕红 0.10-0.15、膝盖的红晕 0.08-0.12、脚底到 0.19——
    分不开，结果乳晕只标了一半、膝盖上一片碎点。要看的是和周围的反差，不是绝对的红。
    在已有的贴图资产上重新导入，编辑器会往 `Saved\Crashes` 写两份 ensure 报告（`!bIsAReimport`）——不是崩溃，导入照常完成。
  - **检查过的**（男性隐藏后的近景，原版 / v0.1 / v0.2，干和湿；样张在 `out\skin_v0.2_room\`）：身体自己的特征上没有第二圈、
    接缝或错位；脖子接缝修后还剩一条淡线——**原版自己就有**（两块材质在接缝处的遮蔽值 0.64 / 0.75 和细节法线的密度都不一样，
    出汗的高光把它显出来），没有动。脸的贴图比身体密 3.7 倍而水的法线是按像素算的，所以同样的水珠在脸上比在身上扁——也没有动。
  - **男性身体**（11-28，用户："把男人也加上吧"；样张 `out\him_skin_sweat\`）。同一套流程，不同的地方：
    - 包里给男性的只有身体：微法线 `cm_nextgen_body_base_n`（8K，普通法线图，x 在 R）、`SSA_male_body`（**RGB 是他的肤色图**，
      A 是血管）、`thickness_body_male`；没有光泽图（保持中性），没有头部的微法线和肤色。HS2 男女底模的 UV 布局是同一套
      （身体重合 0.99，头 0.996），所以按女性布局画的两张汗图对他同样适用——头部就只拿汗和厚度，其余中性。
    - **姿势**（`fit.py --pose`）：ROE 的男性绑定时手臂下垂 50°，HS2 的是 T 姿。只靠"把地标送到对应位置"的空间变形，
      手臂的关节下去了、粗细却留在原地——一条被压扁的手臂。所以先把源身体摆成目标的姿势：四肢的每根骨骼按父子顺序转到
      目标同名骨骼的方向（`CHAINS`），皮肤按它自己的权重跟着走（线性蒙皮），然后才是地标和表面贴合。ROE 男性的骨架叫 Bip000、
      每根手指两节、脸上没有骨骼：39 对地标。结果：两层皮肤相距中位数 0.35 mm。
    - **微法线切得更细**（`PACK_MALE` 的 `relief_cells` 256 = 6 mm，女性是 48 = 3 cm）：他的法线图上布满肌肉的棱线，按 3 cm 切
      会把"包里那个身体的肌肉"带过来，叠在 ROE 男性自己的肌肉旁边成重影；6 mm 只留毛孔和细褶。
    - 结果：8K 里 65 % 是皮肤（身体 81.7 % / 头 18.3 %），相距中位数 0.56 mm；微法线的坡度 rms 0.12 / 0.14（女性 0.075——男性的
      皮肤本来就粗一些，干燥时看着自然，没有减）。他自己画的特征（乳头、肚脐、眉毛、嘴唇、头发）照旧保留；包里身体的肚脐
      落在他肚脐下方 3 cm，在肤色细节里只剩 1 %，看不出。
    - **他的眼球**见"踩过的坑"：它们和皮肤在同一个材质槽里，第一次对应因此整个作废。
  - 贴图都是别人的作品：只在本机（`Import/_local/`、`_work/` 不进仓库）。
- **四档皮肤，运行时切换**（`AMishiCouple::SkinVersion`，键 N / 面板"皮肤" / 机位表 `skin`）：**3 = v0.3** 在 v0.2 之上把
  **肤色**也换成真实的（见下一条；材质有这张图的话，没有的材质和 v0.2 一样）；**2 = v0.2** 皮肤包烘进来的
  贴图（材质有的话）+ 减弱的平铺纹理 + 包里的汗流水珠；**1 = v0.1** 只有平铺的细纹毛孔和均匀小汗珠；**0 = 原版** 游戏自己的细节法线、
  没有汗珠（汗膜和潮红还在）。材质里是 `MPC_Mishi` 的三个开关 `SkinColour` / `SkinBaked` / `SkinRelief`，实例里同时存着各档的数值
  （`BakedTone`、`BakedTile`、`BakedBeads`、`ReliefOn`、游戏的 `DetailStrength`），所以切换不用重建任何东西。对比图也这样拍：同一个
  机位表里写 `"skin": 3` / `2` / `1` / `0`。
- **v0.3 真实肤色（12-13 样本，用户："人物皮肤颜色还能再想办法真实一点么"；`Tools/skin_transfer/tone.py`，本地，可选）**。
  - 量出来的问题（贴图 × `_BaseColor`，只算皮肤的像素，CIELAB D65）：她的裸身 **L\* 82.5、a\* 20.0、b\* 15.1**（色相 37°：粉），
    脸 L\* 83.2、a\* 12.9、b\* 14.4。真人用分光光度计量的（Xiao et al. 2017, *Skin Research and Technology* 23(1) 21-29，202 个中国人）：
    手臂内侧 L\* 60.9（SD 3.4）a\* 7.0 b\* 15.0，脸颊 58.9 / 11.4 / 14.2，额头 56.4 / 11.7 / 16.3。也就是游戏的皮肤**亮了 20 多个 L\***
    （反射率 0.60 对 0.30），**身体红了将近 3 倍**，而且**脸比身体白、比身体不红**——真人正好相反。ROE 男性（L\* 65.8 a\* 18.6 b\* 16.7）
    和色卡的"浅肤色"块（65.7 / 13.7 / 16.9）倒很接近真人。
  - 做法：不是整张图乘一个系数（脸本来就比身体白、不红，同一个系数会把脸变成黄绿灰色），而是**换掉厘米以上的颜色**：
    `T` = 皮肤包照片里的皮肤在每个像素对应的位置（`correspond.py` 的对应表）——膝盖、指节、脚底、耳朵、鼻子、脸颊更红，晒不到的地方更白；
    它的色调用一个系数挪到目标（身体中位数 L\* 71、a\* 9.5、b\* 15：手臂内侧的明度 +3 SD、它的色相；包的头部另一个系数到 L\* 69.5、
    a\* 11.5、b\* 15：量到的脸颊、额头的红度）。`L` = 游戏自己的颜色。两者都在 1.5 cm 的范围里求平均（材质 UV 里的高斯），
    不算游戏自己画的特征（`bake.py` 的 `own_marks`：乳晕、肚脐、嘴唇、眼妆、头皮的灰）、不算包里自己的特征（它的嘴唇、乳头、眼睛）、
    不算根本不是肤色的地方（脸贴图上头发底下的深灰——那里系数是 1，保持游戏的颜色）。系数 = `T / L`，存成
    `<材质>_hm_t.png`（1024，线性，128 = 1）。材质里 **游戏的颜色 × 系数**：1.5 cm 以上是包里照片的颜色（调过色），以下是游戏自己的画——
    乳晕、嘴唇这些按它们和周围皮肤的对比照旧保留。
  - 结果：身体 L\* 82.5 → **71.5**、a\* 20.0 → **8.9**、b\* 15.1 → 15.2（色相 37° → 60°），像素的范围 L\* 65-77、a\* 5-15、b\* 12-18
    （量到的中国人皮肤：a\* 3-18、b\* 9-21）；脸 L\* 83.2 → 71.8、a\* 12.9 → 9.7（脸的材质还包着脖子和上胸，脸本身更红一些）。
    一个身体 + 它的脸 20 秒。样张 `out\skin_v0.3_room\`（eros11_10：v0.2 / v0.3 / v0.3 + 曝光 +0.5 EV）。
  - 命令（裸身和它的脸；对应表是 v0.2 时做好的）：
    ```powershell
    python Tools\skin_transfer\tone.py _work\hs2\corr_nude_pc_a01_nk_body_8192.npz pc_a01_nk_body E:\game_export\RiseOfEros\_meta\_hq_materials\textures\pc_a01_nk_body_rgbx_Albedo.png --uv-cm 150.5 --base 0.988,0.996,1.0
    python Tools\skin_transfer\tone.py _work\hs2\corr_nude_pc_a_nk_face_4096.npz pc_a_nk_face E:\game_export\RiseOfEros\_meta\_hq_materials\textures\pc_a_nk_face_rgbx_Albedo.png --uv-cm 41 --base 0.99,0.996,1.0 --out Import\_local\skin\on_pc_a01_nk_body
    python Tools\ue_remote.py Tools\import_slice.py eros11_10 materials        # 实例是各蜜室切片共用的
    ```
    `--target` / `--face-target`（L\*,a\*,b\*）换目标；`--sigma-cm` 换"多大以上的颜色换成包里的"；`--preview <目录>` 写贴图的前后对比。
  - **所有皮肤**（用户 12-13："所有的皮肤都加个这个v0.3吧"）：`python Tools\skin_transfer\tone_all.py`——四个角色的裸身、脸、
    全部服装的皮肤（57 个材质）和男性，每个角色保留她自己肤色特点的一半；菲欧娜（洛奇英雄传的贴图本来就是真实肤色）和牙齿不动。
    改了什么、每个角色的目标、踩过的坑（换装 FBX 大 100 倍、4 张脸借同角色的对应、头皮）见 **`docs/skin_v0.3.md`**。
  - 次表面散射的 `SSP_Mishi_Skin` 没动（它的 `surface_albedo` 0.90 / 0.66 / 0.58 是按原来的亮皮肤定的；只影响散射的半径形状，不影响颜色）。
- **出汗**。场景的湿度 `MPC_Mishi.Wet`（0-1）先是一层**汗膜**：粗糙度降到 `WetRoughness` 0.3、颜色暗 8 %、细纹被填平一半多；
  然后是**汗珠**：`Tools/textures/sweat.png`（`python Tools/make_sweat.py`：R G = 汗珠的法线，B = 汗珠在哪，A = 这颗汗珠在多大的湿度
  出现）—— 湿度越高冒出来的越多，小的先出、大的后出，直径 0.5-2.3 mm（`sweat_tile_cm` 8），3 m 外只剩汗膜的光泽；
  身上的分布不均匀（一片多一片少）。脸上的汗珠量是身体的 0.75（`sweat`）。
- **潮红**：和 Unity 版一样（`RoeSkin.shader`）——满值时颜色 ×(1.07, 0.92, 0.90)，全身略偏暖偏红。
- **谁来推**：蜜室切片按阶段走（潮红 0.1 / 0.35 / 0.6 / 0.9，汗 0 / 0.2 / 0.45 / 0.8，4 秒缓入，`B` 键 / 面板开关）；展示切片不随阶段变。
  机位表可以直接指定：`"wet": 0.8`、`"flush": 0.9` 从这个机位起定住，`-1` 还给阶段。
- **带汗 / 无汗两个版本**（`AMishiCouple::bSweat`，键 `G` / 面板“出汗：开 / 关” / 机位表 `"sweat": false`）：`B` 是潮红和汗一起关，
  `G` 只关汗——湿度 0.6 秒内退到 0 并一直留在 0（汗膜、汗珠、汗流都跟着湿度走，所以一起没有），潮红继续按阶段走；
  再开，汗按当前阶段 4 秒缓入。机位表里定住的 `wet` 优先于这个开关（对比图用得着）。
- **头发高光**。Unreal 的各向异性为正时高光**沿** Tangent 拉长；给的 Tangent 是发丝方向，所以数值必须是负的（`anisotropy` -0.7）
  高光才横跨发丝成一条带。粗糙度 0.5 时带子的宽度和游戏自己的 Kajiya-Kay（幂 15）差不多。游戏的 `_ShiftNoiseMap`
  （沿发丝的条纹噪声）让法线沿发丝前后倾一点（`shift_noise`），每缕头发的高光位置不同，带子是参差的而不是一条直线。
  在房间的柔光里几乎没有高光可言，区别主要在阳光下（展示切片）。
- **开销**：v0.1（细纹、汗、头发）同一时刻前后各测一次（1080p DLAA，蜜室房间）45.2 / 44.6 / 47.8 fps → 45.5 / 45.5 / 47.3 fps，
  量不出差别。v0.2 的烘焙图：三档皮肤是同一个着色器换了几个数，按 N 切换量不出任何东西，所以把皮肤母材质
  **带着这些图 / 不带 / 再带着**各构建一次来测（`import_slice.py <切片> materials --no-baked` 不带：没有这五张图的采样，也没有
  由它们算出的东西；再导入一次不带这个参数就恢复）。出汗 0.8、每个机位三轮，当时显卡同时被别的程序占着，所以数值整体偏低，
  但三次构建受到的占用相同：全景 25.3 / 24.3 / 24.7，脸 23.3 / 22.4 / 22.0，胸口 16.6 / 15.8 / 16.0，腹部 18.1 / 17.9 / 17.5 fps——
  差别在机器自身的漂移之内。**真正花钱的是出汗的皮肤占满画面**：同一轮里同样的机位，干 26.7 / 25.0 / 21.4 / 21.5，
  湿 25.2 / 22.1 / 16.2 / 18.3（胸口近景 -24 %）——那是 v0.1 就有的汗膜（粗糙度 0.3 的高光反射），不是这些图。
  定住的画面连拍 8 帧量闪动（`still_noise.py`，1080p DLAA）：三档皮肤、干湿都一样（房间 0.8-1.1，阳光下 0.7-0.9）。

## 灯光（`mishi_look.py`）

游戏把房间的灯几乎全烘焙了（只有一盏平行光是实时的，打在角色上）。这里全部是实时灯 + Lumen：

- **太阳** = 游戏烘焙的窗光（平行光，3.0，仰角 46°）。它是房间里唯一的硬光，给地板和床单留下窗格和床架的影子。
- **主光** = 游戏的实时平行光（1.3，仰角 22°）。再放一个太阳会被墙挡住、还会让所有影子成双，
  所以它变成一块柔光箱（1.8 × 1.4 m 面光），立在窗和床之间、离角色 3 m。
- 天花板下的天空面板、两盏床补光、吊灯、蜡烛、台灯：都是真的灯，照亮来自它们的位置。
- **光照通道**：太阳的强度是主光的 2.7 倍，直射到皮肤上就是一块死白。两具身体只在通道 1 上；
  太阳只照通道 0（房间），另有一盏同方向、30% 强度的"皮肤太阳"只照通道 1。房间的影子照样落在身上。
  其他灯两个通道都照。
- 天空球 + 实时捕获的天光、指数高度雾 + 体积雾（窗口的光柱）、无界后期体积（手动曝光、bloom、暗角、色差）。

URP 灯光强度 × π = UE 的 lux / candela（URP 的漫反射没有 1/π）。

**每个房间自己的数**（`LOOK_ROOMS`，按 slice.json 的 `room`）。上面那张表是在 07 号房间调的——有窗、有游戏烘焙的太阳。
别的房间烘焙时用的灯不一样，照搬就不对：

- **10 号（圆形书房）没有窗光**：游戏用一整片天花板下的圆盘"天空光"（半径 7.3 m，朝下，烘焙）、一片朝上打亮穹顶的、
  和四十盏小灯把它照亮。按 07 号给面光的份额（十分之一：那里靠太阳的反弹填满房间）书房是个黑洞（全景画面平均亮度 25，
  07 号是 80；游戏自己的画面两间是 109 和 127）。改了三处才对：
  1. Unity 的 **Disc 灯**把半径放在 `area_size` 的第一个数里（第二个数是矩形留下的旧值）——换成等面积的方形面光；
  2. 面光的**照射范围从面光中心算**：13 m 宽的面光、10 m 的范围，光还没到墙就衰减完了——范围加上面光的半宽；
  3. 圆盘嵌在天花板的雕花**里面**（比雕花下沿高 6 cm）：游戏的烘焙不在乎（光线穿过单面网格的背面），这里房间网格一律双面，
     光只从中间漏下来——`panel_drop` 把朝下的面光降 30 cm。
  然后 `panel_scale` ×4.2、`lamp_scale` ×2.5：全景平均亮度 65-80，和 07 号同一水平；1080p DLAA 45-49 fps（44 盏灯，和 07 号相当）。

## 硬件光追和路径追踪

项目打开了硬件光追（`r.RayTracing`），Lumen 的光线打在真实的三角形上 —— 包括两具身体，软件 Lumen（距离场 + 表面缓存）
根本看不见它们。Lumen 的档位在 `LOOK["lumen_ray_lighting"]`，下面是 RTX 4090 笔记本、1600×900、100% 渲染分辨率下量到的：

| 档位 | 帧率 | 说明 |
|---|---|---|
| 软件 Lumen | 46 | 间接光偏亮（同一块墙的画面亮度 89，路径追踪基准 68）；它看到的场景只是一团粗糙的距离场 |
| `surface_cache` | 65 | 光线命中处从表面缓存取光照；身体没有表面缓存，只起遮挡作用 |
| `reflections`（默认） | 51 | 反射在命中处自己算光照：身体会出现在反射里 |
| `hit` | 45 | 间接光也在命中处算：皮肤的颜色会映到旁边的床单上 |

后三档的亮度都和路径追踪基准对得上（同一机位：墙 64–74 对 68，皮肤 187–190 对 186）。

**路径追踪定格图**：机位表里给一个机位加 `"pt": 400`（每像素采样数）。到了拍摄时刻，两具身体和镜头停住
（不再推进动作、形态键、蒙皮），切到路径追踪，每帧累积一个采样，采满后降噪（NNE 降噪器，引擎自带）再存图。
路径追踪里是真的次表面散射、真的面光源软阴影、发光球真的照亮周围、真的景深。它的雾会把光在路上削弱
（光栅化的雾只加辉光不减光），所以拍摄时加 0.3 档曝光（`pt_ev`）。`"hold": 秒数` 是不用路径追踪的定格：
身体停住，让 Lumen 和时域超分在静止画面上收敛。名字以 `_` 开头的机位不存图，只用来推进场景（按阶段键、等过渡）。

## 镜头

- **景深**：全画幅传感器、由视场角算出的焦距、f/2。对焦点跟着她的眼睛（画面里有脸时），否则是轨道目标。
  景深随距离平方缩小 —— 半米处 f/2 只有几毫米清晰 —— 所以近距离自动收光圈，保证 16 cm 的纵深清晰。
- **不穿墙**：从目标向镜头打一条射线（房间网格用自身三角面做碰撞），墙、床头板、床垫挡住时镜头收到它前面
  （立刻收进、慢慢退回）。
- **细物体淡出**：床柱、栏杆、灯杆这类"细长"的物体（自身包围盒的中间边 < 50 cm）不推镜头；
  从镜头到两具身体的头 / 胸 / 胯 / 膝 / 脚 / 手各打一条视线，被哪个细物体挡住，那个物体就抖动淡出
  （材质读逐物体的 custom primitive data），它的影子和反弹光保留。保持 1.2 秒，身体动的时候不会闪。
  贴着镜头的细物体也淡出（镜头周围 45 cm 内，`NearFadeRadius`），不管它挡没挡住人。
- **镜头是个球，不是一个点**：不穿墙那条射线很细，缓慢横移的镜头可以绕到一块床板端头的后面而射线还从它旁边一寸处穿过——
  床板又黑又虚地盖住三分之一个画面，直到射线碰上它、镜头才猛地跳到前面（巡游片 p1_side 里有四分之一秒，`film_jitter.py`
  查出来的：帧间差 27）。现在最后 45 cm 路程上再推一个半径 12 cm 的球（`LensClearance` / `LensReach`），球碰到什么镜头就停在它前面。
  镜头还是会"跳"到前面（只是不再先被挡住），所以分镜的横移方向要避开这种位置：p1_side 的 drift 从 -3 改成 +3。
  查是什么东西贴着镜头：进程加 `-MishiCamDebug`，日志里每 3 帧一行 `camdebug`（镜头位置、最近的 8 个网格和尺寸）。

## 检查图和巡游片

`-MishiShots=<json>` 是一张机位表，每个机位可以：按一个阶段键（`phase`）、跳到部位的某一秒（`at`）、
绕游戏的目标转（`yaw` / `y` / `zoom`）或绕她的一根骨骼（`bone` + `from` 骨骼轴方向 + `distance`；
`up` = 画面的上方向也按骨骼轴，躺着的脸也是正的）、慢慢运动（`drift` 度/秒、`rise`、`dolly`、`push` 厘米/秒）、
跑一条控制台命令（`cmd`，做对照实验用）、切换男性画法（`his_style`）、显示面板（`hud`）、
换画质（`upscale`: tsr / dlaa / quality / balanced / performance，`rr`: 光线重建开或关——和面板按钮走同一条路）、
开关展示切片的弹簧 / 技能特效 / UR 光环（`springs`、`fx`: true / false，`aura`: 0 关 / 1 战斗 / 2 常开）、
定住出汗和潮红的程度（`wet`、`flush`: 0-1，-1 还给阶段）、出汗开关（`sweat`: true / false）、换皮肤版本（`skin`: 2 / 1 / 0，见下）、
特写（`closeup`: 1 脸 / 2 胸 / 0 关，之后的 `yaw` / `y` / `zoom` 就绕那根骨骼转）。
`delay`: N —— 机位开始 N 秒后才按它的 `phase`（一个机位里先站姿、再放动作，见"一个动作的多机位影片"）；`shake`: 镜头震动的倍数
（从这个机位起，1 = 游戏的）。
带 `hold`（秒）的机位先把场景定住再拍；再带 `series`: N 就把定住的姿势连拍 N 帧（`<名字>_00.png` …）。
每次运行还在图片旁边写一份 `timing.json`：每个机位跑了多少帧、用了多久、每一帧的耗时，以及引擎自己的四块秒表
（游戏线程 / 渲染线程 / RHI 线程 / 显卡，就是 `stat unit` 显示的那几个数）。
不带 `-MishiTour` 时每个机位存一张图；带上就逐帧存，机位表就是分镜表。
录片时游戏没有声音设备，但把"哪一帧开始放哪个声音"写进 `timeline.json`，`tour_audio.py` 据此用 ffmpeg
合成和游戏里一样的音轨（语音被下一句打断、部位音效循环到下一段、BGM 垫底）。
`ue.ps1 tour` 的选项：`-Fps 60`（默认 30。动作片段和烘焙的特效本来是 60 帧的，按 30 录等于隔一帧丢一帧，快动作用 60）；
`-Lufs -16`（整条音轨用一个增益提到这个响度，超过 −1 dBFS 的几个峰——命中声的一两毫秒——由限幅器压住。按游戏自己的音量
混出来约 −21 LUFS，在电脑上放偏小。原来增益只提到最响的峰碰 −1 dBFS 为止，a08 的片子因此停在 −19 LUFS，比 a06 小 3 dB）；
分镜表里 `"voice": false` 的机位不放语音，音效照放（有的服装把台词当技能音效放，文件名 `vo_...` 的音效也算语音：琳恩 j08）。帧率写在 `timeline.json` 的 `fps` 里，后面的工具都读它。

成片的三个检查（系统 Python，要 numpy / Pillow；录完后 `Saved\MishiTour\<切片>\timeline.json` 还在，逐帧图已删，所以都从 mp4 里读）：

```powershell
python Tools\film_scan.py   out\a08_s01_tour.mp4 Saved\MishiTour\a08_s01\timeline.json            # 镜头前有东西挡住的帧（柱子、墙）
python Tools\film_jitter.py out\a08_s01_tour.mp4 Saved\MishiTour\a08_s01\timeline.json [镜头名 ...]  # 帧间差：saw 大 = 有东西隔几帧跳一下
python Tools\film_sheet.py  out\a08_s01_tour.mp4 Saved\MishiTour\a08_s01\timeline.json sheet.jpg --per-shot 3 s1_ s2_ s3_   # 某些镜头的拼版
```

## 展示切片：伊娜丝 a08 × 战斗舞台 s01（`a08_s01`）

```powershell
# Unity 端：角色和舞台各跑一次（模型来自 Assets/RoeFighter/Generated/a08，动作表和技能时间线来自 Assets/ROE）
cd E:\code\othercode\mishi
.\tools\unity_batch.ps1 -Method Mishi.EditorTools.MishiUeExport.ExportShowcase -Name ue_show_actors -Graphics `
    -Extra '-mishiChar','a08','-mishiStage','s01','-mishiOut','E:\code\othercode\mishi_ue5\Import','-mishiWhat','actors'
.\tools\unity_batch.ps1 -Method Mishi.EditorTools.MishiUeExport.ExportShowcase -Name ue_show_room -Graphics `
    -Extra '-mishiChar','a08','-mishiStage','s01','-mishiOut','E:\code\othercode\mishi_ue5\Import','-mishiWhat','room'
# 技能特效：逐帧烘焙（60 fps，目标在她正前方 6 m）-> Import\a08_s01\fx
.\tools\unity_batch.ps1 -Method Mishi.EditorTools.MishiUeExport.ExportEffects -Name ue_fx -Graphics `
    -Extra '-mishiChar','a08','-mishiStage','s01','-mishiOut','E:\code\othercode\mishi_ue5\Import','-mishiFxFps','60','-mishiTarget','6'
# UE 端
cd E:\code\othercode\mishi_ue5
python Tools\make_showcase.py Import\a08_s01                 # showcase.json + skill_sheet.json (+ fx\fx.json) -> slice.json，烘焙天空（--no-sky 跳过烘焙）
python Tools\ue_remote.py Tools\import_slice.py a08_s01      # 编辑器要开着；只重做特效材质：... a08_s01 effects level
powershell -File Tools\ue.ps1 play   -Slice a08_s01          # 窗口运行，自己操作
powershell -File Tools\ue.ps1 shots  -Slice a08_s01 -Tag x   # 检查图（Tools\shots_a08_s01.json）
powershell -File Tools\ue.ps1 tour   -Slice a08_s01 -ResX 1920 -ResY 1080   # 影片 -> out\a08_s01_tour.mp4（Tools\tour_a08_s01.json）
powershell -File Tools\ue.ps1 stills -Slice a08_s01          # 路径追踪定格图 -> out\stills\a08_s01（Tools\stills_a08_s01.json）
# 带特效的动作定格（Lumen 实时画面，离屏 4K；路径追踪里没有特效）-> out\stills\a08_s01_fx
powershell -File Tools\ue.ps1 stills -Slice a08_s01 -Tag fx -Shots Tools\stills_a08_s01_fx.json -ResX 3840 -ResY 2160
# 特效检查图（三个技能 24 个时刻）
powershell -File Tools\ue.ps1 shots  -Slice a08_s01 -Tag fx -Shots Tools\shots_a08_s01_fx.json
```

**再加一个展示切片**（11-28 用户："把inase的审音者的战斗场面也做出来"、"还有丰收女神的" → `a06_s01`、`g05_s01`）。服装的中文名在
游戏的 `BattleSuitName` 表里（`suit_Ines_6_name` = 审音者；编号 N 就是模型 a0N；"丰收女神"在表里叫"丰收圣女" = `suit_Luf_5` = g05）。
Unity 工程里已经有这套服装（`Assets\ROE\<id>`、`Assets\RoeFighter\Generated\<id>`、清单里有它）的，直接走上面三条导出命令
（`-mishiChar <id>`），然后：

```powershell
python Tools\make_showcase.py Import\<id>_s01            # slice.json + 天空（同一个舞台再做一遍也行，--no-sky 跳过）
python Tools\make_showcase_shots.py Import\<id>_s01      # 没有手写机位表的切片：按 slice.json 写出 Tools\shots_<切片>.json 和 _fx.json（每个技能的命中时刻）
python Tools\ue_remote.py Tools\import_slice.py <id>_s01
powershell -File Tools\ue.ps1 shots -Slice <id>_s01 -Tag look
powershell -File Tools\ue.ps1 shots -Slice <id>_s01 -Tag fx -Shots Tools\shots_<id>_s01_fx.json
```

Unity 工程里**还没有**的服装（a06、j08 就是）先从游戏安装目录还原，步骤是 `roe_fighter_unity2` 的 README"加一个角色的步骤"，工具在
`mishi\tools` 里都有（都在 PowerShell 里跑；`import_*.py` 要等 Unity 没在运行时再跑）：

```powershell
cd E:\code\othercode\mishi
python tools\cab_index.py build _work\cab_index.json                 # 游戏更新过就重建（约一分钟）
python tools\stage_bundles.py _work\bundles_a06 a06                  # 这套服装的 49 个包
Start-Process E:\tools\AssetRipper_1.3.14\AssetRipper.GUI.Free.exe -ArgumentList '--headless','--port','5599','--log-path','E:\code\othercode\mishi\_work\assetripper.log' -WindowStyle Hidden
python tools\rip.py --bundles _work\bundles_a06 --out _work\ripped_a06 --log _work\assetripper.log
mkdir _work\bundles_skills_a06; copy "<游戏包目录>\gameplay_prefab_suit_ines_6.ab" _work\bundles_skills_a06\
python tools\rip.py --bundles _work\bundles_skills_a06 --out _work\ripped_skills_a06 --log _work\assetripper.log   # 拉进 832 个依赖包，约 5 分钟
python tools\import_ripped.py --src _work\ripped_a06\ExportedProject\Assets
python tools\import_skills.py suit_ines_6 --src _work\ripped_skills_a06\ExportedProject\Assets    # 约 12 分钟（要扫一遍整个 Assets\ROE）
python tools\skill_sheet.py suit_ines_6 a06
python tools\roe_showcase.py a06                                                                   # 展示姿势的两句语音
.\tools\unity_batch.ps1 -Method RoeFighter.EditorTools.RoeFighterBuilder.BuildAll -Graphics -Extra '-roeChars','a06'
```

这一串（Unity 没开着的时候）也可以一条命令跑完：`python _work\scratch\rip_outfit_chain.py j08 suit_lynn_8`（本地脚本，不在仓库里；
它自己开、关 AssetRipper）。之后和上面一样导出。这几个切片遇到并修掉的：

- **伊娜丝 · 圣狩者（a13，12-12 用户："这个新inase的战斗展示也做一下"）**：她的包**只在下载缓存里**（12-11 更新），
  安装目录没有——`cab_index.py` / `stage_bundles.py` / `ar_load.py` 现在取两个目录里最新的那份（见"再加一个蜜室切片"里
  "游戏更新后的新包在下载缓存"），`rip_outfit_chain.py` 的技能预制体也一样。整条路：拆包 3 分钟（技能预制体拉进 1039 个包）、
  `import_skills` 9 分钟、Unity `BuildAll` + 人物导出 5 分钟、舞台 + 特效 2 分钟、UE 导入 5 分钟。她没有 UR 姿态（9 个按钮）。
  技能 1 起手时地上那片**彩虹色的薄膜**是游戏自己的：地裂材质 `suit_Ines_13_groundcrack06_UVNe_UM` 的底图就是一张全息彩虹纹理
  （`buff_shieldIV_1_noise01`），粒子透明度 27%，蓝色菲涅尔边光（贴地的低机位看得最亮）——不是导出的错。
  界面截图里出现过引擎的黄字"[VSM] Non-Nanite Marking Job Queue overflow"（Development 包也会显示）：`DefaultEngine.ini`
  加了 `r.Shadow.Virtual.AllowScreenOverflowMessages=0`，阴影照常画，只是不再打这行字。
- **琳恩 · 赤血霸王（j08，11-29 用户："再做一个赤雪霸王 琳恩的"；游戏里叫"赤血霸王"，`suit_Lynn_8`，琳恩的模型是 j 开头的）**：
  游戏把她两个互动动作的片段名拼错成 `recat_01` / `recat_02`，按名字找 `react_01` 找不到，切片原来只有 7 个按钮——
  `make_showcase.py` 的 `CLIP_ALIASES` 认这两个错名。她没有 UR 姿态。前片（`Skirt_L_01` / `Skirt_R_01`，921 个共用顶点）按一片布解算。
  游戏材质缓存（`E:\game_export\RiseOfEros\_meta\_hq_materials`）里没有 j08：导入时警告"no game material data"，角色贴图
  全部用切片自己 `textures\` 里 Unity 导出的那份，看下来材质都对。
- **天乃宫妃 · 寂静之冕（m02，11-29 用户："寂静之冕这个角色也复现一下战斗场面和出厂动画，这个应该是有液体效果的"）**：
  Unity 工程里本来就有她，从 `BuildAll` 起导出即可。她"互动"两个片段也拼错成 `recat_01/02`。
  - **会动的网格特效**：她大招里的触手不是粒子，是一个蒙皮网格（`FX_skill03`），由特效自己的 Timeline 让它长出来、卷动
    （`FX_H_suit_Amano_2_skill03_hit_Timeline_2_all` 放置若干个 `..._Timeline_1`）。Unity 的特效导出原来只烘焙粒子，
    这类特效整个被跳过。现在 `MishiUeEffects.cs`（mishi 工程）：一个名字只对应"只有 Timeline / 网格"的预制体时也收下，
    每帧按特效自己的时间把它的 Timeline `Evaluate` 一下，把它当时显示的每个网格（蒙皮的先 `BakeMesh`）按"三角形汤"写进
    烘焙文件。触手用的是她自己的材质（低模的 `pc_m02_ld_body2`）：`make_showcase.py` 的 `fx_material_name()` 和
    `mishi_fx.py` 让这样的批次直接用角色自己的材质实例（高模的那个），所以触手是有光照、有高光的黑色液体。
  - 游戏的 `Particles/Unlit` 着色器不用 `_Emissive`（材质里残留着别的着色器的值）：原来照加，她的水滴成了实心的橙红
    圆片；现在只有开了 `_EMISSION` 才用 `_EmissionColor`（审音者也有一个材质受影响，重新导入特效后生效）。
  - **黑色液体是纯黑**（11-29 用户："继续修吧"）：她的液体贴图本身就是黑底配紫色纹路（`suit_Amano_2_obj04_2`：大半接近 0，
    纹路约 0.45 sRGB），紫色水珠也是暗紫。游戏把特效不发光的那部分颜色（贴图 × 粒子颜色）原样显示；我们这里它和整个场景
    一样过曝光，展示场景的曝光是 2^-1.1，暗色再落进色调曲线的趾部，就成了纯黑。`mishi_fx.FX_LOOK_SLICE` 给 m02 的特效把
    这部分颜色乘回 2^1.1，发光部分同时除回去（所以已经调好的发光不变）。现在是带纹路的深紫（比 Unity 的参考图暗一些、偏蓝
    一点：那张图没有色调曲线，"电影"画风的暗部也偏冷）。其他角色的特效没动，要统一时把她们的场景名加进同一个表、重新导入特效。
  - **技能 1 / 2 的"紫纹平面"**不是材质的问题：这两招她会潜进黑液，胯部沉到舞台下面几米，自由镜头跟着她的胯也下去了 ——
    看到的是地上那片黑液贴片的背面，和天空球在舞台下面的云。现在镜头跟随的高度最低到"胯贴地"（`MishiCameraPawn.cpp`），
    镜头留在舞台上，看着她潜下去的那滩液体。
- **露妃 · 皎绫丽装（g08，11-29 用户："再做个rouffe的皎绫丽装吧"，从水系招式调研里挑的；`suit_Luf_8`）**：同样从游戏还原。
  她的"互动 1"片段在游戏里叫 `reac_t01`（`CLIP_ALIASES` 也认它）。技能 2 "汹涌水幕"的时间线 8.2 秒，但看得见的水只有
  0.75 秒脚下的水花和 0.9 – 1.9 秒敌人那边（她前方 6 m）悬在半空的水幕和水球。
  看过成片以后改的三处（11-29 用户："效果再看看还有哪些可以优化的" → "先做1-3"；对照 `out\g08_s01\04_修正前后.jpg`）：
  1. **头发**：游戏给她的发色本来就深（`_BaseColor` 0.54 / 0.41 / 0.41），游戏里看起来是棕色，靠的是头发着色器里两道很宽的
     Kajiya-Kay 高光：按高光色着色，权重 0.5 ×（1 − 底色）——越深的头发越亮。Unreal 的头发没有这一项，所以几乎是黑的。现在
     导入时按游戏的数值（`_PrimarySpecularColor` / `_PrimaryShrink`、次高光同理）算出这两道高光在各个角度上的平均值，
     作为 `SheenColor` 折进头发的颜色（`mishi_materials.hair_sheen()`，母材质版本 22）。g08 头发的颜色因此和游戏立绘里
     一致（线性 0.17 / 0.08 / 0.06，立绘 0.20 / 0.09 / 0.07）。帽檐的阴影里仍然偏暗：这个舞台是低调的电影光，
     阴影里本来就暗。
     （我先前说"头发材质丢了三张贴图"是看错了：Unity 导出里确实只有一张，但导入用的是游戏材质缓存里的定义，四张都在。）
     其它切片的头发要等下次重新导入材质才会带上这一项：a06 / a08 的银发只亮约 5 %，g05 / j08 的数值来自 Unity 导出，还没算过。
  2. **帽子的两条丝带**：没有任何动作片段给它们关键帧，以前直直挂着。现在是一类骨骼布料 `hat`（`Hat_bow tie04-05`、
     `06-07`；两条丝带共同挂着的蝴蝶结 `tie00` 不参与，`without_knots()`），碰撞体是头、颈、胸和新加的左右上臂。
  3. **大招近景水花里的方格**：游戏的特效遮罩只有 128 – 256 px，又是块压缩的，解出来的 PNG 带着 4×4 的方块；水花贴到
     镜头前时一个方块有 20 – 30 px 宽。`fx_deblock.py` 找出方块明显的贴图（g08 的 46 张里 17 张），做一份放大一倍、
     模糊掉块边的副本；特效贴图也一律按 BC7 导入（以前是 DXT，会再压出一层方块）。其它切片要 `--force` 重新导入特效才生效。

- g05 的骨架**没有 `Root` 节点**，两足骨架直接挂在模型根上，导出器原来找不到模型根（`ExportActor` 现在两种都认）。
- a06 的武器（古琴 `wp_a_06`）的贴图不在游戏材质缓存里（缓存只导出它自己用到的材质的贴图）——`import_slice.py` 找不到时
  改用切片自己 `textures\` 里 Unity 导出的那份（AssetRipper 的 PNG，法线图是普通 RGB，和缓存的 `__nrm` 副本一样）。
- a06 有一个特效材质用的是游戏的 UI 粒子着色器（`Pinkcore/UIParticles/Default`），工程里没有对应的：指到普通粒子着色器上
  （`mishi\tools\import_ripped.py` 的 `SHADER_MAP` 里也加了）。
- 天空见"踩过的坑"：同一个编辑器里连着导入两个展示切片，前一个的天空会变黑。
- MutateDistortion 自己的"折射背后画面"那一部分原来没画（纯扭曲的 `Distortion` 材质一直在画）。带 `_DistortNormalMap` 且
  `_ScreenDistortStrength` > 0 的材质现在用母材质 `M_Mishi_FxMutateScreen`，按游戏着色器的写法：贴图没盖住的地方透出被法线图
  推开的背后画面（`rgb = lerp(背后的画面, 颜色, 贴图的 alpha)`，不透明度只取粒子颜色的 alpha）。a06 的大招里是
  `suit_Ines_6_obj_4` 一个材质——命中点处原来是一块发白的方片；g05 有 11 个带屏幕法线图的，其中 6 个强度不为 0（0.1 – 0.25），
  11-29 重新导入后也换了；a08 没有这种材质。

**动作**（面板上 9 或 10 个按钮，数字键 1-9、0）：战斗站姿、展示、互动 1 / 2、技能 1 / 2、大招、受击、倒下，
UR 的服装（g04、g05、a06，a08 没有）还有第十个"UR 姿态"（片段 `idle_ur01`）。一次性动作播完回到
站姿或展示姿势；"自动"按一张表轮流播。`slice.json` 的 `kind` 是 `showcase`，没有男性，阶段就是按钮。

**只看人**（面板"只看人"、键 `O`、控制台 / 机位表 `cmd`：`MishiOnlyPeople 1 / 0`；11-29 用户："加一个隐藏场景只看人的按钮"）：
场地或房间的模型和雾都藏起来（也不再挡镜头），身后换成摄影棚式的灰色背景（`/Game/Mishi/Materials/M_Mishi_Studio`，
下暗上亮，乘了曝光的倒数，所以哪个场景里都是同一种灰）。人身上的光不变：灯都开着，天空球留在背景后面，
天光照旧实时采它（背景不是 "Is Sky"，不进那次采集）。蜜室里一样能用（床也藏起来了）。再按一次全部回来。

**换场地**（面板"场地：<名字>"、键 `L`、控制台 / 机位表 `cmd`：`MishiStage 0 / 1 / 2`；11-29 用户："24周年庆和26周年庆的两个场景都复刻下来吧，让战斗场面可以换这几个场景"）：
只在战斗展示里有。0 = 场景自己的场地，往后是单独导入的场地关卡 `/Game/Mishi/Maps/stage_<id>`（12-05 起游戏的 6 个战斗场地都有了：
`e24_anni_s01` 2024 周年庆、`e26_anni_s01` 2026 周年庆、`e23_steel_s02` 宫殿舞厅、`l002_s01` 废墟竞技场、`l003_s03` 白色花园，
加上各展示切片自己的 `s01` 城堡屋顶；按钮只列出确实有关卡的）。新场地以流式关卡加载在她的站位（关卡原点 = 游戏里的站位），
加载出来以后才把原场地的模型、灯、天光、雾、后期体积收起来，所以切换时没有空白帧；切回 0 全部还原。换场地前先关掉"只看人"。
每个场地有一个转角（`MishiPlayerController.cpp` 的 `StageNames`）：游戏的战斗镜头对着宫殿，我们的展示镜头对着她的脸，
五个导入的场地都转 180°，宫殿才在她身后（12-05 检查图确认）。
宫殿舞厅和废墟竞技场的天空盒材质没有贴图（游戏里背景全是墙），`make_showcase.py` 就不烘焙天空：镜头转到开阔的那一侧会看到一片
纯色底，默认机位看不到。

再导一个场地（Unity 工程里跑，角色随便哪个，只要房间）：

```powershell
# Unity：导出场地 -> Import\m02_<s>，改名成 Import\stage_<s>（在同一个 PowerShell 里调用，数组参数才不会被拆开）
. E:\code\othercode\mishi\tools\unity_batch.ps1 -Method Mishi.EditorTools.MishiUeExport.ExportShowcase -Graphics -Extra @('-mishiChar','m02','-mishiStage','<s>','-mishiOut','E:\code\othercode\mishi_ue5\Import','-mishiWhat','room')
python Tools\make_showcase.py Import\stage_<s> --stage
powershell -File _work\scratch\import_new_slice.ps1 -Slice stage_<s> -Steps "textures room materials level"
# 检查：机位表里 {"cmd": "MishiStage 1", "seconds": 6, ...}（等它流式加载完），看站位、灯光、天空、朝向
```

然后在 `StageNames` 里给它定转角，重新编译。

**时间线**：游戏每个技能是一条 Timeline。`make_showcase.py` 把它变成每个部位的 cues，`AMishiCouple::FireCues` 到点执行：

| cue | 做什么 |
|---|---|
| `sfx` / `voice` | 技能自己的音效（播到完）/ 语音（日 / 英，被下一句打断） |
| `shake` | 命中时震镜头（幅度、时长、频率来自游戏的 Cinemachine impulse） |
| `move` | **单位的位移**：`attack` = 0.2 秒冲到目标前 1 m（目标 = 舞台敌方第一个站位，她正前方 6 m），`return` = 回原位。动作片段是配合这个位移做的 —— 片段里她往回退的量正好是单位往前冲的量；不做位移她会在原地向后滑 2.4 m |
| `camera` | **游戏的技能镜头**：挂在单位身后 4.27 m、高 1.42 m 的虚拟相机，视场角 40°，跟着冲刺走。面板"技能镜头"打开时技能期间切过去（默认关：自由镜头更适合看盔甲）。大招在游戏里没有自己的镜头，这里给了同一个 |
| `fx` | **技能特效**：从这个部位的第 0 秒开始回放烘焙好的那一段（见下）。UR 光环不是 cue：它是循环的，按部位亮灭（见下） |
| `hit` | 命中时刻（没有用到：命中特效已经在烘焙里） |

技能的编排是给"身后的技能镜头"看的：她冲到敌人面前，然后**转身朝镜头**定格（技能 1 的 1.0–2.0 秒和 3.0–3.8 秒、
大招的 3.2–3.8 秒）。所以从正面的自由镜头看，这几个定格是背影；影片和定格图的机位是按每个姿势的朝向摆的。
技能 1 里巨剑会分成两把，技能 2 把剑扔出去再接住 —— 武器骨骼 `Point007_L/R` 直接挂在根上，自己有动作。

**自由镜头跟人**：轨道中心跟着她的胯（`Bip001`）走，水平全跟、起跳只跟一半、原地晃动不跟，滞后 0.22 秒；
往下最多跟到"胯贴地"（m02 潜进黑液时胯在舞台下几米，镜头原来跟到了地板下面）。
近景的清晰纵深放宽到 36 cm（一块肩甲从前沿到后沿都清楚）。

**一个动作的多机位影片**（11-28 用户："审音者的大招，多个角度帮我做个视频"；11-29 看过第一版："看看效果还有哪些可优化的" → "全做"。
成片 `out\a06_s01\05_审音者_大招_多机位_第二版.mp4`，68 秒，1080p 60 帧）：同一个动作从 10 个机位各完整放一遍 ——
正面全景、右前方、右侧、背面、左侧、低机位、高机位俯拍、上半身近景（从左前上方越过古琴）、腰臀近景（左后方）、环绕 ——
带游戏的语音、音效和 BGM，左下角标机位名。

```powershell
python Tools\make_angles_tour.py Import\a06_s01          # 分镜表 -> Tools\tour_a06_s01_angles.json（默认大招；--action skill1 换动作，--only 只留几个机位）
# 先录一版小样核对构图（离屏，约 3 分钟），每个机位 6 帧拼成一张图看
powershell -File Tools\ue.ps1 tour -Slice a06_s01 -Shots Tools\tour_a06_s01_angles.json -Tag angles_preview -ResX 960 -ResY 540 -Fps 60
python Tools\film_sheet.py out\a06_s01_tour_angles_preview.mp4 Saved\MishiTour\a06_s01\timeline.json sheet.jpg --per-shot 6
# 正片（1080p 60 帧，约 7 分钟；逐帧图临时占 25 GB）-> out\a06_s01_tour_angles.mp4（没有字的版本），再写机位名、加淡入淡出
powershell -File Tools\ue.ps1 tour -Slice a06_s01 -Shots Tools\tour_a06_s01_angles.json -Tag angles -ResX 1920 -ResY 1080 -Fps 60 -Lufs -16
python Tools\tour_captions.py out\a06_s01_tour_angles.mp4 Saved\MishiTour\a06_s01\timeline.json Tools\tour_a06_s01_angles.json `
    out\a06_s01\05_审音者_大招_多机位_第二版.mp4 --title "伊娜丝 · 审音者 · 大招" --fade-in 0.4 --fade-out 1.0
```

- **一个机位 = 一个镜头**：先 0.6 秒站姿（`delay`），再按动作，结尾再留 0.4 秒站姿。第一版是切镜头的那一帧就按动作，0.13 秒人已经
  起跳，来不及认新角度。不能用"一个站姿镜头 + 一个同机位的动作镜头"：那是第二次"切"，画面的时间累积（抗锯齿、Lumen）
  在一个静止的画面中间被清掉一次。
- **yaw 的方向**（相对自由镜头的默认朝向）：15 是正面，往大走依次是她的右侧（105）、背面（195）、左侧（285）。
  哪边是哪边、近景框到哪里，都是先看小样定的。右前方用 40：到 60 时立在她右手边的古琴把人挡住。
- **每段自己的曝光和震动**：背面那段镜头朝向舞台背光的一侧（画面平均亮度 0.16，别的段 0.35），加 0.8 档；腰臀近景加 0.5 档
  （机位表里是 `"cmd": "r.ExposureOffset x"`——每个机位都要写，0 也写，否则沿用上一个的；`shake` 同理）。命中时的镜头震动
  是按游戏的远机位定的幅度，近景里把整幅画面甩糊：现在震动随镜头到目标的距离缩小（`ShakeFullDistance`，3.3 m 以内成比例），
  近景再乘 0.6。
- **环绕不是整圈**：从左后方（250）经右侧绕到左前方，290°。她左边 4 米就是舞台边缘（一道栏杆和它前面的一根柱子），镜头扫过去时
  柱子会为镜头淡出，但它离镜头只有一个巴掌远，淡出的残影把整幅画面糊掉三分之一秒。查这种事：进程加 `-MishiCamDebug`，
  日志里 `camdebug` 一行列出镜头 1.2 m 内的网格和距离（`obj008(50x277x50 slender d23)`）；成片里找"比前后 8 帧都糊得多"的帧。
- **高机位俯拍**代替了原来想做的"侧面远景"：想把她和 6 米外的命中点框进一个平视的侧面镜头，机位正好落在舞台的柱子后面；
  命中点那里也没有敌人的模型，只有火花和一下闪光（背面那段看得到）。
- **声音**：同一句语音只在第一段和最后一段放（`"voice": false`）；整条音轨提到 −16 LUFS（`-Lufs -16`）；片头 0.4 秒淡入、
  片尾 1 秒淡出（`tour_captions.py --fade-in / --fade-out`，画面和声音一起）。
- 分镜表里的 `label` 游戏不读；`tour_captions.py` 按 `timeline.json` 里每个镜头的起始帧把它叠在画面左下角（字用 Pillow 画成
  小图，ffmpeg `overlay` 按时间段显示）。字是录完以后加的，改标题不用重录；`--names` 给没有标题的镜头标上镜头名（检查用的拷贝）。
- 别的展示切片、别的动作：`python Tools\film.py <切片> [<动作>]`，见下。

**自己做一个动作的多机位视频**（11-29 用户："顺带写一个制作视频的脚本，下次我可以自己选做哪个"）：

```powershell
cd E:\code\othercode\mishi_ue5
python Tools\film.py                    # 列出能做的服装和动作，问选哪个（回车 = 第一套 / 大招）
python Tools\film.py g05_s01            # 直接做这一套的大招
python Tools\film.py a06_s01 skill1     # 别的动作：react1 react2 skill1 skill2 skill3 hurt
python Tools\film.py a08_s01 --preview  # 先出一版 960×540 的小样（约 3 分钟）看机位
```

或者双击工程目录下的 `film.cmd`。脚本依次做：写分镜表（`make_angles_tour.py`）、看显卡（剩的显存不到约 6 GB 先问一句）、
离屏录制（`ue.ps1 tour`，60 帧，音轨 −16 LUFS）、写机位名和淡入淡出（`tour_captions.py`）、查镜头有没有擦到舞台上的东西
（`film_check.py`）、打开成片。成片 `out\<切片>\<服装>_<动作>_多机位.mp4`，没有字的版本 `out\<切片>_tour_angles[_<动作>].mp4`。
1080p 60 帧、一个 5 秒的大招（10 个机位，约 64 秒的片子）录 6 – 7 分钟，录的时候逐帧图临时占 25 GB 左右，编码完删掉。
选项：`--fps 30`、`--height 720 / 1440 / 2160`、`--no-captions`、`--no-open`、`--yes`（显卡忙也照录）、
`--name 汹涌水幕`（标题和文件名里用技能的本名，不写就是按钮名"技能 2"）。录完把时间线复制一份放在没有字的版本旁边
（`out\<切片>_tour_angles[_<动作>].timeline.json`）：同一个切片下一次录制会覆盖 `Saved\MishiTour\<切片>`，以后重写字幕要用它。

- 结尾提示"有 N 处画面突然变糊或变黑，只出现在一个机位里"：那个机位的镜头在她动起来以后擦到了舞台边上的柱子或栏杆。
  在 `Tools\make_angles_tour.py` 的 `OWN` 里给这套服装把那个机位的 `zoom` 调小（拉近），再做一次。同一时刻几个机位都糊的是
  招式自己的闪光，不用管。`python Tools\film_check.py <成片> <timeline.json> [<分镜表>] --sheets <名字>` 单独查、出拼版。
- `OWN` 里还可以写 `"<切片>/<动作>"`：只给这一个动作用的机位，叠在这套服装的 `OWN` 上面；不在默认 10 个机位里的名字是
  另加的一段（插在环绕前面，标题取它的 `label`；`"skill_cam": true` 就是游戏自己的技能镜头）；`"_length"` 指定这个动作每段
  放多少秒（特效在动作之后还在的时候用。默认不延长：烘焙的特效时长是游戏整条技能时间线，a08 的大招 9 秒，她的动作只有
  5.1 秒）。现在用到的：`g08_s01/skill2`——汹涌水幕的水在她前方 6 m，正面全景、右前方、背面都改成对着她和水幕之间的中点拍，
  再加一段游戏技能镜头。舞台两边离她 4 m 就是栏杆和柱子，所以不从侧面拍；从高处往下看，悬在半空的水幕不是被画面边切掉就是
  在画面外，高机位用默认的。
- `OWN`：某套服装要和默认不一样的机位。现在有：a06 的上半身近景（越过古琴拍）；a08 的左侧 / 右侧 / 环绕拉近（她放大招时会走动，
  默认距离下镜头擦到舞台两边的柱子）；g05 的腰臀近景改从左前方拍（从后面只拍到她的长发）；j08 的左侧拉近（她砸地后回位时
  镜头擦到舞台左边的柱子，整幅画面糊 8 帧）。
- **跟骨骼的机位只上下跟 80 cm**（`"band"`：高机位、上半身近景、腰臀近景）：琳恩的大招旋身跃起 3.1 m（胯部最快每秒 15 m）、
  在空中停 0.4 秒再砸地，原来镜头跟着骨骼（滞后 0.2 秒）追上去，她砸回地面时近景还对着天空。现在她跃出画面上方、再砸回
  画面里。a06 / a08 / g05 的大招上下都在 0.66 m 以内，这个范围对它们没有影响。
- 做好的：`out\a06_s01\05_审音者_大招_多机位_第二版.mp4`、`out\a08_s01\嫉妒女神_大招_多机位.mp4`、
  `out\g05_s01\丰收圣女_大招_多机位.mp4`、`out\j08_s01\赤血霸王_大招_多机位.mp4`（11-29，后三条用 `film.py` 做的）。
- 舞台 s01 两边的柱子离她站的地方只有 4 米左右：4 米远的机位只适合原地不动的招式。
- **镜头躲障碍物要当帧躲开**：原来是 0.05 秒内"收进来"，这 3 帧镜头在柱子里面——画面全黑（a08 的环绕里出现过）。现在当帧就
  收到障碍物前面（`AMishiCameraPawn::UpdatePose`），代价是那一下会跳；退出去仍然是慢慢的。

**天空**：舞台的天空盒是立方体贴图 × 4.59，游戏在它上面盖了一条雾色带，从地平线一直盖到仰角 41°、浓度 86% ——
所以游戏里平视过去天空是一片平的浅蓝，底下的画（云海、雪山、贴着地平线的太阳）根本看不到。`mishi_sky.py`
把立方体贴图烘焙成一张 UE 方向的经纬图（16 位 PNG，线性 / 8），**默认不要雾带**（`--fog-band` 保留）；
关卡里它贴在 10 km 外的天空球上（Is Sky 材质，天光实时捕获它，捕获分辨率 512 —— 抛光的金属要映出云）。

**太阳**：游戏把这个舞台的平行光放在仰角 73°（正午的平光，烘焙）。这里太阳放在天空图里发亮的方位
（她正前方偏右 35°），仰角抬到 32°：从她周围的地毯向天空打射线，量出这个角度下她和前后 5 m 都在阳光里，
城堡塔楼的影子落在远处。颜色偏暖 (1, 0.90, 0.76)。数字都在 `mishi_look.py` 的 `LOOK_SHOWCASE`。

**跟机补光**：一个太阳照不全 —— 站姿朝向偏离太阳 49°，展示姿势 22°，技能的定格姿势背对太阳。
`AMishiCameraPawn::Fill` 是一盏挂在相机上的平行光（沿视线、略从上方），只照角色的光照通道、不投影、不反弹，
光源张角 24°（在金属上是一片柔和的高光而不是闪光灯的亮点），强度约为太阳的 0.29（`LOOK["camera_fill"]`）。
舞台不受它影响；路径追踪同样认光照通道。

**盔甲材质**（`M_Mishi_Armor`，数字在 `mishi_materials.py` 的 `ARMOR_LOOK`）：游戏的贴图 4096²，
遮罩图 R 金属 / G 光泽 / B AO。游戏把金色画在真实黄金反射率的三分之一上（身体那张 (0.31, 0.21, 0.11)，
盔甲那张 (0.48, 0.36, 0.19)，黄金是 (1.0, 0.77, 0.34)）——它的着色器另外加菲涅尔项。在 UE 里金属的底色就是镜面色，
照搬就是一块暗铜。所以金属部分：底色 ×1.7（保持色相，超过 1 整体压回）、饱和度 ×1.25（浅金映着蓝天会发灰绿）、
粗糙度 ×0.7、缝隙按 AO 压暗 0.35（金属没有漫反射可以给 AO 压）。Lumen 追踪反射的粗糙度上限提到 0.65
（默认 0.4 以上的金属只拿到模糊的探针）。

**骨骼布料**（`FMishiSprings`，面板"物理"开关）：a08 的头发、辫子、腰链、剑上的链子、手腕的饰物在所有动作片段里都是不动的
（游戏里由 Magica Cloth 2 驱动），裙片和前发只在技能里有关键帧。这里把这些骨骼链接到一个弹簧解算器上：
动画姿势是基准；继承单位位移和身体转动的一部分惯性（有速度上限）；Verlet 积分 + 阻尼 + 重力 + 风（每条链有自己的阵风相位）；
每个子步从根到梢依次约束 —— 拉回基准角度、角度上限、胶囊碰撞体（胯、大腿、小腿、躯干、脖子、头）、离基准的最大距离、
地面；骨长不变。**两端都挂住的链**（腰链从胯挂到腰带，`pin_tip`）多做一遍从梢往根的 FABRIK。
种类和数字在 `make_showcase.py` 的 `SPRING_KINDS` / `SPRING_PRESETS` / `SPRING_COLLIDERS` / `WIND`，写进 `slice.json` 的 `springs`；
按骨骼名分类（`skirt_chain` → swag，`chain` / `tassel` / `accessories` → chain，`Riband_*` → ribbon（g05 的披帛和两侧飘带），
`skirt` → skirt，`hair` / `braid` / `bangs` → hair），胸部骨骼不碰（片段里有关键帧）。切换部位时不重置（惯性带过去），`Seek` 时重置。
不是每套服装都像 a08 那样"片段里不动"：g05 的头发和飘带、a06 的头发和裙摆在每个片段里都有关键帧（手 K 的）——
弹簧照样加在上面，关键帧是布料被拉回去的姿势，风和惯性是额外的。想知道某个切片的片段动了哪些骨骼，量每根骨骼相对片段第一帧
转了多少度就行（`female_anim.bin`：每帧每根骨骼 10 个数，位置 3 + 四元数 4 + 缩放 3）。

**碰撞体按这个身体自己的网格拟合**（`make_showcase.py` 的 `body_colliders`；用户 11-28："审音者…裙子和腿和屁股有一点点穿模"，
对照样张 `out\a06_s01\02_裙子穿模_修正前后.jpg`）。原来的碰撞体是写死的一张表：胯是骨盆上一个球，大腿是从髋关节到膝盖的胶囊——
**后面没有臀部**。一条布料链在解算里被重力拉向正下方，而 a06 旗袍的后片静止时就贴在臀上（离皮肤 0.7-1 cm）：UR 姿态里后片陷进
左臀露出一块皮肤，战斗站姿里腰侧一条缝，展示姿势里大腿咬进前片的边。现在从 `female.fbx` 的绑定姿势量出来：

- **臀部**：每侧对髋关节后面的皮肤拟合一个球（a06：半径 9.4 cm），碰撞体比它小一个"布料粒子半径"（2 cm），再缩到静止时不碰布料，
  最后加 1.2 cm 余量（`GLUTE_MARGIN`）——后片的顶端挂在脊柱骨上，底下的皮肤却跟骨盆走，胯一歪皮肤就从后片上沿顶出一条缝；
  不加余量这条缝去不掉，加了后片在臀上抬高约 1 cm。同一个球在大腿骨上再挂一份（小 1 cm）：游戏把臀部一半的皮肤挂在大腿的
  辅助骨上（Xtra04 / Xtra02 占 47 %，骨盆 35 %），腿往后或胯歪着时臀跟着腿走一半。
  余量只加在静止时有布贴着臀部的服装上（a06、a08）；g05 臀上没有布，球就是皮肤的球减去粒子半径（10.7 → 9.2 cm）。
- **大腿**：先量皮肤绕骨骼有多粗（a06：髋 8.4 → 膝 4.7 cm），再放宽到"静止时刚好不碰布料"为止、最多宽 3 / 3.5 cm
  （`WIDE_THIGH`，a06 得到 9.3 → 6.7）。一片布比它的骨骼链宽：前片两侧贴在两条大腿正面，两条链却挂在两腿中间、离大腿轴线 5 cm，
  大腿往前时先碰到的是布的边而不是骨骼。放宽之后腿一动前片就跟着走。
  只在静止时有布贴近大腿的服装上放宽，而且不会比皮肤细：a08 两侧的裙片从髋部起、根部本来就在大腿里面，不能拿它当尺子
  （照它缩会得到 5 → 4 cm，比腿细得多）；g05 腿边没有布，大腿就用皮肤的粗细。
- **短链单独一组**（`skirt_short`，链长不到 35 cm）：长裙的数值允许链尾离关键帧位置 25 cm——比 a06 那条 21 cm 的后片链还长。
  短链的尾端最多离开 0.3 × 链长，角度上限 20°，回弹 0.3。
- 碰撞体的偏移写在 Unreal 的骨骼轴里：FBX 里骨骼自己的 (x, y, z) 是 Unreal 的 (x, −y, z)。
- **看得见**：控制台 `mishi.SpringColliders 1`（机位表里 `"cmd": "mishi.SpringColliders 1"`）把碰撞体画成绿色线框——露在皮肤外面的
  部分才看得到，所以看得到的地方就是碰撞体比身体大的地方。带 `hold` 的机位画不出来（定住的那一帧不重画）。
- 游戏的原动作（布料关）自己也穿：战斗站姿里后片被 K 到一侧、边缘切进髋部。开着布料反而干净——碰撞体把它推回臀部外面。
- 已经做好的切片要重跑 `make_showcase.py` 再 `import_slice.py <切片> level` 才换成拟合的碰撞体。三个展示切片都换了（a08、g05 是
  11-29）：a08 大腿 8.2 → 5.4 cm、臀 7.7 cm；g05 大腿 8.8 → 6.0 cm、臀 9.2 / 8.9 cm。这两套换之前、之后各拍了站姿六个方向和
  三个技能每 0.5 秒四个方向（a08 116 张，g05 110 张）逐张比：没有变差，看得出的变化也很小（a08 技能画面里变化最大的不到 1 %）
  —— 它们本来就没有 a06 那种贴在身上的片。对照图 `out\a08_s01\02_布料修正_前后.jpg`、`out\g05_s01\02_布料和特效修正_前后.jpg`。

**一片布挂在两条链上：链之间也要碰撞**（11-29，从多机位影片里看出来的：大招中段她单腿站着弹琴，支撑腿从前片中间穿出来）。
a06 的前片挂在左右两条骨骼链上（相距 6.6 cm），解算里一条链只是一条线：支撑腿的膝盖往前顶时从两条线**中间**过去，
碰撞把两条链各推到腿的一侧（推的方向是离开胶囊的轴线），布面就被腿从中间穿过——先是膝盖处一个椭圆的洞，再是整条腿露在
前片前面。游戏自己的动作全程都这样（它的技能镜头在她身后，看不到）；原来的布料只在动作开头碰巧挡住。

- 现在同一组里根部相距不到 `panel_gap`（m，`make_showcase.py` 给裙子类写 0.12）的两条链算"一片布"：每一步在各链自己解算之后，
  两条链之间每一级的中点、每一格（上下两级四个粒子）的中心也去碰碰撞体，被推出多少，周围的粒子跟着移多少，再从根部
  把骨长和朝向理一遍（`FMishiSprings::Between` / `Frames`）。布面的中点比膝盖先到，把两条链一起带到腿前面。
  中点用一半的粒子半径（用整个半径，贴在小腹上的前片顶端静止时会被顶起来）。
- 查的办法留着：`mishi.SpringColliders 2` 把碰撞体和布料自己的粒子、骨骼画在所有东西上面（看两条链在腿的哪一侧）；
  `mishi.SpringDump <换一个数>` 往日志写一行一条链：每个粒子离最近的碰撞体多远（负 = 在里面）、它在动作里的位置离多远、
  两者绕那个碰撞体差多少度（超过 90 = 布在腿的另一侧）、最后一轮被"最大距离"和"角度限制"砍掉多少。这次就是靠它排除了
  "最大距离把布拉回腿里"的猜测（一厘米都没砍）。带 `hold` 的机位里两样都不出（定住的场景不再求值）。
- 编辑器开着的时候，出图 / 录片进程的日志是 `Saved\Logs\MishiUE_2.log`，不是 `MishiUE.log`。
- **谁和谁是一片，网格说了算**（`make_showcase.py` 的 `panels()`）：一组链要留着 `panel_gap`，它里面会被配成对的两条链必须真有
  顶点同时蒙在两条链上（至少 8 个）。光看根部的距离会错：a08 两侧的长裙 `Skirt_L_00` / `Skirt_R_00` 在腰上只隔 11.4 cm，却是
  左、右两片（共用的顶点 0 个），中间是她两腿之间的空当——按距离配对就等于在那里凭空加了一片会碰撞的布。它后面那块短片
  `Skirt_M_00` / `Skirt_M_01` 是一片（110 个）；a06 的前片 180 个、后片 80 个。g05 没有裙片（飘带和头发都是单条的链）。

**技能特效**（`FMishiFx`，面板"特效"开关）：a08 三个技能共 20 个特效预制体、148 个粒子系统（Shuriken，没有脚本）。
Niagara 没法用脚本搭出来（Python 能碰到的接口几乎是空的），所以走 **Unity 烘焙、UE 回放**：

- Unity（`MishiUeEffects.cs`）按技能时间线重放：单位位移、身体片段逐帧采样、每个特效预制体挂到它的挂点、
  `ParticleSystem.Simulate` 60 fps 定步长，每帧把每个渲染器的 `BakeMesh` 几何写进 `fx_<动作>.bin`
  （单位出发位置的坐标系）。三种几何：网格粒子 / 轨迹原样写（soup）；朝向相机的公告板只写中心和相机空间的偏移（view）；
  拉伸公告板写头、尾、半宽（stretch）—— 后两种在 UE 里按**当前相机**重新摆。粒子的 Lights 模块写成灯（位置、颜色 × 强度、范围）。
- `make_showcase.py` 写 `fx\fx_index.json`（每段动作的批次，按游戏的渲染队列排序）并给有特效的部位加 `fx` cue。
- `mishi_fx.py` 做材质：游戏的四个粒子着色器各一个母材质（Unity 工程里 `RoeParticle*.shader` 的逐行移植）——
  UnlitMaster（偏移给底图 / 溶解图 / 扭曲图之一、溶解 + 发光边、相乘 / 相减着色、遮罩、软粒子、自发光 / 菲涅尔边缘光）、
  Default（滚动贴图 × 颜色 + `_Emissive`）、MutateDistortion、Distortion（把身后的画面按法线图推开：冲击波、热浪）。
  顶点数据怎么带：UV0 = 贴图坐标，UV1 = 自定义数据里的偏移，UV2 = （溶解量，扭曲强度），UV3 = 自发光（亮度 + 色相），
  法线 = 表面自己的法线，顶点色 = 粒子颜色。
- UE 回放：一个 `UProceduralMeshComponent`，每个批次一个网格段（索引取这一批最长的那一帧，以后只更新顶点），
  三盏点光源跟着粒子灯走。

要点：只有 UnlitMaster 的混合方式来自材质；另外三个着色器**固定是普通半透明**，它们材质里的 `_SrcBlend / _DstBlend`
是换着色器留下的旧值（用 Unity 工程的 `tools/shader_asm.py` 读游戏着色器的渲染状态确认）。背面剔除（`_Cull`）在材质里按法线做：
刀光的正面和背面是两张不同的网格（亮的和暗的），发光的外壳不能露出里面。特效贴图在游戏里都是线性的（不勾 sRGB）。
自发光是 HDR（最高 58），在这个场景的曝光下 ×0.3（`FX_LOOK`）；粒子灯 ×0.8（`LOOK["fx_light_scale"]`）。
路径追踪定格图里没有特效（它们不进光追场景）。

**UR 光环**（面板"光环：战斗 / 常开 / 关"；机位表 `aura`: 1 / 2 / 0）：单位的技能表里还有一条不属于任何动作的**循环**时间线 `ur` ——
稀有度 UR 的战斗服共用的增益特效 `FX_H_demonize_ur`：一圈贴着身体的橙色火焰（25 张大公告板，不透明度最高只有 3.5%，
靠 ×36 的 HDR 自发光发亮）加十几颗火星。游戏里它就很淡，这里也一样：头肩上方几缕火焰丝、身边飘着火星。

- **烘焙成首尾相接的一个周期**（`MishiUeEffects.cs` 的 `FxLoop`）。循环的粒子系统一直随机发射，"前 5 秒"的最后一帧和第一帧
  是两批不相干的粒子，照原样循环就是每 5 秒所有粒子同时换一批。做法：先空跑到粒子数稳定（最长寿命 ×2 + 1 秒），再跑两个周期；
  第 f 帧 = 时刻 f 那些"在这个周期里出生"的粒子 + 时刻 f + 周期 那些"在周期结束前出生、年龄大于 f"的粒子
  （`ParticleSystem.SetParticles` 摆好再 `BakeMesh`）。每个粒子的一生恰好出现一遍，寿命跨过周期末尾的那段绕回开头。
  量过：接缝处出生 + 消失的粒子 0–2 个，平时相邻两帧最多 3 个。`fx.json` 里这段动作标 `"loop": true`，300 帧。
- **什么时候亮**：`slice.json` 的 `aura`（`make_showcase.py` 的 `AURA_PARTS`）—— 战斗站姿、三个技能、受击；展示姿势和互动
  （图鉴里的姿势）不亮，倒下不亮。"常开"则除了倒下都亮。0.4 秒淡入淡出。它和技能特效互不相干
  （另一个 `FMishiFx` + 自己的网格），技能期间照样烧；路径追踪的机位里和技能特效一起隐藏。
- **跟着她的胯**：游戏把它挂在单位原点（`transformPivot/VfxAnchor/ur`）。可是动作片段会把她带离原点好几米
  （大招收尾 2.3 m，技能 2 前冲 1.6 m），照搬的话火焰会留在她身后的空地上烧。这里让它待在她胯的正下方、
  单位所在的地面高度，滞后 0.1 秒（胯的晃动不传给火焰）。
- **亮度**：技能特效的自发光统一 ×0.3（不然火花烧成一片白）。光环的火焰本来就是"很亮的颜色 × 很低的不透明度"，
  进到画面里只有 1 左右，再 ×0.3 就只剩 Unity 里的三分之一，看不见。所以**只被循环动作用到的材质**另算：
  自发光最强分量 × 粒子最高不透明度（烘焙时记在 `fx.json` 的 `max_alpha`）不超过 1.5 的不压，超过的压到刚好 1.5、
  最多压到 0.3（`FX_LOOK["aura_knee"]`）。于是火焰 ×1，火星（不透明度到 1、自发光 24）仍是 ×0.3。
- Unity 里的对照图（按游戏自己的时间线播）：
  `.\tools\unity_batch.ps1 -Method RoeFighter.EditorTools.RoeSkillTest.Run -Graphics -Extra '-roeChar','a08','-roeAction','ur','-roeTimes','1,2,3,4.5','-roeOut','<目录>'`

## 画面风格：游戏 / 电影（`mishi_look.py` 的 `STYLE` / `STYLES`）

风格是盖在 `LOOK` 表上面的一层，**建关卡时**生效（曝光、补光比例、暗角、调色都写进关卡的后期体积和灯里）：

```powershell
python Tools\ue_remote.py Tools\import_slice.py a08_s01 level                 # 默认风格 cinema
python Tools\ue_remote.py Tools\import_slice.py a08_s01 level --style game    # 换回游戏风（或环境变量 MISHI_STYLE）
```

| | game（游戏原样） | cinema（用户 11-21："偏电影"） |
|---|---|---|
| 思路 | 明亮、均匀，皮肤压在影调曲线高处 | 低调：主光比补光强，身体有受光面和背光面 |
| 曝光 | 蜜室 -1.1，展示 -0.7 | 蜜室 -1.4，展示 -1.1 |
| 补光 | 蜜室 fill 0.35 / 天空板 0.10 / 天光 1.0；展示跟机补光 0.5 / 天光 0.7 | 0.25 / 0.08 / 0.8；0.3 / 0.62 |
| 影调 | 引擎默认胶片曲线 | 斜率 0.92、趾部 0.57、肩部 0.30，对比 1.03，最深的暗部提一点（gamma 1.06：暗角是暗的不是死黑） |
| 颜色 | — | 饱和度 0.93，高光偏暖 (1.04, 1, 0.95)、暗部偏冷 (0.95, 1, 1.06) |
| 其它 | 暗角 0.25 / 0.3 | 暗角 0.42，胶片颗粒 0.18 |

11-22 起两部成片和所有定格图都是电影风（成片用 DLAA 录）；之前游戏风的留在旁边作对照：`out\*_tour_game.mp4`、`out\stills\*_game`。

量出来（`Tools/measure_look.py`：画面亮度分位数、皮肤亮度；`Tools/ab_sheet.py` 把两个检查图文件夹拼成左右对比）：皮肤中位数基本不变（0.5–0.6），整幅画面中位数 0.49 → 0.36（a08），
接近全黑的像素 3% → 6%（a08）、4% → 12%（蜜室全景）。`grade` 里的键就是引擎后期设置的名字，想加什么直接加。

## 头发：放大贴图 + UE 头发着色（12-11 用户："1"）

```powershell
python Tools\hair_upscale.py --all                          # 每个角色的 *_hair_rgbx_Albedo + 共用的 MGA / 法线 -> Import\_local\hair_x4
python Tools\ue_remote.py Tools\import_slice.py a08_s01 materials   # 导成 <名字>_x4，头发实例用上（每个切片各跑一次）
```

- **三档，运行时切换**（键 J / 面板"头发" / 机位表 `"hair": 2 | 1 | 0`）：2 = 放大贴图 + UE 的头发着色（默认），1 = 只放大贴图，
  0 = 游戏原样（和改之前逐像素一样：平均差 0.12/255）。只有一个母材质 `M_Mishi_Hair`，它读 `MPC_Mishi` 的 `HairX4` / `HairModel`，
  所以所有切片、衣柜里所有服装的头发一起切。
- **放大**：ROE 所有角色的头发共用一套发束图集（`pc_common_hair_rgbx_MGA` / `_Normal` / `_Shift`），每人只有自己的颜色图，都是 512 px，
  一缕头发一两个像素宽。ESRGAN（4x-UltraSharp，`E:\tools\upscale`）放大颜色；alpha 和 MGA 的每个通道也当灰度图过网络——
  发丝边缘变清晰变细，普通缩放只会变糊；法线图只做 Lanczos（网络是用照片训练的，不能画法线）。放大后的细节是网络补的。
- **着色**：母材质的着色模型是"From Material Expression"，一个 If 按 `HairModel` 选 Hair / Default Lit（逐像素，可以运行时切）。
  UE 的头发模型把 Normal 输入当**发丝方向**（引擎注释："N is the vector parallel to hair pointing toward root"），这里是沿发片贴图
  向下（`RootDirection` -1），再按游戏的 shift 噪声往外倾一点（每缕高光高低不同）；**Scatter（Metallic 引脚）= 1**：发片上的
  漫反射只有它加权的 Kajiya-Kay 一项，低了背光处发黑——11-15 第一版因此没用头发模型；**Backlit** 接在 Make Material Attributes
  的 `ClearCoat` 引脚上（就是 CustomData0，写 `CustomData0` 连不上）；发丝里的明暗（MGA.B）和发根放进 AmbientOcclusion
  （`HairAO` 0.7，不然整头一样亮、没有层次）；颜色 ×0.85（头发模型的漫反射取颜色的平方根，偏亮）。数值在 `HAIR_LOOK`。
- 对比图：`out\hair_samples\`（原版 / 新版，密室和阳光下各一组）。
- 没覆盖：菲欧娜的头发（她的材质是自己的 ROE/Environment 类，不是游戏的头发材质）。

## 动态天空（`AMishiSky`，12-12 用户："6"）

战斗展示的天空原来是把游戏天空盒烘成的一张图（`mishi_sky.py`）。现在可以换成 UE 自己的物理天空，五档（键 T / 面板"天空" /
机位表 `"sky": 0-4` / 控制台 `MishiSky N`）：**0 原版 → 1 清晨 → 2 正午 → 3 黄昏 → 4 夜晚**。

- 运行时生成，不改任何关卡：`SkyAtmosphere`（瑞利 / 米氏散射：正午蓝、低太阳红、地平线的雾；行星顶在她脚下 2 km，往栏杆外看下去
  是 2 km 的空气，像远处的海）、`VolumetricCloud`（引擎自带的 `m_SimpleVolumetricCloud`，积云在她上方 0.8 - 2.3 km）、太阳和月亮
  （大气光 0 / 1：低太阳被大气自己染红、变暗）、星空（18 km 的球，叠加混合，材质里抵消曝光）。
- **场景原来的天空球和太阳在组件层面隐藏**（`SetHiddenInGame`）——换场地和"只看人"隐藏的是整个 Actor、关的是组件的 Visibility，
  三者互不覆盖。雾、天光、后期曝光改过的值都记下，切回 0 原样还原（检查：天空区域平均差 1.9/255）。换场地后新场地的天空和太阳
  同样被替下（`PlayerTick` → `Refresh`）。
- 数值表 `Times`（`MishiSky.cpp`）：太阳以场景原来那个太阳为基准（它的照度、方位、角大小、光照通道——每个展示切片调好的）；
  曝光 清晨 +1.2 / 正午 0 / 黄昏 +1.2 / 夜晚 +3.5；跟镜头的补光按 2^-曝光 降下来（否则夜里像打闪光灯）；`SkyLuminanceFactor` 2.5
  （5.5 lux 的太阳下物理天空比原来的天空图暗 2.5 倍，正午是深蓝）；云量 `Cloud_GlobalCoverage` 0（-0.2 只有地平线几缕，
  0.05 发灰，0.15 阴天）；雾密度 ×0.4、颜色交给大气。
- 调参（机位表 `cmd`，不用重编译）：`MishiSkyClouds 底km 厚km 云量 密度`、`MishiSkyFog 密度倍数 衰减 最大不透明度`（-99 = 不变）。
- 素材：`python Tools\ue_remote.py Tools\make_sky_assets.py`（建关卡时也会建）-> `/Game/Mishi/Sky/MI_Mishi_Clouds`、`M_Mishi_Stars`。
- 样张：`out\sky_samples\`（五个时段 × 全身 / 低角度 / 脸；换场地和还原；面板）。
- 坑：第一版想做"屋顶下面的云海"，可屋顶几乎挡住所有往下的视线，一张图里都看不到，改成头顶的积云。雾的 height falloff 越大越往下浓
  （改成 0.2 时栏杆外一片深蓝，后来发现那其实是 2 km 下的地面，雾没关系）。夜晚曝光 +3.5，技能特效和光环也亮 11 倍。

## 拍照（键 P，12-12 用户："2"）

- 按 P（或面板"拍照"）：画面定住，路径追踪每个像素 256 个采样（真实的柔和阴影、皮肤透光、景深），降噪一次，存到
  `图片\Mishi\<场景>_<日期>_<时间>.png`。拍的时候按钮显示进度，再按 P 或 Esc 取消。1080p 大约十几秒到几十秒。
  更细：控制台 `MishiPhoto 1024`。
- **窗口多大照片多大**：路径追踪没有高分辨率截图，换分辨率会从 1 个采样重来。要大图就全屏（或用出图脚本 `ue.ps1 stills` 离屏出 4K）。
- 和出图脚本的路径追踪定格用同一套开关（`PathTraceOn` / `PathTraceOff`：DLSS 保持开、渲染比例拉回 100%、NGX 网络不销毁、
  特效连同它们的灯关掉）；另外拍照时把光追管线改成**阻塞编译**（`r.RayTracing.NonBlockingPipelineCreation 0`，拍完还原）——
  默认后台编译，没编完的材质先画成黑色，第一张照片会有黑块。代价：第一次拍可能要等着色器编译。
- 动态天空下拍照：路径追踪里的天空大气和云不是体积计算（`r.PathTracing.EnableReferenceAtmosphere` 跟后期设置，没开），背景和
  环境光来自天光的实时捕获，云是柔的。
- 测试钩子：`-MishiAt=6:MishiSky+3;12:MishiPhoto+128 -MishiPhotoQuit`（第几秒执行哪条控制台命令，"+" 代替空格；照片存完退出）。
  机位表运行时不能拍照（两套定格会互相打架）。

## 密室灯光

在密室里点击 **MegaLights** 可随时切换。默认沿用工程设置（关），按钮只影响当前密室。
想让这次运行中进入的每个密室都默认打开，可运行 `.\out\package\Windows\MishiUE.exe -MishiRoomMegaLights`。
控制台命令 `MishiRoomMegaLights 1` 和 `MishiRoomMegaLights 0` 只改变当前密室相机，战斗和菜单沿用原设置。
实际光照效果取决于显卡和引擎配置。之前的性能对比见 `docs/todo.md` 的 D8。

## 画质选项：TSR / DLSS（可选插件）

装了 NVIDIA 的 DLSS 插件、显卡也支持时，**启动就是 DLSS**（用户 11-22："打开默认就是dlss"）—— DLAA 档：原生分辨率，只用它做抗锯齿，
量下来画面最稳，还比 TSR 快一点（见下面两张表）。没装插件就是引擎自己的 TSR、100% 分辨率。运行、出图、录片都是这个默认。
面板上多出两个按钮：

- **画质**：TSR → DLAA（原生分辨率，只用 DLSS 做抗锯齿）→ DLSS 质量（渲染 67% 宽度）→ 平衡（58%）→ 性能（50%）
- **光线重建**（DLSS Ray Reconstruction）：Lumen 的反射和阴影改由 DLSS 的一个降噪器处理（只在 DLSS 开着时可用）

```powershell
# 安装（编辑器关着）：zip 是 NVIDIA 官方的 "DLSS 4.5 plugin for UE 5.8"（developer.nvidia.com/rtx/dlss，公开链接，1.2 GB；
# 经代理很慢的话 curl 加 --noproxy "*"）
python Tools\install_dlss.py E:\tools\ue_dlss\UE5.8_DLSS4.5Plugin_v8.9.0.zip
powershell -File Tools\ue.ps1 cpp
# 运行 / 出图 / 录片：不写 -Upscale 就是 DLAA（没装插件则 TSR）
powershell -File Tools\ue.ps1 play  -Slice a08_s01                              # 启动就是 DLAA
powershell -File Tools\ue.ps1 play  -Slice a08_s01 -Upscale quality -RR         # tsr | dlaa | quality | balanced | performance；-RR = 光线重建
powershell -File Tools\ue.ps1 shots -Slice a08_s01 -Tag x -Upscale tsr          # 要引擎自己的 TSR
```

- 插件放在 `Plugins/`（**不进仓库**：NVIDIA 的二进制，按它的 RTX SDK 许可分发），`MishiUE.uproject` 里标成可选：没装照常编译运行，只有 TSR。
- **打包的 exe 里也是 DLSS**（11-29 用户："dlss这个功能现在有了么"）：第一版 exe 其实是 TSR —— 启动日志
  "Ignored optional reference to 'DLSS' plugin; plugin was not built by target"。Development 版的游戏会丢掉"没登记为已编译"
  的可选插件，而这张登记表编在引擎的 Projects 模块里，启动器装的引擎用的是 Epic 自己编好的那份（不知道我们的插件）。
  所以 `package.ps1` 打包期间把工程文件里这两个插件临时写成普通引用（进包的就是这份），打完把原文放回（上次中断留下的也会放回）。
- 游戏模块不依赖插件的模块：按名字找它 Blueprint 库的静态函数（`QueryDLSSSupport` / `EnableDLSS` / `EnableDLSSRR`）来调用，
  分辨率档位就是 `r.ScreenPercentage`。`EnableDLSSRR` 自己知道要关掉哪些 Lumen 的降噪（并在关闭时恢复）。
- `Config/DefaultEngine.ini`：`bAllowOTAUpdate=False`（不从应用里联网取新模型）、`bShowDLSSSDebugOnScreenMessages=False`（画面里不出调试字）。
- **路径追踪的机位**：引擎在路径追踪期间本来就不跑任何时域放大器（`FSceneRenderer`："path tracer does its own anti-aliasing"），
  DLSS 也不跑。所以 DLSS **保持开着不动**，只做两件事：把渲染比例暂时拉回 100%（质量 / 平衡 / 性能档下路径追踪也要画满分辨率），
  让插件别把闲置的网络丢掉（`r.NGX.FramesUntilFeatureDestruction`：它默认闲置 3 帧就销毁，定格图之间又要重建）。
  **不要在定格图前后开关 DLSS**：原来是"拍之前关、拍完再开"，第二张定格图就把显卡弄崩了
  （D3D12 PageFault / device removed：网络刚建好 14 帧又被拆掉）。现在两张表 25 张定格图连着出，网络只建一次。
- 驱动里的 NGX 仍会在初始化时拉起若干 `nvngx_update.exe` 去联网查更新，可能一直挂着：`ue.ps1` 等的是引擎进程本身，
  结束后把它拉起的这些进程清掉。
- 帧生成（DLSS-G）没有接：还要装 Streamline 那几个插件（`install_dlss.py --frame-generation`），只对实时运行有意义。
- 插件自己记着光线重建：关 DLSS 时它顺手把光线重建关掉，但记下"之前开着"，下次开 DLSS 又自动打开——面板这时显示的却是关。
  所以 `SetUpscale` 每次都明确告诉它要不要（`EnableDLSSRR`）。

### 帧率（`ue.ps1 bench`）

```powershell
powershell -File Tools\ue.ps1 bench -Slice a08_s01 -ResX 3840 -ResY 2160 -Tag r2160     # 离屏渲染，任何分辨率都行；不写分辨率 = 1920x1080
python Tools\bench_table.py Saved\MishiShots\a08_s01_bench_r1080 Saved\MishiShots\a08_s01_bench_r1440 Saved\MishiShots\a08_s01_bench_r2160
```

`Tools/shots_bench.json` 在**一次运行**里把八种组合轮四遍（机位表的 `upscale` / `rr`），每次先让它稳定 1 秒、再量 3 秒同一段展示动作，
并各存一张图。出图时场景的时钟固定每秒 30 步、画面能多快就多快，所以"帧数 / 用时"就是这档画质能跑到的帧率。
a08_s01 展示动作、RTX 4090 Laptop、硬件光追 Lumen（帧/秒）：

| 画质 | 1920×1080 | 2560×1440 | 3840×2160 |
|---|---|---|---|
| TSR 100%（默认） | 89 | 63 | 32 |
| DLAA | 96 | 73 | 36 |
| DLAA + 光线重建 | 74 | 48 | 23 |
| DLSS 质量（67%） | 112 | 113 | 63 |
| DLSS 质量 + 光线重建 | 110 | 83 | 44 |
| DLSS 平衡（58%） | 114 | 103 | 73 |
| DLSS 性能（50%） | 128 | 112 | 81 |
| DLSS 性能 + 光线重建 | 133 | 116 | 69 |

- 110–130 帧已经是 CPU 的上限（渲染线程一帧 7.5–9 ms）：1080p 和 1440p 上 DLSS 各档之间的差别在测量误差之内。
  分辨率越高差得越开：4K 下质量档是 TSR 的 2 倍，性能档 2.6 倍。
- DLAA 比 TSR 还快一点（TSR 在全分辨率上自己就不便宜）；光线重建要掉 15–35% 的帧率。
- **机器不空闲也能量**：显卡被别的程序分走时（另一个窗口在跑 Blender 批处理：显卡 100% 十几秒、歇两三秒，循环），
  同一档画质一帧要么 10 ms 要么 55 ms，整段平均出来的数毫无意义（TSR 16–91 帧都量到过）。`bench_table.py` 把每档四轮的逐帧耗时
  切成 45 帧的片段，只认**没被打扰**的那些（最快片段的 1.25 倍以内），取它们的中位数；"undisturbed" 一列是这种片段占的比例，
  空闲的机器上接近 100%。某一格比上下两格离谱、比例又只有百分之几，就是那一档从头到尾没碰上空档：再跑一遍，
  同一分辨率的几次运行可以一起交给 `bench_table.py`，它会合并。
- 单帧的耗时不能直接用：离屏出图没有交换链把游戏线程拦住，它会领先显卡几帧，然后一次等上几百毫秒（6 6 6 6 60 19 403 …）。

### 怎么选（量出来的）

`Tools/shots_noise.json` + `Tools/still_noise.py`：把姿势定住、关掉胶片颗粒，连拍 16 帧。场景里什么都没动，帧与帧之间的差别
就是渲染器自己的不安分（Lumen 的噪声、抗锯齿的抖动、亮边的闪烁）。a08 和蜜室各三个机位（全身 / 胸 / 脸），1920×1080：

| | TSR | DLAA | DLAA + 光线重建 |
|---|---|---|---|
| 闪动（每个像素偏离 16 帧平均值多少，8 位亮度级） | 0.21–0.34 | **0.15–0.22** | 0.16–0.32 |
| 最闪的 1% 画面 | 0.9–3.9 | **0.6–1.3** | 0.7–3.6 |
| 细节（16 帧平均图的拉普拉斯标准差，TSR = 1） | 1 | 0.90–0.95 | 1.01–1.10 |

- **DLAA 最稳**：闪动比 TSR 低三四成，差别主要在发丝上；细节略少一点（TSR 带锐化）。
- **光线重建**：细节比 TSR 还多一点，但不比 DLAA 稳（金属边缘、发丝更闪），还掉帧。它是为反射 / 阴影噪声很重的场景准备的，
  这两个场景里 Lumen 自己的降噪已经够干净。想要最锐的单张图可以开，录片不开。
- 运动中（把三段技能分别用 TSR 和 DLAA 逐帧录下来对比）两者几乎一样，没有看到论坛上说的 DLSS 拖影。
- 所以**默认就是 DLAA**，成片和 4K 的特效定格图都用它录；路径追踪的定格图不受影响。没装插件就是 TSR，差别不大。

## 操作

| 输入 | 作用 |
|---|---|
| 左键拖动 | 转镜头（左右偏航，上下改轨道高度） |
| 右键拖动 | 平移目标（限制在游戏允许的盒子里） |
| 滚轮 / Q E / PageUp PageDown | 缩放 |
| A D / ← →，W S / ↑ ↓ | 偏航，轨道高度 |
| 中键 / Home | 镜头复位 |
| F | **特写：脸 → 胸 → 关**（面板"特写"按钮同样）—— 镜头绕她的头 / 胸转，滚轮能拉近到 10 cm（游戏原版的轨道最近只到 0.2 倍，这个场景是 66 cm）；右键拖动微调对准的位置 |
| 1 2 3 4 | 阶段 1-4（和游戏一样：先走过渡部位）；展示切片：1-9 是九个动作，0 是第十个“UR 姿态”（a06、g05 有） |
| 空格 | 自动开 / 关 |
| V | 语音：日 → 英 → 关 |
| M | **男性：显示 / 隐藏**（面板"男性"按钮同样；再显示时回到隐藏前的画法） |
| K | 男性的画法：他自己的皮肤 / 游戏的剪影（面板"画法"按钮） |
| X / B | 部位音效 / 潮红出汗 开关（展示切片默认关：按 B 再按 4，汗和潮红几秒后出来；1 / 2 / 3 / 4 = 汗 0 / 0.2 / 0.45 / 0.8） |
| G | **出汗：开 / 关**（面板“出汗”按钮同样）—— 关 = 无汗版：不管哪个阶段皮肤都是干的，潮红照常；再按一次汗按阶段回来 |
| N | **皮肤：v0.3 → v0.2 → v0.1 → 原版**（面板上的"皮肤"按钮同样）—— 当场对比新旧皮肤；v0.3 = 真实肤色（所有角色的皮肤；菲欧娜本来就是） |
| O | 只看人：藏起场地 / 房间，身后换成灰色摄影棚 |
| L | 战斗展示换场地：原场地 → 2024 周年庆 → 2026 周年庆 → 宫殿舞厅 → 废墟竞技场 → 白色花园（面板"场地"按钮同样） |
| J | **头发：v2 → v1 → 原版**（面板"头发"按钮同样）—— v2 放大贴图 + UE 头发着色，v1 只放大贴图 |
| T | **天空**（战斗展示）：原版 → 清晨 → 正午 → 黄昏 → 夜晚（面板"天空"按钮同样） |
| P | **拍照**：路径追踪 256 采样，存到 `图片\Mishi\`；拍的时候再按 P 或 Esc 取消（面板"拍照"按钮同样） |
| H | 面板显示 / 隐藏 |
| 面板（展示切片） | 技能镜头、物理（弹簧）、特效、**光环**（战斗 → 常开 → 关）；装了 DLSS 插件还有画质、光线重建 |

## 踩过的坑

- **连着导入两个展示切片，前一个的天空变黑**：展示切片的天空球材质实例 `MI_Sky` 都挂在同一个母材质 `M_Mishi_SkyMap` 上，
  而 `mishi_look.py` 原来每建一次关卡就把这个母材质**删掉重建**。删除时编辑器把"当前已加载的引用者"的父材质清空——
  同一次编辑器会话里先导入 g05_s01 再导入 a06_s01，g05 的天空实例没了父材质，整片天空是黑的（没加载的 a08_s01 不受影响）。
  一开始以为是 g05 技能里的压暗特效，关掉特效和光环重拍天空照样黑才排除。现在母材质只在不存在时才建；要改它的图就手动删掉，
  再把每个展示切片的 `level` 重建一遍。
- **显卡被别的任务占满时 Unreal 会整个挂掉**（11-28 两次 `DXGI_ERROR_DEVICE_HUNG`：游戏窗口和编辑器先后退出）。那不是系统内存：
  当时另一个项目的任务占着 16 GB 显存里的 16 GB。开编辑器、导入、拍图之前先看一眼：
  `nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv`，按进程看用
  `(Get-Counter '\GPU Process Memory(*)\Dedicated Usage').CounterSamples`。
- **男性的眼球用的是他整张身体贴图**（用户 11-28："男人的眼仁是不是不太对"）：游戏把他画成纯色剪影，一个材质同时盖在皮肤的
  子网格和两个眼球的子网格上——眼球就是女性那套眼球网格（每只 432 个面），UV 各自铺满整张方格，本来是配眼睛贴图的。FBX 导出
  把共用材质的子网格并成一个槽，UE 里他的皮肤材质就落在眼球上：每只眼球上是一张缩小的全身贴图。现在 Unity 的导出
  （`MishiUeExport.SplitEyeballs`）把"和身体同材质、但 UV 比身体细 4 倍以上"的子网格改用它自己的材质 `MaleEyes`；导入时这个槽用
  这一场景里女性的眼睛定义（`M_Mishi_Eye`）+ 游戏里唯一的棕色虹膜（g 系的 `pc_g_nk_eye_iris`）+ 深棕的角膜缘；
  剪影画法下眼球也换成剪影（`AMishiCouple::HisEyes`）。**同一对眼球还毁掉过皮肤的对应**：把材质的三角形画进 UV 方格时，
  眼球的三角形盖住了所有 UV 岛——"90 % 的像素对到了头上"，而且因为眼球朝向各异、全走慢路径，算了 38 分钟（正常 4 分钟）。
  `correspond.py` 现在按同一条规则丢掉这种"别的贴图的零件"（按连通块算；女性的三个材质一块都不丢）。
  旧切片要重新导出角色（`-mishiWhat actors`）再 `import_slice.py <切片> bodies --force`，然后 `materials level`。
- **机位表的 `phase` 从 0 数**：`"phase": 3` 才是阶段 4（写成 4 不报错，停在原来的阶段——出汗开关的第一次测试就这样白拍了一轮）。
- **旁白对错了姿势**：游戏的旁白表（`MemoryModeVisualNovel`，键 `Ines_2_MMAvg01`）里的数字是**服装**的编号，不是姿势的编号，也不是序号；
  和服装对应的姿势是游戏用那套服装的名字命名的那个（道具 `suit_Ines_posture_4_name` = "圣誓者 / 亲密 3"，服装 `suit_Ines_2` = "圣誓者"）。
  Unity 工程原来按姿势号的顺序发旁白，125 个姿势里 99 个拿到的是别的姿势的——4 号（站立后入）下面写的是口交那段，
  直到 11-28 给面板截图才看见。`mishi/tools/eros_text.py` 现在按名字对；已经导出的切片用 `slice.json` 的 `lines` 直接换掉再重建关卡。
- **Unreal 的 Python 把 bool 属性名开头的 b 去掉**：C++ 里同时有 `bSkinState`（开关）和 `SkinState`（材质参数集）时，两个在 Python 里都叫
  `skin_state`，拿到的是那个 bool。导入脚本给它赋参数集失败，又被一句 `except: pass` 吞掉——结果参数集从来没挂上，
  **UE 版的出汗和潮红几个星期里一直没生效**，直到 11-22 做汗珠时三档湿度拍出来一模一样才发现。现在参数集叫 `SkinCollection`，
  没挂时 BeginPlay 自己按路径加载，赋值失败会报警告。教训：属性名不要只差一个 b；`set_editor_property` 的失败不要静默。
- 各向异性的符号：见"皮肤和头发的近景"。+0.8 用了很久，高光一直是顺着发丝的亮线，没人把它当高光带。
- 材质 Custom 节点接向量参数要选 `RGBA` 输出：默认输出是 RGB，代码里写 `.zw` 编译失败，游戏里整个材质变成灰色棋盘格
  （日志 `Failed to compile Material`）。
- 实例参数写了一半脚本就报错的话，实例已经被 `clear_all_material_instance_parameters` 清空——同样是一头灰发；修好脚本重跑即可。
- 测帧率要同一时刻 A/B：笔记本显卡热了以后同一画面会慢 7 %（下午 49 fps，傍晚 45 fps），和改动无关。
- Python 里结构体数组的元素是拷贝：改完要收集起来整个赋回去（骨骼网格的材质槽就是这样丢的）。
- 导入骨架后要立刻 `save_directory`，否则网格的 skeleton 回来是 None。
- `unreal.Quat4f` 不能带值构造；`set_bone_track_keys` 要 `unreal.Vector` / `unreal.Quat`。
- 编辑器在后台时 `take_high_res_screenshot` 不出图：检查图一律走 `-game` 进程。
- 检查图要等相机读到轨道参数（`IsSetUp`）再开拍，否则第一个机位是默认值。
- 1920×1080 的窗口在这台笔记本上会被系统缩成奇数尺寸（x264 拒收）：录片用 `-RenderOffscreen`。
- 录片逐帧存 PNG 时每帧 0.4 秒都花在压缩上（66 秒的片子录 13 分钟）：逐帧存 BMP，编码完删掉。
- 骨骼网格的包围盒是站姿的：角色躺下后头在盒外，脸部特写时**整个身体被视锥剔除**（人突然消失）。
  两具身体的 `BoundsScale` 设成 6。
- 灯光强度 / 曝光怎么改都不变的"高光"多半不是高光：这次鼻梁上的白斑是太阳直射的漫反射。
  用 `ShowFlag.Specular 0`、`ShowFlag.DirectLighting 0` 这类开关一次跑一组对照最快。
- **光追管线默认在后台编译**，没编完的命中着色器用"全黑替代材质"顶着：路径追踪出来一片黑，带命中光照的反射也是黑的。
  出图和录片的进程加 `-dpcvars=r.RayTracing.NonBlockingPipelineCreation=0`（`ue.ps1` 已带）；第一次链接要 3 分钟，之后有缓存。
- **房间外壳是朝内的单面平面**：光线从背面来就直接穿过去。Lumen 给表面缓存算阴影的光线因此让太阳穿过屋顶和墙，
  整个房间都在反弹阳光（间接光是基准的 3 倍）。房间材质一律双面，再加 `r.LumenScene.DirectLighting.HardwareRayTracing.ForceTwoSided=1`。
  判断谁对谁错的办法：出一张路径追踪做基准，再用 `r.Lumen.Visualize.IndirectDiffuse 1` 加各类灯的 ShowFlag 看间接光从哪盏灯来。
- 5.8 里 `r.Lumen.HardwareRayTracing.LightingMode`：0 表面缓存、**1 间接光和反射都算命中光照、2 只有反射**（和后期体积里枚举的顺序不一样）。
  不确定的控制台变量用 `<变量名> ?` 打帮助到日志里看；`DumpConsoleCommands` 的输出不进日志。
- 桌面默认的渲染分辨率是自动的（1600×900 时只有 84%，靠 TSR 放大）：配置里写死 `r.ScreenPercentage=100`。
- 写文件工具会把内容里的 `\uXXXX` 变成字符；bash heredoc 会吃反斜杠。带反斜杠的脚本用写文件工具写。
- **材质编译失败是静默的**：`TextureSampleParameter2D` 采样类型设成 Linear Color、默认贴图却是引擎的 sRGB 默认贴图，
  母材质编不过，引擎悄悄换成默认材质（天空球变黑，屏幕上一行黄字 "skydome mesh ... does not cover"）。
  给参数一张线性的默认贴图；导入后在编辑器日志里搜 `Failed to compile`。
- 指数高度雾会把 10 km 外的天空球整个盖成雾色（看起来像"天空是平的"）：设 `fog_cutoff_distance`。
- Is Sky 的网格不用关"光追可见"：Lumen 的光追场景自己会排除它（`r.RayTracing.ExcludeSky`），路径追踪只让相机光线看见它
  （其余光线拿天光，不会算两遍）。关掉的话路径追踪的背景变成模糊的天光贴图，地平线以下是黑的。
- 编辑器开着时 `-game` 进程的日志是 `Saved\Logs\MishiUE_2.log`，不是 `MishiUE.log`。
- 机位表的 `bone` 也可以是男方的骨骼（`Bip000-R-Hand`：女方骨架里没有这个名字就找男方）；`"hide_her": true` 只留男方
  （看他的手、手腕）。路径追踪的机位自动把技能特效连同它们的灯一起关掉（特效不在光追场景里，只剩地上一片橙光更怪）。
- 机位表里 `from` 是**骨骼轴**方向；只有 `bone` 没有 `from` 是绕那根骨骼转（`yaw` / `y` / `zoom`）。
  一个机位同时给 `phase` + `at` 再拍很短的时间，拍到的是混合途中的姿势：先用一个 `_` 机位进入那个部位。
- **程序化网格的 UV 是 16 位浮点**（`FStaticMeshVertexBuffer` 默认半精度）：往一个 UV 里打包"整数部分 + 小数部分"会被截掉
  （特效的自发光色相变成黄 / 品红的色块）。2048 以内的整数能原样通过。
- 顶点切线会被引擎对着法线**正交化**：想借切线多带一个向量（真实法线）不行，带进去的是它垂直于法线的那部分。
- 双面材质画封闭网格时，背面的菲涅尔项是满的（`1 - saturate(N·V)` = 1）：发光外壳变成一整块白。按游戏的 `_Cull` 剔掉背面。
- Unity `ParticleSystemRenderer.BakeMesh` 默认把本地空间的粒子系统留在本地空间：烘焙时加 `BakeRotationAndScale | BakePosition`。
  一个技能里两个挂点可以重名（Skill3_hit01）：时间线节点不能按名字合并。
- **男方的手腕错位 = 上面说的"阶梯"**（用户 11-21："男性的动作似乎手腕有问题"）：前臂骨骼（单轴的肘关节）是阶梯的，
  而带着前臂蒙皮的扭转骨骼 `ForeTwist` / `ForeTwist1` 挂在**上臂**下面、自己有平滑的曲线。于是手掌骨骼跟着停住的前臂走，
  前臂的皮跟着扭转骨骼走：旧轨道里手掌离前臂末端平均 1 cm、最大 8.8 cm，前臂骨和扭转骨最多差 21°——手腕被扯开、还一跳一跳。
  去掉阶梯后最大 0.13 cm / 0.3°。量法：在上臂空间里分别用"前臂 → 手"和"ForeTwist → ForeTwist1 → 末端"算手腕位置，求差。
  `python Tools\check_tracks.py Import\<切片>` 一条命令出这三样：阶梯轨道数、负缩放骨骼、两只手腕的错位。
  女方同理（a08 和蜜室都已重新导出）。eros15_07 女方 445 条、男方 178 条骨骼轨道是阶梯的，脚趾一跳 50°、男方小腿一跳 24°。
- **重建母材质后，别的切片整个变灰**：`mishi_materials.Graph` 原来是把母材质资产删掉再新建——所有切片里引用它的材质实例
  都丢了父级（没有父级的实例 = 引擎的灰色默认材质，带棋盘格），只有当时正在导入的那个切片被重新关联。
  a08 那次升级母材质版本之后，eros15_07 的 89 个实例里 87 个没有父级，一周后才发现。现在母材质**原地重建**
  （清空节点重搭，资产不换），实例的父级一直在；检查：`python Tools\ue_remote.py Tools\check_parents.py`。
- **出图 / 录片等着色器和资源编译完再开拍**（`StepShots` 开头）：材质的着色器还在编译时画出来的是灰色默认材质，
  贴图还在生成时是灰块；缓存是冷的（母材质刚重建、换了机器）时整部片子都是。
- **右肩塌陷 = 一根镜像的辅助骨骼**：她两肩的三角肌各由一个辅助球骨骼撑着（`GeoSphere001` / `GeoSphere002`，挂在上臂下面，
  随手臂反向转动）。右边那个是左边的镜像拷贝，缩放是 (-1.133, -1.133, -1.133)。FBX 导入建参考姿势时把镜像去掉了
  （旋转不变、缩放变正），而动作轨道里还是负缩放 —— 蒙皮矩阵 = 动画 × 参考姿势的逆，两边不一致，这根骨骼管的那块皮
  就绕着关节被翻到身体里去了：肩头没了，手臂像从腋下长出来（手臂离绑定姿势越远越明显）。
  过原点的镜像（三个轴都负）在"动画 × 逆绑定"里本来是抵消的，所以 `mishi_anim.py` 写轨道时把它去掉；
  只有一两个轴为负的是真镜像，保留并报警。查法：`female_anim.bin` 里找缩放为负的骨骼，对比骨架参考姿势的缩放。
- 出图 / 录片的 `-game` 进程也开着 Python 远程执行：它在跑的时候 `ue_remote.py` 可能连到它而不是编辑器
  （报 `module 'unreal' has no attribute 'CustomMaterialOutputType'` 之类缺编辑器类的错）。等出图进程结束再导入。
- **DLSS 开了又关、关了又开，中间只隔十几帧，显卡会缺页崩溃**（日志 `LogD3D12RHI: Error: PageFault ... GPU Crashed or D3D Device Removed`，
  进程退出码 3）。出在路径追踪定格图上：每张图"关 DLSS → 拍 → 开 DLSS"，两张图之间只有半秒。见"画质选项"里路径追踪那条。
  面板上连续点"画质"按钮各档之间至少隔了一次点击的时间，量帧率时每档隔 1 秒以上，都没出过问题。
- **量帧率时先看显卡是不是只有自己在用**：`nvidia-smi` 看占用和功耗，`timing.json` 里显卡那块秒表（card ms）在 10 和 55 之间跳、
  和画质档位无关，就是有别的程序在分显卡。两天里量出的"DLSS 各档忽快忽慢"全是这个原因，不是 DLSS 的问题。见"画质选项 · 帧率"。
- **循环的特效不能烘"前 N 秒"拿去循环**：粒子是随机发射的，末帧和首帧是两批粒子，接缝处全体换人。
  要烘成周期性的一段（见"UR 光环"）。另外带预热（prewarm）的系统重启后的头几帧粒子数也不稳（19 → 9 → 25）。
- **特效材质第一次被画时会漏**：引擎可能还在给它建管线状态，这几帧就不画——技能 1 的第一刀在出图里时有时无地缺一串火花，
  画面渲染得快的时候（DLSS 质量档）整帧特效都没有。开场时 `FMishiFx::Prewarm` 用每个特效材质各画一个半毫米的三角形（24 帧）。
- **出图进程的日志窗口被点一下，整个进程就暂停**（Windows 控制台的"快速编辑"：标题变成"选择 ..."，写日志的线程卡住）。
  `ue.ps1` 不再带 `-log`（没有控制台窗口，日志照样在 `Saved\Logs`）。
- PowerShell 的 `Start-Process -Wait` 等的是**整个进程树**：引擎拉起的子进程不退出它就一直等（DLSS 的 `nvngx_update.exe`）。
  改成 `-PassThru` 之后 `$p.WaitForExit()`（先取一次 `$p.Handle`，否则退出码读不到）。
- **机位跳进技能中段马上拍，特效是空的**：引擎默认等一个网格的管线状态（PSO）编译好才开始画它，头几帧没有。
  出图 / 录片的进程带 `r.PSOPrecache.ProxyCreationStrategy=0`、`r.AsyncPipelineCompile=0`（`ue.ps1` 的 `$Capture`）；
  正常运行不受影响（特效在技能开始 0.7 秒后才出现，那时早编译好了）。
- `shots` 是窗口模式：要的分辨率比屏幕大就被系统缩小（要 3840×2160 得到 1423×889）。大图走 `stills`（离屏），
  机位表里不写路径追踪就是 Lumen 画面。
- **解包出来的动作片段里有"阶梯"**：游戏把片段存成每个浮点一条流，恒定不变的分量（单轴关节四元数的 x、y：前臂、小腿、指节、嘴角）
  是带无穷大斜率的阶梯流；写回成四元数曲线后，这种关键帧的出斜率是 `(-Infinity, -Infinity, 0.04, -0.01)`，Unity 重建片段时
  **一个分量无穷大就把整个关键帧当阶梯**——前臂停 40 帧再跳 2.4°，手指一跳 20°（游戏里是平滑的）。特写里手一抽一抽就是它。
  Unity 导出端的 `MishiUeExport.Unstepped` 把"前后两个关键帧数值相同"的无穷大斜率改成 0 再采样；数值真的变了的阶梯保留。
  查法：对成片逐帧求差（单帧尖峰），再看 `female_anim.bin` 里哪些骨骼"多数帧不动、偶尔一跳"。
- 她的朝向不能凭感觉：站姿朝 -19°、展示姿势 +52°、技能里到处转（按两肩的连线算）。机位的 `yaw` = 她的朝向 + 20 时正对她。
- **Git Bash 里直接调 `UnrealEditor.exe` 会把地图路径改掉**：`/Game/Mishi/Maps/a06_s01` 被 MSYS 当成文件路径，变成
  `C:/Program Files/Git/Game/Mishi/Maps/a06_s01`（日志 `Failed to enter ...`，进程照样以 0 退出，一张图也没有）。
  要自己拼命令行就在 PowerShell 里拼；`ue.ps1` 没这个问题。
- **特效母材质缺哪个就只建哪个**（`mishi_fx.build_masters`）：整套重建会把别的切片已经导入的实例的父材质抽掉，
  和天空母材质是同一个坑。

## 还没做 / UE5 能继续发挥的方向

- 蜜室切片的 Effect 层（液体、粒子）：可以走展示切片同一条"Unity 烘焙、UE 回放"的路；或者 Niagara + 贴花（要在编辑器里手搭）
- 蜜室切片的弹簧物理（`springs` 目前只有展示切片在配；蜜室的动作是手 K 的，头发不动）、胸部
- 特效：路径追踪里看不到特效
- Groom 发丝（没有发丝数据，只有发片）、Substrate 皮肤、路径追踪的动态片段（Movie Render Queue）
- 头发近看像"铁丝"：发片贴图只有 512 px，每缕画得粗。可以试 AI 放大贴图，或在材质里把每缕再分细
- 潮红只是全身偏暖；脸颊 / 耳朵 / 胸口的局部红晕需要一张区域遮罩（游戏的 MGAC.A 不是）
- 男性：头部没有皮肤包的微法线和肤色细节（包里没有男性头部的皮肤，只有汗和厚度）；他的阴毛区边缘太柔，没被判成"自己的特征"；
  眼睛的大小参数和眼睑遮蔽图照用女性的；`pc_a00_nk_dick` 那块材质没有烘焙图（HS2 的对应部位是另一个网格、另一套贴图）
- 回忆模式、换身体、更多场景和房间、选择菜单
- 打包（Cook）：中文字体在打包版里需要带一个 CJK 字体

## 别的游戏的角色：菲欧娜 · 白色荷叶短裙（`fiona_s01`，洛奇英雄传：逆命 PCF_005）

12-05 用户："把 vindictus fate 中的 fiona 的 005 那个模型也加入进来"。她不在 Unity 工程里，模型、动作、材质另走一条路：

```powershell
# 1. 她自己的动作：客户端 Fiona/Animation/Sequences 里的 AnimSequence -> .psa（UE Viewer，一个包一次调用）
#    战斗站姿 battle_idle / 展示 Rest_Idle / 互动 Emo_Cheering_Bel、Emo_Dance / 技能 ActiveSkill01、02 / 大招 ActiveSkill05 /
#    受击 Damage_Strong_Front_Begin / 倒下 Die_Front  -> D:\vindictus_exports\fiona_anims
# 2. Blender 3.6：PCF_005.blend（ripper_tpose 导出的）+ 这些 .psa -> Import\fiona_s01\female.fbx、anims\<clip>.fbx、textures\
& "D:\Program Files\blender-3.6.15-windows-x64\blender.exe" -b E:\game_export\Vindictus\Fiona\blend\PCF_005\PCF_005.blend --python Tools\fiona_build.py -- Import\fiona_s01 D:\vindictus_exports\fiona_anims
# 3. 切片文件（场地、灯光、镜头用 m02_s01 的城堡屋顶），再导入
python Tools\make_fiona_slice.py
powershell -File _work\scratch\import_new_slice.ps1 -Slice fiona_s01 -Steps "textures audio bodies room materials level"
powershell -File Tools\ue.ps1 shots -Slice fiona_s01 -Tag look
```

- **骨头名**：镜头代码认 3ds Max Biped 的名字，`fiona_build.py` 把主干骨改名（pelvis -> Bip001 Pelvis、head -> Bip001 Head ……）。
  她的头骨正前方是 +Y（ROE 的是 -Y），菜单的脸部照用 `make_menu.py` 的 `FACE_FROM`。
- **动作**：每个动作一个 FBX（Blender 导出的位移 UE 读得对），`import_slice.py` 的 `fbx_clips` 导入，没有 Unity 的 `female_anim.json`。
- **坑：动作把她拉变形了**（12-05 用户："站立姿势都变形了"）。动作是做在基础身体的骨架上的，每根骨头的位移都存着，这件衣服的骨长
  和它不一样；游戏按网格自己的骨长播（平移重定向 Skeleton）。所以只有 root 和 pelvis 留位移，其余只留旋转；衣服、羽毛、胸部物理
  的骨头在游戏里是物理驱动的（动作里是 150° 乱转的值），整条去掉，停在绑定姿势。之前裙子整个被扯没了。
- **材质**：当成场地那一类（ROE/Environment：底色、法线、MGA），走 lit / masked 母材质；眼球、头发、眉毛、睫毛的颜色是节点算出来的，
  在 Blender 里烘焙成底色图；UE 的法线绿通道先翻一次（导入时会再翻回来）；ARM -> MGA（R 金属、G 1-粗糙、B AO）。
  假眼球反光、眼影、泪腺三层半透明壳删掉了。
- **坑：胸部凹进去**（12-05 用户："胸部凹进去了"）。不光位移，辅助骨的旋转也是按另一套骨头朝向做的（breast_l 约 100°，
  *_side_inn、*_in/_out、clavicle_pec/scap、latissimus 这些修正骨到 180°）。现在只留主骨架的旋转（`KEEP_ROTATION` 白名单），其余停在绑定姿势。
- **皮肤**：脸、手、上身、腿用 ROE 的皮肤母材质（`make_fiona_slice.py` 的 `SKIN`，光泽 `SKIN_GLOSS`）。
- **眉毛**：一根根的发丝卡片，太细，硬裁切下远处看不见，贴图里把发丝加粗（`THICKEN`）。
- **乳摇**：游戏里是运行时物理，这里给两侧 breast_physics_01..04 各加一条骨骼弹簧（`BREAST_SPRING`）。
- **武器**：游戏里的长剑 SK_Longsword01 挂 weapon_r（右手），盾 SK_Shield01 挂 shield_l（左前臂），UE Viewer 导出到
  `D:\vindictus_exports\fiona_weapons`；`fiona_build.py` 把它们放到挂点骨的绑定位置、权重全给那根骨，成为身体的一部分。
- **头发、裙子、羽毛的物理**（12-06）：`Tools/fiona_chains.py`（Blender）列出她的骨链写到 `Import/fiona_s01/fiona_chains.json`
  （头发分叉，分叉的那根骨头不进弹簧，留着当锚点）；`make_fiona_slice.py` 的 `SPRING_KINDS` 用 ROE 调好的数（m02 的头发、
  j08 的裙子、g05 的飘带），碰撞体挂在她改过名的主骨上（ROE 的臀部球是 Biped 轴向的偏移，没搬）。共 99 条链。
  ```powershell
  & "D:\Program Files\blender-3.6.15-windows-x64\blender.exe" -b E:\game_export\Vindictus\Fiona\blend\PCF_005\PCF_005.blend --python Tools\fiona_chains.py -- Import\fiona_s01
  ```
- **语音和音效**（12-06 用户："加上特效和语音"）：游戏里她自己的语音（攻击、重击、受伤、倒下）和通用的挥剑声，UE Viewer
  `-sounds` 导出成 wav 到 `D:\vindictus_exports\fiona_voices`。`Tools/fiona_swings.py`（Blender）从动作里找挥剑的时刻
  （剑尖相对骨盆的速度峰值），写到 `fiona_swings.json`；`make_fiona_slice.py` 的 `cues()` 在每次挥剑配挥剑声，最用力的几下
  （间隔 1.2 秒以上）配喊声，受击、倒下开头各一声。
- **特效：剑的拖尾**。她游戏里的特效是 Niagara，搬不过来；`Tools/fiona_fx.py` 用 `fiona_swings.json` 里每帧剑根、剑尖的位置
  烘焙成我们播放器自己的格式（`fx/fx_<action>.bin`，MFX1，kind 0 三角面），每帧一条最近 0.22 秒的带子（帧之间 Catmull-Rom 补点），
  越快越亮、越旧越淡；两层叠加（UnlitMaster，_DstBlend One）：游戏的刀光渐变 T_Gra_02_e 和风丝 T_AuraLine_04（导出到
  `D:\vindictus_exports\fiona_fx`）。技能 1、2、大招和互动 1 有。
  ```powershell
  & "D:\Program Files\blender-3.6.15-windows-x64\blender.exe" -b ...\PCF_005.blend --python Tools\fiona_swings.py -- Import\fiona_s01
  python Tools\fiona_fx.py; python Tools\make_fiona_slice.py
  powershell -File _work\scratch\import_new_slice.ps1 -Slice fiona_s01 -Steps "audio effects level"
  ```
- **还没有**：游戏里技能的其他特效（风浪、盾的火花、冲击波）。
  大招会让她跑出好几米（动作自带的位移），镜头跟着走。

## 镜头：任意角度、视野

12-06 用户："目前这个角度能变成任意角度么，镜头的视野太窄了"。
- **上下角度**（用户随后："上下也要能360旋转，所有角度不要有限制"）：原来只能在游戏 Cinemachine 的三档机位（低 / 中 / 高）之间拖。
  现在拖出 0..1 后按端点那一档的半径继续绕球面，没有尽头：越过头顶到她背后、钻到地板下面再转回来（`DegreesPerY` = 60，
  Y 每多 1 转 60°；Y 只在一整圈内回绕）。画面的"上"取球面切线方向，越过正上方 / 正下方时画面连续翻过去，不跳。
  三档机位以外不做防穿墙（不会被墙或地板拉近），所以转到地板下面看到的是舞台底面。
  拍图文件里 `y` < 0 仍表示"游戏默认高度"，所以拍图只能用 > 1 的值绕到下方（例如 y 4.8 是正下方附近）。
- **鼠标，Blender 式**（用户："做成类似blender的控制视角的，比如鼠标中键，或者alt"）：
  中键拖 = 绕她转（上下左右）；Shift+中键拖 = 平移（镜头上移 / 下移 / 左右）；Ctrl+中键拖 = 拉近拉远；
  Alt+左键 等于中键（Blender 的"模拟三键鼠标"），Alt+Shift+左键平移、Alt+Ctrl+左键缩放。
  原来的照旧：左键拖转、右键拖平移、Shift+左键平移、滚轮缩放。中键单击不拖（移动 < 4 像素）或 Home = 回到游戏默认视角。
  平移不再限制在游戏的方框里，步长随距离变（远了一步大）。
- **视野**：游戏原来是竖直 25°（长焦）。现在默认 45°；面板"视野"按钮在 25 / 35 / 45 / 60 / 75° 之间轮换，`[` `]` 每次 ±5°（15..90°）。
  技能镜头（游戏自己的机位）还是它自己的视野；拍图文件里的 `fov` 优先于这些。

## 换衣服、隐藏衣服（先在伊娜丝上实验）

12-06 用户："加个隐藏衣服的功能"、"还有能选衣服，换衣服的功能，可以先用inase做实验"。
- 游戏的战斗服模型是"身体 + 衣服"合成的一整个网格，衣服下面没有身体，所以不能只藏衣服的材质。做法是**换整个身体**：
  `AMishiCouple::Dress`（`UMishiDress`，一个 PoseableMesh）每帧在她的动作和骨骼布料算完后按骨骼名字复制她的姿势，原来的身体隐藏
  （它一直在 tick，不会停）。**不用引擎的 Leader Pose**：服装多出来的骨骼（a08 的小腿 / 大腿 / 上臂扭转骨，裸身的大腿、上臂扭转骨和
  小腿辅助骨，a06 都没有）会被它留在绑定姿势的位置，皮肤被拉回去——用户看到"脚踝有问题"、"手臂手肘的位置也有问题"。
  现在这些骨骼按**名字**挑跟随的骨骼（在父骨骼和父骨骼的子骨骼里）：`LCalfTwist` → L Calf、`ThighTwist` → Thigh、`ArmTwist` → UpperArm；
  名字对不上、又在关节上的辅助骨（`knee_L`、裸身的 `Point_ankle`）取上下两根骨骼的中间；其余跟父骨骼。保持服装自己的相对位置（不会额外扭转）。
  **不能按绑定姿势的朝向挑**（3ec9745 那样做过）：绑定时腿是直的，大腿小腿朝向一样，结果小腿扭转骨还是挂在大腿上；还把乳房骨挂到了脖子上。
  她有的骨骼**原样复制**（位置和旋转都照抄她的）。不要"按两套绑定姿势的差补偿旋转"：两套是在不同姿势下绑定的（裸身的手臂和 a06 差 17°，
  a08 的腿差 6.8°），关节位置又照抄她的，补偿后肢体偏离了自己的骨骼链——裸身弯着的手肘被拉成一个长尖角（用户："右胳膊肘弯曲的地方，有一点点不对"）。
  换衣服时日志（`Saved\Logs`）里有 `MishiDress ...`：每根和她绑定姿势不同的骨骼、每根多出来的骨骼跟了谁——改规则后先看这个。不能简单挂在父骨骼下：Biped 把 a08 的小腿扭转骨 `LCalfTwist` 挂在**大腿**下，膝盖一弯它不跟着转，
  a08 的护腿蒙在它上面，护腿和凉鞋就对不上（用户："衣服换成嫉妒女神后脚脖子还是不对"）。
  骨骼名在 UE 里空格变成连字符：拍图的 `bone` 要写 `Bip001-L-Foot`；`from` 是骨骼局部方向、`distance` 单位厘米（看脚踝用 `[0,0,-1]` / `[0,1,0]`、70）。服装的模型是别的切片已经导入的身体（同一套骨架），打包时 `/Game/Mishi` 整个都会带上。
- slice.json `"outfits": [{"label", "mesh", "nude"}]`：mesh 空 = 切片自己的身体；`nude` 那一套就是"隐藏衣服"换上的。
  `Tools/inase_outfits.py` 给 `a06_s01`、`a08_s01` 写上：审音者（a06）、嫉妒女神（a08）、无（`eros04_10` 的裸身 `pc_a01_nk`）。
  **重跑 make_showcase.py 后要再跑一次它**，然后 `import_slice.py <切片> level`（关卡里的 SliceJson 才更新）。
- 有多套服装时，点击 **服装** 或按 **I** 打开列表，按名称点选，当前服装高亮。按 **C** 仍可轮换，**U** 切换显示。
  列表打开时按 **Esc** 先收起列表。拍图文件可以写 `"outfit": N`。
- 已知：武器是战斗服网格的一部分（a06 的琴），换成别的服装后武器就没了；别的服装里本切片没有的骨骼（比如别人的裙摆）
  只摆在绑定姿势，不会摆动；表情的 morph 不跟过去。

## 衣柜

工具支持原有的 a、g、j、m 和新增的 b、c、k。新增三位的服装尚未导入。以下命令只检查文件，均不会启动 Blender 或 UE。

```powershell
python Tools/make_wardrobe.py export --dry-run --families b c k
python Tools/make_wardrobe.py lists --dry-run --families b c k
powershell -File Tools/wardrobe_import.ps1 -Only "b c k" -DryRun
```

换装清单只引用 UE 已有网格，保留专用的换装列表。导入工具按角色查找需要重建的关卡，
中断后会再次处理清单比关卡新的项目。每导入 15 套服装重启一次编辑器以释放显存。

12-06 用户："把互动场景里伊娜丝的其他衣服也加上"、"其他角色的都加上"。菜单里有的四位（伊娜丝 a、露妃 g、琳恩 j、天乃宫妃 m）
每套服装都做成一个"衣柜切片" `Import/wardrobe_<id>`（kind `wardrobe`：只有身体，没有动作和关卡），她所有场景（战斗展示、密室）的
"服装"按钮都能换上。编号战斗服的中文名来自游戏的 BattleSuitName（`Tools/make_wardrobe.py` 的 `SUITS`），时装按 blend 名翻译（`COSTUMES`）。

```powershell
# 0. 材质缓存（没有的角色先补：ripper_tpose）
cd E:\code\othercode\ripper_tpose; py -3 scripts\riseoferos\hq_material_data.py j02 --out E:\game_export\RiseOfEros\_meta\_hq_materials --all
# 1. Blender 导出：<game_export>/<Name>/blend/pc_<id>_hd/*.blend -> Import\wardrobe_<id>\female.fbx（+ materials.json / textures）
py -3 Tools\make_wardrobe.py export [--force] [id ...]
# 2. UE 分批导入（-Force 重导网格），再写各场景的 outfits 列表并重做相关关卡
powershell -File Tools\wardrobe_import.ps1 [-Only "a02 g05"] [-Force] [-NoLevels]
```

导出（`Tools/wardrobe_export.py`）踩过的坑：
- blend 里骨架挂在一个转了 90° 的空物体下（Unity 的 Y 朝上），单位是米：先脱离父物体、把变换烘进数据，再放大 100 倍。
  只靠 FBX 的单位换算，进 UE 的身体只有 1.6 cm 高。
- Blender 的骨骼 Y 轴沿骨头，Unity/Max 导出的是 X 轴：`UMishiDress` 把两套绑定朝向之差**吸附到最近的 90° 轴向排列**
  （`SnapToAxes`），只换轴，不补姿势差（补姿势差会让手肘变尖，见上一节）。
- 材质槽名用游戏材质名（去掉 `HQ_`；头部的 eye/brow/lash/eye_overlay 换成 `pc_<字母>_nk_*`），导入器从游戏数据做材质。
  时装零件（`Rouffe_BrideBra_obj001@bride`，导入器跳过带 `@` 的名字）和缓存里没有的，取 blend 里打包的贴图
  （Albedo / MGA / Normal / Emission，按名字前缀认：Blender 名字最长 63 字符，会截成 `..._rgbx_Alb`），写进 materials.json。
- UE 的 FBX 导入会把材质名末尾的 `_skin<N>` 截掉（`pc_a07_hd_skin2` -> `pc_a07_hd`，后面加 `_`、改成 `-skin` 都没用），
  所以导入器按 **imported_material_slot_name**（FBX 里的原名）找材质；`-skin<N>` 再换回 `_skin<N>` 查游戏数据。
- 镜片：blend 叫 `<零件>_Transparent_mat`（还可能被截成 `_Transpare_mat`），游戏数据叫 `<零件>_Transparent`：按前缀对上。
- 挂在骨头上的硬零件（头纱、头冠、兔耳、戒指）在 FBX 骨骼网格里不存在"挂"这回事，会留在半空：导出前改成整块蒙皮到那根骨头。
- 覆盖导入会保留旧的材质槽：mesh_options 打开 `reset_to_fbx_on_material_conflict`。
- 一次编辑器会话连着导入几十套 4K 贴图的服装，显存涨到 11 GB 时 D3D12 设备丢失、编辑器退出过一次（12-06 21:28）；
  已导入的不丢，用 `-Only` 从断点接着导。琳恩 j01 系列的贴图缓存要 `hq_material_data.py j01 --all --force-exports` 补。

**菲欧娜的"无"**（`Tools/make_fiona_nude.py` -> `Import/wardrobe_fiona_nude`）：游戏里她所有服装底下的基础身体
（`Fiona_BaseBody.blend`，去掉白色打底的 `inner` 壳），走 `fiona_build.py --body`，材质和她的服装一样处理。

## 换身体为什么老出问题，以及加新模型前的检查表

12-06 一天里换身体出了五次关节问题（脚踝两次、手肘两次、大腿根一次），用户："总结下为什么总是有问题，尽量其他模型能避免"。

**根本原因**：把一具身体套到另一具的骨架上，两者可以在四个互不相干的方面不同，每一方面要用不同的办法处理。
我每次只处理了当时暴露的那一个，而且有两次把一个方面的办法错用到另一个方面上：

| 两具身体哪里不同 | 例子 | 正确处理（`UMishiDress`） | 用错办法的后果 |
|---|---|---|---|
| 1. 多出来的骨骼 | a08 的小腿扭转骨、裸身的膝盖辅助骨 | 按**名字 / 骨架层级**找它该跟的骨骼；关节处的取上下各一半 | 按绑定朝向找：腿直的时候大腿小腿分不出来，护腿留在大腿上 |
| 1b. 扭转骨不挂在自己那段肢体下 | a10 / a11 / a12：大腿扭转骨挂在**脊柱**下，上臂扭转骨挂在锁骨下 | 名字里有 twist 的，按"左右 + 肢体"在**整副骨架**里找（`TwistLimb`） | 只在父骨骼和兄弟里找：靴筒留在原地拧成一团（"探秘者的腿有问题"） |
| 1c. 同名不同物 | 两套衣服各有一根 `skirt_L_01` / `shoulder_R` / `AC-ankle` / `Prop1`，位置差 10 cm 到 1.7 m、朝向差 120°~145° | 非身体主干的同名骨骼，绑定差 > 4 cm 或换轴后还差 > 25°，**不认作同一根**，跟父骨骼走（日志 `a namesake only`） | 照抄：65 套里筛出 87 根，肩甲、裙摆、脚踝被带歪 |
| 2. 骨骼轴向约定 | Blender 导出的骨骼 Y 沿骨头，Unity 的 X 沿骨头；Biped 左右镜像 | 朝向差**吸附到 90° 的整数倍**（`SnapToAxes`），只换轴 | 不处理：整个身体塌成一团 |
| 3. 绑定姿势 | 裸身手臂比 a06 低 17°；菲欧娜基础身体前臂差 37° | **不补偿**：直接抄她的朝向（吸附后的轴向除外） | 把姿势差当轴向差补上：弯着的手肘被拉成尖角 |
| 4. 关节位置 / 比例 | 菲欧娜基础身体：肘 5.7 cm、手 20 cm、髋 6.9 cm | 差得远（> 4 cm）的骨骼走 **FK**：抄她的朝向，位置用自己的骨长从父骨骼推 | 抄她的关节位置：手肘、大腿根被撕开 |

另外两个流程上的原因：
- **验证方式不对**。前几次是拍全身图"看着差不多"就说修好了，关节在画面里只有几个像素，或者干脆在画外。
  有两次机位跑到地板下面，拍到的是黑图，我还是往下走了。
- **没先看数字**。日志里早就能看出问题（哪根骨骼跟了谁、绑定差多少度多少厘米），我是在用户第三次说不对之后才加的日志。

**加一个新身体 / 新角色前，照这个顺序做**：
1. 导入后先换上一次，读 `Saved\Logs\MishiUE.log` 里的 `MishiDress` 行，不要先看图：
   - `not hers, goes with X`：逐条看 X 对不对（扭转骨跟的是不是它那一段肢体；关节辅助骨是不是"X and Y"）。
   - `bind differs N deg (axes traded: M deg), D cm`：M 应该在同一条肢体上一致；N−M 的余量是姿势差（正常，不补偿）；
     D > 4 cm 的应该带 `FK: its own lengths`，而且从那根骨骼往下整条都是。
   - D 很大而身体又是同一套骨架，说明导出的单位或坐标系错了（1.6 cm 高的身体、躺着的身体），回去查导出。
2. 蒙皮骨架和动作骨架不是一套的（菲欧娜基础身体是 Biped，她的动作是 UE 骨架）：在导出脚本里把肢体主骨**改名**成她的骨骼名并挂到她的骨骼下；
   辅助骨的权重按**骨架层级**（最近的已对应祖先）归并，不要按名字猜（`bow_02` 名字像手臂，其实挂在脊柱下）。见 `Tools/fiona_build.py --body`。
3. 再拍图，而且必须是：同一姿势、同一机位、**原版和换上去的各一张**，对着脚踝、膝盖、大腿根、手肘、手腕、肩各拍近景
   （`bone` + `from` + `distance`，骨骼名用连字符：`Bip001-L-Foot`）；至少再拍一个大动作（踢腿 / 抬手过头）。
   拍出来先确认画面里真的是那个关节，黑图、地板图不算。
4. 只有拍到并对比过的才说"修好了"；exe 里没点过的要明说。
5. **批量筛**：一次加很多套时，不要只抽查。`_work\scratch\run_all.ps1` 那样在每个场景里把每套各换一次，把 `MishiDress` 日志按套分段，
   机器筛三样：名字像肢体（thigh / calf / arm / boot ...）却一路跟到躯干骨的；`bind differs` 里 > 4 cm 或余量 > 25° 的；`a namesake only` 的数量。
   12-06 用户报"探秘者的腿"后这样筛了 65 套，才发现 1b 和 1c 是通病而不是一套的问题。

### 第五种不同：身体自己的权重撑不住她的动作（12-12，审音者隐藏衣服后右手肘有个尖）

前四种都是"骨骼放哪儿"。这一种骨骼全对，问题在**换上去的那具身体的蒙皮权重**：隐藏衣服换上的裸身是蜜室场景的
（`eros04_10` 的 `pc_a01_nk`），它的权重是给蜜室动作做的——那里手肘最多弯 85°。审音者抱琴的站姿右肘弯 116°、技能到 135°：
弯过 90° 以后，裸身肘部的线性混合蒙皮（前臂扭转骨 0.43 / 上臂 0.32 / 肌肉辅助骨）把手肘外侧挤成一个尖、上臂上一道折痕；
审音者自己的身体同样是这两根骨骼，但过渡更宽更缓，弯到 135° 还是圆的。查法：同一动作里按弯曲角度（`at`）拍 45° / 70° / 90° /
120° / 135°，原来的尖只在 90° 以后出现。

- **修法：把她手肘一带的权重搬到裸身的一个副本上**（`Tools/weight_transfer.py`，`python Tools\ue_remote.py Tools\weight_transfer.py all`）：
  副本 `/Game/Mishi/eros04_10/Female/female_battle`（蜜室场景用的原件不动），审音者和嫉妒女神的"无"指向它
  （`make_wardrobe.py` 的 `NUDE`、`inase_outfits.py`，再 `import_slice.py <切片> level`）。离肘关节 7 cm 以内整段换成审音者的、
  到 11 cm 渐变回原来的（没有接缝）；每个顶点在两具身体里**各自用自己的前臂骨骼**描述——沿前臂离肘关节多远、绕手臂转到哪个角度
  （角度从世界的上方量起：两套绑定姿势的手臂差的是绕手臂 17° 的滚转），取审音者手臂上最近的 4 个顶点按距离混合。
  改权重用 UE 5.8 的 `unreal.SkinWeightModifier`（`set_skeletal_mesh` / `set_vertex_weights` / `commit_weights_to_skeletal_mesh`）；
  它的顶点编号就是 FBX 的控制点顺序（身体在前、头发在后），写之前先用权重核对一遍编号。
- 顺带做了、但**不是这个尖的原因**的：她没有的辅助骨（肘 / 膝 / 踝 / 腕 / 锁骨的肌肉骨、肩的 GeoSphere）现在按**裸身自己的动作**学出的
  规则跟关节走（`Tools/helper_table.py`：从裸身的 10 段蜜室动作里，每根辅助骨找一根最能预测它的关节，留 40 个样本；
  运行时取最近的 3 个混合，超出样本范围按学到的比例继续转——`<网格>_helpers`，`UMishiHelperTable`）；她也有的辅助骨（肘尖骨、
  前臂扭转骨）保持"自己在父骨骼上的位置 + 她的相对动作"。控制台 `MishiDressHelpers 0 / 1 / 2` 对比（默认 1）。
  三种做法拍出来肘尖都一样尖——直到换了权重。
- 别的女主的"无"（`wardrobe_g_nude` / `j` / `m` / 菲欧娜）是她们自己的身体，没有改；她们的技能里手肘弯得深时可能有同样的问题，
  同一个工具改 `TARGET_FBX` / `SOURCE_FBX` / `COPY_MESH` 即可。

## 待办（12-07 用户："windows的版本就先做到这，todo都记一下"）

状态：5 个角色、10 个场景、70 套身体；最后提交 b94ddb1；exe 在 `out\package\Windows\MishiUE.exe`（约 9.2 GB）。

**已知没修的**
- 琳恩"偶像"（`wardrobe_j01_idol`）头发槽 `pc_j_nk_hair__UVMap` 缺材质。导入器已支持去掉 `__UVMap` 后缀回查，旧资源待重新导入验证。
- 换上别的服装后没有那套的武器和技能特效（武器是原场景身体网格的一部分）；别的服装的裙摆 / 飘带 / 头发骨只跟父骨骼，不摆动；表情 morph 不跟。
- 扭转骨只跟肢体整体转，不做扭转分配：手腕、大腿转得很大时那一段有轻微扭曲。

**没验证的**（代码改了、日志筛过，但没有按检查表逐关节拍图对比，也没在 exe 里点过）
- 65 套衣柜服装里只看过十来套的图；`a namesake only` 筛掉的 87 根骨骼对应的十几套（白耀圣铠、血月战鬼、私房天使、灵恩满溢、瑶华盛放、彼岸毒花、净世羽裳、医生 / 女仆 / 泳装 ...）只抽看了 3 套。
- 头纱、头冠、兔耳这类"挂在骨头上的硬零件"改成蒙皮后没拍图确认（新娘、婚纱、兔女郎）。
- 菜单新排法（5 张卡一行、多了换行滚动、"服装 N"）只截到过半屏；exe 里的镜头操作、C / U 键、"服装"按钮都没实际点过。
- 密室场景里换衣服只拍过圣誓者、探秘者两张。

**可以接着做的**
- 服装列表已有名称和直接点选，缩略图待做。新增角色的衣柜进度见 `docs/todo.md` 的 E2。
- 换衣服时把武器单独留下（把武器从身体网格里拆成独立部件）。
- 菲欧娜其他服装（PCF_001 ~ 012、067 的 blend 都在）和其余技能特效（风刃、盾击火花、冲击波）。
- 安装包 9.2 GB：衣柜服装的 4K 贴图可以降到 2K。

## iOS 版（`ios/`，原生 SceneKit，不用 UE）

12-07 用户："在当前mac mini上再改造成一个ios app"，然后离开 48 小时让我自己做完。Windows 已关机，只拷来了裸身伊娜丝
（`eros04_10` 的 `pc_a01_nk`）的通用格式资源，所以第一版是：**一个角色的查看器**——可转可缩放的 3D 影棚，站姿和密室姿势 4 的四段循环动作。

```bash
# 1. 资源：把单独备份的 local/ 放到仓库根目录，然后转换资源、放图标、生成工程
ios/tools/setup.sh
# 2. 编译、装进模拟器并截图（iPhone 18 Pro Max）
cd ios && tools/run.sh /tmp/shot.png 8
```

**衣服：嫉妒女神（a08，12-12 用户："inase嫉妒女神的衣服也加上，加个隐藏衣服的按钮"）**
- 从 Windows 拷来 `Import/a08_s01` 的 `female.fbx`、`female_anim.json`（只要骨骼表）、`materials.json`，以及游戏缓存里的
  `pc_a08_hd_body1/2` 贴图（Albedo、MGAC、`Normal__nrm`），放进 `local/src/`。贴图从 4K 缩到 2K。武器 `wp_a08` 不要：摆姿势时会悬在半空。
- `export_model.py --outfit a08 ... pc_a08_hd_skin,pc_a08_hd_body1,pc_a08_hd_body2`：只取身体和衣服三个材质的部分
  （它的头、头发、眼睛不要，头部一直用裸身模型的），用 a08 自己的骨架（215 根），写出 `outfit_a08.json/.bin`（3.7 MB）。
  头发网格里有 32 个三角形用的是 body2（发饰），保留下来了。
- `Outfit.swift` 每帧按骨骼名抄她的姿势，规则和 Windows 版 `UMishiDress` 一样（见上面"换身体为什么老出问题"）：
  同名、绑定位置相差在 4 cm 以内的骨骼抄她的朝向和位置，绑定朝向的差只吸附到 90° 换轴，**不补姿势差**（手臂差 17°，腿差 4°）；
  超过 4 cm 的走 FK；扭转骨按名字跟它那段肢体（`LCalfTwist` → L Calf）；其余跟父骨骼。不属于 Biped 主干的同名骨骼，
  相差超过 4 cm 或 25° 的不认（这里是 `knee_L/R`，相差 4.4 cm，跟大腿走）。启动时控制台打印 `MishiOutfit a08 ...`，逐条列出。
- 穿上衣服时：裸身身体的皮肤换成不画的材质，头保留；**不把脚放平**（凉鞋是带跟的，动作本来就是按高跟做的），身体也不下移。
- 材质：露出的皮肤 `pc_a08_hd_skin` 用皮肤着色器，贴图取 body1 的；衣服是 `Materials.cloth`：Albedo 的 alpha 小于 0.5 的地方镂空，
  MGA 分别是 R 金属度、G 光泽、B 遮蔽，双面渲染。
- 面板："隐藏衣服 / 穿上衣服"排在第二行最前面。启动默认穿着；`MISHI_NUDE=1` 让它启动时不穿。以后有第二套服装时，会多出"服装：X"按钮。
- 检查过的（近景截图）：脖子接缝、手肘、手腕、膝盖、护腿、凉鞋，站姿和姿势 3、4，都是 60 fps。
  没做的：表情 morph。
- **物理**（12-12 用户："衣服的物理效果加上"，`Cloth.swift`）：弹簧骨骼，和游戏用的 DynamicBone 一个思路。按名字挑会动的骨骼链：
  裙摆布条 `Skirt_*`、裙边长链 `Skirt_Chain_*`、腰链 `chain0*`、臂链 `chain_arm*`、发辫 `Braid*`、手链 `Bone02*`。
  同时挂着几条链的骨骼（`Skirt_L_00` 胯部的金属片）不动。每节是一个质点：保持到上一节的长度，受重力（按 1/90 s 一步），
  有阻尼，还有一点"回到姿势"的弹力。链子第一节固定在身上、只转动；最后一节补一个虚拟末端，让它也能摆。
  两条腿各有两段胶囊碰撞体（大腿 7.2 cm、小腿 5 cm 半径，大腿最上面 1/5 不算，那里是挂裙摆的胯片），布不会穿进腿里。
  **回弹力要很小（布和长链都是 0.003）**：一开始用 0.05，她弯腰时裙摆照样水平翘在身后，开不开物理看不出区别；
  0 的话会垂成一条直线，站姿时 A 字的下摆也会收拢。现在弯腰时裙摆自然往下垂，站姿时和原来的形状差不多。
  位置一下跳超过 0.5 m（换姿势时她被挪回中央、刚穿上）就从姿势重新开始，不会被甩出去。仍然 60 fps。
  **腰链修正**：它挂在 a08 骨架顶上的 `Root` 下面，这根骨骼没有对应的骨骼可以跟，原来留在绑定位置不动；现在挂在顶层骨骼下面的
  骨骼改为跟着骨盆走。没有父骨骼的骨骼用 rig 的变换，不再直接用世界坐标里的绑定位置。
  检查开关：`MISHI_NOCLOTH=1` 关掉物理；`MISHI_CLOTH=回弹,阻尼,重力倍数[,长链回弹[,前后片回弹]]`。
- **裙子和屁股穿模**（12-12 用户："动起来的时候裙子和屁股穿模了"），三处一起改：
  1. 碰撞体改用 Windows 版给 a08 配的那套（slice.json `springs.colliders`）：骨盆球 10.5 cm、上粗下细的大腿胶囊（8.2 → 5.4 cm）
     和小腿胶囊、左右臀部各一个球、大腿根后面各一个球；质点自身半径 1.2 cm。原来只有两条腿的胶囊，没有屁股。
     **臀部球的偏移不能照抄**：那是 UE 骨骼轴下的厘米数，和这边的骨骼轴对不上，用 `MISHI_COLLIDERS=1` 画出来，球在胯的两侧。
     现在按她站着的绑定姿势写世界方向的偏移（两侧 6.5 cm、向后 5.5 cm），再换算到骨骼自己的坐标里。
     `MISHI_GLUTE=两侧,向下,向后` 可以调。
  2. 碰撞原来只推质点，两节之间那段布还是直的，能横穿过屁股；现在每段在 1/4、1/2、3/4 处检查，在里面就把下面的点绕上面的点转出去。
  3. **前后两片盖布（`Skirt_M_*`）不自由下垂**：每片只有两节骨骼，弯不出屁股的弧度。自由下垂时，姿势 4 弯腰从背后看，
     屁股从后片中间穿出来；被碰撞推出去，又整块翘起来、把屁股露出来。现在回弹 0.2：基本保持原来贴身的形状，只轻轻晃动。
     两侧长布条照旧自由下垂。
- **一动裙子就翘起来**（12-12 用户："如果有动作的时候就翘起来了"）。先看数字：`MISHI_CLOTHLOG=1` 每 0.25 秒打印每条链末端
  离竖直向下多少度、离动作里的位置多远（`MishiCloth <动作> Skirt_L_06=角度/距离cm ...`）。改之前，技能、受击里布条末端到
  100°–165°（朝上），离原位 1 m 多；姿势 2 的裙边长链也到 120°–140°。Windows 版的弹簧有两样我没做，补上：
  1. **跟随**：每帧把骨盆这一帧的移动和转动按 60% 带给所有质点（Windows 是 inertia 0.5）。转身、跳跃，还有动作的位移每帧被挪回中央，
     原来全部变成甩布的速度。`MISHI_FOLLOW` 可调。
  2. **角度限制**：每节和动作里的方向最多差多少，从链根 30° 线性到末端 80°（Windows 的 limit_root / limit_tip）。
     被身体推出去时可以再多 20°。`MISHI_LIMIT=根,末端`（度）。
  改之后：战斗站姿、互动、受击的布条在 10°–60° 以内，技能和跳跃最多 70°–80°（腿本身也抬那么高），离原位 0.4–0.8 m。
  连拍大招、技能 1、受击，没有再翻到腰上去。弯腰的密室姿势里裙边长链和前后片会跟着身体转到 70°–110°，这是身体弯了，不是翘起来。
- **姿势 2 后片还是翘起来**（12-12 用户："姿势2的时候有问题，裙子还是翘起来的"）：从背后看，开物理后后片整块被顶起来、
  屁股露在外面；关掉物理是盖着的。原因：后片做的时候就贴在屁股上，本来就陷在臀部碰撞球里；碰撞把它推到球面上，
  中段检查又以上端为支点转动，越靠上的检查点放大越多（1/4 处的推出量放大 4 倍），整片被撬起来。
  改成**布在原姿势里陷进碰撞体多深，就允许它陷多深**（`pushOut` 的 `asMade`：有效半径取"原姿势那个点到碰撞体轴线的距离"和
  碰撞半径中较小的），只阻止它比原来更深。日志里后片 `M_02/M_03` 离原位从 7 cm 变成 1 cm；
  从背后连拍姿势 2、再看姿势 4，后片都盖着，和关掉物理时一样。
- **裙子动得太少**（12-12 用户："精细一点的裙子物理，人物动的时候，尤其是动作2，裙子都没怎么动"）。日志量出来：姿势 2 里两侧布条只摆
  10°–13°、末端移动 7–12 cm，前后片离原位 0–1 cm。改了四处：
  1. **相邻布条横向连接**：每侧三条布条（`Skirt_L_01…`、`_08…`、`_16…`），同一高度的点互相牵着（从末端往上一一对应，只限制拉开超过
     105%，不限制挤拢：布会折，不会伸长），一侧像一整片布。共 24 条连接。
  2. **跟随从 60% 降到 40%**，布条阻尼从 0.10 降到 0.05：身体的晃动更多变成布的摆动，也停得慢些。
  3. **风**：Windows 版给这套衣服配了阵风（周期 3.4 s）。这里是前方吹来的微风，强度在 2.2 m/s² 上下起伏（重力 9.8），
     布条受全额、链子受 1/4。面板"风"开关，默认开；`MISHI_NOWIND=1` 关。
  4. **前后片**回弹从 0.2 降到 0.03：有"不比原来更深"的碰撞兜底，可以晃了。
  结果：姿势 2 两侧布条末端移动范围 17–41 cm（原来 7–12 cm），前后片 1–4 cm，后片仍盖着；技能、受击没有翻上去；仍 60 fps。
  局限：裙子由骨骼链带动，一条布条只有 4–6 节，褶皱的细节取决于模型本身蒙皮，做不到逐顶点的布料模拟。
- **重力像是不对**（12-12 用户："动作2的时候看看裙子的重力是向下的么"）：姿势 2 两侧布条末端始终偏离竖直 35°–46°。
  逐个关掉风（`MISHI_NOWIND`）、碰撞（`MISHI_NOCOLLIDE`）、横向连接（`MISHI_NOLINKS`），全关也一样：不是它们。
  真正的原因是**回弹的量纲**：回弹是"每一步把位置往原位拉一个比例"，重力每一步只让位置移动 g·h² ≈ 1.2 mm（h = 1/90 s），
  回弹 0.003 对 40 cm 的偏移就是 1.2 mm，两者正好在离原位 40 cm 处抵消，裙子停在半空、跟着骨盆斜着。
  布条和裙边长链回弹降到 0.0003，前后片降到 0.01（仍然大致顺着身体盖着）。之后姿势 2 布条偏离竖直 8°–30°（会摆），
  站姿 1°–15°；侧面看裙子竖直垂下，背面后片仍盖着。顺带把角度限制改成"允许在原方向和竖直向下之间的任何方向"，
  只拦往上、往外甩：弯腰时原方向是斜的，只围着原方向限制会挡住下垂。
- **更飘、更软**（12-12 用户："裙子能再飘动一些么，柔软一些，现在太生硬了"）：
  1. 薄布只受 70% 的重力（`MISHI_LIGHT`），链子仍是 100%。
  2. 风加"湍流"：每个质点按自己的相位（第几条布条 × 1.7 + 第几节 × 0.9）受一个随时间转动的小推力，
     横向、顺风、上下三个分量频率不同，越往下摆越大（链根 35%，末端 100%，末端约 3 m/s²，`MISHI_FLUTTER`），
     于是波纹沿着布条往下走，各条布条不再同步晃动。链子只受 1/4。
  3. 跟随从 40% 再降到 30%。
  结果：站着不动时布条在 1°–20° 之间飘（原来 1°–15°），姿势 2 布条末端移动范围约 40 cm（原来约 20 cm）；
  连拍几帧，裙摆形状每帧都不一样；背面后片仍盖着；技能里没有翻上去；仍 60 fps。

**嫉妒女神的战斗动作（12-12 用户："嫉妒女神的战斗动作也加上"）**
- 从 Windows 拷来 `a08_s01/female_anim.bin`（16 MB，10 段），以及武器贴图 `wp_a08_rgbx_*`（切片自己 Unity 导出的那份，法线本来就是 RGB）。
  `export_model.py --outfit` 现在把这套骨架自己的动作一起导出（按它自己的骨骼顺序，镜像换算和她的动作一样），
  还写出 slice.json 的 parts（循环与否、放完接哪段），并按 Windows 面板的叫法加上标签：战斗站姿、展示、互动 1/2、技能 1/2、大招、受击、倒下。
  `outfit_a08.bin` 变成 20 MB。
- 播放（`Body.Source`）：她的每根骨骼按名字取这段动作里同名骨骼的局部变换（`Root_G` ↔ `Root`）；她特有的辅助骨保持绑定姿势。
  不补绑定姿势差，和穿衣服时同一个原则。非循环的动作放完接 `next`（技能、互动、受击 → 战斗站姿，倒下 → 躺地），面板高亮跟着变。
- 武器：剑挂在 `Point007_L/R` 和 `chain01–04` 上，这几根骨骼在 Biped 之外、挂在骨架顶上的 `Root` 下面，她的骨架里没有。
  播它自己的动作时，这些骨骼直接用动作数据，武器显示出来；其余时候隐藏。所以它们不进物理（之前当成"腰链"加了物理，其实是武器链）。
  材质名 `wp_a_08_hd`，贴图名 `wp_a08`：`Materials.cloth` 加了 `maps` 参数，否则剑是纯白的。
- 桌子只在密室姿势里出现。没穿衣服时会按脚踝高度把身体往下放，这个调整只往下、最多 3 cm：
  战斗动作的跳跃会把脚踝抬高半米，按原来的公式身体会被再抬一遍。
- 面板第二行是战斗动作。没穿衣服也能播，只是没有武器。没做的：特效、声音、受击和技能的镜头。

**不进 git 的东西都在 `local/`**（仓库是公开的，游戏资源不能提交；这个文件夹单独备份，换机器时拷到仓库根目录再跑 `ios/tools/setup.sh`）：
- `local/src/`（49 MB）：唯一必需的输入，裸身伊娜丝的 FBX、逐帧动作数据和贴图。
- `local/icon.png`（2 MB）：app 图标，是游戏模型的渲染图。
- `local/windows_tars/`（430 MB）：从 Windows 拷来时的原包；`inase_core.tar`、`inase_hm.tar` 是 UE 格式，`inase_src.tar` 就是 `src/` 的打包。iOS 用不上。
- 其余被忽略的都能重新生成：`ios/MishiViewer/Assets/`（setup.sh 转换出来）、`ios/MishiViewer.xcodeproj/`（xcodegen）、`ios/build/`（编译）。

**为什么不用 UE 打 iOS 包**：只有这台 Mac、只能跑模拟器，UE 对 iOS 模拟器支持弱，还要先装 60 GB 引擎；拷来的 `Content` 是 UE 专用格式，
没有 UE 读不了（`local/windows_tars/inase_core.tar`、`inase_hm.tar` 目前没用上）。原生 app 直接吃 Unity 导出的 FBX + PNG + 逐帧动作数据。

**转换（`ios/tools/export_model.py`，纯 Python）**
- Mac 上的 Blender 3.6 同样读不了 Unity 导出的 FBX（`KeyError`，蒙皮和材质都丢），所以用仓库自己的 `Tools/mishi_fbx.py` 解析：
  顶点、法线、切线（副法线定手性）、UV、材质分组、蒙皮簇（每顶点取最大的 4 个权重）。
- 空间用 FBX 自己的（右手、Y 朝上），换成米，正好是 SceneKit 的。动作是 Unity 的局部变换（左手），导出时沿 X 镜像：
  位置 (x,y,z)→(−x,y,z)，四元数 (x,y,z,w)→(x,−y,−z,w)。逆绑定矩阵 = 簇的 TransformLink 求逆。
- 一直保持 100 的矫正形态键 `E04_Shoulder_Right_001` 直接烘进网格；其余形态键没做。
- 输出 `model.json` + `model.bin`（21 MB：2.9 万 + 1.26 万顶点、211 根骨骼、10 段动作）。

**app（`ios/MishiViewer/*.swift`）**
- `Body.swift`：每根骨骼一个节点，`SCNSkinner` 蒙皮；每帧把动作数据插值后写进骨骼。**站姿是造出来的**：绑定姿势（T 字）把手臂放下、
  把高跟鞋脚型放平并整体下移 6 cm，加呼吸和重心轻晃；眨眼靠上眼睑骨骼（绕 Z 转 0.5 弧度）；眼球跟随镜头，只跟一半、最多 12°
  （她的眼球半径 1.75 cm，按真人的 28° 转虹膜会滑出眼睑）。播放姿势时自动把她挪回地板中央（动作里她站在桌边）。
  站姿的手臂放下 1.38 弧度、前臂弯 0.25；手指各关节绕骨骼自己的 Z 轴弯（指根 0.6 倍、中节 1 倍、末节 0.8 倍，越往小指越弯），
  拇指也弯一点，像手自然垂着的样子（12-12 加，之前是僵直张开的手）。
  **手腕**（12-12 用户要求检查）：前臂的扭转骨 `ForeTwist` 挂在**上臂**下面，不是前臂的子骨骼；只弯前臂时它还是直的，
  手腕一圈皮肤跟着它，手看起来折了。现在弯肘的同一个旋转（换到上臂空间、绕肘关节）也作用在 `ForeTwist` 上。动作里不会有这个问题，
  因为动作数据自己驱动扭转骨。**以后造姿势改任何骨骼，都要先查有没有挂在别处、却蒙着同一块皮肤的扭转骨 / Sub 骨。**
  **脚**：模型和动作都是按穿高跟鞋做的。脚踝到脚掌（Toe0）的倾角绑定姿势是 73°，动作里是 79°–88°，而且逐帧在变。
  站姿：脚绕自己的 Z 轴转 0.6 弧度（约 39°），脚趾 Toe0 往回转 −0.4 贴地，身体下移 6 cm。
  动作：每帧量一次倾角，把脚转到同样的 39°，身体按脚踝高度相应下移，桌子挂在同一个节点下跟着下移，手和桌面不会分开。
  之前动作里她一直踮着脚，脚跟离地几厘米；站姿的脚趾往下扣。
- `Props.swift`：**姿势里的桌子**。游戏的房间没拷来，但 5 段动作里她的左手腕都停在同一处（动作空间 (0.12, 0.745, 0.575)，
  用 FK 算出来的），所以在掌心下面（0.725 m）造一张桌子，近边在 0.44 m，让开大腿和弯腰时的胸口。做成**玻璃桌面 + 细黑金属框**：
  镜头多半从她正面看，木桌会挡住腿。桌子挂在动作空间里，跟着她一起被挪回中央；回到站姿时淡出。
- `Materials.swift`：皮肤 = Albedo + 法线 + MGAC（G 光泽、B 遮蔽）+ 平铺毛孔法线 + 主光明暗交界处的透红（手写的，灯不动）；
  眼睛按游戏的合成算法（虹膜 / 巩膜 / 遮罩，见 `Tools/mishi_materials.py` 的 EYE_CODE，没做视差）加一层清漆；
  头发两层：硬切的发芯写深度、投影，外面叠一层半透明发梢。
- `Stage.swift`：四种灯光（影棚 / 明亮 / 暖光 / 逆光），地板只受灯照、用雾隐入黑暗，景深对焦在旋转中心。
- 面板：站姿 / 姿势 1–4、暂停、转台、注视、镜头（全身 / 上身 / 脸）、灯光、出汗、慢放、复位、隐藏面板（双击画面切换）。
  手势是 SceneKit 自带的：单指转、双指捏合缩放、双指平移。

**踩过的坑**
- 皮肤 Albedo 带 alpha（是另一张遮罩，不是透明度）：不关掉混合，身体是半透明的。
- **数值贴图不能当图片交给着色器**：自定义采样的贴图（毛孔法线、眼睛遮罩）以图片传入会被当成 sRGB 颜色解码，平坦法线的 0.5 变成 0.21，
  等于沿切线方向歪了一个固定角度；躯干和腿的 UV 岛朝向相反，于是大腿上出现一条明暗分界线。改用 `MTKTextureLoader`（SRGB 关）。
- 设了 `focalLength` 会改掉视野，要再把 `fieldOfView` 设回来。
- 检查用环境变量（`tools/run.sh out.png 秒 KEY=VALUE ...`）：`MISHI_CAM=x,y,z,tx,ty,tz,fov`、`MISHI_MOTION=p1`、`MISHI_LOOK=0..3`、
  `MISHI_FRAMING=n`、`MISHI_WET`、`MISHI_NO_PANEL`、`MISHI_STATS`、`MISHI_SKIN=flat|nonormal|noao|norough`、`MISHI_FOOT`、`MISHI_BLINK`、
  `MISHI_ARM=上臂,前臂`、`MISHI_CURL=轴x,y,z,角度[,拇指轴x,y,z,角度]`、`MISHI_TABLE=桌面高,近边`、`MISHI_TOE=轴x,y,z,角度`、`MISHI_CLIPFEET=0`（动作的脚保持原样）。
- SceneKit 的玻璃：`transparency` 配 `dualLayer` 看起来是不透明的白板；要用漫反射颜色的 alpha（0.10）+ `transparencyMode = .aOne`，
  并且不写深度。

**没做的 / 限制**：只有她一个角色，衣服只有嫉妒女神一套（带她的战斗动作）；没有场景、声音、特效、男性；桌子是按手的位置造的玻璃桌，不是游戏里的那张；没有皮肤细节包（v0.2）；
只在模拟器里跑过（60 fps），没上过真机，真机需要 Apple 开发者签名。要加别的角色，得等 Windows 开机再拷它的 FBX、PNG、动作数据。

## 打包成 exe

11-29 用户："把这个游戏做成exe吧，做个类似ROE的选人的页面，选了人之后可以去密室，也可以展示战斗场面"。

```powershell
cd E:\code\othercode\mishi_ue5
powershell -File Tools\package.ps1                 # 菜单 + 打包（Development，带控制台），约 30 – 60 分钟
powershell -File Tools\package.ps1 -Config Shipping  # 发布版：没有控制台、日志
powershell -File Tools\package.ps1 -SkipMenu -NoCook # 只把特效数据重新拷到已有的包里
```

结果是 `out\package\Windows\MishiUE.exe`（双击启动）。包里是游戏的角色和场景：**只在这台电脑上用，不要上传、不要发给别人**。

**不渲染的回归检查**可在项目根目录运行。第一条核对本地菜单、图片文件和每张卡的关卡入口。
第二条另用 Development 包逐一加载主菜单和场景，检查服装列表开合、数量及密室灯光开关。
日志在 `_work/check_menu/`。此检查不判断截图、材质、动画或实际帧率。

```powershell
python Tools/check_menu.py
python Tools/check_menu.py --exe --controls
```

- **选人页面**（`SMishiMenu`，Slate，按 1920×1080 排版、随窗口缩放）：一排角色卡（她第一套战斗服的脸部特写），点进去是
  她的页面：左边大图跟着鼠标指的条目变，右边"战斗展示"（每套服装一张全身图）和"密室"（每个场景一张图；没有的写
  "她还没有密室场景"）。点条目进入那个场景；**在场景里按 Esc 或点面板上的"返回选人"回到菜单**，并回到刚才那个角色的页面。
- 菜单的数据来自已导入的场景：`Import\<场景>\slice.json` + `Content\Mishi\Maps\<场景>.umap` 都在的才算；角色按模型字母
  分组（a 伊娜丝、g 露妃、j 琳恩、m 天乃宫妃……，名字是游戏 CharacterName 表里的）。图片是 `make_menu.py` 用
  `ue.ps1 stills` 在我们自己的场景里拍的（`out\stills\<场景>_menu`，拍过就不再拍，`--reshoot` 重拍），不用游戏的界面图。
  新导入一个场景后重新跑 `package.ps1` 就会出现在菜单里。
- 打包时 `package.ps1` 把 `Content\Mishi\Maps` 下每个关卡都列进 `-map=`：只靠 `DirectoriesToAlwaysCook=/Game/Mishi`，
  关卡里的资源都进了包，关卡本身却没有（菜单能开，点进场景报 "Failed to load package"）。`Config\DefaultGame.ini` 里
  `bUseZenStore=False`：用 Zen 存储时烘焙成功、收集文件那一步连不上 ZenServer。
- 装了 DLSS 插件时，打包期间工程文件里的 DLSS 临时不是"可选"（见"画质选项"）：否则 exe 只有 TSR。打完自动恢复原文。
- 运行时唯一要从磁盘读的是各场景烘焙好的特效（`Import\<场景>\fx\fx_index.json` + `fx_*.bin`）：`package.ps1` 打完包后
  把它们拷到 `out\package\Windows\MishiUE\Import\...`。
- `Config\DefaultEngine.ini` 的 `GameDefaultMap` 现在是菜单；`ue.ps1 play -Slice ...` 照旧直接打开那个场景。
- 检查：`MishiUE.exe -MishiMenuTest` 自动走一遍（列表 → 第一个角色 → 她的第一个战斗 → 回菜单 → 她的第一个密室），
  每一步截图到 `Windows\MishiUE\Saved\MishiMenuTest\`，然后退出。
