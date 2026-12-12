// Her materials from the game's own maps (ripper_tpose's cache): skin (albedo, normal, MGAC: G gloss, B occlusion), hair,
// eyes (the game's eye is composed in the eyeball's UV square: iris, sclera, mask), brows, teeth.
import MetalKit
import SceneKit
import UIKit

enum Materials {
    /// The skin's gloss on the map's own: dry, and with a film of sweat.
    static let dryGloss: Float = 0.64, wetGloss: Float = 1.12

    static func all(_ model: Model) -> [String: SCNMaterial] {
        ["pc_a01_nk_body": skin(model, "pc_a01_nk_body", detail: 0.5),
         "pc_a_nk_face": skin(model, "pc_a_nk_face", detail: 0.4),
         "pc_common_tooth": teeth(model),
         "pc_a_nk_eyes": eyes(model),
         "pc_a_nk_eyebrow": brows(model),
         "pc_a_nk_tears": hidden(),
         "pc_a_nk_hair": hair(model, soft: false),
         "pc_a_nk_hair#soft": hair(model, soft: true)]
    }

    /// A map of numbers, not colours (a normal, a mask), for a shader modifier's own sampler: as a Metal texture, linear.
    /// (As an image SceneKit takes it for sRGB colour: a flat normal's 0.5 came out as 0.21, a tilt along the tangent - and where
    /// two UV islands lie turned against each other, a line of light across her thighs.)
    private static let loader = MTLCreateSystemDefaultDevice().map { MTKTextureLoader(device: $0) }

    static func numbers(_ url: URL?) -> SCNMaterialProperty? {
        guard let url, let loader, let tex = try? loader.newTexture(URL: url, options: [.SRGB: false, .generateMipmaps: true]) else { return nil }
        let p = SCNMaterialProperty(contents: tex)
        p.wrapS = .repeat; p.wrapT = .repeat; p.mipFilter = .linear
        return p
    }

    private static func set(_ p: SCNMaterialProperty, _ url: URL?, components: SCNColorMask? = nil) {
        guard let url else { return }
        p.contents = url
        p.wrapS = .repeat
        p.wrapT = .repeat
        p.mipFilter = .linear
        p.maxAnisotropy = 8
        if let components { p.textureComponents = components }
    }

    /// `maps`: whose pictures, when not the material's own (an outfit's bare skin is painted in its first cloth's maps).
    static func skin(_ model: Model, _ name: String, detail: Float, maps: String? = nil) -> SCNMaterial {
        let m = SCNMaterial()
        m.name = name
        m.lightingModel = .physicallyBased
        let maps = maps ?? name
        set(m.diffuse, model.texture(maps + "_rgbx_Albedo"))
        set(m.normal, model.texture(maps + "_rgbx_Normal__nrm"))
        // MGAC: the gloss in green (turned into roughness below), the occlusion in blue
        set(m.roughness, model.texture(maps + "_rgbx_MGAC"), components: .green)
        set(m.ambientOcclusion, model.texture(maps + "_rgbx_MGAC"), components: .blue)
        m.ambientOcclusion.intensity = 0.7
        m.metalness.contents = 0.0
        m.blendMode = .replace          // (the albedo's alpha is no opacity: she is solid)
        if let p = numbers(model.texture("pc_common_detailskin_rgbx_Normal__nrm")) {
            m.setValue(p, forKey: "detailTex")
        }
        m.setValue(NSNumber(value: detail), forKey: "detailAmount")
        m.setValue(NSNumber(value: name.contains("face") ? 22.0 : 60.0), forKey: "detailTiling")
        m.setValue(NSValue(scnVector3: Stage.keyDirection), forKey: "keyDir")
        m.setValue(NSNumber(value: 0.055), forKey: "scatter")
        m.setValue(NSNumber(value: Materials.dryGloss), forKey: "glossScale")
        m.shaderModifiers = [.surface: """
        #pragma arguments
        texture2d<float> detailTex;
        float detailAmount;
        float detailTiling;
        float3 keyDir;
        float scatter;
        float glossScale;
        #pragma body
        constexpr sampler detailSampler(filter::linear, mip_filter::linear, address::repeat);
        // (the albedo's alpha is another mask, and the image comes premultiplied by it: undone)
        _surface.diffuse.rgb = _surface.diffuse.rgb / max(_surface.diffuse.a, 0.02);
        _surface.diffuse.a = 1.0;
        // gloss -> roughness (the game's smoothness 0.85 on the map)
        float gloss = clamp(_surface.roughness * glossScale, 0.0, 1.0);
        _surface.roughness = 1.0 - gloss;
        // the tiled pores: a second normal over the first, in the surface's own frame
        float3 dn = detailTex.sample(detailSampler, _surface.diffuseTexcoord * detailTiling).xyz * 2.0 - 1.0;
        float3 n = normalize(_surface.normal + (_surface.tangent * dn.x + _surface.bitangent * dn.y) * detailAmount * 0.28);
        _surface.normal = n;
        // light let through the skin: a warm rise where the surface turns away (the game's translucent colour)
        float rim = pow(1.0 - clamp(dot(n, _surface.view), 0.0, 1.0), 3.0);
        _surface.emission.rgb += _surface.diffuse.rgb * float3(0.66, 0.10, 0.06) * rim * 0.08;
        // ... and where the key light leaves it: red carried round the terminator into the shade (a pre-integrated skin's
        // band, done by hand: the lamps do not move)
        float3 l = normalize((scn_frame.viewTransform * float4(keyDir, 0.0)).xyz);
        float nl = dot(n, l);
        float band = smoothstep(-0.35, 0.0, nl) * (1.0 - smoothstep(0.0, 0.4, nl));
        _surface.emission.rgb += _surface.diffuse.rgb * float3(0.85, 0.20, 0.12) * band * scatter;
        """]
        // (for the checks: MISHI_SKIN = flat | nonormal | noao | nomod)
        switch ProcessInfo.processInfo.environment["MISHI_SKIN"] ?? "" {
        case "flat": m.lightingModel = .constant; m.shaderModifiers = nil
        case "nonormal": m.normal.contents = nil
        case "noao": m.ambientOcclusion.contents = nil
        case "nomod": m.shaderModifiers = nil
        case "norough": m.roughness.contents = 0.6; m.shaderModifiers = nil
        default: break
        }
        return m
    }

    static func teeth(_ model: Model) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        set(m.diffuse, model.texture("pc_common_tooth_rgbx_Albedo"))
        set(m.normal, model.texture("pc_common_tooth_rgbx_Normal__nrm"))
        m.roughness.contents = 0.25
        m.metalness.contents = 0.0
        m.blendMode = .replace
        return m
    }

    /// The hair in two layers: the strands' solid middles cut hard (they write depth, they cast the shadow), and over them the
    /// fine ends the cut throws away, blended.
    static func hair(_ model: Model, soft: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.name = soft ? "hair soft" : "hair"
        m.lightingModel = .physicallyBased
        set(m.diffuse, model.texture("pc_a_nk_hair_rgbx_Albedo"))
        set(m.normal, model.texture("pc_common_hair_rgbx_Normal__nrm"))
        m.normal.intensity = 0.6
        m.roughness.contents = 0.40
        m.metalness.contents = 0.0
        m.isDoubleSided = true
        if soft {
            m.blendMode = .alpha
            m.writesToDepthBuffer = false
            m.shaderModifiers = [.surface: """
            #pragma body
            float a = _surface.diffuse.a;
            if (a >= 0.6 || a < 0.03) { discard_fragment(); }
            _surface.diffuse.rgb *= float3(0.981, 0.93, 0.93);
            _surface.diffuse.a = a / 0.6;
            _surface.diffuse.rgb *= _surface.diffuse.a;
            """]
        } else {
            m.blendMode = .replace
            m.shaderModifiers = [.surface: """
            #pragma body
            if (_surface.diffuse.a < 0.6) { discard_fragment(); }
            _surface.diffuse.rgb *= float3(0.981, 0.93, 0.93);
            """]
        }
        return m
    }

    static func brows(_ model: Model) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        set(m.diffuse, model.texture("pc_a_nk_eyebrow_rgbx_Albedo"))
        m.roughness.contents = 0.7
        m.metalness.contents = 0.0
        m.blendMode = .alpha
        m.transparencyMode = .aOne
        m.writesToDepthBuffer = false
        m.isDoubleSided = true
        return m
    }

    /// An outfit's cloth, leather and metal (the game's ROE/Character): albedo with an alpha cut-out at 0.5 (lace, straps' holes),
    /// MGA(C): metal in red, gloss in green, occlusion in blue.
    /// `maps`: whose pictures, when not named as the material (the weapon: material wp_a_08_hd, maps wp_a08).
    static func cloth(_ model: Model, _ name: String, maps: String? = nil) -> SCNMaterial {
        let m = SCNMaterial()
        m.name = name
        m.lightingModel = .physicallyBased
        let maps = maps ?? name
        set(m.diffuse, model.texture(maps + "_rgbx_Albedo"))
        // (the game cache's normal maps come as __nrm, plain RGB; the slice's own Unity export's are plain RGB already)
        set(m.normal, model.texture(maps + "_rgbx_Normal__nrm") ?? model.texture(maps + "_rgbx_Normal"))
        let mga = model.texture(maps + "_rgbx_MGAC") ?? model.texture(maps + "_rgbx_MGA")
        set(m.metalness, mga, components: .red)
        set(m.roughness, mga, components: .green)
        set(m.ambientOcclusion, mga, components: .blue)
        m.ambientOcclusion.intensity = 0.8
        m.isDoubleSided = true          // (a skirt's inside, a strap seen from behind)
        m.blendMode = .replace
        m.setValue(NSNumber(value: 1.0), forKey: "glossScale")
        m.shaderModifiers = [.surface: """
        #pragma arguments
        float glossScale;
        #pragma body
        if (_surface.diffuse.a < 0.5) { discard_fragment(); }
        _surface.diffuse.rgb = _surface.diffuse.rgb / max(_surface.diffuse.a, 0.02);
        _surface.diffuse.a = 1.0;
        _surface.roughness = 1.0 - clamp(_surface.roughness * glossScale, 0.0, 1.0);
        """]
        return m
    }

    static func hidden() -> SCNMaterial {
        let m = SCNMaterial()
        m.transparency = 0
        m.writesToDepthBuffer = false
        m.colorBufferWriteMask = []
        return m
    }

    static func eyes(_ model: Model) -> SCNMaterial {
        let m = SCNMaterial()
        m.name = "eyes"
        m.lightingModel = .physicallyBased
        m.diffuse.contents = UIColor.white
        m.roughness.contents = 0.18
        m.metalness.contents = 0.0
        m.clearCoat.contents = 1.0
        m.clearCoatRoughness.contents = 0.04
        m.blendMode = .replace
        for (key, tex) in [("irisTex", "pc_a_nk_eye_iris_rgbx_Albedo"), ("scleraTex", "pc_common_eye_sclera_rgbx_Albedo"),
                           ("maskTex", "pc_common_eye_iris_rgbx_Mask"), ("occTex", "pc_common_eye_rgbx_Occlusion")] {
            // (the iris and the sclera are colours; the mask and the occlusion are numbers)
            if key == "maskTex" || key == "occTex" {
                if let p = numbers(model.texture(tex)) { m.setValue(p, forKey: key) }
            } else if let url = model.texture(tex) {
                let p = SCNMaterialProperty(contents: url)
                p.mipFilter = .linear
                m.setValue(p, forKey: key)
            }
        }
        // Pinkcore/Heros/Eye with the game's numbers (see Tools/mishi_materials.py EYE_CODE), without the parallax
        m.shaderModifiers = [.surface: """
        #pragma arguments
        texture2d<float> irisTex;
        texture2d<float> scleraTex;
        texture2d<float> maskTex;
        texture2d<float> occTex;
        #pragma body
        constexpr sampler eyeSampler(filter::linear, mip_filter::linear, address::clamp_to_edge);
        float2 uv = _surface.diffuseTexcoord;
        float2 p = uv - 0.5;
        float pivot = 0.433 * 0.5;
        float pivot2 = pivot * pivot;
        float width = 0.369 * 0.01;
        float d2 = (dot(p, p) - pivot2) * 5.0 + pivot2;
        float inStart = (pivot2 - 0.0001 - width) * (1.0 - 0.661);
        float inEnd = pivot2 - width;
        float outEnd = mix(pivot2 + width + 0.0001, 0.25, 0.21);
        float ringIn = smoothstep(0.0, 1.0, clamp((d2 - inStart) / (inEnd - inStart), 0.0, 1.0));
        float ringOut = smoothstep(0.0, 1.0, clamp((d2 - outEnd) / (pivot2 + width - outEnd), 0.0, 1.0));
        float ring = clamp(ringIn + ringOut - 1.0, 0.0, 1.0);
        float2 mask = maskTex.sample(eyeSampler, p * 0.6 + 0.5).rg;
        float irisW = mask.r;
        float pupilScale = mix(0.75, 0.35, 0.56);
        float2 irisUV = p * (pupilScale * 0.6) + 0.5;
        float3 iris = irisTex.sample(eyeSampler, irisUV).rgb;
        float3 sclera = scleraTex.sample(eyeSampler, p * 0.864 + 0.5).rgb;
        float3 albedo = mix(sclera, iris, irisW);
        albedo = mix(albedo, float3(0.461, 0.472, 0.528), ring);
        float occ = occTex.sample(eyeSampler, uv).r;
        albedo *= 1.0 - occ * mix(0.5, 0.3, irisW);
        _surface.diffuse.rgb = albedo;
        _surface.roughness = mix(0.2, 0.35, irisW);
        _surface.emission.rgb += iris * irisW * 0.08;
        """]
        return m
    }
}
