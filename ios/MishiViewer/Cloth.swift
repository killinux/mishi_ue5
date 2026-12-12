// The outfit's loose parts swing: skirt strips, chains, the braid - spring bones, as the game's own (DynamicBone-like).
// Each bone of a chain is a point mass: it keeps its length to the one above, falls under gravity, slows with damping and is
// pulled back a little towards where the pose has it; then each bone is turned to point at the next.  The chain's first bone
// stays on the body (it only turns); the last one gets a made-up tip so that it swings too.  Her legs push the points out
// (capsules from hip to knee to ankle), so the skirt does not go through her thighs when she bends.
import SceneKit
import simd

final class Cloth {
    private struct Point {
        let bone: Int              // the bone it is (or, for a tip, the bone it ends)
        let up: Int                // the point above it in the chain (-1: pinned on the body, it only turns)
        let tip: Bool
        let length: Float          // rest distance to the point above
        let springy: Float         // pull back to the pose, per 1/90 s
        let damping: Float
        var x = SIMD3<Float>(repeating: 0)
        var last = SIMD3<Float>(repeating: 0)
    }

    private var points: [Point] = []
    private var aim: [Int: Int] = [:]          // bone -> the point it turns to face
    private var pointOf: [Int: Int] = [:]      // bone -> its point
    private let bind: [simd_float4x4]
    private let parents: [Int]
    private var fresh = true
    private var spare: Double = 0

    // (for the checks: MISHI_CLOTH = "springy,damping,gravity" for the skirt; 0 springy = hangs free)
    private static let tune: [Float] = (ProcessInfo.processInfo.environment["MISHI_CLOTH"] ?? "").split(separator: ",").compactMap { Float($0) }

    /// What swings, and how: by name.  The skirt's strips and the loincloths are light cloth; the chains heavier and looser.
    private static func kind(_ name: String) -> (springy: Float, damping: Float)? {
        if name.hasPrefix("Skirt_Chain") { return (tune.count > 3 ? tune[3] : 0.003, 0.08) }
        if name.hasPrefix("Skirt_") { return (tune.count > 0 ? tune[0] : 0.003, tune.count > 1 ? tune[1] : 0.10) }
        if name.hasPrefix("chain_arm") { return (0.05, 0.08) }
        if name.hasPrefix("chain") { return (0.03, 0.07) }
        if name.hasPrefix("Braid") { return (0.08, 0.12) }
        if name.hasPrefix("Bone02") { return (0.06, 0.10) }        // (the chain hanging from her left hand's bracelet)
        return nil
    }

    init(bones: [String], parents: [Int], bind: [simd_float4x4]) {
        self.bind = bind
        self.parents = parents
        var children: [Int: [Int]] = [:]
        for (i, p) in parents.enumerated() where p >= 0 { children[p, default: []].append(i) }
        // a bone swings when it is of a loose kind and does not hold several strips at once (Skirt_L_00: the hip plate they hang from)
        let swings = (0 ..< bones.count).filter { Cloth.kind(bones[$0]) != nil && (children[$0]?.count ?? 0) <= 1 }
        let set = Set(swings)
        // parents before children (the export's order is the rig's: parents first - kept, but made sure of)
        func depth(_ i: Int) -> Int { parents[i] < 0 ? 0 : 1 + depth(parents[i]) }
        for i in swings.sorted(by: { depth($0) < depth($1) }) {
            let k = Cloth.kind(bones[i])!
            let p = parents[i]
            let up = set.contains(p) ? (pointOf[p] ?? -1) : -1
            let len = p >= 0 ? simd_distance(Outfit.place(bind[i]), Outfit.place(bind[p])) : 0
            pointOf[i] = points.count
            points.append(Point(bone: i, up: up, tip: false, length: len, springy: k.springy, damping: k.damping))
            if up >= 0 { aim[p] = pointOf[i] }
        }
        // the last of each chain: a tip as far beyond it as it is from the one above (its vertices hang past its joint)
        for i in swings where aim[i] == nil {
            let p = parents[i]
            let len = p >= 0 ? simd_distance(Outfit.place(bind[i]), Outfit.place(bind[p])) : 0.05
            let k = Cloth.kind(bones[i])!
            aim[i] = points.count
            points.append(Point(bone: i, up: pointOf[i]!, tip: true, length: max(len, 0.02), springy: k.springy, damping: k.damping))
        }
    }

    func reset() { fresh = true }

    /// Where the pose has a point: its bone's place; a tip, one bone length on along the line from the bone above.
    private func target(_ p: Point, _ world: [simd_float4x4]) -> SIMD3<Float> {
        let at = Outfit.place(world[p.bone])
        guard p.tip else { return at }
        let up = parents[p.bone]
        // (the direction the bone itself points in the pose: from its parent's place, carried by its own turn)
        let from = up >= 0 ? Outfit.place(world[up]) : at - SIMD3(0, 0.05, 0)
        let d = at - from
        return at + (simd_length(d) > 1e-5 ? simd_normalize(d) : SIMD3(0, -1, 0)) * p.length
    }

    /// One frame: the points moved on (in steps of 1/90 s), then the bones turned to them.  `world`: the pose, changed in place.
    func step(_ world: inout [simd_float4x4], dt: Double, body: Body) {
        let legs = body.legCapsules()
        if fresh || dt <= 0 {
            for i in points.indices { let t = target(points[i], world); points[i].x = t; points[i].last = t }
            fresh = false
        }
        // (a jump - she was put back in the middle, a new pose snapped in: start from the pose, not from a fling)
        if let p = points.first, simd_distance(p.x, target(p, world)) > 0.5 { fresh = true; return step(&world, dt: 0, body: body) }
        spare = min(spare + dt, 0.1)
        let h: Float = 1.0 / 90
        let gravity = SIMD3<Float>(0, -9.8 * (Cloth.tune.count > 2 ? Cloth.tune[2] : 1), 0) * h * h
        while spare >= Double(h) {
            spare -= Double(h)
            for i in points.indices {
                let t = target(points[i], world)
                if points[i].up < 0 && !points[i].tip {
                    points[i].last = t; points[i].x = t            // (on the body: it only turns)
                    continue
                }
                var p = points[i]
                let anchor = points[p.up].x
                var x = p.x + (p.x - p.last) * (1 - p.damping) + gravity
                x += (t - x) * p.springy
                x = anchor + Cloth.unit(x - anchor) * p.length
                for c in legs {
                    x = Cloth.pushOut(x, c.a, c.b, c.r)
                }
                x = anchor + Cloth.unit(x - anchor) * p.length
                p.last = p.x
                p.x = x
                points[i] = p
            }
        }
        // the bones turned to face their next point, the chain's top first (each one's frame carried down from the one above)
        var turned: [Int: simd_float4x4] = [:]
        for p in points where !p.tip {
            let i = p.bone, up = parents[i]
            var frame = world[i]
            if let above = turned[up] {
                frame = above * (bind[up].inverse * bind[i])
            }
            frame.columns.3 = SIMD4(p.x, 1)
            if let a = aim[i] {
                let next = points[a]
                // where the next point sits in this bone's frame as bound (a tip: one length on, along the bone's own line)
                let rest: SIMD3<Float>
                if next.tip {
                    let from = up >= 0 ? Outfit.place(turned[up] ?? world[up]) : p.x - SIMD3(0, 0.05, 0)
                    rest = Cloth.unit(Outfit.place(frame) - from)
                } else {
                    rest = Cloth.unit(Outfit.m3(frame) * Outfit.place(bind[i].inverse * bind[next.bone]))
                }
                let now = Cloth.unit(next.x - p.x)
                let q = simd_quatf(from: rest, to: now)
                let r = simd_float3x3(q) * Outfit.m3(frame)
                frame = Outfit.compose(r, p.x)
            }
            turned[i] = frame
            world[i] = frame
        }
    }

    private static func unit(_ v: SIMD3<Float>) -> SIMD3<Float> {
        let l = simd_length(v)
        return l > 1e-6 ? v / l : SIMD3(0, -1, 0)
    }

    /// A point out of a capsule (segment a-b, radius r).
    private static func pushOut(_ x: SIMD3<Float>, _ a: SIMD3<Float>, _ b: SIMD3<Float>, _ r: Float) -> SIMD3<Float> {
        let ab = b - a
        let t = max(0, min(1, simd_dot(x - a, ab) / max(simd_dot(ab, ab), 1e-6)))
        let c = a + ab * t
        let d = x - c
        let l = simd_length(d)
        return l < r ? c + (l > 1e-5 ? d / l : SIMD3(0, 0, 1)) * r : x
    }
}
