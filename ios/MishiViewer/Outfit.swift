// An outfit over her: another slice's body-and-clothes mesh on its own skeleton, which copies her pose by bone name each frame
// (ios/tools/export_model.py --outfit writes it).  The rules are the Windows version's (README: "换身体为什么老出问题"):
//  - a bone she has too (same name, bound within 4 cm): her orientation, the two bind poses' difference only snapped to the nearest
//    90-degree swap of axes - a difference of pose is NOT made up for (made up, a bent elbow was pulled into a point) - and her
//    joint's place.  Further than 4 cm: her orientation, its own length from its parent (FK).
//  - a bone of the outfit's own: a twist bone goes with its limb found by name (LCalfTwist -> L Calf: the rig hangs it on the
//    thigh, and on the thigh the shin guard stayed straight at a bent knee), anything else with its parent - each as bound to it.
//  - the same name but bound far from hers, or turned > 25 degrees after the snap, on a bone not of the Biped's own: not hers.
import SceneKit
import simd

struct OutfitFile: Decodable {
    let bones: [String]
    let parents: [Int]
    let inverse_bind: Int
    let meshes: [ModelFile.Mesh]
}

final class Outfit {
    let id: String
    let label: String
    let root = SCNNode()
    private var nodes: [SCNNode] = []
    private var bind: [simd_float4x4] = []
    private enum Rule { case copy(Int, simd_float3x3), fk(Int, simd_float3x3, Int), follow(Int) }
    private var rules: [Rule] = []
    private var world: [simd_float4x4] = []
    private var done: [Bool] = []
    private let body: Body
    private(set) var report: [String] = []
    private var cloth: Cloth?
    var physicsOn = true
    /// Start the cloth again from where the pose has it (after a jump: put on, a new pose snapped in).
    func settle() { cloth?.reset() }

    init?(id: String, label: String, model: Model, body: Body, materials: [String: SCNMaterial]) {
        let jurl = model.folder.appendingPathComponent("outfit_\(id).json"), burl = model.folder.appendingPathComponent("outfit_\(id).bin")
        guard let jdata = try? Data(contentsOf: jurl), let f = try? JSONDecoder().decode(OutfitFile.self, from: jdata),
              let data = try? Data(contentsOf: burl, options: .alwaysMapped) else { return nil }
        self.id = id
        self.label = label
        self.body = body
        root.name = "outfit " + id
        let nb = f.bones.count
        let inv: [simd_float4x4] = data.withUnsafeBytes { raw in
            let p = raw.baseAddress!.advanced(by: f.inverse_bind).assumingMemoryBound(to: Float.self)
            return (0 ..< nb).map { i in
                let b = p.advanced(by: i * 16)
                return simd_float4x4(SIMD4(b[0], b[1], b[2], b[3]), SIMD4(b[4], b[5], b[6], b[7]),
                                     SIMD4(b[8], b[9], b[10], b[11]), SIMD4(b[12], b[13], b[14], b[15]))
            }
        }
        let bound = inv.map { $0 != matrix_identity_float4x4 }
        bind = inv.map { $0.inverse }
        for name in f.bones {
            let n = SCNNode()
            n.name = name
            nodes.append(n)
            root.addChildNode(n)          // (flat: each bone's place is set in the world, the skinner reads only that)
        }

        // her bones and their bind poses
        let hers = Dictionary(uniqueKeysWithValues: body.model.file.bones.enumerated().map { ($1, $0) })
        let herInv = body.model.inverseBind
        let own = Dictionary(uniqueKeysWithValues: f.bones.enumerated().map { ($1, $0) })
        for i in 0 ..< nb {
            let name = f.bones[i], parent = f.parents[i]
            let up = parent >= 0 ? parent : i
            if let h = hers[name], bound[i], herInv[h] != matrix_identity_float4x4 {
                let herBind = herInv[h].inverse
                let d = Outfit.m3(herBind).inverse * Outfit.m3(bind[i])
                let snapped = Outfit.snap(d)
                let apart = simd_distance(Outfit.place(herBind), Outfit.place(bind[i]))
                let residual = Outfit.angle(Outfit.m3(herBind) * snapped, Outfit.m3(bind[i]))
                let core = name.hasPrefix("Bip001 ")
                if !core && (apart > 0.04 || residual > 25 * .pi / 180) {
                    rules.append(.follow(up))
                    report.append(String(format: "%@: a namesake only (%.1f cm, %.0f deg), goes with %@", name, apart * 100, residual * 180 / .pi,
                                         f.bones[up]))
                } else if apart > 0.04 && parent >= 0 {
                    rules.append(.fk(h, snapped, parent))
                    report.append(String(format: "%@: bound %.1f cm from hers - FK: its own lengths", name, apart * 100))
                } else {
                    rules.append(.copy(h, snapped))
                    if residual > 3 * .pi / 180 {
                        report.append(String(format: "%@: bind differs %.0f deg after the snap (a pose difference: not made up)", name, residual * 180 / .pi))
                    }
                }
            } else {
                var leader = up
                if let limb = Outfit.limb(of: name), let l = own[limb] { leader = l }
                // (a bone hung on the skeleton's own top - a08's waist chain on "Root" - goes with her hips: the top stays put
                // while she bends and turns)
                if parent >= 0, f.parents[parent] < 0, !f.bones[parent].hasPrefix("Bip001"), let pelvis = own["Bip001 Pelvis"] { leader = pelvis }
                rules.append(.follow(leader))
                if leader != up || hers[name] == nil && name.lowercased().contains("twist") {
                    report.append("\(name): not hers, goes with \(f.bones[leader])")
                }
            }
        }
        world = bind
        done = Array(repeating: false, count: nb)
        cloth = Cloth(bones: f.bones, parents: f.parents, bind: bind)

        // the meshes, skinned to its own bones
        let inverseValues = inv.map { NSValue(scnMatrix4: SCNMatrix4($0)) }
        for mesh in f.meshes {
            let nv = mesh.vertices
            func slice(_ o: Int, _ n: Int) -> Data { data.subdata(in: o ..< o + n) }
            func source(_ semantic: SCNGeometrySource.Semantic, _ offset: Int, _ comps: Int) -> SCNGeometrySource {
                SCNGeometrySource(data: slice(offset, nv * comps * 4), semantic: semantic, vectorCount: nv, usesFloatComponents: true,
                                  componentsPerVector: comps, bytesPerComponent: 4, dataOffset: 0, dataStride: comps * 4)
            }
            let weights = source(.boneWeights, mesh.bone_weights, 4)
            let indices = SCNGeometrySource(data: slice(mesh.bone_indices, nv * 8), semantic: .boneIndices, vectorCount: nv,
                                            usesFloatComponents: false, componentsPerVector: 4, bytesPerComponent: 2, dataOffset: 0, dataStride: 8)
            let elements = mesh.parts.map {
                SCNGeometryElement(data: slice($0.offset, $0.indices * 4), primitiveType: .triangles, primitiveCount: $0.indices / 3, bytesPerIndex: 4)
            }
            let geometry = SCNGeometry(sources: [source(.vertex, mesh.positions, 3), source(.normal, mesh.normals, 3),
                                                 source(.tangent, mesh.tangents, 4), source(.texcoord, mesh.uvs, 2)], elements: elements)
            geometry.materials = mesh.parts.map { materials[$0.material] ?? SCNMaterial() }
            let node = SCNNode(geometry: geometry)
            node.name = mesh.name
            let skinner = SCNSkinner(baseGeometry: geometry, bones: nodes, boneInverseBindTransforms: inverseValues,
                                     boneWeights: weights, boneIndices: indices)
            skinner.skeleton = root
            node.skinner = skinner
            node.castsShadow = true
            node.boundingBox = (SCNVector3(-3, -1, -3), SCNVector3(3, 3, 3))
            root.addChildNode(node)
        }
        for line in report { print("MishiOutfit \(id) " + line) }
    }

    /// Her pose onto the outfit's bones (after her body has been posed this frame).
    func update(dt: Double) {
        let herWorld = body.bones.map { $0.simdWorldTransform }
        let rigWorld = root.parent?.simdWorldTransform ?? matrix_identity_float4x4
        for i in 0 ..< done.count { done[i] = false }
        func solve(_ i: Int) -> simd_float4x4 {
            if done[i] { return world[i] }
            done[i] = true            // (set first: a loop through a bad leader ends at the bind pose)
            var m = bind[i]
            switch rules[i] {
            case let .copy(h, d):
                m = Outfit.compose(Outfit.m3(herWorld[h]) * d, Outfit.place(herWorld[h]))
            case let .fk(h, d, parent):
                let p = solve(parent)
                let at = p * (bind[parent].inverse * bind[i])
                m = Outfit.compose(Outfit.m3(herWorld[h]) * d, Outfit.place(at))
            case let .follow(l):
                m = l == i ? rigWorld * bind[i] : solve(l) * (bind[l].inverse * bind[i])
            }
            world[i] = m
            return m
        }
        for i in 0 ..< nodes.count { _ = solve(i) }
        if physicsOn { cloth?.step(&world, dt: dt, body: body) }
        for i in 0 ..< nodes.count {
            nodes[i].simdWorldTransform = world[i]
        }
    }

    /// A twist bone's limb by its name: "Bip001 LCalfTwist1" -> "Bip001 L Calf", "ThighTwist_RT" -> "Bip001 R Thigh".
    static func limb(of name: String) -> String? {
        let n = name.replacingOccurrences(of: "Bip001", with: "").replacingOccurrences(of: " ", with: "")
        guard n.lowercased().contains("twist") else { return nil }
        let side: String
        if n.hasPrefix("L") || n.hasSuffix("_L") || n.contains("_L") { side = "L" } else if n.hasPrefix("R") || n.contains("_R") { side = "R" } else { return nil }
        for (key, limb) in [("Calf", "Calf"), ("Thigh", "Thigh"), ("Fore", "Forearm"), ("UpperArm", "UpperArm"), ("Arm", "UpperArm")] where n.contains(key) {
            return "Bip001 \(side) \(limb)"
        }
        return nil
    }

    static func m3(_ m: simd_float4x4) -> simd_float3x3 {
        simd_float3x3(SIMD3(m.columns.0.x, m.columns.0.y, m.columns.0.z), SIMD3(m.columns.1.x, m.columns.1.y, m.columns.1.z),
                      SIMD3(m.columns.2.x, m.columns.2.y, m.columns.2.z))
    }
    static func place(_ m: simd_float4x4) -> SIMD3<Float> { SIMD3(m.columns.3.x, m.columns.3.y, m.columns.3.z) }
    static func compose(_ r: simd_float3x3, _ p: SIMD3<Float>) -> simd_float4x4 {
        simd_float4x4(SIMD4(r.columns.0, 0), SIMD4(r.columns.1, 0), SIMD4(r.columns.2, 0), SIMD4(p, 1))
    }

    /// Each column to its nearest axis (sign kept, length kept): a swap of axes, a mirror - no turn.
    static func snap(_ d: simd_float3x3) -> simd_float3x3 {
        func one(_ c: SIMD3<Float>) -> SIMD3<Float> {
            let a = abs(c), len = simd_length(c)
            if a.x >= a.y && a.x >= a.z { return SIMD3(c.x > 0 ? len : -len, 0, 0) }
            if a.y >= a.z { return SIMD3(0, c.y > 0 ? len : -len, 0) }
            return SIMD3(0, 0, c.z > 0 ? len : -len)
        }
        return simd_float3x3(one(d.columns.0), one(d.columns.1), one(d.columns.2))
    }

    /// The angle between two frames (scale and mirror taken out).
    static func angle(_ a: simd_float3x3, _ b: simd_float3x3) -> Float {
        func unit(_ m: simd_float3x3) -> simd_float3x3 {
            simd_float3x3(simd_normalize(m.columns.0), simd_normalize(m.columns.1), simd_normalize(m.columns.2))
        }
        let r = unit(a).transpose * unit(b)
        return acos(max(-1, min(1, (r.columns.0.x + r.columns.1.y + r.columns.2.z - 1) / 2)))
    }
}
