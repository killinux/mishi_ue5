// The picture and the panel: the SceneKit view (turn with a finger, pinch to go in, two fingers to move) and what plays.
import SceneKit
import SwiftUI

final class Viewer: NSObject, ObservableObject, SCNSceneRendererDelegate {
    let stage = Stage()
    private(set) var body: Body?
    @Published var motions: [String] = []
    @Published var motion = ""
    @Published var paused = false
    @Published var turning = false
    @Published var eyesOn = true
    @Published var look = 0
    @Published var framing = 0
    static let framings = ["全身", "上身", "脸"]
    @Published var wet = false
    @Published var wind = Cloth.windOn
    @Published var slow = false
    private var skins: [SCNMaterial] = []
    @Published var error: String?
    /// The outfits there are (in the app's Assets: export_model.py --outfit) and which she wears; nil: none.
    static let wardrobe: [(id: String, label: String, heels: Bool)] = [("a08", "嫉妒女神", true)]
    private var outfits: [Outfit] = []
    @Published var outfitNames: [String] = []
    /// The battle moves (an outfit's slice's), as (part name, label).
    @Published var battle: [(name: String, label: String)] = []
    @Published var wearing: Int? = nil
    private var lastWorn = 0
    private var lastFrame: TimeInterval?
    weak var view: SCNView?

    override init() {
        super.init()
        do {
            let model = try Model()
            var materials = Materials.all(model)
            materials["pc_a08_hd_skin"] = Materials.skin(model, "pc_a08_hd_skin", detail: 0.5, maps: "pc_a08_hd_body1")
            materials["pc_a08_hd_body1"] = Materials.cloth(model, "pc_a08_hd_body1")
            materials["pc_a08_hd_body2"] = Materials.cloth(model, "pc_a08_hd_body2")
            materials["wp_a_08_hd"] = Materials.cloth(model, "wp_a_08_hd", maps: "wp_a08")
            skins = materials.filter { $0.key.hasSuffix("_body") || $0.key.hasSuffix("_face") || $0.key.hasSuffix("_skin") }.map { $0.value }
            let b = Body(model: model, materials: materials)
            stage.turntable.addChildNode(b.root)
            body = b
            for w in Viewer.wardrobe {
                guard let o = Outfit(id: w.id, label: w.label, model: model, body: b, materials: materials) else { continue }
                o.root.isHidden = true
                b.wear(o.root)
                if let src = o.source {
                    b.add(src)
                    battle += o.moves
                }
                outfits.append(o)
                outfitNames.append(w.label)
            }
            if !outfits.isEmpty && ProcessInfo.processInfo.environment["MISHI_NUDE"] == nil { dress(0) }
            if ProcessInfo.processInfo.environment["MISHI_NOWIND"] != nil { Cloth.windOn = false; wind = false }
            if ProcessInfo.processInfo.environment["MISHI_NOCLOTH"] != nil { outfits.forEach { $0.physicsOn = false } }
            motions = b.motions.filter { $0.loop }.map { $0.name }
            if let asked = ProcessInfo.processInfo.environment["MISHI_MOTION"] { play(asked) }
            if let l = ProcessInfo.processInfo.environment["MISHI_LOOK"].flatMap({ Int($0) }) { look = l; stage.setLook(l) }
            if ProcessInfo.processInfo.environment["MISHI_WET"] != nil { toggleWet() }
        } catch {
            self.error = "\(error.localizedDescription)"
        }
    }

    func play(_ name: String) {
        motion = name
        body?.play(name)
    }

    /// The next framing: the whole of her, her upper body, her face - from the side the camera is on now, aimed at where she
    /// is now (a clip stands her elsewhere than the stance).
    func nextFraming() {
        framing = (framing + 1) % Viewer.framings.count
        guard let body, let view, let cam = view.pointOfView else { return }
        let hips = body.place(of: "Bip001 Pelvis") ?? SIMD3(0, 0.95, 0)
        let head = body.place(of: "Bip001 Head") ?? SIMD3(0, 1.5, 0)
        let chest = body.place(of: "Bip001 Spine2") ?? SIMD3(0, 1.25, 0)
        let (target, distance): (SIMD3<Float>, Float) = [((hips + head) * 0.5 + SIMD3(0, -0.28, 0), 4.3), (chest + SIMD3(0, 0.02, 0), 1.75),
                                                          (head + SIMD3(0, 0.06, 0.02), 0.72)][framing]
        let old = view.defaultCameraController.target
        var dir = cam.simdWorldPosition - SIMD3(old.x, old.y, old.z)
        dir = simd_length(dir) > 0.01 ? simd_normalize(dir) : SIMD3(0, 0, 1)
        // (her face from in front of it, wherever she has turned it - a little from above when she bows)
        if framing == 2 {
            dir = body.facing
            // (not from under the floor when she looks down at it)
            let low = (0.12 - target.y) / distance
            if dir.y < low { dir = simd_normalize(SIMD3(dir.x, low, dir.z)) }
        }
        SCNTransaction.begin()
        SCNTransaction.animationDuration = 0.6
        cam.simdWorldPosition = target + dir * distance
        cam.simdLook(at: target)
        SCNTransaction.commit()
        view.defaultCameraController.target = SCNVector3(target.x, target.y, target.z)
    }

    /// Into an outfit (nil: none - her bare body).
    func dress(_ index: Int?) {
        wearing = index
        if let index { lastWorn = index }
        for (i, o) in outfits.enumerated() { o.root.isHidden = i != index; o.settle() }
        body?.showSkin(index == nil)
        body?.flatFeet = index.map { !Viewer.wardrobe[$0].heels } ?? true
    }

    /// The clothes off, or back on (the outfit worn last).
    func toggleClothes() { dress(wearing == nil ? lastWorn : nil) }

    /// The next outfit.
    func nextOutfit() { dress(((wearing ?? -1) + 1) % max(outfits.count, 1)) }

    // (for the checks: MISHI_COLLIDERS=1 shows what the cloth keeps out of, as red see-through balls)
    static let showColliders = ProcessInfo.processInfo.environment["MISHI_COLLIDERS"] != nil
    private var colliderNodes: [SCNNode] = []
    private func drawColliders(_ b: Body) {
        let cs = b.colliders()
        var k = 0
        for c in cs {
            for t in stride(from: Float(0), through: 1, by: c.a == c.b ? 2 : 0.25) {
                if k == colliderNodes.count {
                    let m = SCNMaterial()
                    m.diffuse.contents = UIColor(red: 1, green: 0.1, blue: 0.1, alpha: 0.35)
                    m.lightingModel = .constant
                    m.writesToDepthBuffer = false
                    let n = SCNNode(geometry: SCNSphere(radius: 1))
                    n.geometry?.materials = [m]
                    n.renderingOrder = 50
                    stage.scene.rootNode.addChildNode(n)
                    colliderNodes.append(n)
                }
                let n = colliderNodes[k]; k += 1
                n.simdWorldPosition = simd_mix(c.a, c.b, SIMD3(repeating: t))
                n.simdScale = SIMD3(repeating: c.ra + (c.rb - c.ra) * t)
            }
        }
    }

    func nextLook() {
        look = (look + 1) % Stage.looks.count
        stage.setLook(look)
    }

    func toggleWet() {
        wet.toggle()
        SCNTransaction.begin()
        SCNTransaction.animationDuration = 0.8
        for m in skins { m.setValue(NSNumber(value: wet ? Materials.wetGloss : Materials.dryGloss), forKey: "glossScale") }
        SCNTransaction.commit()
    }

    func toggleSlow() {
        slow.toggle()
        body?.speed = slow ? 0.35 : 1
    }

    func togglePause() {
        paused.toggle()
        body?.paused = paused
    }

    func reset() {
        stage.resetCamera()
        view?.pointOfView = stage.cameraNode
        view?.defaultCameraController.target = stage.target
        stage.turntable.eulerAngles = SCNVector3Zero
        framing = 0
    }

    func renderer(_ renderer: SCNSceneRenderer, updateAtTime time: TimeInterval) {
        if let cam = renderer.pointOfView { body?.gaze = eyesOn ? cam.simdWorldPosition : nil }
        // the lens is focused on what the view turns about: sharp where one looks, the far floor soft
        if let node = renderer.pointOfView, let cam = node.camera, let v = view {
            let target = v.defaultCameraController.target
            let d = simd_distance(node.simdWorldPosition, SIMD3(target.x, target.y, target.z))
            cam.focusDistance = CGFloat(max(d, 0.15))
        }
        body?.update(at: time)
        let dt = lastFrame.map { min(time - $0, 0.1) } ?? 0
        lastFrame = time
        if let w = wearing, w < outfits.count { outfits[w].update(dt: dt) }
        if Viewer.showColliders, let b = body { drawColliders(b) }
        // (a move once through goes on to the next by itself: the panel follows)
        if let m = body?.motion, m != motion { DispatchQueue.main.async { self.motion = m } }
        if turning { stage.turntable.eulerAngles.y += 0.004 }
    }
}

struct SceneView3D: UIViewRepresentable {
    let viewer: Viewer

    func makeUIView(context: Context) -> SCNView {
        let v = SCNView()
        v.scene = viewer.stage.scene
        v.pointOfView = viewer.stage.cameraNode
        v.delegate = viewer
        v.isPlaying = true
        v.rendersContinuously = true
        v.antialiasingMode = .multisampling4X
        v.preferredFramesPerSecond = 60
        v.backgroundColor = .black
        v.allowsCameraControl = true
        let c = v.defaultCameraController
        c.interactionMode = .orbitTurntable
        c.target = viewer.stage.target
        c.inertiaEnabled = true
        c.minimumVerticalAngle = -89
        c.maximumVerticalAngle = 89
        v.showsStatistics = ProcessInfo.processInfo.environment["MISHI_STATS"] != nil
        viewer.view = v
        // (for the checks: MISHI_FRAMING = how many times the framing button is pressed, two seconds in)
        if let n = ProcessInfo.processInfo.environment["MISHI_FRAMING"].flatMap({ Int($0) }) {
            DispatchQueue.main.asyncAfter(deadline: .now() + 2) { for _ in 0 ..< n { viewer.nextFraming() } }
        }
        return v
    }

    func updateUIView(_ uiView: SCNView, context: Context) {}
}

struct ViewerView: View {
    @StateObject private var viewer = Viewer()
    @State private var panel = true

    var body: some View {
        ZStack(alignment: .bottom) {
            SceneView3D(viewer: viewer).ignoresSafeArea()
            if let e = viewer.error {
                Text(e).foregroundColor(.white).padding()
            }
            if panel && ProcessInfo.processInfo.environment["MISHI_NO_PANEL"] == nil {
                VStack(spacing: 10) {
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 8) {
                            chip("站姿", on: viewer.motion == "") { viewer.play("") }
                            ForEach(Array(viewer.motions.enumerated()), id: \.offset) { i, name in
                                chip("姿势 \(i + 1)", on: viewer.motion == name) { viewer.play(name) }
                            }
                        }.padding(.horizontal, 16)
                    }
                    if !viewer.battle.isEmpty {
                        ScrollView(.horizontal, showsIndicators: false) {
                            HStack(spacing: 8) {
                                ForEach(Array(viewer.battle.enumerated()), id: \.offset) { _, move in
                                    chip(move.label, on: viewer.motion == move.name) { viewer.play(move.name) }
                                }
                            }.padding(.horizontal, 16)
                        }
                    }
                    ScrollView(.horizontal, showsIndicators: false) { HStack(spacing: 8) {
                        if !viewer.outfitNames.isEmpty {
                            chip(viewer.wearing == nil ? "穿上衣服" : "隐藏衣服", on: viewer.wearing == nil) { viewer.toggleClothes() }
                            if viewer.outfitNames.count > 1 {
                                chip("服装：" + (viewer.wearing.map { viewer.outfitNames[$0] } ?? "无"), on: false) { viewer.nextOutfit() }
                            }
                        }
                        chip(viewer.paused ? "继续" : "暂停", on: viewer.paused) { viewer.togglePause() }
                        chip("转台", on: viewer.turning) { viewer.turning.toggle() }
                        chip("注视", on: viewer.eyesOn) { viewer.eyesOn.toggle() }
                        chip("镜头：" + Viewer.framings[viewer.framing], on: viewer.framing != 0) { viewer.nextFraming() }
                        chip("灯光：" + Stage.looks[viewer.look].name, on: viewer.look != 0) { viewer.nextLook() }
                        if !viewer.outfitNames.isEmpty {
                            chip("风", on: viewer.wind) { viewer.wind.toggle(); Cloth.windOn = viewer.wind }
                        }
                        chip("出汗", on: viewer.wet) { viewer.toggleWet() }
                        chip("慢放", on: viewer.slow) { viewer.toggleSlow() }
                        chip("复位", on: false) { viewer.reset() }
                        chip("隐藏面板", on: false) { panel = false }
                    }.padding(.horizontal, 16) }
                }
                .padding(.vertical, 12)
                .frame(maxWidth: .infinity)
                .background(.ultraThinMaterial.opacity(0.85))
            }
        }
        .background(Color.black)
        .statusBarHidden(true)
        .onTapGesture(count: 2) { panel.toggle() }
    }

    private func chip(_ title: String, on: Bool, _ action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(title)
                .font(.system(size: 15, weight: .medium))
                .foregroundColor(on ? .black : .white)
                .padding(.horizontal, 14).padding(.vertical, 8)
                .background(on ? Color(red: 0.95, green: 0.55, blue: 0.36) : Color.white.opacity(0.14))
                .clipShape(Capsule())
        }
    }
}
