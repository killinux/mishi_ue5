"""Mishi UE5: the hits' live sparks - /Game/Mishi/Fx/NS_MishiHitSparks, a one-shot Niagara burst (12-20, user "现在想要多一些
拖尾的效果" -> "全做"; first built 12-26).  AMishiCouple spawns it at a hit (the slice's "burst" cues: trail_fx.burst_cues) and
sets its user parameter "Tint" to the skill's colour.  Sparks fly up out of the hit in a cone, fall, bounce off the floor;
fast ones are drawn out along their way, slow ones are dots.

Built with the experimental ToolsetRegistry + NiagaraToolsets plugins of UE 5.8 (Niagara's stacks have no other Python way in).
Run inside the open editor (Remote Execution, game thread):
    python Tools/ue_remote.py Tools/mishi_niagara.py              stops if the asset exists
    python Tools/ue_remote.py Tools/mishi_niagara.py --overwrite  deletes the old asset first

MishiUE.uproject "Plugins" needs (editor-only, never cooked):
    {"Name": "ToolsetRegistry", "Enabled": true, "TargetAllowList": ["Editor"]},
    {"Name": "NiagaraToolsets", "Enabled": true, "TargetAllowList": ["Editor"]}

How the calls work (UToolsetRegistry::ExecuteTool -> UToolCallAsyncResultString):
  * synchronous tools are complete when execute_tool() returns: read .error / .value at once;
    .value is JSON {"returnValue": ...};
  * the async ones (GetSystemCompileState, GetStackIssues) finish at once too when no compile is
    in flight - otherwise they finish on a later editor tick (FTSTicker), never inside this script.
    So the script compiles with the blocking console command fx.PreventSystemRecompile first.
  * JSON keys are matched case-insensitively; refs are {"refPath": "/Pkg/Asset.Asset"} or the
    plain path string; instanced values are {"struct": "/Script/...", "value": {...}}.
Every module / input name is read from the topology at run time and printed.
"""
import json
import sys

import unreal

# ------------------------------------------------------------------------------------------ settings
ASSET_DIR = "/Game/Mishi/Fx"
ASSET_NAME = "NS_MishiHitSparks"
SYSTEM_PATH = "%s/%s.%s" % (ASSET_DIR, ASSET_NAME, ASSET_NAME)   # replaced by what CreateNiagaraSystem returns

# DirectionalBurst system template = cone burst + gravity + drag + speed-scaled sprites. Its emitters
# carry no parent emitter (no import of a template emitter), so the copy is self-contained. Its ribbon
# emitter and the location-event module feeding it are removed below. Lightweight templates are
# stateless emitters, which the toolset cannot edit.
TEMPLATE_SYSTEM = "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst"
COLLISION_MODULE = "/Niagara/Modules/Collision/Collision.Collision"
GRAVITY_MODULE = "/Niagara/Modules/Update/Forces/GravityForce.GravityForce"
RANDOM_RANGE_FLOAT = "/Niagara/DynamicInputs/UniformRange/V2/RandomRangeFloat.RandomRangeFloat"
# Additive, unlit, Particle Color -> Emissive, two-sided: an HDR tint blooms. Swap for a project material.
SPARK_MATERIAL = "/Niagara/DefaultAssets/DefaultSpriteMaterial.DefaultSpriteMaterial"

SPAWN_COUNT = 60
SPEED_RANGE = (200.0, 650.0)        # cm/s = 2..6.5 m/s
LIFETIME_RANGE = (0.4, 0.9)         # s
GRAVITY = (0.0, 0.0, -980.0)        # cm/s^2
CONE_AXIS = (0.0, 0.0, 1.0)         # local +Z; spawn the component with +Z along the hit normal
CONE_ANGLE = 90.0                   # degrees (the template's 48 sent them all nearly straight up); None = keep the template's
SPRITE_SIZE_MIN = (0.5, 3.5)        # cm, x = width, y = length along the velocity (12-26: 1..2 wide read as grains of rice)
SPRITE_SIZE_MAX = (1.1, 7.0)
# The template draws a particle out by its speed (ScaleSpriteSizeBySpeed: its length x 0.3 standing still .. x 3.3 at the
# threshold) - with its 15 m/s threshold our 2..6 m/s sparks were all short ovals, dots (12-26).  At 6 m/s: full length.
STRETCH_AT_SPEED = 600.0            # cm/s
UNIFORM_SIZE_RANGE = (1.5, 3.0)     # only if the module is in a uniform size mode
RESTITUTION = 0.35                  # bounce
FRICTION = 0.3
LOOP_DURATION = 1.0                 # s, system and emitter play once
TINT_NAME = "User.Tint"             # C++: Component->SetVariableLinearColor(TEXT("Tint"), Color)
TINT_DEFAULT = (6.0, 2.4, 0.6, 1.0)  # HDR warm orange
# The cues give the skill's colour 4 x as bright (trail_fx.burst_cues): every channel past white, the gold and the fire's
# orange came out cream (12-26).  The particles carry 0.4 of it - 1.6 x: a hot core, the skill's colour still in it.
TINT_SHARE = 0.4

OVERWRITE = "--overwrite" in sys.argv[1:]

# ------------------------------------------------------------------------------------------ names
TS_SYSTEM = "NiagaraToolsets.NiagaraToolset_System"   # "<module>.<UClass name without U>"
TS_INFO = "NiagaraToolsets.NiagaraToolset_Info"

FLOAT = "/Script/Niagara.NiagaraFloat"
INT = "/Script/Niagara.NiagaraInt32"
BOOL = "/Script/Niagara.NiagaraBool"                  # value is -1 (true) or 0 (false)
POSITION = "/Script/Niagara.NiagaraPosition"
VEC2 = "/Script/CoreUObject.Vector2f"
VEC3 = "/Script/CoreUObject.Vector3f"
VEC4 = "/Script/CoreUObject.Vector4f"
COLOR = "/Script/CoreUObject.LinearColor"
LINKED = "/Script/NiagaraEditor.NiagaraExt_StackInputData_Linked"
ENUM_VALUE = "/Script/NiagaraEditor.NiagaraExt_StackInputData_Enum"
DYNAMIC = "/Script/NiagaraEditor.NiagaraExt_StackInputData_DynamicInput"

STACKS = ("emitterSpawnScript", "emitterUpdateScript", "particleSpawnScript", "particleUpdateScript")

WARNINGS = []


def log(msg):
    print("[MISHI] " + msg)


def warn(msg):
    WARNINGS.append(msg)
    print("[MISHI] WARNING: " + msg)


class ToolError(RuntimeError):
    pass


def tool(name, args, toolset=TS_SYSTEM, allow_pending=False):
    """Run one tool; return its parsed returnValue (or the pending result object if allowed)."""
    res = unreal.ToolsetRegistry.execute_tool(toolset, name, json.dumps(args))
    if res is None:
        raise ToolError("%s: execute_tool returned nothing" % name)
    if not res.is_complete:
        if allow_pending:
            return res
        raise ToolError("%s: still pending (an async tool waiting for a compile)" % name)
    if res.error:
        raise ToolError("%s: %s" % (name, res.error))
    return json.loads(res.value).get("returnValue") if res.value else None


def g(obj, key, default=None):
    """Case-insensitive dict lookup (exported keys are lowerCamel, e.g. moduleName, bIsEditable)."""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        low = key.lower()
        for k, v in obj.items():
            if k.lower() == low:
                return v
    return default


def path_of(ref):
    return g(ref, "refPath", "") if isinstance(ref, dict) else (ref or "")


def unwrap(v):
    """Instanced value {"struct": ..., "value": {...}} -> the inner value."""
    return g(v, "value", v) if isinstance(v, dict) and g(v, "struct") is not None else v


def short(v, n=150):
    s = json.dumps(unwrap(v), separators=(",", ":"), ensure_ascii=False)
    return s if len(s) <= n else s[:n - 3] + "..."


def ref(emitter=None, script=None, module=None, inputs=None, renderer=None):
    """FNiagaraExt_StackItemReference. emitter None = system scripts; script = ENiagaraScriptUsage name."""
    r = {"system": {"refPath": SYSTEM_PATH}}
    if emitter:
        r["emitterName"] = emitter
    if script:
        r["scriptName"] = script
    if module:
        r["moduleName"] = module
    if inputs:
        r["inputNameStack"] = list(inputs)
    if renderer is not None:
        r["rendererIndex"] = renderer
    return r


def literal(type_path, v):
    """FNiagaraExt_StackInputValue holding a local value of the input's own type."""
    if type_path == FLOAT:
        body = {"value": float(v)}
    elif type_path == INT:
        body = {"value": int(v)}
    elif type_path == BOOL:
        body = {"value": -1 if v else 0}
    elif type_path in (VEC3, POSITION):
        body = dict(zip("xyz", map(float, v)))
    elif type_path == VEC2:
        body = dict(zip("xy", map(float, v)))
    elif type_path == VEC4:
        body = dict(zip("xyzw", map(float, v)))
    elif type_path == COLOR:
        body = dict(zip("rgba", map(float, v)))
    else:
        raise ToolError("no literal for input type %s" % type_path)
    return {"struct": type_path, "value": body}


def type_of(inp):
    return path_of(g(g(inp, "type"), "classStructOrEnum"))


class Module:
    """One module instance: emitter (None = system), stack usage name, module (function) name."""

    def __init__(self, emitter, script, name):
        self.emitter, self.script, self.name = emitter, script, name

    def inputs(self):
        topo = tool("GetModuleTopology", {"moduleRef": ref(self.emitter, self.script, self.name)})
        return {g(i, "name"): i for i in (g(topo, "inputs") or [])}

    def input_ref(self, *names):
        return ref(self.emitter, self.script, self.name, names)

    def get(self, *names):
        return tool("GetStackInputData", {"stackInputRef": self.input_ref(*names)})

    def put(self, names, value):
        return tool("SetStackInputData", {"stackInputRef": self.input_ref(*names), "inputData": value})


def editable(inputs, name):
    return name in inputs and g(inputs[name], "bIsEditable", True) and g(inputs[name], "bIsVisible", True)


def safe(fn):
    """Run one optional step; a failed step is a warning, the build goes on."""
    def wrapper(*a, **k):
        try:
            return fn(*a, **k)
        except ToolError as e:
            warn(str(e))
            return None
    return wrapper


@safe
def set_value(mod, name, value):
    ins = mod.inputs()
    if not editable(ins, name):
        warn("%s.%s missing or not editable - skipped (inputs: %s)" % (mod.name, name, ", ".join(sorted(map(str, ins)))))
        return False
    stored = mod.put([name], literal(type_of(ins[name]), value))
    log("  %s.%s = %s" % (mod.name, name, short(stored)))
    return True


def enum_entries(enum_path):
    text = tool("UEnum_Info", {"enum": {"refPath": enum_path}}, toolset=TS_INFO)
    entries = g(json.loads(text), "Values", []) if text else []
    return [e for e in entries if not str(g(e, "Name", "")).endswith("_MAX")]


@safe
def set_enum(mod, name, display):
    """Pick an enum input's value by its display name ("Once", "Random", "Ray Traced" ...)."""
    ins = mod.inputs()
    if not editable(ins, name):
        warn("%s.%s missing or not editable - skipped" % (mod.name, name))
        return False
    enum_path = type_of(ins[name])
    entries = enum_entries(enum_path)
    want = display.lower()
    hit = [e for e in entries if str(g(e, "DisplayName", "")).lower() == want] or \
          [e for e in entries if want in str(g(e, "DisplayName", "")).lower()]
    if not hit:
        warn("%s.%s: no '%s' in %s %s" % (mod.name, name, display, enum_path,
                                          [g(e, "DisplayName") for e in entries]))
        return False
    value = {"struct": ENUM_VALUE, "value": {"enum": {"refPath": enum_path}, "enumName": g(hit[0], "Name")}}
    stored = mod.put([name], value)
    log("  %s.%s = %s" % (mod.name, name, short(stored)))
    return True


def ensure_mode(mod, names, mode_input, mode_display):
    """Make the inputs in names editable, flipping the module's mode switch if needed."""
    ins = mod.inputs()
    if all(editable(ins, n) for n in names):
        return True
    if mode_input in ins and set_enum(mod, mode_input, mode_display):
        ins = mod.inputs()                      # a static switch reshapes the visible inputs
        return all(editable(ins, n) for n in names)
    return False


@safe
def set_random_range(mod, name, lo, hi):
    """Make a float input a RandomRangeFloat dynamic input (reusing one already there) and set its range."""
    ins = mod.inputs()
    if not editable(ins, name):
        warn("%s.%s missing or not editable - skipped" % (mod.name, name))
        return
    children = []
    if g(ins[name], "bIsDynamic"):
        root = unwrap(tool("GetDynamicInputChain", {"stackInputRef": mod.input_ref(name)}))
        asset = path_of(g(unwrap(g(root, "value")), "dynamicInputAsset"))
        children = [g(unwrap(c), "name") for c in (g(root, "inputs") or [])]
        log("  %s.%s is the dynamic input %s, inputs %s" % (mod.name, name, asset, children))
    if "Minimum" not in children or "Maximum" not in children:
        mod.put([name], {"struct": DYNAMIC, "value": {"dynamicInputAsset": RANDOM_RANGE_FLOAT}})
        log("  %s.%s -> %s" % (mod.name, name, RANDOM_RANGE_FLOAT))
    mod.put([name, "Minimum"], literal(FLOAT, lo))
    mod.put([name, "Maximum"], literal(FLOAT, hi))
    log("  %s.%s = random %s..%s" % (mod.name, name, lo, hi))


@safe
def link(mod, name, var_name, type_path):
    value = {"struct": LINKED, "value": {"linkedVariable": {"name": var_name,
                                                           "type": {"classStructOrEnum": type_path}}}}
    stored = mod.put([name], value)
    log("  %s.%s -> linked to %s (%s)" % (mod.name, name, var_name, short(stored)))


# ------------------------------------------------------------------------------------------ steps
def stack_modules(emitter, script):
    topo = tool("GetScriptStackTopology", {"scriptRef": ref(emitter, script)})
    return g(topo, "modules") or []


@safe
def find_module(emitter, script, script_part):
    """First module in a stack whose module script path contains script_part."""
    for m in stack_modules(emitter, script):
        if script_part.lower() in path_of(g(m, "moduleScript")).lower():
            return Module(emitter, script, g(m, "moduleName"))
    return None


def check_tools():
    try:
        schemas = json.loads(unreal.ToolsetRegistry.get_all_toolset_json_schemas() or "[]")
    except ValueError:
        return
    for ts in schemas:
        name = str(g(ts, "name", ""))
        if name.startswith("NiagaraToolsets."):
            tools = {str(g(t, "name", "")).split(".")[-1] for t in (g(ts, "tools") or [])}
            log("toolset %s: %d tools" % (name, len(tools)))
            if name == TS_SYSTEM:
                need = {"CreateNiagaraSystem", "GetSystemSummary", "GetEmitterTopology", "GetModuleTopology",
                        "SetStackInputData", "AddModule", "RemoveModule", "RemoveEmitter", "AddUserVariables",
                        "SetRendererData", "GetSystemCompileState", "GetStackIssues"}
                if need - tools:
                    warn("tools missing from %s: %s" % (TS_SYSTEM, sorted(need - tools)))


def compile_now(label):
    """Blocking compile: fx.PreventSystemRecompile = RequestCompile + WaitForCompilationComplete."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    cmd = "fx.PreventSystemRecompile " + SYSTEM_PATH
    unreal.SystemLibrary.execute_console_command(world, cmd)
    log("compiled (%s): %s" % (label, cmd))


def keep_sprite_emitter():
    summary = tool("GetSystemSummary", {"system": {"refPath": SYSTEM_PATH}})
    emitters = g(summary, "emitters") or []
    for e in emitters:
        classes = [path_of(c).split(".")[-1] for c in (g(e, "rendererClasses") or [])]
        log("  emitter %s: %s enabled=%s renderers=%s" % (g(e, "emitterName"), g(e, "simTarget"),
                                                          g(e, "bEnabled"), classes))
    sprite = [e for e in emitters
              if any("SpriteRenderer" in path_of(c) for c in (g(e, "rendererClasses") or []))]
    if not sprite:
        raise ToolError("the template has no sprite emitter")
    keep = g(sprite[0], "emitterName")
    for e in emitters:
        if g(e, "emitterName") != keep:
            tool("RemoveEmitter", {"emitterToRemove": ref(g(e, "emitterName"))})
            log("  removed emitter %s" % g(e, "emitterName"))
    return keep, g(sprite[0], "simTarget")


@safe
def dump_emitter(emitter):
    topo = tool("GetEmitterTopology", {"emitterRef": ref(emitter)})
    for key in STACKS:
        stack = g(topo, key) or {}
        mods = ["%s%s" % (g(m, "moduleName"), "" if g(m, "enabled", True) else "(off)")
                for m in (g(stack, "modules") or [])]
        log("  %s: %s" % (g(stack, "scriptName", key), ", ".join(mods)))
    for r in g(topo, "renderers") or []:
        log("  renderer #%s %s" % (g(r, "rendererIndex"), path_of(g(r, "rendererClass")).split(".")[-1]))
    return topo


@safe
def remove_event_modules(emitter, topo):
    for key in STACKS:
        stack = g(topo, key) or {}
        for m in g(stack, "modules") or []:
            if "/modules/events/generate" in path_of(g(m, "moduleScript")).lower():
                tool("RemoveModule", {"moduleToRemove": ref(emitter, g(stack, "scriptName"), g(m, "moduleName"))})
                log("  removed %s (it fed the removed ribbon emitter)" % g(m, "moduleName"))


@safe
def emitter_props(emitter):
    blob = json.loads(g(tool("GetEmitterData", {"emitterRef": ref(emitter)}), "propertyValues") or "{}")
    log("  emitter data: %s" % {k: g(blob, k) for k in ("SimTarget", "bLocalSpace", "CalculateBoundsMode")})


@safe
def play_once(mod, label):
    if mod is None:
        log("  %s: no state module" % label)
        return
    ins = mod.inputs()
    if not editable(ins, "Loop Behavior"):
        log("  %s.%s: Loop Behavior not editable here (life cycle driven by the system?)" % (label, mod.name))
        return
    set_enum(mod, "Loop Behavior", "Once")
    if editable(mod.inputs(), "Loop Duration"):
        set_value(mod, "Loop Duration", LOOP_DURATION)


@safe
def add_module_before_solver(emitter, module_asset):
    """AddModule inserts after ModuleName (or at the end): name the module just before the solver."""
    mods = stack_modules(emitter, "ParticleUpdateScript")
    solver = [i for i, m in enumerate(mods) if "solveforcesandvelocity" in path_of(g(m, "moduleScript")).lower()]
    after = None
    if solver and solver[0] > 0:
        after = g(mods[solver[0] - 1], "moduleName")
    elif solver:
        warn("the solver is the first Particle Update module - %s goes to the end" % module_asset)
    else:
        warn("no SolveForcesAndVelocity in Particle Update - %s goes to the end" % module_asset)
    added = tool("AddModule", {"moduleLocationRef": ref(emitter, "ParticleUpdateScript", after),
                               "moduleAsset": {"refPath": module_asset}})
    name = g(added, "moduleName")
    log("  added %s as '%s' after '%s'" % (module_asset, name, after))
    return Module(emitter, "ParticleUpdateScript", name)


@safe
def print_tooltip(mod, name):
    ins = mod.inputs()
    if name not in ins:
        return
    schema = tool("GetStackInputSchema", {"inputReference": mod.input_ref(name)})
    log("  %s.%s = %s | %s" % (mod.name, name, short(mod.get(name)), g(g(schema, "metaData"), "description", "")))


def report():
    try:
        state = tool("GetSystemCompileState", {"system": {"refPath": SYSTEM_PATH}}, allow_pending=True)
    except ToolError as e:
        warn(str(e))
        return None
    if not isinstance(state, dict) and state is not None:
        return state                                    # still compiling: caller finishes on a tick
    log("compile: %s compiling=%s errors=%s warnings=%s" % (
        g(state, "aggregateStatus"), g(state, "bIsCompiling"), g(state, "bHasErrors"), g(state, "bHasWarnings")))
    for s in g(state, "scripts") or []:
        events = [e for e in (g(s, "compileEvents") or []) if g(e, "severity") in ("Warning", "Error")]
        if g(s, "lastCompileStatus") != "UpToDate" or events:
            log("  %s/%s: %s %s" % (g(s, "emitterName"), g(s, "scriptName"), g(s, "lastCompileStatus"),
                                    g(s, "errorSummary", "")))
            for e in events[:6]:
                log("    %s: %s" % (g(e, "severity"), g(e, "message")))
    try:
        issues = tool("GetStackIssues", {"system": {"refPath": SYSTEM_PATH}})
    except ToolError as e:
        warn(str(e))
        return None
    log("stack issues: %s errors, %s warnings, %s infos" % (
        g(issues, "numErrors"), g(issues, "numWarnings"), g(issues, "numInfos")))
    for i in g(issues, "issues") or []:
        if g(i, "severity") in ("Error", "Warning") and not g(i, "bIsDismissed"):
            fixes = ["%s:%s (%s)" % (g(f, "style"), g(f, "description"), g(f, "fixId")) for f in (g(i, "fixes") or [])]
            log("  %s %s: %s %s" % (g(i, "severity"), g(i, "stackDisplayPath"), g(i, "shortDescription"), fixes))
    return None


def save():
    asset = unreal.load_asset(SYSTEM_PATH)
    ok = unreal.EditorAssetLibrary.save_loaded_asset(asset, False)
    log(("saved " if ok else "SAVE FAILED: ") + SYSTEM_PATH)
    dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    foreign = [n for n in dirty if not n.startswith("/Game/")]
    if foreign:
        warn("engine/plugin packages are now dirty - do NOT save them: %s" % foreign)


def finish_on_tick(pending):
    """Fallback when the compile is still running: open the asset editor (its view model compiles)
    and finish from a Slate tick. These lines then go to the Output Log only, not to ue_remote.py."""
    asset = unreal.load_asset(SYSTEM_PATH)
    unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).open_editor_for_assets([asset])
    box = {"t": 0.0, "h": None}

    def tick(dt):
        box["t"] += dt
        if not pending.is_complete and box["t"] < 180.0:
            return
        unreal.unregister_slate_post_tick_callback(box["h"])
        if pending.is_complete:
            report()
            save()
        else:
            warn("compile did not finish within 180 s - asset left unsaved")
        log("done (tick), %d warning(s)" % len(WARNINGS))

    box["h"] = unreal.register_slate_post_tick_callback(tick)
    log("compile still running - finishing from a tick callback; watch the Output Log")


# ------------------------------------------------------------------------------------------ main
def main():
    global SYSTEM_PATH
    log("NS_MishiHitSparks (UE %s)" % unreal.SystemLibrary.get_engine_version())
    if not unreal.ToolsetRegistry.is_available() or not unreal.ToolsetRegistry.is_toolset_registered(TS_SYSTEM):
        log("NiagaraToolsets not registered: enable ToolsetRegistry + NiagaraToolsets in MishiUE.uproject, restart")
        return
    check_tools()

    eal = unreal.EditorAssetLibrary
    package = "%s/%s" % (ASSET_DIR, ASSET_NAME)
    if eal.does_asset_exist(package):
        if not OVERWRITE:
            log("%s already exists - nothing changed (re-run with --overwrite to delete and rebuild it)" % package)
            return
        old = eal.load_asset(package)
        unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_editors_for_asset(old)
        del old
        log("--overwrite: deleted %s = %s" % (package, eal.delete_asset(package)))
        unreal.SystemLibrary.collect_garbage()
    eal.make_directory(ASSET_DIR)

    # 1. the system, copied from the template
    created = tool("CreateNiagaraSystem", {"assetName": ASSET_NAME, "assetPath": ASSET_DIR,
                                           "templateSystem": {"refPath": TEMPLATE_SYSTEM}})
    SYSTEM_PATH = path_of(created) or SYSTEM_PATH
    log("created %s from %s" % (SYSTEM_PATH, TEMPLATE_SYSTEM))
    compile_now("template copy")          # CreateNiagaraSystem started a compile; let it finish first

    # 2. keep only the sprite emitter
    emitter, sim = keep_sprite_emitter()
    log("sprite emitter: %s (%s)" % (emitter, sim))
    if sim != "CPUSim":
        warn("emitter is %s: CPU 'Ray Traced' collision does not apply, GPU depth collision will" % sim)
    emitter_props(emitter)
    topo = dump_emitter(emitter)
    remove_event_modules(emitter, topo)

    # 3. play once (system state, then emitter state if it runs its own life cycle)
    log("loop behaviour:")
    play_once(find_module(None, "SystemUpdateScript", "SystemState"), "system")
    play_once(find_module(emitter, "EmitterUpdateScript", "EmitterState")
              or find_module(emitter, "EmitterSpawnScript", "EmitterState"), "emitter")

    # 4. one burst of SPAWN_COUNT
    log("burst:")
    burst = find_module(emitter, "EmitterUpdateScript", "SpawnBurst_Instantaneous")
    if burst:
        set_value(burst, "Spawn Count", SPAWN_COUNT)
    else:
        warn("no SpawnBurst_Instantaneous in Emitter Update")

    # 5. User.Tint (LinearColor, HDR default)
    log("user parameter:")
    try:
        tool("AddUserVariables", {"system": {"refPath": SYSTEM_PATH}, "variablesToAdd": [{
            "name": TINT_NAME, "type": {"classStructOrEnum": COLOR},
            "defaultValue": {"struct": COLOR, "value": dict(zip("rgba", TINT_DEFAULT))},
            "description": "Spark colour (HDR). Set per spawn: SetVariableLinearColor(\"Tint\", ...)"}]})
        users = tool("GetUserVariables", {"system": {"refPath": SYSTEM_PATH}})
        log("  user variables: %s" % [(g(u, "name"), short(g(u, "defaultValue"))) for u in (g(users, "userVariables") or [])])
    except ToolError as e:
        warn(str(e))

    # 6. Initialize Particle: lifetime, size, colour from User.Tint
    log("initialize particle:")
    init = find_module(emitter, "ParticleSpawnScript", "InitializeParticle")
    if init:
        if ensure_mode(init, ["Lifetime Min", "Lifetime Max"], "Lifetime Mode", "Random"):
            set_value(init, "Lifetime Min", LIFETIME_RANGE[0])
            set_value(init, "Lifetime Max", LIFETIME_RANGE[1])
        else:
            warn("could not reach Lifetime Min/Max")
        if ensure_mode(init, ["Sprite Size Min", "Sprite Size Max"], "Sprite Size Mode", "Random Non-Uniform"):
            set_value(init, "Sprite Size Min", SPRITE_SIZE_MIN)
            set_value(init, "Sprite Size Max", SPRITE_SIZE_MAX)
        elif ensure_mode(init, ["Uniform Sprite Size Min", "Uniform Sprite Size Max"], "Sprite Size Mode", "Random Uniform"):
            set_value(init, "Uniform Sprite Size Min", UNIFORM_SIZE_RANGE[0])
            set_value(init, "Uniform Sprite Size Max", UNIFORM_SIZE_RANGE[1])
        else:
            warn("could not reach the sprite size inputs")
        if ensure_mode(init, ["Color"], "Color Mode", "Direct Set"):
            link(init, "Color", TINT_NAME, COLOR)   # Scale Color later multiplies its fade into this
        else:
            warn("could not reach Initialize Particle.Color")
    else:
        warn("no InitializeParticle in Particle Spawn")

    # 7. velocity: up the cone, 2..6 m/s
    log("velocity:")
    vel = find_module(emitter, "ParticleSpawnScript", "/Velocity/")
    if vel:
        log("  module %s" % vel.name)
        ins = vel.inputs()
        if "Cone Axis" in ins:
            set_value(vel, "Cone Axis", CONE_AXIS)
        print_tooltip(vel, "Cone Axis Coordinate Space")
        print_tooltip(vel, "Cone Angle")
        if CONE_ANGLE is not None:
            set_value(vel, "Cone Angle", CONE_ANGLE)
        speed = next((n for n in ("Velocity Strength", "Velocity Speed", "Speed") if n in ins), None)
        if speed:
            set_random_range(vel, speed, *SPEED_RANGE)
        else:
            warn("no speed input on %s: %s" % (vel.name, sorted(map(str, ins))))
    else:
        warn("no velocity module in Particle Spawn")

    # 8. gravity, then collision before the solver (forces -> collision -> solve)
    log("forces + collision:")
    grav = find_module(emitter, "ParticleUpdateScript", "GravityForce") or add_module_before_solver(emitter, GRAVITY_MODULE)
    if grav:
        set_value(grav, "Gravity", GRAVITY)
    col = add_module_before_solver(emitter, COLLISION_MODULE)
    if col:
        set_value(col, "Restitution", RESTITUTION)
        set_value(col, "Friction", FRICTION)
        if sim == "CPUSim":
            set_enum(col, "CPU Collision Type", "Ray Traced")
        print_tooltip(col, "Collision Enabled")
    fade = find_module(emitter, "ParticleUpdateScript", "ScaleColor")
    if fade:
        set_value(fade, "Scale RGB", (TINT_SHARE, TINT_SHARE, TINT_SHARE))
    else:
        warn("no ScaleColor in Particle Update - the sparks keep the cue's full brightness")
    stretch = find_module(emitter, "ParticleUpdateScript", "ScaleSpriteSizeBySpeed")
    if stretch:
        set_value(stretch, "Velocity Threshold", STRETCH_AT_SPEED)
    else:
        warn("no ScaleSpriteSizeBySpeed in Particle Update - the sparks stay as short as they are made")
    dump_emitter(emitter)

    # 9. sprite renderer: material, velocity-aligned, facing the camera
    log("renderer:")
    renderers = g(tool("GetEmitterTopology", {"emitterRef": ref(emitter)}), "renderers") or []
    sprite = [r for r in renderers if "SpriteRenderer" in path_of(g(r, "rendererClass"))]
    if sprite:
        index = g(sprite[0], "rendererIndex")
        props = {"Material": SPARK_MATERIAL, "Alignment": "VelocityAligned", "FacingMode": "FaceCamera"}
        try:
            tool("SetRendererData", {"renderer": ref(emitter, renderer=index),
                                     "rendererData": {"propertyValues": json.dumps(props)}})
            back = json.loads(g(tool("GetRendererData", {"rendererRef": ref(emitter, renderer=index)}),
                                "propertyValues") or "{}")
            log("  renderer #%s: %s" % (index, {k: g(back, k) for k in props}))
        except ToolError as e:
            warn(str(e))
    else:
        warn("no sprite renderer left")

    # 10. compile, report, save
    compile_now("final")
    pending = report()
    if pending is not None:
        finish_on_tick(pending)
        return
    save()
    log("done, %d warning(s)%s" % (len(WARNINGS), "" if not WARNINGS else ": " + " | ".join(WARNINGS)))


try:
    main()
except ToolError as error:
    log("STOPPED: %s" % error)
    raise
