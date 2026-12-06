// Where she stands: a dark studio - a floor that takes her shadow, a key light, a fill and a rim, and a painted surround the
// skin and the eyes mirror (soft boxes on a dark ground).
import SceneKit
import UIKit

final class Stage {
    /// Towards the key lamp (world), for the skin's own terminator.
    static let keyDirection: SCNVector3 = {
        let v = simd_normalize(SIMD3<Float>(2.4, 2.9 - 1.0, 2.4))
        return SCNVector3(v.x, v.y, v.z)
    }()

    let scene = SCNScene()
    let cameraNode = SCNNode()
    let turntable = SCNNode()
    private var lamps: [SCNNode] = []
    private let floorMaterial = SCNMaterial()

    /// The looks: the lamps' strengths and colours (key, fill, two rims), the surround's strength, the room's colour.
    struct Look {
        let name: String
        let lumens: [CGFloat]
        let colors: [UIColor]
        let surround: CGFloat
        let room: UIColor
        let exposure: CGFloat
    }
    static let looks: [Look] = [
        Look(name: "影棚", lumens: [1400, 260, 950, 520],
             colors: [UIColor(red: 1.0, green: 0.975, blue: 0.95, alpha: 1), UIColor(red: 0.80, green: 0.87, blue: 1.0, alpha: 1),
                      UIColor(red: 1.0, green: 0.94, blue: 0.88, alpha: 1), UIColor(red: 0.86, green: 0.90, blue: 1.0, alpha: 1)],
             surround: 0.62, room: UIColor(red: 0.030, green: 0.031, blue: 0.036, alpha: 1), exposure: -0.25),
        Look(name: "明亮", lumens: [1100, 620, 500, 400],
             colors: [.white, UIColor(red: 0.95, green: 0.97, blue: 1.0, alpha: 1), .white, .white],
             surround: 1.25, room: UIColor(red: 0.42, green: 0.43, blue: 0.46, alpha: 1), exposure: -0.1),
        Look(name: "暖光", lumens: [1500, 120, 1300, 300],
             colors: [UIColor(red: 1.0, green: 0.82, blue: 0.62, alpha: 1), UIColor(red: 0.55, green: 0.62, blue: 0.95, alpha: 1),
                      UIColor(red: 1.0, green: 0.66, blue: 0.40, alpha: 1), UIColor(red: 0.60, green: 0.66, blue: 1.0, alpha: 1)],
             surround: 0.38, room: UIColor(red: 0.045, green: 0.030, blue: 0.026, alpha: 1), exposure: -0.2),
        Look(name: "逆光", lumens: [260, 140, 2200, 1800],
             colors: [UIColor(red: 0.85, green: 0.90, blue: 1.0, alpha: 1), UIColor(red: 0.80, green: 0.87, blue: 1.0, alpha: 1),
                      UIColor(red: 1.0, green: 0.95, blue: 0.90, alpha: 1), UIColor(red: 0.90, green: 0.94, blue: 1.0, alpha: 1)],
             surround: 0.28, room: UIColor(red: 0.012, green: 0.013, blue: 0.018, alpha: 1), exposure: -0.1),
    ]

    func setLook(_ index: Int) {
        let look = Stage.looks[index % Stage.looks.count]
        for (i, n) in lamps.enumerated() {
            n.light?.intensity = look.lumens[i]
            n.light?.color = look.colors[i]
        }
        scene.lightingEnvironment.intensity = look.surround
        scene.background.contents = look.room
        scene.fogColor = look.room
        // (a lit room has a lit floor; a dark one the pool of light under her)
        floorMaterial.diffuse.contents = look.surround > 1.0 ? UIColor(white: 0.5, alpha: 1) as Any : Stage.floorPool().cgImage as Any
        cameraNode.camera?.exposureOffset = look.exposure
    }


    init() {
        scene.background.contents = UIColor(red: 0.030, green: 0.031, blue: 0.036, alpha: 1)
        scene.lightingEnvironment.contents = Stage.surround()
        scene.lightingEnvironment.intensity = 0.62

        scene.rootNode.addChildNode(turntable)
        // the floor goes into the dark of the room: no horizon
        scene.fogColor = UIColor(red: 0.030, green: 0.031, blue: 0.036, alpha: 1)
        scene.fogStartDistance = 3.2
        scene.fogEndDistance = 9
        scene.fogDensityExponent = 1.0

        // the floor: a wide disc of light that dies away into the dark of the room (no horizon line)
        let plane = SCNPlane(width: 40, height: 40)
        let fm = floorMaterial
        fm.lightingModel = .lambert          // (lit by the lamps only: the surround does not wash it grey)
        fm.diffuse.contents = Stage.floorPool().cgImage
        plane.materials = [fm]
        let floorNode = SCNNode(geometry: plane)
        floorNode.eulerAngles.x = -.pi / 2
        floorNode.castsShadow = false
        scene.rootNode.addChildNode(floorNode)

        func light(_ type: SCNLight.LightType, _ lumens: CGFloat, _ color: UIColor, at: SCNVector3, shadows: Bool = false) -> SCNNode {
            let n = SCNNode()
            let l = SCNLight()
            l.type = type
            l.intensity = lumens
            l.color = color
            if shadows {
                l.castsShadow = true
                l.shadowMode = .forward
                l.shadowMapSize = CGSize(width: 4096, height: 4096)
                l.shadowSampleCount = 24
                l.shadowRadius = 5
                l.shadowBias = 1.5
                l.shadowColor = UIColor(white: 0, alpha: 0.7)
                l.automaticallyAdjustsShadowProjection = false
                l.orthographicScale = 2.6
                l.zNear = 0.5
                l.zFar = 12
            }
            n.light = l
            n.position = at
            n.look(at: SCNVector3(0, 1.0, 0))
            scene.rootNode.addChildNode(n)
            return n
        }
        lamps = [light(.directional, 1400, .white, at: SCNVector3(2.4, 2.9, 2.4), shadows: true),
                 light(.directional, 260, .white, at: SCNVector3(-3.0, 1.2, 1.8)),
                 light(.directional, 950, .white, at: SCNVector3(-2.2, 2.3, -2.8)),
                 light(.directional, 520, .white, at: SCNVector3(2.6, 1.8, -2.6))]
        setLook(0)

        let cam = SCNCamera()
        cam.fieldOfView = 32
        cam.zNear = 0.02
        cam.zFar = 60
        cam.wantsHDR = true
        cam.wantsExposureAdaptation = false
        cam.exposureOffset = -0.25
        cam.contrast = 0.18
        cam.saturation = 0.98
        cam.vignettingIntensity = 0.35
        cam.vignettingPower = 1.2
        cam.bloomIntensity = 0.25
        cam.bloomThreshold = 0.95
        cam.bloomBlurRadius = 10
        cam.screenSpaceAmbientOcclusionIntensity = 1.2
        cam.screenSpaceAmbientOcclusionRadius = 0.06
        cam.screenSpaceAmbientOcclusionBias = 0.02
        cam.screenSpaceAmbientOcclusionDepthThreshold = 0.1
        cam.screenSpaceAmbientOcclusionNormalThreshold = 0.3
        cam.wantsDepthOfField = true
        cam.fStop = 2.2
        cam.focalLength = 42          // (24 mm of sensor at 32 degrees)
        cam.sensorHeight = 24
        cam.apertureBladeCount = 7
        cam.focalBlurSampleCount = 25
        cam.focusDistance = 4.3
        cam.fieldOfView = 32
        cameraNode.camera = cam
        resetCamera()
        scene.rootNode.addChildNode(cameraNode)
    }

    var target = SCNVector3(0, 0.78, 0)

    func resetCamera() {
        // (for the checks: MISHI_CAM = "x,y,z,tx,ty,tz[,fov]")
        if let s = ProcessInfo.processInfo.environment["MISHI_CAM"] {
            let v = s.split(separator: ",").compactMap { Float($0) }
            if v.count >= 6 {
                cameraNode.position = SCNVector3(v[0], v[1], v[2])
                target = SCNVector3(v[3], v[4], v[5])
                cameraNode.look(at: target)
                if v.count > 6 { cameraNode.camera?.fieldOfView = CGFloat(v[6]) }
                return
            }
        }
        cameraNode.camera?.fieldOfView = 32
        cameraNode.position = SCNVector3(0.0, 0.95, 4.3)
        cameraNode.look(at: target)
    }

    /// The floor's colour: lit under her, gone at ten metres.
    static func floorPool() -> UIImage {
        let size = CGSize(width: 1024, height: 1024)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        return UIGraphicsImageRenderer(size: size, format: format).image { ctx in
            let c = ctx.cgContext
            UIColor(red: 0.05, green: 0.05, blue: 0.06, alpha: 1).setFill()
            c.fill(CGRect(origin: .zero, size: size))
            let g = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: [UIColor(white: 0.62, alpha: 1).cgColor, UIColor(white: 0.30, alpha: 1).cgColor,
                               UIColor(red: 0.05, green: 0.05, blue: 0.06, alpha: 1).cgColor] as CFArray, locations: [0, 0.4, 1])!
            c.drawRadialGradient(g, startCenter: CGPoint(x: 512, y: 512), startRadius: 0, endCenter: CGPoint(x: 512, y: 512), endRadius: 150, options: [])
        }
    }

    /// The far wall: a dark, cool gradient with a lighter pool behind her.
    static func backdrop() -> UIImage {
        let size = CGSize(width: 1024, height: 1024)
        return UIGraphicsImageRenderer(size: size).image { ctx in
            let c = ctx.cgContext
            let space = CGColorSpaceCreateDeviceRGB()
            let colors = [UIColor(red: 0.20, green: 0.21, blue: 0.24, alpha: 1).cgColor, UIColor(red: 0.035, green: 0.037, blue: 0.045, alpha: 1).cgColor] as CFArray
            let g = CGGradient(colorsSpace: space, colors: colors, locations: [0, 1])!
            c.drawRadialGradient(g, startCenter: CGPoint(x: 512, y: 470), startRadius: 0, endCenter: CGPoint(x: 512, y: 512), endRadius: 760,
                                 options: [.drawsAfterEndLocation])
        }
    }

    /// What the skin mirrors (an equirectangular picture): a dark room, a big soft box in front above, strips at the sides and
    /// behind, a warm floor.
    static func surround() -> UIImage {
        let size = CGSize(width: 2048, height: 1024)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        return UIGraphicsImageRenderer(size: size, format: format).image { ctx in
            let c = ctx.cgContext
            let space = CGColorSpaceCreateDeviceRGB()
            // the room: lighter above, darker below
            let room = CGGradient(colorsSpace: space, colors: [UIColor(white: 0.34, alpha: 1).cgColor, UIColor(white: 0.16, alpha: 1).cgColor,
                                                              UIColor(red: 0.13, green: 0.11, blue: 0.10, alpha: 1).cgColor] as CFArray, locations: [0, 0.55, 1])!
            c.drawLinearGradient(room, start: .zero, end: CGPoint(x: 0, y: size.height), options: [])
            func box(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ color: UIColor) {
                let g = CGGradient(colorsSpace: space, colors: [color.cgColor, color.withAlphaComponent(0).cgColor] as CFArray, locations: [0.35, 1])!
                c.saveGState()
                c.translateBy(x: x, y: y)
                c.scaleBy(x: w, y: h)
                c.drawRadialGradient(g, startCenter: .zero, startRadius: 0, endCenter: .zero, endRadius: 1, options: [])
                c.restoreGState()
            }
            // (x: 0 .. 2048 round the horizon, the middle is straight ahead of her; y: 0 the zenith)
            box(1180, 300, 300, 190, UIColor(red: 1.0, green: 0.97, blue: 0.93, alpha: 1))       // the key box, front right, above
            box(700, 420, 170, 240, UIColor(red: 0.62, green: 0.70, blue: 0.86, alpha: 1))       // the fill, front left
            box(120, 360, 120, 300, UIColor(red: 1.0, green: 0.92, blue: 0.84, alpha: 1))        // a strip behind, left
            box(1930, 360, 120, 300, UIColor(red: 1.0, green: 0.92, blue: 0.84, alpha: 1))       // ... and right
            box(1024, 60, 520, 90, UIColor(white: 0.75, alpha: 1))                               // overhead
        }
    }
}
