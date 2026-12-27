"""Mishi UE5: the materials of the hits' weight (12-20, user "现在想要多一些拖尾的效果" -> "全做"), made in the open editor:

    python Tools/ue_remote.py Tools/mishi_hitfx.py

/Game/Mishi/Materials/Hit/M_Mishi_Ghost     her ghosts left behind in a fast move (AMishiCouple::LeaveGhost): unlit, additive,
                                            brightest at the body's rims (Fresnel), "Colour" x "Opacity" per ghost (it fades)
/Game/Mishi/Materials/Hit/M_Mishi_HitPulse  a hit's blow on the picture (AMishiCameraPawn::UpdatePulse): the picture smeared out
                                            from its middle, a pale flash at its edges, by "Strength" (0..1, dying away)
"""
import unreal

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
FOLDER = "/Game/Mishi/Materials/Hit"


def fresh(name):
    path = FOLDER + "/" + name
    if eal.does_asset_exist(path):
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    return m


def node(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def scalar(m, name, value, x, y):
    s = node(m, unreal.MaterialExpressionScalarParameter, x, y)
    s.set_editor_property("parameter_name", name)
    s.set_editor_property("default_value", value)
    return s


def custom(m, code, inputs, x, y, out=unreal.CustomMaterialOutputType.CMOT_FLOAT3, desc="custom"):
    c = node(m, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", code)
    c.set_editor_property("output_type", out)
    c.set_editor_property("description", desc)
    ins = []
    for n, _, _ in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    for n, src, pin in inputs:
        if not mel.connect_material_expressions(src, pin, c, n):
            unreal.log_warning("[MISHI] %s: %s did not connect" % (desc, n))
    return c


def ghost():
    m = fresh("M_Mishi_Ghost")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", False)
    m.set_editor_property("used_with_skeletal_mesh", True)
    colour = node(m, unreal.MaterialExpressionVectorParameter, -900, -100)
    colour.set_editor_property("parameter_name", "Colour")
    colour.set_editor_property("default_value", unreal.LinearColor(1.0, 0.8, 0.5, 1.0))
    opacity = scalar(m, "Opacity", 1.0, -900, 150)
    fres = node(m, unreal.MaterialExpressionFresnel, -900, 300)
    fres.set_editor_property("exponent", 2.5)
    fres.set_editor_property("base_reflect_fraction", 0.04)
    # (12-20: x3 with 0.10 inside read as a white body over hers - the ghosts overlap, adding up; now mostly the rims, in colour)
    c = custom(m, "return Colour.rgb * (0.03 + 1.1 * Rim) * Opacity * 1.4;",
               [("Colour", colour, ""), ("Opacity", opacity, ""), ("Rim", fres, "")], -450, 0, desc="ghost glow")
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


PULSE = """
// the picture smeared toward its middle: samples along the way to the view's centre, placed in the view (0..1) and turned into
// the input's own uv by the engine (12-20: my own view / buffer ratio read another part of the picture at the edges - a frame
// of floor round the sky)
float2 d = ViewUV - 0.5;
// (the pass runs every frame - AMishiCameraPawn keeps it in from the start, so that it is ready at the first blow: 12-20, a
// material first wanted at a hit stood in for by the engine's while it was made - a frame of stone round the picture);
// no blow: the picture as it is, one read
if (Strength < 0.001)
    return SceneTextureLookup(ViewportUVToSceneTextureUV(ViewUV, 14), 14, false).rgb + Dummy * 0.0;
float3 acc = 0;
for (int i = 0; i < 10; i++)
{
    float t = Strength * 0.06 * (i / 9.0);
    acc += SceneTextureLookup(ViewportUVToSceneTextureUV(0.5 + d * (1.0 - t), 14), 14, true).rgb;
}
acc /= 10.0;
// a pale flash out at the edges
float edge = saturate(length(d) * 2.2 - 0.6);
return acc + edge * edge * Strength * 0.3 + Dummy * 0.0;
"""


def pulse():
    m = fresh("M_Mishi_HitPulse")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    strength = scalar(m, "Strength", 0.0, -900, 0)
    screen = node(m, unreal.MaterialExpressionScreenPosition, -900, 150)
    # (a scene texture node of the input itself: without one the material does not bind the scene textures the lookups read)
    scene = node(m, unreal.MaterialExpressionSceneTexture, -900, 300)
    scene.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    c = custom(m, PULSE, [("Strength", strength, ""), ("ViewUV", screen, "ViewportUV"), ("Dummy", scene, "Color")], -450, 0, desc="hit pulse")
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


g, p = ghost(), pulse()
print("[MISHI] hit materials: %s, %s" % (g.get_path_name(), p.get_path_name()))
