# 待办（TODO）

用户 12-13："把这些都列成todo，下次再做，完成一个标记一个"。

完成一项就把 `[ ]` 改成 `[x]`，后面写上日期和提交号，例如 `[x] … —— 12-14 完成，abc1234`。

## 2027-01-01 晚进度：奥莉拉娜 14 个密室（已暂停，仅剩打包与验证）

用户要求先暂停并记录 TODO，下次接着完成。**现有可用的 `out\package\Windows\MishiUE.exe` 未被改动**，所有中间构建进程已干净退出，`MishiUE.uproject` 已还原。

- **已完成**：
  - 修复 `mishi` 导出器 `Assets/Mishi/Editor/MishiUeExport.cs` 两处问题：
    1. 同预制体内嵌道具（`f_eros18_10` 的 `pc_toy003_nk` 排在 `pc_f01_nk` 前面）不再误选道具当角色根，自动挂载内嵌道具骨骼；
    2. `Rebind` 改为优先按最高权重共享骨骼对齐（`Bip001 Head`），再把次要共享骨骼（`Bip001 Neck`，1.37 cm）残差吸收到顶点并统一绑定姿势。
  - 全部 **14 个密室**已从 Unity 导出（绑定冲突全部 `0.00 cm`），并补回魔化 1「魔王巴尔」`ffm_eros01_10` 缺失的 7 条三语文本（`Rana_5`）。
  - 皮肤 v0.3 校正图已生成 4 张并审计 0 全零像素：`Tools/skin_transfer/tone_all.py` 已将普通奥莉拉娜 `f`（偏冷白，`REDNESS_OWN=0`、`FACE_REDNESS_OWN=0.6`）与魔化 `f_fm`（小麦魔化肤色）分开计算目标肤色；30 项 Python 单元测试通过（含 `Tools/tests/test_tone.py` 新增用例）。
  - 全部 **14 个密室**已 0 警告导入 UE5（`Content/Mishi/Maps/f_eros01_10` … `f_eros20_10`、`ffm_eros01_10`），14 组检查图及脸部特写（含 `ffm_eros01_10` 近距特写、`f_eros09_10` / `f_eros18_10` 靠枕道具）均已逐关目视确认正常。
  - 全部 **14 张封面与角色头像**（头像取自 `f_eros19_10`）已拍完并微调复核（`Tools/make_menu.py` 已写入 `ROOM_VIEW`、`FACE_ROOM`、`FACE_CROP`），新版 `Import/_menu/menu.json`（11 人、11 场战斗、87 个密室、196 张图）和 `Content/Mishi/Maps/Menu.umap` 已导入并保存。
  - 增量打包已跑到 Cook `38,000 / 40,208` 后按指令暂停，大部分烘焙结果已留在 `Saved/Cooked`。
- **下次继续（预计 8–10 分钟收工）**：
  1. [ ] 完成打包（菜单关卡已保存，可加 `-SkipMenu` 跳过重开编辑器）：
     `powershell -NoProfile -ExecutionPolicy Bypass -File Tools\package.ps1 -SkipMenu -Out E:\code\othercode\mishi_ue5\out\package_new`
  2. [ ] 保留 `out\package\Windows\MishiUE\Saved` 后安全替换目录（`out\package` -> `out\package_prev`，`out\package_new` -> `out\package`）。
  3. [ ] 新版 exe 验证：
     - `python Tools\check_menu.py --exe --controls`（99 个入口：主菜单 + 98 场景）
     - `python Tools\check_playback.py --jobs 4 --scene f_eros01_10 --scene f_eros02_10 --scene f_eros03_10 --scene f_eros04_10 --scene f_eros05_10 --scene f_eros06_10 --scene f_eros07_10 --scene f_eros08_10 --scene f_eros09_10 --scene f_eros14_10 --scene f_eros18_10 --scene f_eros19_10 --scene f_eros20_10 --scene ffm_eros01_10`
     - `python _work\scratch\exe_check.py menu fam=f tag=f_0101`（`_work/scratch/exe_check.py` 已修正则支持 `ffm_eros01_10`），确认通过后删 `out\package_prev`。
  4. [ ] 运行 `python _work\scratch\dedupe_import_textures.py` 合并 14 个新密室的书房贴图硬链接，勾掉 E 节奥莉拉娜条目，按需提交并推送 `mishi_ue5` 与 `mishi` 改动。

## 2027-01-01 接手进度

本机仍从 `out\package\Windows\MishiUE.exe` 启动。共 10 人、76 张服装卡、73 个密室、11 场战斗。
今天首次更新前的程序和调试符号在 `_work\backup_pre_0101\`。修复黑脸前的完整包在
`_work\face_debug\backup\package\`，新版保留原有的 `Saved` 目录内容。

- [x] **检查报告修复与 Windows 版更新** —— 01-01，`80bd5c4`。修复前的完整版本在
  `_work\fix_0101_1908\backup\package\`，同目录上一级保留了原始数据和 UE 资产备份。
  - 深月美咲 1、2、4、5、6 缺少下一段动作，现按本关的第一阶段返回规则衔接。露妃 1 在 p5 后回到 p1。
    修复 37 关的 84 段语音选择及 5 场战斗的 28 处台词通道。资源只有单一语言的台词沿用现有语种。
  - 菲欧娜只列自己的两项。单人密室可控制潮红和出汗，面板按当前内容显示音效和打击开关。拍照中保留取消与返回，
    结束后恢复原参数。镜头越过垂直方向时平移不再反向，复位同时还原视野。
  - 修复换装资料漏读，更新「夺心者」「白玉仪装」「雪风君临」和「彼岸毒花」校色图，补上琳恩「偶像」的头发材质。
    71 张校色图在有效区域均无全零系数。小装饰物保留外观，关闭 8 个缩放过小的碰撞体。缺少可选骨骼表时直接使用原有备用规则。
  - 伊娜丝 11、露妃魔化 1、克拉拉 20 共恢复 25 条原文，已保存至本机切片和关卡。对应的本地文本键为
    `Ines_13`、`Luf_5`、`Keleira_03`。如重新导出这三关，保留现有 `lines`。露妃 6「黑曜战衣」按用户选择保留语音，不补写旁白。
  - 18 项 Python 测试、85 个入口和 84 关播放检查通过。新增 `python Tools/check_playback.py`，可用
    `--scene c_eros01_10` 单查。393 个阶段、830 次备用模型加载均已检查。无渲染、静音验证涵盖语音选择和拍照取消，
    未逐关目测、试听或实测鼠标操作。记录在 `_work\fix_0101_1908\` 和 `_work\check_playback\`。
- [x] **密室男性面部黑斑** —— 01-01，`15ededf`。修复 v0.3 肤色校正缺少参考色时系数归零的问题，
  更新了 67 个密室共用的男性贴图，重新打包，沿用原菜单缩略图。深月美咲 `c_eros01_10` 和伊娜丝
  `eros04_10` 的正脸、侧脸、汗水效果均已对照检查，前者还验证了 MegaLights。14 项 Python 测试通过，
  安装后抽查主菜单、6 个密室和 1 场战斗，全部加载成功。对比图和日志在 `_work\face_debug\`。
- [x] **按名称选服装** —— 01-01，`216299e`。点击服装按钮或按 I 打开列表，当前服装高亮，可滚动点选。
  C 键继续轮换，Esc 先收起列表。没有可切换服装时不显示列表。
- [x] **D8 / B1 密室单独控制 MegaLights** —— 01-01，`216299e`。面板按钮只改当前相机，
  启动参数 `-MishiRoomMegaLights` 为本次运行的所有密室开启。默认仍关，是否改默认值留待确认。
- [x] **E1 菜单名称与分组** —— 01-01，`216299e`。54 个待做项目的名称已逐一核对，蜜莉安、奥莉拉娜的
  FM 1 与普通 1 分开。模拟完整清单有 15 人、129 张卡、127 个密室入口和 11 个战斗入口。尚未新增关卡。
- [x] **E2 换装工具** —— 01-01，`216299e`。可按 b、c、k 分组预检，只列出 UE 已有网格，保留专用列表。
  重建从固定 10 关改为按清单变化选择。核对关卡内的 JSON 后，排除了 41 个仅时间戳不同的关卡。
  导入每 15 套重启一次编辑器。贴图用新文件替换，避免写穿硬链接。透明镜片和 `__UVMap` 槽位的修复只做过模拟测试。
- [x] **无渲染检查** —— 01-01，`216299e`。编辑器和 Win64 Development 编译成功，10 项 Python 测试通过。
  `python Tools/check_menu.py --exe --controls` 检查主菜单及 84 个场景，85/85 通过。49 关的服装列表能开合，
  73 个密室收到灯光开启指令，11 场战斗保持原设置。日志在 `_work/check_menu/`，未验证画面、实际点选效果或帧率。
  材质缓存和分批导入的只读预览见 README 的“衣柜”。

**尚未完成**的 E1、E2、E3 见 E 节，另有 C7 三张封面、B2–B17 和 C1–C6。上面的子项不计入新关卡或新服装数量。

## A. 12-13 没做完的（卡在显存上：ComfyUI 占了 15.7 / 16 GB）

- [x] **A1 导入伊娜丝 8 个新密室**：姿势 1 智谕者、2 逐理者、3 福音者、5 洁律者、7 窜影者、8 审音者、20 嫉妒女神、21 探秘者，
  都在书房（房间 10）。Unity 已经导出到 `Import/eros01_10` … `Import/eros21_10`。每个跑
  `python Tools\ue_remote.py Tools\import_slice.py <切片>`（全部步骤），编辑器要开着。
  —— 12-19 完成（每个约 2 分钟，0 警告）。顺带发现这 8 个加上 eros11_10、eros28_07 都没有换装列表（按 C 换不了衣服）：
  `python Tools\make_wardrobe.py lists` + `python Tools\inase_outfits.py` 后重建了这 10 个关卡，现在各有 19 套。
- [x] **A2 补完换装场景的 v0.3 材质**：12-13 导入被系统停在 `wardrobe_g01_yoga`，剩下 43 个，从 `wardrobe_g02` 开始，
  每个跑 `import_slice.py <切片> materials`。校正图已经全部做好，在 `Import/_local/skin/`。
  —— 12-19 完成（43 个，0 警告）。顺带发现琳恩的"彼岸毒花"（`wardrobe_j07`）以前从没导进 UE，换装列表指向空模型：
  补导了（`import_slice.py wardrobe_j07 textures bodies materials`），并重建了 j08_s01 的关卡。
- [x] **A3 检查图**：8 个新姿势各拍一组，机位表是 `Tools/shots_eros<NN>_10.json`；每个角色拍一组 v0.2 / v0.3 皮肤对比。
  —— 12-19 完成：下面两个问题都修了，8 个密室重拍全部正常。
  —— 12-19 拍了（`_work/scratch/a3_check.py`，图在 `_work/scratch/a3/`）：换装 v0.3 三位女主都对，彼岸毒花也出来了；
  密室 01 02 03 05 正常。发现两个问题：
  - eros21 探秘者：镜头在两人身体里面（姿势数据 `zoom` 是 0，游戏会把它限制在 `zoom_min`..`zoom_max`）。
    已修：`MishiSlice.cpp` 读镜头时同样限制，重拍正常。
  - eros07 窜影者、eros08 审音者、eros20 嫉妒女神：手臂、脸被拉出一米多。原因是这几个姿势的 Unity 预制体存的时候人在摆姿势，
    导出器把辅助骨骼和头发的绑定姿势按当时的位置写进了 FBX。已修导出器（`MishiUeExport.ToBindPose`：导出前先把骨骼放回绑定姿势），
    重新导出了这 3 个姿势（只导人物，`_work/scratch/eros_reexport_actors.py 7 8 20`），绑定姿势跟 eros01 一致，
    重新导入 UE（身体要 `--force`），重拍正常。（Unity 许可证 12-14 过期，用户 12-19 在 Unity Hub 登录续期。）
- [x] **A4 菜单**：用新皮肤重拍封面（`python Tools\make_menu.py --reshoot`，约 21 张路径追踪图），看按服装分组的新菜单。
  审音者、嫉妒女神、圣狩者三张卡应该同时有"战斗"和"密室"。
  —— 12-19 完成：6 个角色、9 个战斗、13 个密室、41 张图（含芬妮克丝）；三张卡都有战斗 + 密室。
- [x] **A5 打包 exe 并测试**：`Tools\package.ps1`，再跑一次 exe 的菜单测试（`-MishiMenuTest`）。
  —— 12-19 完成（6 分钟，13.5 GB）。菜单测试 5 步都过。6 个角色时第 6 张卡被切掉一半（卡片宽度少算了按钮边框），
  改了 `SMishiMenu.cpp` 的卡片尺寸，重新打包，6 张卡一排正好放下。
- [x] **A6 姿势 19 夺心者**（单人，加两个会动的道具 `pc_a01_e19_toy01/02`）—— 12-27 完成，已进 exe：
  - Unity 里她这个姿势的动作没挂上（导出时 0 段动作）；
  - 会动的道具要单独导出成带动画的模型（现在只导不动的道具）；
  - UE 里要支持没有男角色的场景，道具跟着她的动作播放。
  工作量几个小时，放在最后。
  - **12-27 做完**（三个障碍 12-20 / 12-26 做 D12 时都解决了）：
    - Unity（3 分钟）：`python _work/scratch/rip_eros_chain.py a10 suit_Ines_posture_19 10 eros_build_a10 ue_actors_a10 ue_room_a10`。
      重建伊娜丝一家 9 套（119 秒）：`a10 eros19: 10 parts (10 with her clip, 0 with his)`（12-12 那次是 0 段）；导出
      `carries the moving prop` 两次（按摩棒 `toy01`、红色透明充气垫 `toy02`），245 根骨骼，10 段动作 -> `Import/eros19_10`。
    - UE：`make_wardrobe.py lists` + `inase_outfits.py`（19 套），`import_slice.py eros19_10`（121 秒，0 警告）。两个道具有自己的
      材质（`pc_toy001_nk`、`pc_toy002_nk_m02`，充气垫是透明的），换装时走 12-26 的通用版 `ShowHerBody`，不跟着她的身体隐藏。
    - 检查图 `_work/scratch/a3/eros19_10_sheet.jpg`、`eros19_10_toy_sheet.jpg`（裸体、夺心者、婚纱，两个道具都在）；
      机位表 `Tools/shots_eros19_10.json`。封面用游戏自己的开场机位。菜单：伊娜丝第 14 张卡「夺心者」。
    - **打包**（和天乃宫妃的 2 个一起）：17:36-17:41，`package.ps1 -Out …\out\package_new` 再换目录，BUILD SUCCESSFUL，5 分钟，
      21.9 GB，烹饪 0 错误。菜单 8 个角色、11 场战斗、41 个密室、101 张图。
    - **exe 验证**（exe 12-27 17:38；`python _work/scratch/exe_check.py menu new3` -> `_work/scratch/a3/exe_check_new3_sheet.jpg`）：
      菜单测试 5 步都过，伊娜丝"战斗 3 · 密室 14 · 服装 19"、天乃宫妃"战斗 1 · 密室 3 · 服装 8"；`m_eros08_10` 裸体、净世羽裳、
      第三段正常；`m_eros20_10` 俯视、枕头特写（第一、三段，换上寂静之冕）、女仆装侧面，枕头都在她头下；`eros19_10` 开场、
      全景、夺心者、婚纱第四段，两个道具都在。

- [x] **A7 芬妮克丝 · 宠溺女神（h09）的战斗场景**（用户 12-19："把宠溺女神的战斗场景也做一下"、"宠溺女神的皮肤再真实一点"）：
  游戏包 -> Unity（`rip_outfit_chain.py h09 suit_fen_9`、`unity_showcase_chain.ps1 -Char h09`）-> `make_showcase.py` ->
  UE `h09_s01`（城堡屋顶，9 个按钮，技能 宠爱狙击 / 怒涛射击）。皮肤：v0.3 校正 + HS2 照片皮肤全套（`bake.py`，身体 8K、脸 4K），
  身体的红度不留她游戏里偏淡的那一半（`tone_all.py` 的 `REDNESS_OWN`）；脸保留她自己的偏淡（用户 12-19："脸有点红"——
  脸的目标比身体红一档，再叠上照片脸的泛红，在她偏白的设计上像脸红；头部 a* 8.0 -> 6.0）。12-19 做好并打进 exe。
  待看：技能 3 在 2.12 s 左下角镜头前有一块灰色方片（可能是游戏自己的特效面片）。

- [x] **A8 蒂法（FF7 重制版，标准服装）的战斗场景**（用户 12-19："把最终幻想7中的tifa的战斗场面也加进来"，选了重制版 + 标准服装 + 可切裸体）：
  UE Viewer 导出她的战斗动作（`Motion/Player/PC0002_Tifa/Battle00`，.psa）和手套（`WE0002_00`，游戏里是武器）->
  `Tools/tifa_build.py`（Blender：归档的 PC0002_00 blend + 手套 + 9 段动作 -> FBX）-> `Tools/make_tifa_slice.py`（城堡屋顶，
  弹簧：头发 77、裙子 30、胸 4、吊带腰带 40、耳环 3；换装：标准服装 / 无 = Nexus #661 裸体）-> UE `tifa_s01`。
  踩过的坑：脸部骨骼的动作是占位常量（游戏另用表情系统），保留会把脸吸成一点 -> 只保留在某段动作里真的动的骨骼；
  FF7 骨骼朝 +X，FBX 的轴设置改不了 UE 里的朝向 -> 用切片的 offset 转 180°；技能的位移全在根骨 Trans 上（最多 19 m）->
  四段大位移动作改成原地。还没做：语音、技能特效、技能镜头。

## D. 12-19 晚"看看还有哪些可以优化的" -> 用户："都改了吧"

- [x] **D10 提交推送**：12-19 完成。mishi_ue5 9a99ca3、mishi 2b2ba71、ripper_tpose fca9717（CLAUDE.md）。
  12-27 22:35 再次提交推送（用户："该清理的清理一下，该push的push"）：mishi_ue5 `e61c972`（12-20 – 12-27 的全部改动）、mishi `2803320`（导出器）。
  `ripper_tpose` 有 124 个别处的改动，不是这边的，没碰；mishi 里两个 `RoeStudio*` 设置文件是 11-29 的换行符变动，没提交。
- [x] **D2 蒂法技能镜头**：12-19 完成（9a99ca3）。
- [x] **D6 打包提速**：12-19 完成，12-20 提交。`package.ps1` 增量烘焙（`-iterate` + legacy iterative）+ 直接输出到 out\package（去掉
  11 GB 的复制）；不改资源时 6.5 分钟 -> 4 分钟。`-FullCook` 强制全量。
- [x] **D7 宠溺女神技能 3 的灰板**：12-19 完成，12-20 打进 exe 并提交。是她射出的箭（`suit_Fen_9_obj01_UM`，灰色菱形贴图）贴着镜头飞过。
  所有特效母材质加"离镜头 1 m 内消失、2.5 m 起完整"（`mishi_fx.py` 的 CULL 片段，VERSION 6）；现在只剩一点淡影。
- [x] **D4 蒂法表情**：12-19 完成，12-20 打进 exe（5 分钟，菜单测试 5 步都过）并提交。Facial00 的表情姿势按动作套上（站姿严肃、展示微笑、胜利高兴、
  技能 2 用游戏自带的极限技表情动画 `B_AtkLimit01_0_FA` 等）。
- [x] **D5 蒂法头发**：12-19 完成，12-20 打进 exe 并提交。头发弹簧加了骨盆碰撞体，阻尼稍大。
- [x] **D3 蒂法皮肤**：12-20 完成。量下来她的颜色已经是真人范围（身体 L\*a\*b\* 71/11/17、脸 69/11/16，v0.3 的目标是
  71/9.5/15、69.5/11.5/15），和菲欧娜一样不用调色；她的贴图本身就是照片级（法线里有毛孔），HS2 照片皮肤不再叠。
  脸平的真正原因是少了游戏自带的表面贴图：归档的 blend 只有颜色和法线，游戏里每个部位还有 `_M`（金属度、粗糙度、
  毛孔凹陷）和 `_O`（环境遮蔽）。现在从游戏包导出（UE Viewer），换算成我们的遮罩（`make_tifa_slice.py` 的
  `surface_mask`）：皮肤、脸、衣服、手套、头发都有了逐像素的粗糙度，脸有了毛孔凹陷和遮蔽，护臂和扣子是金属。
  坑：只有头部的 `_O` 和颜色贴图同一套 UV，身体、头发、手套的 `_O` 画在第二套 UV 上（贴上去肚子变暗），按边缘相关性
  检查布局，对不上的不用。平铺毛孔层（ROE 角色用的）保留：关掉后鼻尖高光发糊。
  对比图：`_work/scratch/a3/tifa_skin_*`。
- [x] **D1 蒂法语音和特效**：12-20 完成。全部用游戏自己的数据：
  - 声音在史克威尔自家的 SEAD 音频库里（`.sab`，HCA 编码），UE Viewer 导不出：`Tools/ff7r_sound.py` 按库里"声音 → 序列 →
    音轨 → 素材"的链接解出每个声音（ffmpeg 7 能解 HCA）。日语、英语语音各 342 句，技能音效 90 个。
  - 什么时候播什么，用的是她动作文件里游戏自己的事件表（FF7R 的紧凑格式，按字节规律读）：音效、语音别名、镜头震动的时间。
    语音别名查游戏的语音表（`Atk_Normal_05` → 几句候选，轮流用）。技能 1 有 26 条提示（三连拳、五次跳、踢、9 次震动），
    极限技 1、2，胜利、受伤、倒下都有。语音走游戏里的日 / 英开关（V 键）。
  - 特效：游戏的粒子是 Cascade 系统，搬不过来；做了拳脚拖尾（`Tools/tifa_fx.py`，`tifa_build.py` 每帧采样拳头指节线和
    脚踝到脚尖）：技能 1 金色、极限技 1 白光、极限技 2 水蓝（龙卷时是一圈环）。命中火花、水花这些粒子没有。
  - 坑：英语库里序列 id 全是 274，按 id 链接会让每句话带上 274 段音频（误生成的 2.1 GB 在 `_work/tifa_src/vo_us_broken_1220`，
    等确认后删）；`vib_*` 是手柄震动波形，不播。
- [ ] **D8 是否让密室默认开启 MegaLights**（= B1，01-01 已加独立开关，默认值未改）。12-20 样品拍了，还没正式开。书房 eros04 的 44 盏灯本来就都投影（虚拟阴影贴图）；用
  `r.MegaLights.EnableForProject=1` 打开后（5.8 引擎自带，要硬件光追，我们开着；方向光不归它管），门洞吊灯、台灯、壁灯
  都成了有光斑、有软阴影的真光源，房间明暗层次更强，人物近景几乎不变。对比图 `_work/scratch/a3/megalights_eros04_compare.jpg`，
  脚本 `_work/scratch/megalights_test.py`。帧率没测成：13:04 起别的窗口的 ComfyUI 占满显卡，测出来同一设置 14–27 fps 乱跳，
  作废。等显卡空了在 exe 里测（`megalights_test.py exefps off|on`），再问用户要不要全项目打开（DefaultEngine.ini 一行）。
  - **12-27 帧率测了**（用户 16:56："comfyui 已经关了，继续当前项目"；显卡空着，exe 12-27 13:54，离屏 1920×1080，
    每组量 18–20 秒，书房全景量了两轮，两轮只差 0.3–0.4 fps）：

    | 场景 | 关 | 开 | 变化 |
    |---|---|---|---|
    | 书房 `eros04_10` 全景（`05_wide`） | 38.6 / 38.9 | 44.9 / 44.5 | +15% |
    | 书房 `eros04_10` 近景（`03_front`） | 43.0 | 48.3 | +12% |
    | 伊娜丝 `a08_s01` 战斗站姿 | 38.2 | 30.6 | −20% |
    | 伊娜丝 `a08_s01` 大招 | 31.1 | 27.3 | −12% |
    | 蒂法 `tifa_s01` 技能 1（带打击的随动灯） | 37.9 | 33.5 | −12% |

    结论：**密室（几十盏灯）开了更快，战斗场景（灯少，MegaLights 有一笔固定开销）开了更慢——不适合全项目打开，只适合给密室开**
    （按关卡开：后期体积的 MegaLights 选项，或进密室时设 `r.MegaLights.EnableForProject`）。exe 里启动参数就能开
    （`-dpcvars=r.MegaLights.EnableForProject=1`，不用重新烘焙），画面确实变了：`_work/scratch/a3/megalights_exe_fps_compare.jpg`。
    脚本加了 `ML_SLICE`、`ML_VIEW` 两个环境变量（换场景、换机位）。**还没开**：等用户定要不要给密室开（画面会变：灯成了真光源，
    房间明暗对比更强、整体略暗）。
- [x] **D9 其他角色的密室** —— 12-27 全部做完，已进 exe（露妃 13、琳恩 10、天乃宫妃 3、卡蒂雅 1）。
  12-20 用户"全做"：26 个（23 个新的 + 3 个样品）全部从 Unity 导出到 `Import/<字母>[fm]_eros<NN>_10`
  （`_work/scratch/d9_export_all.py`，可断点续做），**还没导入 UE**（`_work/scratch/d9_import_all.py`，编辑器开着时跑，可续做；
  之后 `make_wardrobe.py lists` 再 `inase_outfits.py`，拍图，`make_menu.py`）。其中 5 个带会动道具的（`b_eros19_10`、
  `g_eros19_10`、`j_eros02_10`、`j_eros18_10`、`m_eros20_10`）要等 D12 的修复重导出，旧的在 `_work/eros_tmp/_before_carry_1220/`（12-27 清理磁盘时删了）。
  菜单：露妃的 `gfm_eros01_10` 是「丰收圣女」（`make_menu.py` 的 `POSTURE_IDS`），卡蒂雅 19 是「摸金丽影」。
  - [x] **琳恩的 9 个 —— 12-26 全部做完**（用户："把琳恩所有的密室也做一下"）：姿势 1 2 3 4 6 11 18 20 21
    （切片 `j_eros02 / 01 / 03 / 04 / 06 / 11 / 18 / 20 / 21_10`：场景号和姿势号 1、2 是反的），加上样品 23 共 10 个，各 20 套换装。
    7 个直接导入（每个约 2 分钟，0 警告）。02、18 带会动的道具（一个枕头 `pc_toy003_nk`，她靠在上面）：用 D12 的导出器修复
    重新导出（`d9_export_all.py j_eros02_10 j_eros18_10`，现在可以点名），日志有 `carries the moving prop`，枕头的 6 根骨骼
    接在她的骨架上，跟着她的动作动——**D12 的 `Carry` 第一次真正跑通**。旧导出当时留在 `_work/eros_tmp/_before_carry_1220/`（12-27 清理磁盘时删了）。
    检查图 `_work/scratch/a3/j_eros<NN>_10_sheet.jpg`、总览 `lynn_overview.jpg`、封面 `lynn_menu_covers.jpg`
    （`_work/scratch/lynn_check.py <切片...>`）。
    - 坑：游戏把道具和男角色一样画成红褐色剪影，所以枕头在**她的**模型上的材质槽也叫 `MaleBody`。导入后 02 的枕头贴着
      男角色的皮肤图，18（单人，没有男角色）没有材质、是引擎的灰格子。`import_slice.py` 现在把她身上的这个槽当作道具
      （`TOY_MATERIAL`）：用房间自己的平铺布料（书房是深红绒布 `common_fabric03`，和床上的靠垫一样），房间没有布料就用纯色。
    - 坑：换装时她自己的模型整个隐藏（`Her->SetVisibility(false)`），枕头在她的模型里，也跟着没了——穿上衣服就靠在空气上。
      `AMishiCouple::ShowHerBody`：她身上有道具时只隐藏她自己的材质段（`ShowMaterialSection`；5.8 里隐藏的段光追也不画）。
      对比图 `_work/scratch/a3/lynn_toy_check.jpg`。露妃 19、天乃宫妃 20、卡蒂雅 19 的道具会走同一条路。
    - 菜单封面：04 06 18 20 21 改用正面，01 用侧面（游戏的开场机位对着他的后背、从她头顶往下、或从他眼睛往上看天花板）；
      02 03 11 用游戏自己的。琳恩现在 10 张服装卡。
    - 检查图里 `09_back`、`10_back_skin`、`16_p4_back` 在她躺着的姿势里是黑的：机位表是通用的，镜头钻进了床里，不是场景的问题。
    - 打包：12-26 15:37 第一次打包被系统停掉（内存不足：15:28 别的窗口开了 ComfyUI，占 35 GB 内存 + 8 GB 显存），停在写 pak 的
      97%，旧 exe 已被覆盖。18:09 内存空出后重打成功（3 分钟，17.5 GB）。exe 里验证：菜单测试 5 步都过，琳恩卡片
      "战斗 1 · 密室 10 · 服装 20"；`j_eros18_10` 裸体、换装后枕头都在；`j_eros06_10` 正常
      （`_work/scratch/exe_check.py` -> `_work/scratch/a3/exe_check_sheet.jpg`）。
  - [x] **露妃的 12 个 —— 12-27 做完，已进 exe**（用户 12-26："露妃 的都做了"；19:50："下次继续吧，该记录的记录一下"；
    12-27 13:35："继续"）：姿势 1 2 3 4 5 6 7 11 18 19 22 + 魔化的姿势 1
    （切片 `g_eros01 … 22_10`、`gfm_eros01_10`），加上样品 24 共 13 个，各 23 套换装。
    - **12-27 收尾**：
      1. 菜单封面：`python Tools\make_menu.py` 13:36-13:42 拍完 12 张（6 分钟），菜单 8 个角色、11 场战斗、38 个密室，
         露妃 13 张服装卡。总览 `_work/scratch/a3/luf_covers_room.jpg`、`luf_covers_roomtall.jpg`：估的两张都合适
         （`g_eros07_10` zoom 3.4 从上方看到她整个人；`g_eros03_10` zoom 0.55 她在画面中间）；`g_eros04_10` 侧面机位 zoom 0.9
         把他的头切掉了，改成 1.15 重拍（13:45）。
      2. 打包：13:43 别的窗口又开了 ComfyUI（`video_gpu_test.py` 带起的 `main.py`，42 GB 内存 + 13 GB 显存），没有开始打包，
         挂了后台监视（空闲内存 ≥ 30 GB 且显存 ≤ 4 GB 连续两次），13:50 空出。**这次打到另一个目录再换过去**，现有的 exe
         中途被停也不会丢：`powershell -File Tools\package.ps1 -Out E:\code\othercode\mishi_ue5\out\package_new`
         （13:51-13:56，BUILD SUCCESSFUL，6 分钟，21.1 GB，烹饪 0 错误），成功后 `out\package` 改名 `out\package_prev`、
         `out\package_new` 改名 `out\package`；exe 验证过后删了 `out\package_prev`。以后内存可能被占时都这样打包。
      3. exe 验证（exe 12-27 13:54）：`python _work\scratch\exe_check.py menu luf` -> `_work/scratch/a3/exe_check_luf_sheet.jpg`：
         菜单测试 5 步都过，露妃卡片"战斗 2 · 密室 13 · 服装 23"；`g_eros19_10` 裸体、换上白玉仪装、换上墨染金香，按摩棒都在
         手里（通用版 `ShowHerBody` 已进 exe）；`g_eros04_10` 裸体和换装、`gfm_eros01_10` 正常。其余 9 个各用 exe 打开拍一张
         （`exe_check.py lufrest` -> `exe_check_lufrest_sheet.jpg`）：都能打开，画面和封面一致。菜单测试只点第一个角色，
         露妃那一页的 13 张卡没有在 exe 里截图（封面图本身看过，`import_menu.py` 报 95 张）。
    - 已做：11 个直接导入（每个约 2 分钟，0 警告）。姿势 19（单人 + 按摩棒）旧导出只有 1 段动作：先重建露妃一家
      （`rip_eros_chain.py g10 suit_Luf_posture_19 10 eros_build_g10`，249 秒，`10 parts (10 with her clip ...)`），再
      `d9_export_all.py g_eros19_10`（`carries the moving prop`，10 段动作），导入 0 警告。`make_wardrobe.py lists` +
      `inase_outfits.py`，12 个关卡都重建了。**12 个的检查图都拍了、都看过**（`_work/scratch/a3/g_eros<NN>_10_sheet.jpg`、
      `gfm_eros01_10_sheet.jpg`，总览 `luf_overview.jpg`、`luf_overview2.jpg`）：姿势和皮肤都正常；露妃没有缺皮肤校正的材质。
    - C++（12-27 13:54 的 exe 里已有）：她的按摩棒有自己的材质槽 `pc_toy001_nk`，露妃有衣柜——
      `AMishiCouple::ShowHerBody` 改成"槽名是 `MaleBody` 或含 toy 的都算道具"，换装时不跟着她的身体隐藏。
      **已验证**（`_work/scratch/a3/luf_toy_check.jpg`）：`g_eros19_10` 裸体、换上白玉仪装、换上墨染金香，按摩棒都在手里。
    - 菜单封面的角度（`make_menu.py` 的 `ROOM_VIEW`）：02、19 用远一点的全景，07、18 再远，03、05 拉近，04、22 用侧面；
      01、06、11、魔化 01 用游戏自己的开场机位。坑：姿势 2、5、7 在游戏数据里的相机配置完全相同
      （贴近的俯视特写，zoom 0.1–0.6）：02 开场是俯视的身体特写，07 开场只有毯子和一只脚——场景没问题，拉远就看到人，场景没改。
    - 12-26 19:29 被系统停过一次（内存不足：19:27 ComfyUI 又开了；当时 UE 编辑器开着占 15 GB 内存 + 7.6 GB 显存，已保存关掉）。
      用户选了"空出来后自动继续"，19:45 左右内存空出后拍完了剩下的图。
    - 这次的 exe：12-27 13:54 打的，21.1 GB，含露妃 13 个、琳恩 10 个密室、卡蒂雅、D11（当天 17:38 又打了一版，
      加进天乃宫妃 2 个和伊娜丝姿势 19，21.9 GB，见 A6）。
  - [x] **天乃宫妃的 2 个 —— 12-27 做完，已进 exe**（用户 16:56："comfyui 已经关了，继续当前项目"）：姿势 8「晓世之愈」
    `m_eros08_10`、姿势 20「净世羽裳」`m_eros20_10`，加上样品 5 共 3 个，各 8 套换装。
    - 姿势 8：12-20 的导出直接导入（125 秒，0 警告）。游戏的开场机位对着她的后背，封面用正面（`ROOM_VIEW`）。
    - 姿势 20（两人 + 会动的枕头 `pc_m01_e20_toy04`）：`d9_export_all.py m_eros20_10`（443 秒，`carries the moving prop`，
      225 根骨骼，8 段动作），导入 106 秒 0 警告。枕头和琳恩的一样在她的模型上用 `MaleBody` 槽 -> 自动用了书房的深红绒布。
    - **坑：枕头不在头下**。检查图里找不到枕头，按骨骼算出来它在场景原点（她的臀部下面、床里面）。原因：游戏的道具预制体里
      枕头的静止位置就是原点；只有 `t1_in` 这一段 0.5 秒的过渡动作带着枕头的曲线（常量：往她头的方向 64 cm、倾斜 15°），游戏里
      放过去之后就一直留在那儿；`p1`–`p5` 没有它的曲线，导出器按列表顺序采样，先采的这 5 段就把它留在了原点。
      修了导出器（mishi `MishiUeExport.cs` 的 `ExportTracks`）：被带出的道具骨骼，每一帧先放到"道具自己的动作结束时"的姿势，
      带着它曲线的动作照常覆盖。日志 `3 prop transforms held where the props' 1 clips leave them (2 away from their rest)`。
      重新导出后和旧数据逐列比较：只有 `pillow_all`、`pillow_A` 两根骨骼变了，其余 223 根和男角色的一字节不差——只把
      `female_anim.bin` 换进 `Import/m_eros20_10`，`import_slice.py m_eros20_10 bodies level`。四个阶段、换装后枕头都在她头下：
      `_work/scratch/a3/m_eros20_10_toy2_sheet.jpg`、`m_eros20_10_toy3_sheet.jpg`。别的带道具的密室不受影响（道具的曲线每段都有）。
    - 检查图 `_work/scratch/a3/m_eros08_10_sheet.jpg`、`m_eros08_10_dress_sheet.jpg`、`m_eros20_10_sheet.jpg`。
    - 打包和 exe 验证见下面 A6 的记录（同一次打包）。
    （卡蒂雅 `b_eros19_10` 12-26 随 D12 做完。）**D9 的 26 个到这里全部做完。**
  以下是 12-20 上午样品时的记录。选的是游戏里和她们已有战斗场景同一套服装的
  姿势（游戏文本 ItemName `suit_<X>_posture_<N>_name`，`_work/scratch/posture_names.py`）：露妃 24「皎绫丽装」、琳恩 23
  「赤血霸王」、天乃宫妃 5「寂静之冕」，书房（房间 10），切片 `g_eros24_10` / `j_eros23_10` / `m_eros05_10`。菜单里这三张服装卡
  都成了"战斗 + 密室"。检查图 `_work/scratch/a3/<切片>_sheet.jpg`。
  - Unity 的姿势目录（`MishiCatalog`）只登记了伊娜丝（上次打 Unity 版时），其他人的姿势资源都在：导出器改成目录里找不到就按 id
    搜（mishi `MishiUeExport.cs`）。她们的场景名和伊娜丝的重名（eros05 两人都有），导出到临时目录再改名
    （`_work/scratch/d9_export.py`）。
  - 换装列表：`make_wardrobe.py lists` 之后一定要接 `inase_outfits.py`，否则伊娜丝三个战斗场景的 4 套列表会被换成全衣柜。
  - 琳恩、天乃宫妃的游戏默认镜头对着男人后背，菜单封面改用正面（`make_menu.py` 的 `ROOM_VIEW`）。
  - 其余还能做的：露妃 12 个、琳恩 9 个、天乃宫妃 2 个姿势（Unity 里都有）。
- [x] **D11 拖尾和打击效果（12-20 "现在想要多一些拖尾的效果" -> 列了 9 项 -> "全做"，蒂法和菲欧娜都做）** —— 12-26 完成，已进 exe：
  - **12-26 收尾**（用户："D11 拖尾和打击效果做这个吧"）：
    - `mishi_hitfx.py` 跑了，`tifa_s01`、`fiona_s01` 的关卡重建了：石框没有了（这个后期材质在密室里也常驻，画面正常）。
    - **Niagara 火花做好了**：`Tools/mishi_niagara.py`（原来的草稿 `_work/scratch/niagara_hit_sparks.py`，从没跑过；对照 5.8 的
      NiagaraToolsets 源码核了 19 个工具的名字和参数，第一次跑就通过）-> `/Game/Mishi/Fx/NS_MishiHitSparks`：击中点向上 90° 锥形
      喷出 60 颗，2–6.5 m/s，受重力，碰地面反弹，颜色 = 技能色（`User.Tint`）。调了两轮：
      模板的"按速度拉长"阈值是 15 m/s，我们的火花只有 2–6 m/s，全是小圆点 -> 阈值 6 m/s，快的拉成细线、慢的是点；
      提示给的颜色是 4 倍亮度，每个通道都过白，金色和火焰色都成了米白 -> 粒子只带 0.4（1.6 倍），宽度减半（0.5–1.1 cm）。
      改参数后 `python Tools/ue_remote.py Tools/mishi_niagara.py --overwrite`。
    - 逐次击中的检查：`_work/scratch/d11_check.py [tifa|fiona]`（每个技能挑几次击中，击中后 0.2 秒拍）->
      `_work/scratch/a3/d11_tifa_sheet.jpg`、`d11_fiona_sheet.jpg`。蒂法 11 张、菲欧娜 13 张：拖尾、冲击环、残影、火花都在，
      火花带各技能的颜色（蒂法技能 1 淡金、极限技 2 淡蓝，菲欧娜技能 2 暖色、技能 3 淡紫）。
    - 坑：菲欧娜的检查图不能用"对准骨骼"的机位（方向跟着骨骼转，对准胸骨成了俯视）；展示场景的环绕镜头本来就带缓动地跟着
      她的胯走，冲刺时会落后——用宽一点的固定视角（zoom 2.0）、击中后 0.16 秒拍，13 张人都在画面里。
    - exe 里验证：蒂法、菲欧娜的火花都在（说明 Niagara 资源烘焙进去了，运行时按路径能加载）。
  - **12-20 晚停在这里**：数据和程序都做完了（C++ 编译通过）。蒂法导入并拍图（拖尾、冲击环、残影、顿帧都看到了）；菲欧娜
    导入了还没拍图。还要在编辑器里做：`python Tools/ue_remote.py Tools/mishi_hitfx.py`（残影调暗 + 冲击材质常驻），
    `import_slice.py tifa_s01 level`、`fiona_s01 level`（残影间隔改成 0.07 秒），Niagara 火花
    `python Tools/ue_remote.py _work/scratch/niagara_hit_sparks.py`（第一次跑；工程已开 ToolsetRegistry + NiagaraToolsets 两个
    只在编辑器加载的插件），然后拍图验证石框没了、残影颜色、火花；再打包。
  - 烘焙部分共用 `Tools/trail_fx.py`（蒂法 `tifa_fx.py`、菲欧娜 `fiona_fx.py` 都改用它）：每条拖尾三层——白热的芯、
    带颜色的辉光（尾巴带发光边缘地溶解掉）、后面空气的热浪扭曲；快的时候掉火花（按速度抛出、受重力、拉长）；
    每次击中一个冲击环 + 16 条速度线 + 一个闪光 + 一盏随动的灯；最快的两段肢体各带一盏灯。按技能分主题：
    蒂法 技能 1 金色加拳头周围的电弧、极限技 1 白光（脚的扫尾拉长成月牙）、极限技 2 水（龙卷时一圈水雾、落地水柱 + 地面水环）；
    菲欧娜 技能 1 冰蓝、技能 2 火焰（62 m/s 的一刀，刀光离开剑身向前飞出变大，剑气）、技能 3 风暴紫（剑身电弧）、
    反应 1 银色，另外保留她游戏自己的风纹贴图（T_AuraLine_04）做第四层。
  - C++ 部分（新的提示类型）：顿帧 hitstop（世界时间按真实时间停 0.045 / 0.08 秒）、画面冲击 pulse（色散 + 从中间向外的
    径向模糊 + 边缘闪白，`M_Mishi_HitPulse`）、残影 afterimage（连击时每 0.07 秒留一个身体的发光轮廓，`M_Mishi_Ghost`，
    技能颜色）、实时火花 burst（Niagara，在击中点生成；系统资源还没做）。开关：Y 键 / HUD「打击：开/关」/ 拍照的 `"hitfx"`。
    击中时间：蒂法用游戏自己的事件表（镜头震动 + 出拳出脚的音效），菲欧娜用挥剑速度峰值（≥ 12 m/s，≥ 50 m/s 算重击）。
  - 坑：播放器每个批次只建一次三角形列表（取最长的那帧），之后每帧只改顶点：所以同一批次每帧的条带数和顺序必须一样，
    暗的条带也要画（透明度 0），同一帧同一批次的多条记录要合并成一条（`Action._merge`）。
  - 坑：-game 拍照里画面四周出现一圈"石头框"——是画面冲击的后期材质第一次被用到时（击中那一刻才加进去）引擎拿替代材质顶着；
    `r.PostProcessing.DisableMaterials 1` 就没有，连拍三轮都复现。改成从关卡开始就一直挂着（强度 0 时只读一次原图）。
  - 坑：拍照的 seek 会跳过之前的提示：残影要在 `SkipCues` 里按剩余时间接着放。
- [x] **D12 卡蒂雅「摸金丽影」的战斗和蜜室（12-20 用户加的）** —— 12-26 完成，已进 exe：suit_Kart_10（b10），技能 弹雨 / 枪斧处决，蜜室 = 姿势 19。
  - Unity 部分一条龙（`_work/scratch/kart_chain.py`）：服装和技能导入（`rip_outfit_chain.py`）、蜜室数据、战斗展示导出
    （`unity_showcase_chain.ps1 -Char b10` -> `Import/b10_s01`，城堡屋顶，10 段动作，4 个技能特效）、蜜室导出
    （-> `Import/b_eros19_10`）。`make_showcase.py Import/b10_s01` 已生成（9 个按钮）。游戏材质缓存 `hq_material_data.py b10 --all`。
  - 姿势 19 是单人 + 会动的道具（按摩棒）——就是 A6 的问题：她的 10 段动作一段都没挂上。原因：这段动作同时带着道具的骨骼
    （道具挂在她手上的道具骨 `Bip001 Prop2/Toy001_dummy/...` 下，游戏把同一段动作同时播在她和道具身上），构建脚本
    （mishi `MishiBuild.IsPropClip`）看到路径里有 "toy" 就当成道具的动作过滤掉了。改成"动了道具、没动身体"才算道具的。
  - 会动的道具以前直接不导出。现在导出器（mishi `MishiUeExport.Carry`）把道具自己的骨骼按同名路径接到身体骨架上，道具网格跟
    身体一起导出，UE 里不用新代码就跟着她的动作动（道具的动作就是她的动作：琳恩 02 / 18、天乃宫妃 20、露妃 19 也是这样）。
    这 5 个密室重新导出；旧的移到 `_work/eros_tmp/_before_carry_1220/`（12-27 清理磁盘时删了）。
  - 没有男角色的场景 UE 端本来就支持（`import_slice.py` 跳过男角色）。
  - **12-26 做完**（用户："D12 卡蒂雅的也做一下"；12-20 晚是做到重建她家数据时被系统停掉的）：
    - Unity（约 4 分钟）：`python _work/scratch/rip_eros_chain.py b10 suit_Kart_posture_19 10 eros_build_b10 ue_actors_b10 ue_room_b10 export_room`。
      两处修复都生效：构建日志 `b10 eros19: 10 parts (10 with her clip, 0 with his)`（12-20 是 0 段）；导出日志
      `carries the moving prop eros19_pc_b01_e19_toy01`，按摩棒的骨骼（`Toy001_dummy`、`toy_bone_*`）在她的骨架里，10 段动作。
    - UE：`import_slice.py b10_s01`（87 秒，10 段动作，49 个特效材质）、`b_eros19_10`（84 秒），都是 0 警告。
      按摩棒有自己的材质 `pc_toy001_nk`（颜色、法线、遮罩贴图齐全），不走琳恩枕头那条"`MaleBody` 槽"的路。
    - 皮肤：她在游戏里是象牙白，红度 a\* 7.8（别人 16–21，比伊娜丝低 12.8）。按"保留一半差值"会把身体定到 a\* 3.1、脸 5.1，发灰。
      `tone_all.py`：`NUDE["b"] = "pc_b01_nk_body"`；身体和芬妮克丝一样不保留偏低的红度（`REDNESS_OWN["b"] = 0`，a\* 9.5）；
      脸保留 0.4（新加的 `FACE_REDNESS_OWN`，a\* 8.9，和芬妮克丝的脸 9.0 一样）。三个材质 `pc_b01_nk_body`、`pc_b10_hd_skin`、
      `pc_b_nk_face`（109 秒），之后两个切片各跑 `import_slice.py <切片> materials level`。对比 `_work/scratch/a3/kart_skin_v2_v3.jpg`。
    - 检查图：`_work/scratch/a3/b10_s01_sheet.jpg`、`b10_s01_fx_sheet.jpg`（技能 1 斧光、技能 2 枪口火光、大招爆炸）、
      `b_eros19_10_sheet.jpg`；机位表 `Tools/shots_b10_s01.json`、`shots_b10_s01_fx.json`、`shots_b_eros19_10.json`。
    - 菜单：第 8 个角色「卡蒂雅」，摸金丽影一张卡（战斗 + 密室）；蜜室封面用游戏自己的开场机位。
    - 打包 4 分钟，17.9 GB。exe 里验证（`python _work/scratch/exe_check.py menu kart` -> `_work/scratch/a3/exe_check_kart_sheet.jpg`）：
      菜单 8 个角色两排各 4 个，卡蒂雅"战斗 1 · 密室 1"；战斗场景站姿、脸、技能 2、大招，蜜室开场、全景、第四段，都正常。
    - 没做：换装。她不在 `make_wardrobe.py` 的四位女主里，没有衣柜；战斗场景也没有"无"。以后要给她加的话注意两点：
      蜜室的裸体模型里带着按摩棒（拿去战斗场景当"无"会多出一根）；`AMishiCouple::ShowHerBody` 现在只认 `MaleBody` 槽是道具，
      `pc_toy001_nk` 这种有自己材质的道具，换装时会跟着她的身体一起隐藏。**露妃 19、天乃宫妃 20 有衣柜，导入时先看道具的槽名**，
      是自己的材质就把 `ShowHerBody` 改成"槽名是 `MaleBody` 或含 toy 的都算道具"。
    - 战斗场景和蜜室里她的发色不同（战斗灰褐、蜜室蓝灰）：游戏的两套头发材质本来如此。
- [x] 最后再问：A6 姿势 19 —— 12-27 做完，已进 exe（没有再问：两个障碍都没了，工作量从"几个小时"变成二十分钟，
  和露妃 19、卡蒂雅 19 是同一条流水线；用户 16:56 说的是"继续当前项目"）。记录在上面 A6 那一条里。

## B. UE5 效果（12-13 介绍过；建议先做 B1-B4）

- [x] **B1 MegaLights** —— 01-01，`216299e`。密室可单独开关，是否默认开启见 D8。
- [ ] **B2 Movie Render Queue 成片**：离线渲染电影质量的视频，路径追踪、运动模糊、抗锯齿堆叠。工作量低。
- [ ] **B3 Substrate 分层材质**：出汗的皮肤做成"皮肤 + 一层水膜"；丝绸、缎面服装的光泽；金属甲的清漆层。
  要把整个项目切到 Substrate，所有材质都得重新编译，工作量高。
- [ ] **B4 ML Deformer 机器学习变形**：手肘、膝盖弯曲更自然；身体接触时胸、腹、大腿的挤压。要先做训练数据（B8），工作量高。
- [ ] **B5 Lumen Lite**（5.8 新增）：更省的全局光照，加一个"流畅"画质档。
- [ ] **B6 局部雾体积**：窗外照进房间的光束、战斗场景的地面薄雾。
- [ ] **B7 Substrate 卡通着色**（5.8 实验功能）：做一个"游戏原味（二次元）/ 写实"一键切换。
- [ ] **B8 Chaos Flesh 软体模拟**：有限元软体，可以直接用，也可以给 B4 生成训练数据。
- [ ] **B9 Chaos Cloth + 版片布料编辑器**：裙摆、披风真正的布料模拟和碰撞（现在用的是骨骼弹簧）。
- [ ] **B10 Groom 发丝头发**：一根根真实发丝加物理。ROE 的头发是面片，要重新做发型资源，工作量很高。
- [ ] **B11 Control Rig 全身 IK**：运行时修正手和身体、脚和地面的穿插。
- [ ] **B12 面部绑定和变形目标编辑**（5.8 增强）：给 ROE 的脸补更细的表情。
- [ ] **B13 Niagara Fluids**：技能里的烟、火、水用实时流体模拟（现在是从游戏烘焙下来的特效）。
- [ ] **B14 异质体积（VDB）**：电影级的大招爆炸、黑雾，支持路径追踪。
- [ ] **B15 Chaos 破碎**：战斗场景里的墙、石柱被技能打碎。
- [ ] **B16 Nanite 曲面细分 / 置换**：战斗场景的地面裂纹、石墙做成真正的几何凹凸。
- [ ] **B17 DLSS 帧生成**：4090 笔记本支持插一帧（两倍帧数），密室场景会更流畅。

## C. 以前提过、还没做的

- [ ] **C1** 新头发（4 倍贴图 + UE 头发着色）推广到所有角色。
- [ ] **C2** 夜晚的亮度（夜景特效是不是太亮）。
- [ ] **C3** 其他女主角裸身的手肘修正（伊娜丝的已经做了）。
- [ ] **C4** 膝盖的权重处理。
- [ ] **C5** 32 GB 的迁移备份要不要打成几个大压缩包传网盘；小的代码备份（`E:\backup\git_uncommitted_20261212`）留还是删。
- [ ] **C6** 皮肤 v0.3 要不要打 git 标签（v0.1、v0.2 是皮肤的，v0.4、v0.5 已经被 iOS 版用了）。
- [ ] **C7** 伊娜丝几张密室封面是他的后背（12-27 在 exe 菜单里看到：圣誓者 姿势 4、洁律者 姿势 5、窜影者 姿势 7，用的是游戏的
  开场机位）。别的角色遇到这种都改成了正面（`make_menu.py` 的 `ROOM_VIEW`）；伊娜丝的是 12-19 定的，没动。要改的话：
  加 `ROOM_VIEW`、删 `out\stills\<切片>_menu`、`make_menu.py`、打包。

## E. 还没做的密室（12-27 盘点）

**12-27 收工记录**（01-01 的更新见本文开头）：
- exe：`out\package\Windows\MishiUE.exe` 12-27 21:42，30.6 GB，73 个密室、11 场战斗、10 个角色，全部在 exe 里验证过。
  两个仓库都已推送（见 D10）。
- 磁盘不再是限制（12-27 22:57：E 盘空闲 593 GB、D 盘 461 GB，原因见下面"磁盘"那条的最后一段）。新密室导出后记得再跑
  `python _work\scratch\dedupe_import_textures.py`；打包照旧用 `-Out …\out\package_new` 再换目录。
- 检查新密室时一定逐个看脸部特写（这次露妃 7、深月美咲 18 的坏脸就是从小图里漏过去的）；导入报 `bind … apart` 警告就是这类问题。
- 重活（Unity 导出、UE 导入、拍图、打包）开工前先看 ComfyUI 有没有占着内存和显存（收工时它在跑：内存 39 GB、显存 13.7 / 16 GB）；
  `import_follow.py` 会自己让路，空了自己接着做。

**下次要做的**（用户 12-27 23:08："都列到todo里吧，下次在做"）。按建议的先后顺序排；E1–E3 是新列的，勾选框在这里，
其余各项的勾选框在它们原来的小节：

- [ ] **E1 剩下的 54 个密室**（建议最先做）：芬妮克丝 10、艾琳 11、蜜莉安 12、奥莉拉娜 14、瑟菈 5、Sweetie Fox 1、天乃宫妃 1。
  每位的姿势清单（各有勾选框）和"E1 的做法"在本节末尾。建议从芬妮克丝开始（她已有战斗场景）。
  按 12-27 那 32 个的实际用时（18:08 开始、21:42 进 exe，约 3.5 小时，含中途等 ComfyUI 约 25 分钟和查修脸部问题）推算，
  54 个约 6 小时机器时间，可以挂着跑；这是估计。包会从 30.6 GB 涨到约 45 GB（那 32 个让包涨了 8.7 GB）。
- [ ] **E2 卡蒂雅、深月美咲、克拉拉的换装**。01-01 预检，三位共 33 个密室和 1 场战斗，目前没有可切换的衣柜网格。
  所需 33 份基础材质缓存只有 b01、b10、c01、c09、k01，缺 28 份。工具已支持三位，未执行真实资源导入。
  归档里高清服装模型都在（`E:\game_export\RiseOfEros\<名>\blend\pc_<id>_hd`，带 .blend 的：Kart 17 个、Misa 12 个、
  Keleira 8 个，12-27 22:50 数的）。做法照那四位：`python Tools/make_wardrobe.py export` -> `Tools\wardrobe_import.ps1` ->
  重跑各密室的 `level` 一步 -> `make_menu.py`、打包。E1 新做的几位要换装的话同理。
- **D8 MegaLights 只给密室开** —— 01-01 开关已进 exe，是否默认开启待定。12-27 的实测见 D 节，密室帧率 +12–15%，灯变成有软阴影的真光源，画面会变；
  战斗场景不开（开了慢 12–20%）。
- **C7 伊娜丝三张封面**（圣誓者 姿势 4、洁律者 姿势 5、窜影者 姿势 7 拍到的是他的后背）—— 小活，做法在 C7。
- [ ] **E3 战斗场景**：游戏 127 套服装只做了 9 场（伊娜丝 3、露妃 2、卡蒂雅 1、琳恩 1、天乃宫妃 1、芬妮克丝 1；另有蒂法、菲欧娜各一场）。
  深月美咲、克拉拉、奥莉拉娜、蜜莉安、艾琳、瑟菈、Sweetie Fox 七位一场都没有。每场要单独做特效和镜头（`Tools/make_showcase.py`），
  是剩下工作量最大的一块；每位没做的服装：`python _work\scratch\rooms_left.py --battles`。做哪几场等用户点。
- **以前列过、还没动的**（勾选框在 B、C 两节）：C1 新头发推广到所有角色；C2 夜景亮度；C3 其他角色裸身的手肘；C4 膝盖权重；
  C5 备份怎么处理、C6 皮肤 v0.3 要不要打标签（这两条要用户定）；B2–B17 的 UE5 效果（其中 B2 Movie Render Queue 成片工作量最低）。


用户 12-27："林恩所有的密室都做完了么"、"卡迪亚的也做完了吧"、"还有哪些没做的列给我"。
盘点脚本 `python _work\scratch\rooms_left.py`（`--battles` 连战斗服装一起列）：拿游戏文本（本机 12-25 那份）里每个角色的
密室姿势（`suit_<名>_posture_<N>`，每套战斗服装一个），对照 UE 里已有的关卡和 Unity 工程里已构建的姿势。
**游戏里 13 个角色共 127 个密室姿势；12-27 21:55 已做 73 个，还差 54 个**（当天上午盘点时是 41 / 86）；战斗场景做了 9 个
（另有菲欧娜、蒂法两个别的游戏的）。

| 角色 | 密室 已做 / 全部 | 战斗 已做 / 全部 |
|---|---|---|
| 伊娜丝 | 14 / 14 | 3 / 14 |
| 露妃 | 13 / 13 | 2 / 13 |
| 琳恩 | 10 / 10 | 1 / 10 |
| 天乃宫妃 | 3 / 4 | 1 / 4 |
| 卡蒂雅 | 15 / 15 | 1 / 15 |
| 芬妮克丝 | 0 / 10 | 1 / 10 |
| 奥莉拉娜 | 0 / 14 | 0 / 14 |
| 蜜莉安 | 0 / 12 | 0 / 12 |
| 深月美咲 | 11 / 11 | 0 / 11 |
| 艾琳 | 0 / 11 | 0 / 11 |
| 克拉拉 | 7 / 7 | 0 / 7 |
| 瑟菈 | 0 / 5 | 0 / 5 |
| Sweetie Fox | 0 / 1 | 0 / 1 |

**12-27 做完，已进 exe（18:08 用户："卡蒂雅 的所有密室都做了，然后做 深月美咲 和 克拉拉 的"；20:15："我刚关了comfy，你抓紧做"）：
32 个 = 卡蒂雅 14 + 深月美咲 11 + 克拉拉 7。**
- **结果**：exe `out\package\Windows\MishiUE.exe` 12-27 21:42，30.6 GB（原地打包 11 分钟，BUILD SUCCESSFUL）。菜单 10 个角色（两排各 5 个）、
  11 场战斗、73 个密室、167 张图；卡蒂雅"战斗 1 · 密室 15"、深月美咲"战斗 0 · 密室 11"、克拉拉"战斗 0 · 密室 7"。
  exe 验证：菜单测试 5 步都过；33 个密室各用 exe 打开拍一张，全部能打开、和封面一致
  （`python _work\scratch\exe_check.py menu fam=b tag=b_1227` -> `_work/scratch/a3/exe_check_b_1227_sheet.jpg`；
  `exe_check.py fam=c,k set=_work\scratch\exe_set_1227.json tag=ck_1227` -> `exe_check_ck_1227_sheet.jpg`）；特写：露妃姿势 7、
  深月美咲姿势 18、克拉拉 4 / 20 的脸，卡蒂雅 12 的钢管，都正常。
- **没做换装**：卡蒂雅、深月美咲、克拉拉都没有衣柜（`make_wardrobe.py` 只有伊娜丝、露妃、琳恩、天乃宫妃），密室里只有裸体。
- **磁盘**：E 盘打包前只剩 32 GB（当天上午 139 GB）。每个密室约 1.1 GB（`Content` 0.5 + `Import` 0.6，每个切片都自带一整套书房的
  贴图和网格），另加烘焙（`Saved\Cooked` 35 → 约 50 GB）和包（21.9 → 30.6 GB）。所以这次没法"打到 `package_new` 再换"，是原地打包的。
  删了 `Saved\StagedBuilds`（11.4 GB，12-19 的旧暂存包，打包脚本早不用了），现在空闲 33.8 GB。**剩下 54 个密室放不下**（这是 21:55 的情况；22:57 起磁盘不再是限制，见本条最后一段）：
  要么先清理，要么让各切片共用书房资源。
  - **12-27 22:30 清理了**（用户："当前项目有哪些可删的" -> "能删的先删了"；盘点 `python _work\scratch\disk_inventory.py`）：
    E 盘空闲 33.8 -> **86.5 GB**。
    - `Import\<切片>\textures` 去重：47.3 GB 里 41.7 GB 是别的切片里一模一样的文件（书房贴图每个密室导一份）。
      `python _work\scratch\dedupe_import_textures.py`：逐个算哈希，相同的换成指向同一份的硬链接——14513 个文件，腾出 42.2 GB，
      每个路径照常可读，导入和导出流程都不用改。以后新导出的密室再跑一次即可（已是链接的会跳过）。
    - 删了：`Saved\MishiShots` 的 2264 张 PNG（12-19 以前的截图，4.2 GB；拼好的总览图和计时 json 留着）、
      `_work\scratch\a3` 各子文件夹里的 1660 张单张 PNG（3.6 GB；总览图 `*_sheet.jpg` 和机位表都在，上文提到的
      `a3/<切片>/`、`a3/fix_<切片>/` 文件夹里现在只剩计时文件）、`_work\eros_tmp\_before_carry_1220`（3.1 GB）。
    - 没动、还能腾的：`Saved\Cooked` 51 GB（删了下次打包要全量烘焙，打完又回来）、`Intermediate` 4.8 GB（要重新编译）、
      `out\stills` 里 11 月的对比图 2.4 GB、`out` 的旧样片 1.9 GB、`_work\scratch` 的旧临时文件约 1.4 GB（`e19_try`、两个 tar）；
      旁边的 Unity 工程 `mishi`：`_work` 11.8 GB（取包的中间文件）、`Library` 27 GB（缓存，删了重开很慢）。
    - 根本的还是 `Content\Mishi` 49.3 GB 里有 40.3 GB 是每个密室各存一份的书房，要改成共用才能解决。
  - **12-27 22:57 磁盘不再是限制**：另一个窗口（用户让它清理 E 盘）把 `E:\game_export` 精简后搬到了 `D:\game_export`，E 盘原处留了
    目录联接，旧路径照常可用。现在 E 盘空闲 593 GB、D 盘 461 GB，剩下的 54 个密室放得下（约 +60 GB，`Import` 去重后更少；包约 45 GB）。
    书房共用仍值得做（`Content`、烘焙和包的体积，打包时间），但不急了。
    - 核对过本项目脚本要用的输入都在：`RiseOfEros\_meta\_hq_materials`（54 个 json、1999 张贴图）、各角色的 `blend\pc_<id>_hd`、
      蒂法的 `FF7Remake\Tifa\blend\PC0002_00_Tifa_Standard` 和 `Tifa_Mod_Natural`、菲欧娜的 `Vindictus\Fiona\blend\PCF_005` 和 `Fiona_BaseBody`。
    - 那边同时删了 `D:\roe_exports`、`D:\hs2_exports`、`D:\stellarblade_exports`、`D:\venom_mods`、`D:\ninjar`、`D:\vindictus`，以及归档里的
      xps、`_meta\mod_sources`、`_work` 缓存、已有高清版的普通版模型。本项目和 `mishi` 的流程脚本都不用它们（只有
      `mishi\tools\research\clothes_burst` 几个旧研究脚本写着 `D:/roe_exports`）；菲欧娜用的 `D:\vindictus_exports` 和 `E:\tools\vindictus` 没动。
    - 归档里内容相同的贴图被合并成了硬链接：**不要原地改写 `E:\game_export` 下的贴图**，要改就写到新文件再替换
      （`hq_material_data.py` 本来就是这么写的；本项目的工具对那里只读）。`Import\<切片>\textures` 去重后同理：导出器遇到已有的贴图
      不重写（`if (!File.Exists(dst)) File.Copy`），校正图和 4 倍头发写在 `Import\_local`；以后有工具要改某个切片的贴图，也要
      "写新文件再替换"，否则会连带改到共用它的所有切片。
- 过程记录：
- Unity 导出：18:15–18:40 全部导出完（`python _work\scratch\d9_export_all.py b c k`，现在按家族字母点名；不点名不导）。
  - **导出提速**：不在目录里的姿势以前是把所有姿势资源一个个整体加载再比 id，排在后面的要加载 5–6 GB、4–7 分钟（琳恩 18 253 秒、
    天乃宫妃 20 443 秒）；改成先按文本找到写着这个 id 的那一个文件再加载（mishi `MishiUeExport.ExportSlice`），现在每个 40–80 秒、1 GB。
  - 三家每个姿势她的动作都挂齐了（构建日志），不用重建。带道具的 5 个：卡蒂雅 12（钢管，静态，随房间）、25（跳蛋，随她带出）、
    克拉拉 4（水晶吊灯，299 个静态网格，随房间）、20（枕头，随她带出）、深月美咲 18（单人 + 枕头）。
  - **坑：深月美咲 18 的枕头没动作、又是蒙皮网格**（琳恩 18 是同一个枕头，但带动作）：导出器把它算作"随房间的静止道具"，而房间文件只收
    静态网格，枕头就漏了。改成"静止但全是蒙皮网格的道具也随她的骨架带出，停在预制体的位置"；`_work\scratch\still_skinned_props.py`
    扫了全部 126 个姿势，这种道具只有这一个。已重导（219 根骨骼，含 6 根枕头骨骼）。
- 皮肤 v0.3 校正图：深月美咲 `pc_c01_nk_body`、`pc_c_nk_face`，克拉拉 `pc_k_nk_body`、`pc_k_nk_face`（各约 2 分钟，都在第一个切片导入前
  做好；`tone_all.py` 现在也认"已导出、还没导入"的切片）。深月美咲游戏里的红度和芬妮克丝一样偏低（a\* 15.9），身体不保留
  （`REDNESS_OWN["c"] = 0`，校正后 a\* 8.8），脸保留（9.5）；克拉拉的身体贴图几乎就是琳恩那张（平均差 0.12 / 255），数值相同。
  克拉拉的游戏材质缓存是新取的（`hq_material_data.py k01 --materials pc_k_nk_body,pc_k_nk_face`）。
- UE 导入 + 检查图：`python _work\scratch\import_follow.py b c k`（跟着导出一个个导入、保存、拍 16 张检查图；可续做；ComfyUI 占满
  内存或显存时自动保存并关掉编辑器让路，空了再自己重开；每导 5 个重启一次编辑器——它会把导过的切片都留在内存里，连导十个后
  内存 17 → 21 GB、显存 7.6 → 11 GB，每个从 131 秒慢到 224 秒）。18:17 开始，每个约 3 分钟。
  - **19:45 的状态：已导入 21 个**（卡蒂雅 14 个全部、深月美咲 01–07），都是 0 警告，检查图都看过、都正常（总览
    `_work/scratch/a3/overview_b1_1.jpg`、`overview_b2_1.jpg`、`overview_b2_2.jpg`、`overview_c1_1.jpg`）。**还剩 11 个**：深月美咲
    11、18、20、26，克拉拉 7 个。19:44 ComfyUI 起来（20 → 36 GB 内存），脚本自动让路，编辑器已保存关闭，等空了自己接着导。
    如果脚本没在跑：开编辑器（`Tools\ue.ps1 editor`）后再跑一次同一条命令即可续做。
  - 卡蒂雅 12 导入有 1 条警告：钢管道具的两个材质槽被 FBX 加了 `_1` 后缀（`Common_Gold05_eros_m03_1`、`Common_Metal01_eros_m01_1`），
    没对上材质。`import_slice.py` 的 `assign_static` 已加回退（去掉数字后缀再找）；21:10 补跑了 `import_slice.py b_eros12_10 materials level`
    （0 警告），克拉拉 4 的水晶吊灯同样靠这个回退，导入时就是 0 警告。
  - 封面机位（`make_menu.py` 的 `ROOM_VIEW`，都看过成图）：卡蒂雅 2 8 9 11 侧面，6 侧面拉远（zoom 1.5），7、10 游戏机位拉近；
    深月美咲 1 侧面，2、6 游戏机位拉近（0.75 / 0.7，0.5 会切头），5 侧面 0.6，7 11 20 侧面 0.7，18 侧面 0.3，26 侧面 0.45；
    克拉拉 1 正面，3 侧面 0.5，4 侧面 0.8，7 游戏机位 0.6，20 侧面 0.7，22 用游戏自己的（它的镜头瞄得比人高，拉近人就出画面）。
    其余用游戏的开场机位。并行拍封面：`python _work\scratch\covers_parallel.py <几路> <字母> [--only …] [--reshoot …]`
    （一个渲染实例约 3 GB 显存，编辑器开着时 1 路、关了 3 路）。
- **坑（12-27 20:25 发现，影响 9 个密室，其中露妃姿势 7 是 12-26 做的、已在 exe 里）：脸皮被拉出去一米、头盖骨飞到一边。**
  克拉拉第一个密室的检查图里一眼能看到；随后确认深月美咲姿势 18、露妃姿势 7（`g_eros07_10`）也一样——这两个之前都被我当成
  正常放过去了（镜头远、被手臂 / 膝盖挡住，总览图又小）。
  - 原因：预制体"存成了某个姿势"的身体，导出器会把骨骼放回**身体**的绑定姿势（`ToBindPose`）；头发是身体旁边的另一个网格，
    它绑定时头骨在别处，于是 FBX 里两份绑定姿势对 `Bip001 Head` 说的位置不同（克拉拉差 33 cm，露妃 7 差 63 cm，深月美咲 18 差
    124 cm）。UE 导入时判定身体那份"Not valid bind pose"，改用头发那份，头骨的参考位置就成了头发的——身体网格上跟着头骨的皮肤
    整体移走（日志 `LogFbx: Valid bind pose for Pose (pc_k01_nk_hair) - pc_k01_nk_body`）。
  - 修（最终做法，见下面"修了三次才对"）：mishi `MishiUeExport.Rebind`——除最大的网格外，凡对"和身体共用的骨骼"的绑定矩阵
    与该骨骼当前位置对不上的网格，整个绑定空间做一次刚性变换对齐过去，再把它自己的骨骼放到新的绑定位置
    （Unity 里画面不变，FBX 里只剩一份一致的绑定姿势）。日志
    `pc_k01_nk_hair moved as one piece to the body's bind pose (Bip001 Head was bound 33.3 cm from where it stands; now 0.00 cm at most)`。
  - 检查工具：`Tools/mishi_fbx.bind_conflict()`；`import_slice.py` 导入身体时发现这种不一致会报警告（以后不会再悄悄漏过）；
    `_work\scratch\fbx_bind_check.py`、`bind_vs_anim.py`。全部切片扫过：受影响的就是克拉拉 7 个、`c_eros18_10`、`g_eros07_10`
    （伊娜丝 `a08_s01` 战斗场景脖子有 2.2 cm 的老差异，没动）。
  - 处理：`python _work\scratch\reexport_female.py <切片…>`（换 `female.fbx` 和 `female_anim.*`）+ `python _work\scratch\fixup_1227.py`
    （`import_slice.py <切片> bodies level --force`，每个拍 4 张脸 `_work/scratch/a3/fix_<切片>/`）。露妃姿势 7 的封面要重拍。
  - **修了三次才对**（前两次的教训）：
    1. 第一次把头发"按当前蒙皮结果烘焙再重新绑定"：当时头发自己的骨骼离头 33 cm，夹在两者之间的顶点被拉着烘了进去，UE 里头发成了
       一缕缕横飞的条。
    2. 第二次改成刚性变换（顶点乘 D、绑定矩阵乘 D 的逆，D 把头发绑定空间里的头骨移到头骨现在的位置——对任何姿势都和原来等价），
       脸对了，头发整片歪了一个角度。原因不在网格：`reexport_female.py` 当时只换了 `female.fbx`，动作数据还是旧的；游戏的动作只给
       头发骨骼打旋转关键帧，位置不打，旧数据里头发根部骨骼的位置是导出当时的陈旧值（离头 37 cm）。
    3. 第三次连 `female_anim.bin / .json` 一起换（新导出里 `Rebind` 把头发自己的骨骼放回头上的绑定位置再采样），9 个全部正常：
       `_work/scratch/a3/fix_k_eros22_10_sheet.jpg`、`fix_k_faces_1.jpg`、`fix_faces_2.jpg`。
    读 UE 里参考姿势的小工具：`python Tools\ue_remote.py _work\scratch\ue_refpose_peek.py <切片>`。
  - 另：`import_follow.py` 两次遇到编辑器 Python 没就绪（`module 'unreal' has no attribute 'CustomMaterialOutputType'`，
    `c_eros26_10`、`k_eros02_10` 没导成），已加自动重试，第二轮补导。
- 菜单：`make_menu.py` 已加三家的服装名（`POSTURE_SUITS`）；深月美咲、克拉拉没有战斗场景，选人页的头像改在密室里拍她的脸
  （`FACE_ROOM`：深月美咲用姿势 7、克拉拉用姿势 3；`ROOM_FACE` 用检查图那个机位、动作第 2 秒；`FACE_CROP` 是量出来的裁剪位置）。
- （以上各步 21:55 都已完成。）原先列的待做：看检查图（总览 `_work\scratch\rooms_overview.py`）、定封面机位（`ROOM_VIEW`）、`make_menu.py`、打包（`-Out` 再换目录）、
  exe 验证、勾掉下面三条。**没做换装**：这三位都没有衣柜。

没做的密室（"姿势号 服装名"；除天乃宫妃姿势 1 外，Unity 工程里都已构建好，可以直接 `MishiUeExport` 导出）：

- [ ] **天乃宫妃 1 个**：1 圣槌祈铃。Unity 里还没有（`Assets/ROE/m01` 没有 `eros_data`），要先从游戏包里取：
  `python _work\scratch\rip_eros_chain.py m01 suit_Amano_posture_1 10`（整条：取包、导入、构建、导出；12-12 圣狩者就是这么做的）。
- [x] **卡蒂雅 14 个** —— 12-27 完成，已进 exe：1 鲜血女爵、2 幽夜女爵、3 荆棘之夜、4 白蔷礼装、5 白浪浮花、6 迅梦飞影、7 纯白恋曲、8 圣弑神使、
  9 蜃影女神、10 胡牌女神、11 虚幻叛客、12 怪盗女仆、21 千面杀神、25 倩丽仙影。（已做：19 摸金丽影。）
- [ ] **芬妮克丝 10 个**：1 仙境奇想、2 梦魇舞者、3 红帽精灵、4 烂漫精灵、5 风雅御藏、6 魅影无形、7 嬉春、8 宠溺女神、
  18 苍穹浩瀚、25 魔法♥萝莎。（她的战斗场景是宠溺女神，密室一个都没有。）
- [ ] **奥莉拉娜 14 个**（01-01 已完成导出、皮肤 v0.3、UE5 导入、检查图复核及菜单更新，仅剩打包与验证，见文首暂停进度）：1 诱情之礼、2 贞洁律者、3 仲夏幻梦、4 恶魔甜心、5 幽魅魔使、6 永焰朱鸟、7 黑翼★诺雅、8 御灵神探、
  9 傲骨飞将、14 洁白俪影、18 铁械战兔、19 异尸鬼妃、20 冰酿精选、魔化 1 魔王巴尔。
- [ ] **蜜莉安 12 个**：1 腥红魅狐、2 惑心迷魅、3 圣夜女王、4 丰饶巫祭、5 边陲灾星、6 玉面天狐、13 光耀舞姬、16 绝命侍奉、
  17 镜华女神、21 纯白誓言、22 翠浪风华、魔化 1 魔王撒旦。
- [x] **深月美咲 11 个** —— 12-27 完成，已进 exe：1 荷月、2 祈月、3 墨月、4 胧月、5 御月、6 新月、7 极月、11 鸣月、18 净月、20 初雪无垢、26 圣盾骑士。
- [ ] **艾琳 11 个**：1 巫之秘、2 蝶之幻、3 夏之诱、4 光之耀、5 霜之华、6 兔之舞、8 深海歌姬、9 自摸天后、10 灵籁祭司、
  19 龙之吟、22 天音女神。
- [x] **克拉拉 7 个** —— 12-27 完成，已进 exe：1 灵诞灿星、2 纯洁盛开、3 赎罪之瞳、4 灵秀芳眸、7 苍白侠影、20 堕罪邪眼、22 骨血朱纹。
- [ ] **瑟菈 5 个**：2 混沌罪火、3 幻沫泡影、6 荆棘圣女、12 猛虎啸铁、19 不朽幽魂。
- [ ] **Sweetie Fox 1 个**：1 极乐甜心。

**E1 的做法**（12-27 那 32 个就是这么做的；都只做书房，房间 10）：
1. Unity 导出：`python _work\scratch\d9_export_all.py h d e f i l`（按家族字母点名，不点名不导；每个 40–80 秒）。天乃宫妃姿势 1 走上面那条
   `rip_eros_chain.py`。
2. 皮肤 v0.3 校正图，在每位第一个切片导入前做：`Tools/skin_transfer/tone_all.py` 的 `NUDE` 加上艾琳 d、蜜莉安 e、奥莉拉娜 f、瑟菈 i、
   Sweetie Fox l 裸体身体的材质名（看导出的 `materials.json`），每人看一次红度（`REDNESS_OWN`）。芬妮克丝注意：`NUDE["h"]` 现在是
   战斗服的皮肤 `pc_h09_hd_skin`（12-19 她只有战斗场景时定的），密室用的是她裸体身体的材质，两个都要有校正图——做之前先看
   `tone_all.py` 怎么取名。游戏材质缓存里没有的先取：
   `cd E:\code\othercode\ripper_tpose; py -3 scripts\riseoferos\hq_material_data.py <id> --out E:\game_export\RiseOfEros\_meta\_hq_materials --materials <身体>,<脸>`。
3. UE 导入 + 检查图：`python _work\scratch\import_follow.py h d e f i l`（跟着导出一个个导入、拍检查图；可续做；ComfyUI 占满时自动让路；
   每 5 个重启一次编辑器）。导入要 0 警告；**每个密室看脸部特写**；带会动道具或单人的姿势看道具在不在（`Carry`）。
4. 导完跑一次 `python _work\scratch\dedupe_import_textures.py`。
5. 菜单：01-01 已补服装名和重号处理（`POSTURE_SUITS`、`POSTURE_IDS`）。开场机位拍不到正面的加 `ROOM_VIEW`
   （并行拍封面 `python _work\scratch\covers_parallel.py <几路> <字母>`，总览 `rooms_overview.py`）；没有战斗场景的五位
   （艾琳、蜜莉安、奥莉拉娜、瑟菈、Sweetie Fox）要在密室里拍头像（`FACE_ROOM`、`FACE_CROP`）。
6. 打包（`Tools\package.ps1 -Out …\out\package_new` 再换目录）、exe 验证（`python _work\scratch\exe_check.py menu fam=<字母> tag=<名>`：
   每个密室用 exe 打开一次，再看几张脸的特写），勾掉上面各位的勾选框和 E1。

换装要的话加进 `make_wardrobe.py`（见 E2）。
