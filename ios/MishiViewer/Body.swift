// Her body in the scene: a node per bone, the two skinned meshes, and the player that moves the bones through a clip.
import SceneKit
import simd

struct BonePose {
    var position: SIMD3<Float>
    var rotation: simd_quatf
    var scale: SIMD3<Float>
}

final class Body {
    let model: Model
    let root = SCNNode()
    private(set) var bones: [SCNNode] = []
    private(set) var meshNodes: [SCNNode] = []
    private var bindPose: [BonePose] = []
    private var clipIndex: [String: Int] = [:]

    // what plays
    private(set) var motion: String = ""
    private var clip: ModelFile.Clip?
    private var clipLoops = true
    private var clock: Double = 0
    private var lastTime: TimeInterval?
    private var fadeFrom: [BonePose] = []
    private var fade: Double = 1
    var speed: Double = 1
    var paused = false
    private var current: [BonePose] = []
    private let rig = SCNNode()          // (the bones' own root under the body: moved to keep her centred)
    private var hips: SCNNode?
    private var offset = SIMD3<Float>(repeating: 0)
    private var centred = false
    /// Her feet set flat (barefoot); off when she wears shoes made for the heels the clips stand her on.
    var flatFeet = true {
        didSet { Stance.feetOn = flatFeet }
    }

    /// What the cloth keeps out of: spheres and tapered capsules on her bones (world).  Sizes are the Windows version's springs
    /// for a08 (slice.json "springs.colliders"); the buttocks' balls are placed here as she stands bound (facing +Z, her left +X),
    /// in metres from the bone - the Windows offsets are in UE's bone axes, which are not these (drawn with MISHI_COLLIDERS=1, they
    /// sat out at her hips' sides).  MISHI_GLUTE = "side,down,back" moves the buttocks' pair for the checks.
    struct Collider { let a: String; let b: String?; let ra: Float; let rb: Float; let at: SIMD3<Float> }
    static let colliderSet: [Collider] = {
        let g = (ProcessInfo.processInfo.environment["MISHI_GLUTE"] ?? "0.065,0.0,0.055").split(separator: ",").compactMap { Float($0) }
        let side = g.count > 0 ? g[0] : 0.065, down = g.count > 1 ? g[1] : 0.0, back = g.count > 2 ? g[2] : 0.055
        return [
            Collider(a: "Bip001 Pelvis", b: nil, ra: 0.105, rb: 0.105, at: .zero),
            Collider(a: "Bip001 L Thigh", b: "Bip001 L Calf", ra: 0.0821, rb: 0.0539, at: .zero),
            Collider(a: "Bip001 R Thigh", b: "Bip001 R Calf", ra: 0.0821, rb: 0.0539, at: .zero),
            Collider(a: "Bip001 L Calf", b: "Bip001 L Foot", ra: 0.055, rb: 0.038, at: .zero),
            Collider(a: "Bip001 R Calf", b: "Bip001 R Foot", ra: 0.055, rb: 0.038, at: .zero),
            Collider(a: "Bip001 Pelvis", b: nil, ra: 0.0767, rb: 0.0767, at: SIMD3(side, -down, -back)),
            Collider(a: "Bip001 Pelvis", b: nil, ra: 0.0767, rb: 0.0767, at: SIMD3(-side, -down, -back)),
            // (where the buttock goes over into the back of the thigh: on the thigh, so it follows the leg)
            Collider(a: "Bip001 L Thigh", b: nil, ra: 0.0667, rb: 0.0667, at: SIMD3(0.012, -0.045, -0.04)),
            Collider(a: "Bip001 R Thigh", b: nil, ra: 0.0667, rb: 0.0667, at: SIMD3(-0.012, -0.045, -0.04)),
        ]
    }()
    /// Each collider's offset in its bone's own frame (from the bind pose's world frame of the bone).
    private lazy var colliderLocal: [SIMD3<Float>] = {
        let inv = model.inverseBind
        return Body.colliderSet.map { c in
            guard let i = model.file.bones.firstIndex(of: c.a), inv[i] != matrix_identity_float4x4 else { return .zero }
            return simd_make_float3(inv[i] * SIMD4(c.at, 0))          // (a direction: the bind frame's turn undone)
        }
    }()

    /// The colliders where she is now: (a, b, radius at a, radius at b); a sphere has a == b.
    func colliders() -> [(a: SIMD3<Float>, b: SIMD3<Float>, ra: Float, rb: Float)] {
        zip(Body.colliderSet, colliderLocal).compactMap { c, local in
            guard let na = bone(c.a) else { return nil }
            let a = simd_make_float3(na.simdWorldTransform * SIMD4(local, 1))
            let b = c.b.flatMap { bone($0) }?.simdWorldPosition ?? a
            return (a, b, c.ra, c.rb)
        }
    }
    private var byName: [String: SCNNode] = [:]
    private func bone(_ name: String) -> SCNNode? {
        if let n = byName[name] { return n }
        let n = bones.first { $0.name == name }
        byName[name] = n
        return n
    }

    /// Something worn: hung where her bones are (moved with her when she is centred).
    func wear(_ node: SCNNode) { rig.addChildNode(node) }

    /// Her bare body's skin shown or not (under clothes; the head - face, eyes, teeth, brows, hair - stays).
    func showSkin(_ on: Bool) {
        for n in meshNodes {
            guard let g = n.geometry else { continue }
            for (i, m) in g.materials.enumerated() where m.name == "pc_a01_nk_body" || m.name == "hidden pc_a01_nk_body" {
                if on, let keep = bareSkin { g.replaceMaterial(at: i, with: keep) }
                if !on, m.name == "pc_a01_nk_body" {
                    bareSkin = m
                    let h = Materials.hidden()
                    h.name = "hidden pc_a01_nk_body"
                    g.replaceMaterial(at: i, with: h)
                }
            }
        }
    }
    private var bareSkin: SCNMaterial?

    /// The table her poses lean on (in the clips' space, so it moves with her when she is centred); away in the stance.
    let table = Props.table()

    init(model: Model, materials: [String: SCNMaterial]) {
        self.model = model
        let f = model.file
        root.name = "body"
        root.addChildNode(rig)
        table.opacity = 0
        table.isHidden = true
        rig.addChildNode(table)
        for (i, name) in f.bones.enumerated() {
            let n = SCNNode()
            n.name = name
            bones.append(n)
            _ = i
        }
        for (i, p) in f.parents.enumerated() {
            (p >= 0 ? bones[p] : rig).addChildNode(bones[i])
        }
        for (i, c) in f.clips.enumerated() { clipIndex[c.name] = i }
        hips = bones.first { $0.name == "Bip001 Pelvis" }
        head = bones.first { $0.name == "Bip001 Head" }
        eyes = bones.filter { $0.name == "Bip001 Eyeball_L" || $0.name == "Bip001 Eyeball_R" }

        // the pose she was bound in: each bone's bind matrix under its parent's (a bone no vertex hangs on: the first frame's)
        let inv = model.inverseBind
        let world = inv.map { $0.inverse }
        let first = f.clips.first.map { model.floats($0.offset, f.bones.count * 10) }
        for i in 0 ..< f.bones.count {
            let p = f.parents[i]
            let identity = inv[i] == matrix_identity_float4x4
            if identity, let fr = first {
                bindPose.append(Body.pose(fr, i))
            } else {
                let local = p >= 0 ? (inv[p] == matrix_identity_float4x4 ? world[i] : inv[p] * world[i]) : world[i]
                bindPose.append(Body.decompose(local))
            }
        }
        current = bindPose
        apply(current)
        headBind = head?.simdWorldOrientation ?? headBind

        let inverseValues = inv.map { NSValue(scnMatrix4: SCNMatrix4($0)) }
        for mesh in f.meshes {
            let nv = mesh.vertices
            func source(_ semantic: SCNGeometrySource.Semantic, _ offset: Int, _ comps: Int) -> SCNGeometrySource {
                SCNGeometrySource(data: model.slice(offset, nv * comps * 4), semantic: semantic, vectorCount: nv, usesFloatComponents: true,
                                  componentsPerVector: comps, bytesPerComponent: 4, dataOffset: 0, dataStride: comps * 4)
            }
            let weights = source(.boneWeights, mesh.bone_weights, 4)
            let indices = SCNGeometrySource(data: model.slice(mesh.bone_indices, nv * 8), semantic: .boneIndices, vectorCount: nv,
                                            usesFloatComponents: false, componentsPerVector: 4, bytesPerComponent: 2, dataOffset: 0, dataStride: 8)
            var elements: [SCNGeometryElement] = []
            var mats: [SCNMaterial] = []
            for part in mesh.parts {
                elements.append(SCNGeometryElement(data: model.slice(part.offset, part.indices * 4), primitiveType: .triangles,
                                                   primitiveCount: part.indices / 3, bytesPerIndex: 4))
                mats.append(materials[part.material] ?? SCNMaterial())
            }
            let sources = [source(.vertex, mesh.positions, 3), source(.normal, mesh.normals, 3),
                           source(.tangent, mesh.tangents, 4), source(.texcoord, mesh.uvs, 2)]
            // (a second layer over the first where a material has a soft twin: the hair's fine ends, blended)
            let soft = mesh.parts.map { materials[$0.material + "#soft"] }
            for layer in 0 ..< (soft.contains { $0 != nil } ? 2 : 1) {
                let geometry = SCNGeometry(sources: sources, elements: elements)
                geometry.materials = layer == 0 ? mats : zip(mats, soft).map { $1 ?? Materials.hidden() }
                let node = SCNNode(geometry: geometry)
                node.name = mesh.name + (layer == 0 ? "" : "#soft")
                let skinner = SCNSkinner(baseGeometry: geometry, bones: bones, boneInverseBindTransforms: inverseValues,
                                         boneWeights: weights, boneIndices: indices)
                skinner.skeleton = rig
                node.skinner = skinner
                node.castsShadow = layer == 0
                node.renderingOrder = layer == 0 ? 0 : 10
                // (she leaves her bind pose's box: never culled)
                node.boundingBox = (SCNVector3(-3, -1, -3), SCNVector3(3, 3, 3))
                root.addChildNode(node)
                meshNodes.append(node)
            }
        }
    }

    /// The way her face looks now (world).
    var facing: SIMD3<Float> {
        guard let head else { return SIMD3(0, 0, 1) }
        return simd_act(head.presentation.simdWorldOrientation * headBind.inverse, SIMD3<Float>(0, 0, 1))
    }

    /// A bone's frame now (world, the model's values - not the presentation's).
    func place(matrix bone: String) -> simd_float4x4? { self.bone(bone)?.simdWorldTransform }

    /// Where a bone stands now (world), for the camera's framings.
    func place(of bone: String) -> SIMD3<Float>? {
        bones.first { $0.name == bone }?.presentation.simdWorldPosition
    }

    var motions: [ModelFile.Motion] { model.file.parts.filter { $0.clip != nil && clipIndex[$0.clip!] != nil } }

    /// Another skeleton's motion she can play (an outfit's battle slice): its clips, in its bones' order, and for each of her
    /// bones the one of the same name there (-1: none - hers stays as bound under its parent).
    final class Source {
        let id: String
        let data: Data
        let fps: Int
        let count: Int
        let clips: [ModelFile.Clip]
        let parts: [ModelFile.Motion]
        let map: [Int]
        init(id: String, data: Data, fps: Int, bones: [String], clips: [ModelFile.Clip], parts: [ModelFile.Motion], hers: [String]) {
            self.id = id; self.data = data; self.fps = fps; self.count = bones.count; self.clips = clips; self.parts = parts
            let at = Dictionary(bones.enumerated().map { ($1, $0) }, uniquingKeysWith: { a, _ in a })
            let alias = ["Root_G": "Root"]                // (her skeleton's top is "Root_G", the battle rigs' "Root")
            map = hers.map { at[$0] ?? alias[$0].flatMap { at[$0] } ?? -1 }
        }
    }
    private var sources: [Source] = []
    func add(_ source: Source) { sources.append(source) }

    /// The source playing now (nil: her own clips, or the stance) and its bones' pose this frame, in its own order.
    private(set) var source: Source?
    private(set) var sourcePose: [BonePose] = []
    private var nextPart = ""

    /// A part of the slice by its name - hers, or a source's; "" is the pose she was bound in.
    func play(_ name: String) {
        fadeFrom = current
        fade = 0
        motion = name
        clock = 0
        source = nil
        nextPart = ""
        if let part = model.file.parts.first(where: { $0.name == name }), let c = part.clip, let i = clipIndex[c] {
            clip = model.file.clips[i]
            clipLoops = true
        } else if let src = sources.first(where: { s in s.parts.contains { $0.name == name } }),
                  let part = src.parts.first(where: { $0.name == name }), let c = src.clips.first(where: { $0.name == part.clip }) {
            source = src
            clip = c
            clipLoops = part.loop
            nextPart = part.next ?? ""
        } else {
            clip = nil
        }
        // the table only under her own (密室) poses
        let want: CGFloat = clip == nil || source != nil ? 0 : 1
        if table.opacity != want || table.isHidden == (want == 1) {
            table.removeAllActions()
            if want == 1 { table.isHidden = false }
            table.runAction(.sequence([.fadeOpacity(to: want, duration: 0.45), .run { n in n.isHidden = want == 0 }]))
        }
    }

    /// A clip's pose at time t (frames, fractional), bone by bone, out of a block of frames of n bones.
    private static func sample(_ data: Data, _ c: ModelFile.Clip, _ n: Int, _ t: Double) -> [BonePose] {
        let a = Int(t), b = min(a + 1, c.frames - 1)
        let k = Float(t - Double(a))
        return data.withUnsafeBytes { raw in
            let p = raw.baseAddress!.advanced(by: c.offset).assumingMemoryBound(to: Float.self)
            let fa = UnsafeBufferPointer(start: p.advanced(by: a * n * 10), count: n * 10)
            let fb = UnsafeBufferPointer(start: p.advanced(by: b * n * 10), count: n * 10)
            return (0 ..< n).map { i in
                let x = Body.pose(fa, i), y = Body.pose(fb, i)
                return BonePose(position: simd_mix(x.position, y.position, SIMD3(repeating: k)),
                                rotation: simd_slerp(x.rotation, y.rotation, k), scale: simd_mix(x.scale, y.scale, SIMD3(repeating: k)))
            }
        }
    }

    func update(at time: TimeInterval) {
        let dt = lastTime.map { min(time - $0, 0.1) } ?? 0
        lastTime = time
        if !paused { clock += dt * speed }
        var pose = bindPose
        if let c = clip {
            let fps = Double(source?.fps ?? model.file.fps)
            let last = Double(c.frames - 1)
            var t = clock * fps
            if !clipLoops && t >= last && !nextPart.isEmpty {
                let next = nextPart
                play(next)                  // (a move once through, then what follows it: back to the battle stance)
                return update(at: time)
            }
            t = clipLoops ? t.truncatingRemainder(dividingBy: max(last, 1)) : min(t, last)
            if let src = source {
                sourcePose = Body.sample(src.data, c, src.count, t)
                for i in 0 ..< pose.count where src.map[i] >= 0 { pose[i] = sourcePose[src.map[i]] }
            } else {
                pose = Body.sample(model.data, c, model.file.bones.count, t)
            }
            if Stance.clipFeet && flatFeet { Stance.flatFeet(&pose, names: model.file.bones, feet: false) }
        } else {
            pose = Stance.standing(bind: bindPose, names: model.file.bones, time: clock)
        }
        if fade < 1 {
            fade = min(fade + dt / 0.45, 1)
            let k = Float(fade * fade * (3 - 2 * fade))
            for i in 0 ..< pose.count where i < fadeFrom.count {
                pose[i] = BonePose(position: simd_mix(fadeFrom[i].position, pose[i].position, SIMD3(repeating: k)),
                                   rotation: simd_slerp(fadeFrom[i].rotation, pose[i].rotation, k),
                                   scale: simd_mix(fadeFrom[i].scale, pose[i].scale, SIMD3(repeating: k)))
            }
        }
        blink(&pose, dt)
        apply(pose)
        var lift = Stance.lift
        if !flatFeet { lift = 0 } else if clip != nil, Stance.clipFeet { lift = settleFeet(&pose) }
        current = pose
        look()
        // she stays over the middle of the floor: the clips stand her where the room had her (at a table), the stance at the origin
        if let hips {
            let at = rig.simdConvertPosition(hips.simdWorldPosition, from: nil)
            let want = SIMD3<Float>(-at.x, lift, -at.z)
            let k = centred ? Float(min(dt * 3.0, 1.0)) : 1
            offset = simd_mix(offset, want, SIMD3(repeating: k))
            centred = true
            rig.simdPosition = offset
        }
    }

    /// The clips' feet stand on tiptoe (made for heels, and steeper than the bind pose's: 79 - 88 degrees from the ankle down to
    /// the ball of the foot, against 73).  Each frame each foot is turned at the ankle to the stance's slope, and the body let
    /// down by as much as the stance is (from the bind pose's ankle height) - so she stands flat; the table comes down with her.
    private func settleFeet(_ pose: inout [BonePose]) -> Float {
        var ankles: Float = 0, n: Float = 0
        for side in ["L", "R"] {
            guard let fi = model.file.bones.firstIndex(of: "Bip001 \(side) Foot"),
                  let ti = model.file.bones.firstIndex(of: "Bip001 \(side) Toe0") else { continue }
            let f = rig.simdConvertPosition(bones[fi].simdWorldPosition, from: nil)
            let t = rig.simdConvertPosition(bones[ti].simdWorldPosition, from: nil)
            let v = t - f
            let pitch = atan2(-v.y, simd_length(SIMD2(v.x, v.z)))
            pose[fi].rotation = pose[fi].rotation * simd_quatf(angle: pitch - Stance.footSlope, axis: SIMD3(0, 0, 1))
            bones[fi].simdOrientation = pose[fi].rotation
            ankles += f.y; n += 1
        }
        // (only down, and by little: the 密室 clips stand her 1 cm lower than the bind pose; a battle move's jump lifts her ankles
        // half a metre, and that is the clip's own, not to be added again)
        return n > 0 ? Stance.lift + max(-0.03, min(0, ankles / n - Stance.bindAnkle)) : Stance.lift
    }

    // her lids: a blink every few seconds (the upper lids' bones turned down over the eye, the lower ones a little up)
    private var blinkClock = 2.0
    private var blinkAt = 0.0
    private static let lidTest: [Float] = (ProcessInfo.processInfo.environment["MISHI_BLINK"] ?? "").split(separator: ",").compactMap { Float($0) }

    private func blink(_ pose: inout [BonePose], _ dt: Double) {
        blinkClock -= dt
        if blinkClock <= 0 {
            blinkAt = 0.22
            blinkClock = Double.random(in: 2.2 ... 5.5)
        }
        var closed: Float = 0
        if blinkAt > 0 {
            blinkAt -= dt
            let k = Float(1 - blinkAt / 0.22)                    // 0 .. 1 through the blink
            closed = k < 0.4 ? k / 0.4 : 1 - (k - 0.4) / 0.6     // shut fast, open slower
        }
        var axis = SIMD3<Float>(0, 0, 1), full: Float = 0.5
        if Body.lidTest.count >= 4 {
            axis = simd_normalize(SIMD3(Body.lidTest[0], Body.lidTest[1], Body.lidTest[2])); full = Body.lidTest[3]; closed = 1
        }
        guard closed > 0 else { return }
        for (name, amount) in [("Bip001 Eyelid_LT", full), ("Bip001 Eyelid_RT", full), ("Bip001 Eyelid_LB", -full * 0.15), ("Bip001 Eyelid_RB", -full * 0.15)] {
            if let i = model.file.bones.firstIndex(of: name) {
                pose[i].rotation = pose[i].rotation * simd_quatf(angle: amount * closed, axis: axis)
            }
        }
    }

    /// Where she looks (world; nil: straight ahead as the clip has her eyes).
    var gaze: SIMD3<Float>?
    private var eyes: [SCNNode] = []
    private var head: SCNNode?
    private var eyeTurn = simd_quatf(angle: 0, axis: SIMD3(0, 1, 0))

    /// The eyeballs turned towards the gaze, as far as eyes go (the head's own forward is the bind pose's +Z).
    private func look() {
        guard let gaze, let head, !eyes.isEmpty else { return }
        let headRot = head.simdWorldOrientation * headBind.inverse
        let forward = simd_act(headRot, SIMD3<Float>(0, 0, 1))
        let mid = eyes.reduce(SIMD3<Float>(repeating: 0)) { $0 + $1.simdWorldPosition } / Float(eyes.count)
        let to = simd_normalize(gaze - mid)
        // Half the way, and no further than 12 degrees: her eyeballs are large (1.75 cm of radius - measured), and at a real
        // eye's 28 degrees the iris was out of the lids.  A glance that follows, not a stare.
        let full = simd_quatf(from: forward, to: to)
        let angle = min(full.angle * 0.5, 12.0 * .pi / 180)
        let want = full.angle > 1e-4 ? simd_quatf(angle: angle, axis: full.axis) : simd_quatf(angle: 0, axis: SIMD3<Float>(0, 1, 0))
        eyeTurn = simd_slerp(eyeTurn, want, 0.12)
        for e in eyes {
            e.simdWorldOrientation = eyeTurn * e.simdWorldOrientation
        }
    }
    private var headBind = simd_quatf(angle: 0, axis: SIMD3(0, 1, 0))

    private func apply(_ pose: [BonePose]) {
        for (i, n) in bones.enumerated() {
            n.simdPosition = pose[i].position
            n.simdOrientation = pose[i].rotation
            n.simdScale = pose[i].scale
        }
    }

    static func pose<C: RandomAccessCollection>(_ f: C, _ i: Int) -> BonePose where C.Element == Float, C.Index == Int {
        let b = f.startIndex + i * 10
        return BonePose(position: SIMD3(f[b], f[b + 1], f[b + 2]),
                        rotation: simd_normalize(simd_quatf(ix: f[b + 3], iy: f[b + 4], iz: f[b + 5], r: f[b + 6])),
                        scale: SIMD3(f[b + 7], f[b + 8], f[b + 9]))
    }

    static func decompose(_ m: simd_float4x4) -> BonePose {
        let x = SIMD3(m.columns.0.x, m.columns.0.y, m.columns.0.z), y = SIMD3(m.columns.1.x, m.columns.1.y, m.columns.1.z)
        let z = SIMD3(m.columns.2.x, m.columns.2.y, m.columns.2.z)
        var s = SIMD3(simd_length(x), simd_length(y), simd_length(z))
        if simd_dot(simd_cross(x, y), z) < 0 { s = -s }          // (a mirror: through the origin, as the game's bones have it)
        let r = simd_float3x3(x / s.x, y / s.y, z / s.z)
        return BonePose(position: SIMD3(m.columns.3.x, m.columns.3.y, m.columns.3.z), rotation: simd_quatf(r), scale: s)
    }
}

/// A standing pose out of the bind pose (arms out level): the arms let down, a breath, a slow sway of the weight.
enum Stance {
    /// (for the checks: MISHI_FOOT = "x,y,z,angle,lift" - the axis and angle that set the feet flat, the body's lift)
    static let foot: [Float] = (ProcessInfo.processInfo.environment["MISHI_FOOT"] ?? "0,0,1,0.6,-0.06").split(separator: ",").compactMap { Float($0) }
    static let arm: [Float] = (ProcessInfo.processInfo.environment["MISHI_ARM"] ?? "1.38,0.25").split(separator: ",").compactMap { Float($0) }
    static let curl: [Float] = (ProcessInfo.processInfo.environment["MISHI_CURL"] ?? "0,0,1,0.35,0,0,1,0.25").split(separator: ",").compactMap { Float($0) }
    static let toe: [Float] = (ProcessInfo.processInfo.environment["MISHI_TOE"] ?? "0,0,1,-0.4").split(separator: ",").compactMap { Float($0) }
    /// (for the checks: MISHI_CLIPFEET=0 - the clips' feet as they come, on tiptoe)
    static let clipFeet = ProcessInfo.processInfo.environment["MISHI_CLIPFEET"] != "0"
    /// The bind pose's ankle height and the slope from ankle to the ball of the foot once the stance has set the foot flat
    /// (73 degrees less the 0.6 radian turn) - measured, see README.
    static let bindAnkle: Float = 0.141
    static var footSlope: Float { 72.9 * .pi / 180 - (foot.count > 3 ? foot[3] : 0.6) }
    static var lift: Float { foot.count > 4 ? foot[4] : 0 }

    /// Her feet were made for heels (the bind pose and the clips alike: the clips were made with her shoes on): the foot turned
    /// up flat at the ankle, the toes turned back down onto the floor, the body let down onto the heels (`lift`).
    static var feetOn = true
    static func flatFeet(_ p: inout [BonePose], names: [String], feet: Bool = true) {
        guard feetOn else { return }
        func turn(_ name: String, _ q: simd_quatf) {
            if let i = names.firstIndex(of: name) { p[i].rotation = p[i].rotation * q }
        }
        if feet, foot.count > 3, foot[3] != 0 {
            let q = simd_quatf(angle: foot[3], axis: simd_normalize(SIMD3(foot[0], foot[1], foot[2])))
            turn("Bip001 L Foot", q)
            turn("Bip001 R Foot", q)
        }
        if toe.count > 3, toe[3] != 0 {
            let q = simd_quatf(angle: toe[3], axis: simd_normalize(SIMD3(toe[0], toe[1], toe[2])))
            turn("Bip001 L Toe0", q)
            turn("Bip001 R Toe0", q)
        }
    }

    static func standing(bind: [BonePose], names: [String], time: Double) -> [BonePose] {
        var p = bind
        func turn(_ name: String, _ q: simd_quatf) {
            if let i = names.firstIndex(of: name) { p[i].rotation = p[i].rotation * q }
        }
        let t = Float(time)
        let breath = sin(t * 1.5)
        let sway = sin(t * 0.55)
        // (the bones' own axes: found by trying - see README; the left and right arms are mirror images)
        turn("Bip001 L UpperArm", simd_quatf(angle: arm[0] + 0.01 * breath, axis: SIMD3(0, 1, 0)))
        turn("Bip001 R UpperArm", simd_quatf(angle: -arm[0] - 0.01 * breath, axis: SIMD3(0, 1, 0)))
        // The elbow: the forearm bends, and its twist bones bend with it.  They hang on the upper arm, not on the forearm (the
        // game's rig), so turning the forearm alone left the skin round the wrist on the straight arm: a kinked wrist.
        for side in ["L", "R"] {
            guard let f = names.firstIndex(of: "Bip001 \(side) Forearm") else { continue }
            let before = p[f]
            p[f].rotation = before.rotation * simd_quatf(angle: -arm[1], axis: SIMD3(0, 0, 1))
            let delta = p[f].rotation * before.rotation.inverse            // (the same turn in the upper arm's space, about the elbow)
            for twist in ["Bip001 \(side) ForeTwist"] {
                guard let i = names.firstIndex(of: twist) else { continue }
                p[i].position = before.position + simd_act(delta, p[i].position - before.position)
                p[i].rotation = delta * p[i].rotation
            }
        }
        // the fingers a little curled, as a hand hangs: each joint about its bone's bend axis, more towards the tip
        if curl.count >= 4 {
            let axis = simd_normalize(SIMD3(curl[0], curl[1], curl[2]))
            for side in ["L", "R"] {
                for f in 1 ... 4 {
                    for (j, k) in [("", 0.6 as Float), ("1", 1.0), ("2", 0.8)].enumerated().map({ $1 }) {
                        turn("Bip001 \(side) Finger\(f)\(j)", simd_quatf(angle: curl[3] * k * (1 + 0.15 * Float(f - 1)), axis: axis))
                    }
                }
                if curl.count >= 8 {
                    let tAxis = simd_normalize(SIMD3(curl[4], curl[5], curl[6]))
                    turn("Bip001 \(side) Finger01", simd_quatf(angle: curl[7], axis: tAxis))
                    turn("Bip001 \(side) Finger02", simd_quatf(angle: curl[7] * 0.6, axis: tAxis))
                }
            }
        }
        flatFeet(&p, names: names)
        turn("Bip001 Spine1", simd_quatf(angle: 0.012 * breath, axis: SIMD3(0, 0, 1)))
        turn("Bip001 Spine", simd_quatf(angle: 0.02 * sway, axis: SIMD3(1, 0, 0)))
        turn("Bip001 Head", simd_quatf(angle: 0.03 * sin(t * 0.4), axis: SIMD3(1, 0, 0)))
        return p
    }
}
