# 蜜室关卡如何从 Unity 进入 UE5 和 Windows 游戏

维护对象为 `mishi_ue5` 与相邻的 `mishi` 工程。2027-01-02 核对时，UE 内容基线为 `5a1b3ea`，验收工具版本为 `b239e73`，Unity 仓库基线为 `f18541b`。下文相对命令均从 UE 工程根目录执行。

**游戏里点开一间蜜室，最终打开的是一个 UE 地图包。** 要让一间新房间出现在 Windows 版中，需要同时满足三件事。

1. 内容地图保存了场景配置，以及网格、材质、动画和声音等资源的引用。
2. 菜单地图保存了指向该地图的按钮、标题和图片。
3. 发布目录包含重新烘焙的两张地图和它们用到的资源。只更新编辑器里的文件，旧版 EXE 看到的内容不会变。

**查以前用过的脚本**可直接看[脚本索引](#脚本索引)。**查为什么游戏里看不到**可从[分层验收](#分层验收)开始。本文从项目已有的合法源资产讲到本地 Windows 包，不涉及从第三方游戏提取素材。

## 先看数据怎样流动

```mermaid
flowchart TD
    A["Unity 目录、条目和房间"] --> B["MishiUeExport.ExportSlice"]
    B --> C["Import 下的切片目录"]
    C --> D["import_slice.py 导入资源"]
    D --> E["mishi_look.build_level 保存内容地图"]
    C --> F["make_menu.py 扫描切片"]
    E --> F
    F --> G["menu.json 和图片"]
    G --> H["import_menu.py 保存 Menu 地图"]
    E --> I["package.ps1 枚举地图 / BuildCookRun"]
    H --> I
    I --> J["Windows 游戏目录"]
    J --> K["角色页按钮 → OpenLevel → 关卡初始化"]
```

图里有两次汇合。生成菜单时，同时检查源切片和 UE 地图。打包时，分别收集菜单地图和内容地图。因此会出现“有地图但没按钮”和“有按钮但打不开”两种不同故障。

### 按改动决定从哪里开始

下表按“最终要在 Windows 版看到结果”列出需要更新的层。能够复用的前提是对应资产和引用已经通过检查。

| 变更 | 先更新 | 再核对 | 发布时 |
|---|---|---|---|
| 新增一个完整的房间条目 | Unity 源条目与输出目录，UE 资源和同名内容地图 | 角色归属、服装分组、图片、菜单地图 | 构建含新地图和新菜单的包 |
| 只改相机、灯光或阶段规则 | 改动所在的配置或关卡生成器，重新保存内容地图 | 旧菜单图片是否还合适 | 重新 Cook 改动的地图 |
| 更换模型或动作 | 对应 FBX 或轨道及 UE 资产 | 骨架、材质槽、片段名称和关卡对象引用，引用变化时更新地图 | 重新 Cook 变更的资产和相关地图 |
| 只改角色名、卡片归类或菜单图片 | 菜单生成规则或图片、菜单 JSON 和菜单地图 | 卡片指向的包名是否保持正确 | 更新菜单地图及图片资源 |
| 只改角色盘点表 | 更新对应的 `DT_<代号>` | 源记录与现有地图数量 | 现有菜单不读取该表，不会增加入口 |
| 只改 C++ 运行逻辑 | 重新编译目标并验证兼容性 | 数据结构或序列化协议是否变化 | 更新游戏二进制，必要时重存依赖资产并重新 Cook |

### 角色、条目、场景和房间的区别

项目把某个条目放到某个房间所需的一组文件叫 **切片**。下面用本机已有的琳恩书房关卡贯穿说明。

| 名称 | 实际值 | 用途 |
|---|---|---|
| 角色代号 | `j`，琳恩 Lynn | 归入哪位角色的页面 |
| 源条目 ID | `suit_Lynn_posture_2` | 关联源数据和服装名称，确定是“深渊攫取” |
| 场景名 | `eros01` | Unity 保存的场景编号，不保证等于条目编号 |
| 房间 ID | `10` | 选择书房布景，保留字符串形式，包括前导零 |
| 最终切片名 | `j_eros01_10` | UE 导入目录名，同时用作地图名 |
| 地图包名 | `/Game/Mishi/Maps/j_eros01_10` | 菜单按钮传给 UE 的加载目标 |

同一角色的 `j_eros02_10` 实际对应 `suit_Lynn_posture_1`，两条的编号恰好互换。普通与 FM 条目也可能共用数字，例如 `suit_Rana_posture_1` 和 `suit_Rana_FM_posture_1`。做匹配时保留完整 ID 和房间 ID，同一条目可落在多个房间。旧伊娜丝切片还可能没有角色前缀，如 `eros15_07`。仅按目录首字母分组会漏掉它，也容易把 `fiona` 误归给 `f`。

## 脚本索引

### 两个仓库中的正式入口

Unity 文件路径相对于 `../mishi/`，版本由 `ProjectSettings/ProjectVersion.txt` 指定，本机是 Unity 6000.4.12f1。UE 工程使用 5.8。两边的编辑器脚本运行在各自的引擎内。

| 位置 | 文件 | 负责什么 |
|---|---|---|
| Unity | `Assets/Mishi/Editor/MishiBuild.cs` | `BuildAll` 维护 `Generated` 下的目录和条目资产 |
| Unity | `tools/unity_batch.ps1` | 在批处理模式执行指定的编辑器方法，检查工程锁，日志在 Unity 工程的 `_work/logs/` |
| Unity | `Assets/Mishi/Editor/MishiUeExport.cs` | `Mishi.EditorTools.MishiUeExport.ExportSlice` 是蜜室切片导出入口 |
| UE | [ue.ps1](../Tools/ue.ps1) 与 [ue_remote.py](../Tools/ue_remote.py) | 前者可独立启动编辑器做一次导入，后者把脚本送进已打开的编辑器 |
| UE | [import_slice.py](../Tools/import_slice.py) | 一次处理一个切片，调用各导入步骤并写入本次报告 |
| UE | [mishi_fbx.py](../Tools/mishi_fbx.py)、[mishi_anim.py](../Tools/mishi_anim.py) | 检查绑定姿势，转换骨骼轨道及形变曲线 |
| UE | [mishi_materials.py](../Tools/mishi_materials.py)、[mishi_look.py](../Tools/mishi_look.py) | 创建母材质和实例，摆放物件、灯光、环境和关卡控制 Actor |
| 菜单 | [make_menu.py](../Tools/make_menu.py)、[import_menu.py](../Tools/import_menu.py) | 扫描已落地关卡并分组，然后把菜单数据和图片引用写进 `Menu.umap` |
| 发布 | [package.ps1](../Tools/package.ps1) | 更新菜单、调用 Unreal Automation Tool、整理 Windows 发布目录 |

### 以前跑批用的本机脚本

以下文件都在 UE 工程的 `_work/scratch/`。该目录受 [.gitignore](../.gitignore) 排除，单独克隆仓库得不到这些脚本。它们记录了当时如何编排任务，其中有固定盘符、样本名单、日志路径和编辑器进程管理逻辑。不要把它们当作可移植的正式命令。

| 历史文件 | 当时的作用 | 阅读时注意 |
|---|---|---|
| `eros_export_chain.py` | 早期伊娜丝的批量导出 | 使用无前缀命名 |
| `rip_eros_chain.py` | 旧流程中处理 Unity 工程尚无条目的上游任务 | 与已有切片的 UE 导入分属不同阶段，依赖本机外部工具 |
| `d9_export.py` | 先验证露妃、琳恩、天乃宫妃各一项 | 处理不同角色共用场景名的问题 |
| `d9_export_all.py` | 扩展为按角色或切片筛选的批量导出 | 扫描 b 到 m，区分 FM，房间固定为 10。有清单和整房 FBX 就可能跳过 |
| `import_new_slice.ps1` | 启动编辑器、等待远程就绪、导入单项、保存并退出 | 要检查编辑器状态，会管理进程 |
| `d9_import_all.py` | 把已经导出的切片逐一交给打开的 UE 编辑器 | 默认队列排除最早的三个样本，主要依据地图是否存在跳过 |
| `import_follow.py` | 等待导出完成再导入，历史上也做截图检查 | 会重启编辑器以限制内存占用，默认还会生成检查图 |
| `eros_reexport_actors.py`、`reexport_female.py` | 局部源资产修订后重新导出 | 只处理流程的一部分，不能据此判断地图和菜单已更新 |
| `rooms_left.py` | 对照条目目录、Unity 生成项和 UE 地图盘点缺项 | 历史统计要与当前磁盘重新核对 |
| `rooms_overview.py` | 把已有检查图排成对照表 | 用于人工检查，不能证明打包成功 |

这几组程序的分工可以概括为 **Unity 导出器写文件，历史脚本排队和命名，UE 导入器保存资产与地图**。批处理本身没有另一套关卡转换算法。

### 为什么导入角色后仍没有蜜室

本机新增的 [import_character.py](../Tools/import_character.py) 和 [ue_character.py](../Tools/ue_character.py) 走的是旁路。

- `catalog()` 读 Unity 条目，再将已有切片和地图写成数据表 `DT_<代号>` 的 `Slices`、`Maps` 两列。它记录现状，运行时菜单不会查询这张表。
- `import_outfits()` 对已经准备好的着装切片只调用贴图、身体网格和材质步骤。没有创建内容地图，也没有写入菜单。
- `make_menu.slices()` 默认只收录已有地图的切片，明确排除 `wardrobe` 和 `stage`。战斗展示 `showcase` 另归战斗按钮。

以奥莉拉娜为例，`DT_f` 有 14 条源记录，`wardrobe_f13` 是一套独立的着装网格。2027-01-01 22:09 时能匹配到 10 个切片目录，但还没有对应地图。01-02 再次核对时，14 个切片都已生成内容地图和菜单按钮，包括独立的 FM 条目。目录数量只统计匹配到的清单，无法证明每个文件都已写完。

查看即时状态可执行 `python -B -X utf8 Tools/import_character.py 奥莉拉娜 --dry-run`。它会扫描磁盘，不启动 UE，也不会把本次统计写回数据表。

## 从源工程到关卡

### 1. Unity 先解决条目和房间的对应关系

`MishiUeExport.ExportSlice()` 读取 `Assets/Mishi/Generated/MishiCatalog.asset`。导出器先在目录中找条目。目录有时只包含上次构建时选中的角色，找不到时还会扫描 `Generated` 下的 `MishiPostureAsset`，按完整 ID 找到对应文件再加载。房间另从背景目录按 ID 查询。任一项缺失时，导出器会记录错误并提前返回，因此不能只看 Unity 进程是否正常退出。

| 编辑器输入 | 含义 | 影响 |
|---|---|---|
| `-mishiPosture` | 源条目标识 | 完整 ID 可避免不同角色使用同一场景名时选错记录 |
| `-mishiRoom` | 背景房间 ID | 决定布景、灯光及放置参照 |
| `-mishiOut` | 输出根目录 | 导出器在其下创建 `<scene>_<room>`，默认目录名没有角色前缀 |
| `-mishiWhat` | 导出范围 | `actors`、`room` 和 `all` 控制两组 FBX 的写入。分开写是为规避旧版 FBX SDK 连续创建导出器时的崩溃 |

分批时，公共 JSON 仍可能被写出，所以出现 `slice.json` 不代表两个分支都已完成。历史批次先使用临时目录，完成后才按角色命名移入 `Import/`。两个角色若直接向同一路径写同名场景，会互相覆盖。旧脚本还会在物件清单逐字节相同时复用书房网格。清单相同只能说明记录的实例一致，无法证明网格顶点和纹理没有改过。

### 2. 切片把引擎对象拆成可移交的数据

以 `Import/<切片名>/` 为边界。一个目录既有配置，又有它引用的二进制文件。Unity 的 GameObject、材质和 Animator 无法直接成为 Unreal 的 Actor、材质图和动画资产，两个引擎通过这些中间文件交换信息。

| 文件 | 记录的内容 | UE 端用途 |
|---|---|---|
| `slice.json` | 条目标识、房间、锚点、相机、片段、阶段规则、事件和灯光 | 构建关卡，并把整个文本嵌入关卡 Actor |
| `female.fbx`、按需提供的 `male.fbx` | 骨骼、蒙皮网格、形变目标、材质槽 | 生成骨骼网格和骨架。单人内容可以没有第二个模型 |
| `*_anim.json` 和 `*_anim.bin` | 采样率、骨骼顺序、父子关系、片段帧数及逐帧数值 | 在 UE 中重建动画序列 |
| `room_meshes.fbx` | 按网格拆分的静态几何 | 同一网格可在多个位置实例化 |
| `room_instances.json` | 每个实例的网格、变换和材质名称 | 依照 `placements` 还原摆放 |
| `room.fbx` | 以世界位置导出的整房几何 | 用作空间校验基准，避免把整房与分件重复摆放 |
| `materials.json`、`textures/` | 材质参数、纹理名称和贴图 | 构造 UE 材质实例。角色的细节参数还依赖本机材质缓存 |
| `audio/` | 项目已有并允许使用的音频文件 | 转成 UE 音频资产，由配置中的事件引用 |
| `ue_import_report.json` | 此次导入的步骤结果、警告、耗时，异常时还有 `error` | UE 写回的诊断文件，后续局部导入会覆盖旧报告 |

**为什么模型和动作分开传。** 在这个工程原有的 Unity FBX 导出链中，UE 读取到旋转，却可能把骨骼平移读成零。当前 `ExportActor` 用 FBX 传模型，`ExportTracks` 以 60 Hz 采样动作，`mishi_anim.build` 通过 UE 动画数据控制器写入 `AnimSequence`。头部注释中关于 FBX 自带动画的早期描述已经过时。

每帧按骨骼顺序存 3 个位置值、4 个四元数分量、3 个缩放值，最后附形变权重。每个数占 4 字节。可以在不播放的情况下检查文件是否截断。

```text
每帧浮点数 = 10 × 骨骼数 + 形变通道数
预期字节数 = 所有片段的帧数总和 × 每帧浮点数 × 4
```

本机 `j_eros01_10` 的第一套轨道含 208 根骨骼和 11 个形变通道，每帧 2,091 个数，共 3,775 帧。计算得到 31,574,100 字节，与文件一致。大小正确仍需核对骨骼顺序、片段名称和绑定姿势。

**为什么有两套坐标公式。** 房间物件和模型锚点处在世界空间。项目的 `ue_pos` 将 Unity 的米制坐标 `(x, y, z)` 映到 UE 的厘米坐标 `(-x, z, y) × 100`，旋转四元数变为 `(-qx, qz, qy, qw)`。而 FBX 导入后的子骨骼基底已发生变化，其局部位移使用 `(-x, -y, z) × 100`。顶层骨骼由 `top_bone()` 再处理轴向转换。把世界坐标公式套到每根子骨骼上会破坏关节方向。

### 3. UE 导入资产并保存内容地图

[import_slice.py](../Tools/import_slice.py) 要在有 `unreal` 模块和编辑器子系统的进程中运行。系统 Python 负责调度和检查。项目有两种入口。

| 入口 | 机制 | 约束 |
|---|---|---|
| `ue.ps1` 的 `import` 分支 | 通过 `MISHI_SLICE`、`MISHI_QUIT`、`MISHI_FORCE` 传值，启动独立编辑器执行脚本 | 适合单次任务。未指定切片时有历史默认值，需要明确目标 |
| `ue_remote.py` | 使用 UE Python Remote Execution 对已打开的编辑器执行命令 | 连接首个响应节点，多个工程同时运行可能选错。返回 0 只说明远程命令正常返回 |

`main()` 先读 `slice.json`、`materials.json` 和 `room_instances.json`。步骤名可以从脚本参数或 `MISHI_STEPS` 读取。下表说明依赖关系，实际执行次序以 `main()` 为准。

| 步骤 | 生成或复用的对象 | 注意事项 |
|---|---|---|
| `bodies` | 骨骼网格、骨架、动画序列 | 检查绑定冲突、材质槽和片段引用。报告中按 `female` 或 `male` 记录 |
| `room` | `Room/` 下的分件和 `RoomCheck/` 下的整体网格 | 后续摆放需要这些对象已存在 |
| `textures`、`materials` | 贴图、母材质、材质实例、网格槽位绑定 | 材质表达式、颜色空间、法线和遮罩要按 UE 规则处理，不能只复制名称 |
| `audio` | `SoundWave` 等音频资产 | 已有本地转码缓存和 UE 资产是不同层，事件引用也要检查 |
| `effects` | 展示场景的特效贴图和材质 | 主要用于战斗展示，不能据此判定房间完成 |
| `level` | `Content/Mishi/Maps/<切片名>.umap` | 将实例放入世界，设置环境和控制 Actor，保存关卡 |

步骤并不互相隔离。未选 `bodies`、`room`、`audio` 时，导入器会尝试载入已经存在的 UE 资产。选 `level` 仍会走材质处理，因为生成关卡时需要解析实例。只重建关卡前应确认依赖资产齐全。

`mishi_look.build_level()` 会打开或创建地图，调用 `place_room`、`place_lights`、`place_environment` 和 `place_couple`，最后执行 `save_current_level()`。其中有两个容易忽略的行为。

- `open_level()` 会移除文件夹路径以 `Mishi` 开头的旧 Actor 后重新摆放。手工编辑的对象应另放在该前缀之外，重建前应备份重要地图。
- `space_check()` 比较分件摆放后的世界包围盒和整房 FBX 的包围盒，取各轴边界差值的最大值，当前通过条件为小于 25 cm。琳恩例子的报告为 736 个摆放实例、44 盏灯、最大误差 0.0 cm。这个检查不能发现每一个内部物件错位，也不检查材质。

## 从关卡到 Windows 游戏

### 4. 写入菜单，让玩家能找到关卡

[make_menu.slices()](../Tools/make_menu.py) 扫描 `Import/*/slice.json`，要求同名的 `Content/Mishi/Maps/<切片名>.umap` 存在。历史蜜室文件常没有 `kind`，沿用默认分类。角色从 `female.character` 或 `female.root` 识别，服装名来自 `posture` 对应的映射。场景编号只作为缺少条目号时的后备信息。

`menu_item()` 生成含有 `slice`、`map` 和显示信息的条目。`suits_of()` 先建立战斗卡，再按服装名配对蜜室。每张卡只有一个房间按钮，第二个同名房间会另建卡片。**角色数、卡片数和地图数通常不同。**

菜单有三层数据。

| 层次 | 文件 | 用途 |
|---|---|---|
| 中间产物 | `Import/_menu/menu.json` 和 `images/*.png` | 菜单结构及图片。生成器可能复用 `out/stills/` 的旧图，缺图时会启动补图流程 |
| UE 资产 | `Content/Mishi/Maps/Menu.umap` 和 `Content/Mishi/Menu/Textures/` | `import_menu.py` 将文本与纹理引用保存进 `AMishiMenuInfo`，并设置 `AMishiMenuGameMode` |
| 运行时 | [SMishiMenu.cpp](../Source/MishiUE/SMishiMenu.cpp) 与 [MishiMenu.cpp](../Source/MishiUE/MishiMenu.cpp) | 从已加载的菜单 Actor 构造角色页，点击后按包名打开地图 |

只改磁盘上的 `menu.json`，已保存的 `Menu.umap` 仍可能保留旧内容。静态检查成功后，发布前还应确认菜单地图保存过，并实际核对按钮。

### 5. 打包时让 UE 把地图带走

[package.ps1](../Tools/package.ps1) 默认构建 Development 版本。先检查编辑器进程，再生成菜单、通过 UE 导入菜单、保存退出。随后枚举 `Content/Mishi/Maps/*.umap`，把完整包名作为显式地图列表交给 `RunUAT.bat BuildCookRun`。

| 阶段 | 它解决的问题 |
|---|---|
| Build | 编译 Windows 游戏目标。编辑器模块和游戏目标是两个构建产物 |
| Cook | 将编辑器资产转换成适用于 Win64 的运行时资源 |
| Stage | 把可执行文件、配置、运行库和烘焙产物组织到发布目录 |
| Pak 与 IoStore | 按引擎规则封装数据及索引，运行时按包名解析资源 |
| 额外文件 | 有战斗特效数据时，脚本另行复制 `fx_index.json` 和 `fx_*.bin`，对应运行时直接读取的文件 |

[DefaultGame.ini](../Config/DefaultGame.ini) 声明了 `/Game/Mishi` 的常规烘焙范围。菜单里的 `map` 是字符串，引用分析未必能从它发现地图依赖，所以打包脚本还会传入显式地图列表。**打包收集的是 Maps 目录中的所有地图**，包括测试地图和没有独立菜单按钮的舞台。给打包脚本指定新输出目录不会缩小收集范围。

| 打包参数 | 实际行为 | 常见误判 |
|---|---|---|
| `-Config` | 支持 Development 和 Shipping | 本项目自动验收依赖 Development 日志 |
| `-Out` | 控制发布根目录，默认 `out/package` | 应保留完整的 `Windows/` 子目录，单独复制 EXE 会丢失资源 |
| `-SkipMenu` | 沿用现存菜单地图，不执行两段菜单构建 | 新角色或新关卡的按钮可能仍缺失 |
| `-NoCook` | 跳过整个 BuildCookRun，后续额外文件复制仍执行 | 即使菜单地图在编辑器中更新，原包也不会因此包含新版地图 |
| `-FullCook` | 关闭脚本默认采用的增量 Cook 参数 | 不能修复缺失的源文件、地图或菜单记录 |

默认启动文件为 `out/package/Windows/MishiUE.exe`。构建日志在 `_work/package_*.log`。脚本在检测到本地 DLSS 插件时会临时调整项目文件，结束时恢复。异常中断后应核对 `MishiUE.uproject` 与 `_work/MishiUE.uproject.before_package`。菜单子命令并未全部严格检查返回码，因此不能只凭最后的打包成功提示判断内容更新成功。

### 6. 运行时由谁控制关卡

[DefaultEngine.ini](../Config/DefaultEngine.ini) 的 `GameDefaultMap` 指向 Menu，编辑器启动地图由另一个字段控制。游戏加载过程如下。

1. `AMishiMenuController::BeginPlay` 找到 `AMishiMenuInfo`，创建菜单界面。`Go()` 记住角色页索引并调用 `UGameplayStatics::OpenLevel`。
2. 地图中 [AMishiCouple](../Source/MishiUE/MishiCouple.cpp) 的 `LoadSlice()` 将嵌入的 `SliceJson` 交给 [FMishiSlice::Parse](../Source/MishiUE/MishiSlice.cpp)。解析要求 `parts` 非空。空衣柜切片即使文件齐全也不符合这一约定。
3. `BeginPlay()` 准备事件、放置角色并进入初始片段。`GoPhase()` 选择目的片段，`Enter()` 切换，`Tick()` 按时间处理后继关系和事件。能进入第一帧不保证整套状态切换正确。
4. [相机 Pawn](../Source/MishiUE/MishiCameraPawn.cpp) 从场景读取相机配置，[玩家控制器](../Source/MishiUE/MishiPlayerController.cpp) 负责输入与 HUD。Esc 会优先退出拍照或关闭衣柜，随后才能返回菜单。

因此，**导入是把源数据固化为 UE 资源的过程**。运行时使用关卡里保存的文本和对象引用。改动原始 JSON 后，需要更新持有该文本的地图，Windows 版还需要相应的 Cook 和发布。

## 分层验收

以下核对命令不生成新场景。示例使用现有本地工程和已有的 Development 包。执行前确认所在目录包含 `MishiUE.uproject`。

### 用已有切片核对文件、报告和菜单

```powershell
$name = 'j_eros01_10'
$folder = Join-Path 'Import' $name
$source = Get-Content -Raw -Encoding UTF8 (Join-Path $folder 'slice.json') | ConvertFrom-Json
$report = Get-Content -Raw -Encoding UTF8 (Join-Path $folder 'ue_import_report.json') | ConvertFrom-Json
$menu = Get-Content -Raw -Encoding UTF8 'Import/_menu/menu.json' | ConvertFrom-Json

$source | Format-List posture, scene, room
Get-Item -LiteralPath "Content/Mishi/Maps/$name.umap" | Format-List Name, Length, LastWriteTime
$report | Format-List error, warnings, seconds
$report.steps.PSObject.Properties.Name
$report.steps.level | Format-List map, placed, lights, space_check
$menu.characters.rooms | Where-Object { $_.slice -eq $name } | Format-List suit, map
```

核对示例时应看到 `suit_Lynn_posture_2`、`eros01`、房间 `10`，菜单指向 `/Game/Mishi/Maps/j_eros01_10`。如果最近只更新了材质，报告里可能没有 `level`，这时应结合上一次完整日志、地图文件与实际载入结果判断。

### 项目现成的检查工具

```powershell
# 静态检查。轨道检查需要 NumPy
python -B -X utf8 Tools/check_tracks.py Import/j_eros01_10
python -B -X utf8 Tools/check_menu.py --embedded
python -B -X utf8 -m unittest discover -s Tools/tests

# 完成 Cook 后，可再对照本次构建留在磁盘的散装地图
python -B -X utf8 Tools/check_menu.py --embedded Saved/Cooked/Windows/MishiUE/Content/Mishi/Maps

# 以下命令会启动现有 Development 游戏，关闭渲染和声音，日志写入 _work
python -B -X utf8 Tools/check_menu.py --exe --controls --jobs 4
python -B -X utf8 Tools/check_playback.py --rooms-of 奥莉拉娜 --jobs 4
python -B -X utf8 Tools/check_playback.py --scene j_eros01_10
```

`--rooms-of` 可使用中文名、英文名或代号。它按已导入关卡的角色归属筛选，包含 FM，排除战斗。它与逐项指定的 `--scene` 互斥。核对总量时先查看角色预检结果，避免只验证已经存在的关卡而漏掉未导入项。

测试候选目录时，两种运行检查都可在 `--exe` 后指定该目录内的 `Windows/MishiUE/Binaries/Win64/MishiUE.exe`。切换正式目录前先看两个命令的退出码和日志，分别位于 `_work/check_menu/` 和 `_work/check_playback/`。并发进程使用独立的测试配置目录。

| 证据 | 能确认什么 | 还需另查什么 |
|---|---|---|
| [check_tracks.py](../Tools/check_tracks.py) | 分析轨道跳变、负缩放和手腕偏差 | 工具打印诊断值，需要阅读输出 |
| 本轮导入报告与磁盘资产 | 资源实际输出，步骤有没有异常或关键警告 | `import_slice.py` 捕获异常后仍会尝试写报告。检查时间戳，防止把旧报告当成本次结果 |
| [check_menu.py](../Tools/check_menu.py) | 源切片、同名地图、菜单 JSON、卡片按钮和图片文件的一致性 | 不会读取已封装的菜单 Actor，也不会发现从未建立源切片的条目 |
| `check_menu.py --embedded` | 逐个核对菜单和各关卡的原始 JSON 文本是否保存在 `.umap` 或同名 `.uexp` 中 | 支持当前工程的 UTF-8 和 UTF-16LE 文本，换行按导入器归一化。仅改空格也会导致不匹配。该检查不读取最终的 IoStore 容器 |
| `check_menu.py --exe --controls` | 逐张直接加载菜单和清单中的地图，检查实际世界名、初始化日志及部分控件 | 直接加载跳过了菜单点击。无渲染检查无法判断黑脸、穿模或缩略图质量 |
| [check_playback.py](../Tools/check_playback.py) | 检查阶段切换、语音路由和备用网格加载日志 | 不验证实际音质和画面效果 |

**本机统计口径**　2027-01-02 静态核对得到 11 个菜单角色、90 张卡片、87 个蜜室、11 个战斗展示和 196 张菜单图片。`Maps/` 有 104 张地图，其中 98 张是菜单内容，另有 5 张独立舞台和 1 张菜单地图。菜单加载检查的范围是其中 99 张，另外 5 张舞台不在该检查范围内。

### 交换发布目录时如何保留旧版

2027-01-02 的实际发布中，先用独立的候选目录核对 99 个入口，再对奥莉拉娜的 14 项做专项回归。确认游戏进程退出后，将原版 `Windows/MishiUE/Saved` 复制进候选目录，按相对路径和文件摘要核对 220 个文件。随后在同一磁盘内将旧目录改名为 `out/package_prev`，将候选目录改名为 `out/package`。如果第二次改名失败，先恢复原目录名。

切换之后，从正式路径验证了默认菜单、全部 98 个可选场景和 5 张独立舞台。若需回退，保留新版运行后产生的设置和存档，避免用旧版 `Saved` 覆盖新进度。发布记录详见[项目待办](todo.md)。

## 出错时从哪一层查

| 现象 | 优先检查 |
|---|---|
| Unity 有记录，UE 没有可见房间 | 区分 Unity 源条目、实际切片、角色数据表和地图。先确认有没有完整的切片目录 |
| 出现错误的角色或服装名 | 逐一对照完整条目 ID、`female.root`、FM 标记和 `POSTURE_IDS`，不要从文件名数字猜编号 |
| 脚本返回 0，地图没有更新 | 查看本次 `ue_import_report.json` 的 `error`、`warnings` 和 `steps.level.map`，再看 `Saved/Logs/MishiUE.log` 以及实际连接的工程 |
| 角色偏移、动作不连续 | 分开检查房间包围盒、角色锚点、骨骼绑定和帧数据。动画缓存标记使用二进制文件时间与大小，单改元数据可能继续命中旧缓存 |
| 编辑器内地图正常，菜单缺按钮 | 检查 `kind`、同名地图和菜单 JSON，再确认 `Menu.umap` 已重新保存 |
| 菜单有按钮，打包版打不开 | 对照按钮的 `map`、本次显式地图清单、Cook 日志和当前启动的发布路径。检查是否发生回退到默认地图 |
| 游戏仍是旧内容 | 检查改动停在哪一层，尤其是嵌入的 `SliceJson`、`MenuJson`、`-SkipMenu`、`-NoCook` 和输出目录 |

工作区约定只提交代码和文档。`Import/`、`Content/`、`_work/`、`Saved/` 和 `out/` 都是本机产物。换机时应先确认两边工程版本、授权源文件、缓存和工具是否齐全，不能靠仓库里的脚本推断本地资产已经存在。
