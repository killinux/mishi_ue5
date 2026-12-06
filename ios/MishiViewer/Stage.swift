// Where she stands: a dark studio - a floor that takes her shadow, a key light, a fill and a rim, and a painted surround the
// skin and the eyes mirror (soft boxes on a dark ground).
import SceneKit
import UIKit

final class Stage {
    let scene = SCNScene()
    let cameraNode = SCNNode()
    let turntable = SCNNode()
    let key = SCNNode()

    init() {
        scene.background.contents = UIColor(red: 0.022, green: 0.023, blue: 0.028, alpha: 1)
        scene.lightingEnvironment.contents = Stage.surround()
        scene.lightingEnvironment.intensity = 0.9

        scene.rootNode.addChildNode(turntable)
        // the floor goes into the dark of the room: no horizon
        scene.fogColor = UIColor(red: 0.022, green: 0.023, blue: 0.028, alpha: 1)
        scene.fogStartDistance = 4.5
        scene.fogEndDistance = 11
        scene.fogDensityExponent = 1.5

        // the floor: a wide disc of light that dies away into the dark of the room (no horizon line)
        let plane = SCNPlane(width: 40, height: 40)
        let fm = SCNMaterial()
        fm.lightingModel = .physicallyBased
        fm.diffuse.contents = UIColor(white: 0.055, alpha: 1)
        fm.roughness.contents = 0.5
        fm.metalness.contents = 0.0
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
                l.shadowMode = .deferred
                l.shadowMapSize = CGSize(width: 4096, height: 4096)
                l.shadowSampleCount = 16
                l.shadowRadius = 4
                l.shadowBias = 2
                l.shadowColor = UIColor(white: 0, alpha: 0.75)
                l.orthographicScale = 3
                l.zNear = 0.1
                l.zFar = 20
                l.automaticallyAdjustsShadowProjection = true
            }
            n.light = l
            n.position = at
            n.look(at: SCNVector3(0, 1.0, 0))
            scene.rootNode.addChildNode(n)
            return n
        }
        let k = light(.directional, 1150, UIColor(red: 1.0, green: 0.96, blue: 0.92, alpha: 1), at: SCNVector3(1.6, 3.0, 2.6), shadows: true)
        key.addChildNode(SCNNode())
        _ = k
        _ = light(.directional, 380, UIColor(red: 0.82, green: 0.88, blue: 1.0, alpha: 1), at: SCNVector3(-2.8, 1.4, 1.5))
        _ = light(.directional, 900, UIColor(red: 1.0, green: 0.93, blue: 0.86, alpha: 1), at: SCNVector3(-1.2, 2.4, -3.0))

        let cam = SCNCamera()
        cam.fieldOfView = 32
        cam.zNear = 0.02
        cam.zFar = 60
        cam.wantsHDR = true
        cam.wantsExposureAdaptation = false
        cam.exposureOffset = 0.0
        cam.bloomIntensity = 0.25
        cam.bloomThreshold = 0.95
        cam.bloomBlurRadius = 10
        cam.screenSpaceAmbientOcclusionIntensity = 1.2
        cam.screenSpaceAmbientOcclusionRadius = 0.06
        cam.screenSpaceAmbientOcclusionBias = 0.02
        cam.screenSpaceAmbientOcclusionDepthThreshold = 0.1
        cam.screenSpaceAmbientOcclusionNormalThreshold = 0.3
        cameraNode.camera = cam
        resetCamera()
        scene.rootNode.addChildNode(cameraNode)
    }

    var target = SCNVector3(0, 0.92, 0)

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
        cameraNode.position = SCNVector3(0.0, 1.05, 3.9)
        cameraNode.look(at: target)
    }

    /// The floor's colour: lit under her, gone at ten metres.
    static func floorPool() -> UIImage {
        let size = CGSize(width: 1024, height: 1024)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        return UIGraphicsImageRenderer(size: size, format: format).image { ctx in
            let c = ctx.cgContext
            UIColor(red: 0.022, green: 0.023, blue: 0.028, alpha: 1).setFill()
            c.fill(CGRect(origin: .zero, size: size))
            let g = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: [UIColor(white: 0.16, alpha: 1).cgColor, UIColor(white: 0.07, alpha: 1).cgColor,
                               UIColor(red: 0.022, green: 0.023, blue: 0.028, alpha: 1).cgColor] as CFArray, locations: [0, 0.45, 1])!
            c.drawRadialGradient(g, startCenter: CGPoint(x: 512, y: 512), startRadius: 0, endCenter: CGPoint(x: 512, y: 512), endRadius: 250, options: [])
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
