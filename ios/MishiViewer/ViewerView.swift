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
    @Published var error: String?
    weak var view: SCNView?

    override init() {
        super.init()
        do {
            let model = try Model()
            let b = Body(model: model, materials: Materials.all(model))
            stage.turntable.addChildNode(b.root)
            body = b
            motions = b.motions.filter { $0.loop }.map { $0.name }
            if let asked = ProcessInfo.processInfo.environment["MISHI_MOTION"] { play(asked) }
        } catch {
            self.error = "\(error.localizedDescription)"
        }
    }

    func play(_ name: String) {
        motion = name
        body?.play(name)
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
        viewer.view = v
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
                    HStack(spacing: 8) {
                        chip(viewer.paused ? "继续" : "暂停", on: viewer.paused) { viewer.togglePause() }
                        chip("转台", on: viewer.turning) { viewer.turning.toggle() }
                        chip("注视", on: viewer.eyesOn) { viewer.eyesOn.toggle() }
                        chip("复位", on: false) { viewer.reset() }
                        chip("隐藏面板", on: false) { panel = false }
                    }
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
