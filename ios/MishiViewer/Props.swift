// What she touches: the table the poses lean on (the game's room is not here, so one is built where her hand rests).
import SceneKit
import UIKit

enum Props {
    /// (for the checks: MISHI_TABLE = "top,edge" - the top's height and its near edge, metres, in her clips' space)
    static let fit: [Float] = (ProcessInfo.processInfo.environment["MISHI_TABLE"] ?? "0.725,0.44").split(separator: ",").compactMap { Float($0) }

    /// A glass table with a thin dark metal frame: in every clip her left hand rests flat at (0.12, 0.745, 0.575) - measured
    /// from the clips - so the top is just under the palm, and its near edge clears her thighs and chest when she bends over it.
    /// Glass, not wood: the camera mostly looks at her from in front, through the table.
    static func table() -> SCNNode {
        let top = CGFloat(fit.count > 0 ? fit[0] : 0.725), edge = CGFloat(fit.count > 1 ? fit[1] : 0.44)
        let width: CGFloat = 1.3, depth: CGFloat = 0.8, slab: CGFloat = 0.018, rail: CGFloat = 0.022
        let cx: CGFloat = 0.08, cz = edge + depth / 2
        let node = SCNNode()
        node.name = "table"

        let glass = SCNMaterial()
        glass.lightingModel = .physicallyBased
        // (the colour's alpha is how much of it covers what is behind; the light's highlights ride on top)
        glass.diffuse.contents = UIColor(red: 0.55, green: 0.70, blue: 0.70, alpha: 0.10)
        glass.metalness.contents = 0.0
        glass.roughness.contents = 0.05
        glass.transparencyMode = .aOne
        glass.blendMode = .alpha
        glass.isDoubleSided = false
        glass.writesToDepthBuffer = false
        let pane = SCNBox(width: width, height: slab, length: depth, chamferRadius: 0.004)
        pane.materials = [glass]
        let paneNode = SCNNode(geometry: pane)
        paneNode.position = SCNVector3(cx, top - slab / 2, cz)
        paneNode.castsShadow = false
        paneNode.renderingOrder = 20
        node.addChildNode(paneNode)

        let metal = SCNMaterial()
        metal.lightingModel = .physicallyBased
        metal.diffuse.contents = UIColor(white: 0.10, alpha: 1)
        metal.metalness.contents = 0.9
        metal.roughness.contents = 0.32
        func bar(_ w: CGFloat, _ h: CGFloat, _ l: CGFloat, _ x: CGFloat, _ y: CGFloat, _ z: CGFloat) {
            let b = SCNBox(width: w, height: h, length: l, chamferRadius: min(w, h, l) * 0.3)
            b.materials = [metal]
            let n = SCNNode(geometry: b)
            n.position = SCNVector3(x, y, z)
            node.addChildNode(n)
        }
        let under = top - slab - rail / 2
        // the frame under the glass, and four legs at its corners
        bar(width, rail, rail, cx, under, edge + rail / 2)
        bar(width, rail, rail, cx, under, edge + depth - rail / 2)
        bar(rail, rail, depth, cx - width / 2 + rail / 2, under, cz)
        bar(rail, rail, depth, cx + width / 2 - rail / 2, under, cz)
        let legH = top - slab
        for sx in [-1.0, 1.0] as [CGFloat] {
            for z in [edge + rail / 2, edge + depth - rail / 2] {
                bar(rail, legH, rail, cx + sx * (width / 2 - rail / 2), legH / 2, z)
            }
        }
        return node
    }
}
