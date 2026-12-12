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
        var limit: Float = .pi     // how far it may turn from where the pose has it (set once the chain is known)
        var windy: Float = 1       // how much the breeze moves it (chains: a little)
        var light: Float = 1       // how much of gravity it feels (thin cloth floats: less; chains: all)
        var phase: Float = 0       // its own place in the breeze's ripples (strip and depth: waves run down each strip)
        var depth: Float = 0       // 0 at the chain's top .. 1 at its tip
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
        // (the pull back to the pose is a fraction of the distance per 1/90 s step, gravity only g h^2 = 1.2 mm a step: 0.003 held
        // a strip 40 cm off hanging - in 姿势 2 slanted with her hips, 35 - 46 degrees off the vertical, as if gravity pulled
        // sideways.  A tenth of that: the strips hang.)
        if name.hasPrefix("Skirt_Chain") { return (tune.count > 3 ? tune[3] : 0.0003, 0.08) }
        // The front and back flaps: two bones each, too few to bend over her buttock - free, a stiff board that either cut
        // into it or, pushed out, stood off it.  They are made to lie on her as made, and only stir.
        // (they may stir more since a point is kept no deeper in her than as made - pushOut's asMade)
        if name.hasPrefix("Skirt_M") { return (tune.count > 4 ? tune[4] : 0.01, 0.06) }
        if name.hasPrefix("Skirt_") { return (tune.count > 0 ? tune[0] : 0.0003, tune.count > 1 ? tune[1] : 0.05) }
        if name.hasPrefix("chain_arm") { return (0.05, 0.08) }
        if name.hasPrefix("Braid") { return (0.08, 0.12) }
        if name.hasPrefix("Bone02") { return (0.06, 0.10) }        // (the chain hanging from her left hand's bracelet)
        return nil
    }

    private let names: [String]
    private static let log = ProcessInfo.processInfo.environment["MISHI_CLOTHLOG"] != nil
    private var logClock: Double = 0
    var clipName = ""

    init(bones: [String], parents: [Int], bind: [simd_float4x4]) {
        self.names = bones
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
        for i in points.indices where !bones[points[i].bone].hasPrefix("Skirt_") || bones[points[i].bone].hasPrefix("Skirt_Chain") {
            points[i].windy = 0.25
        }
        // thin cloth: 70 % of gravity (the air holds it up a little; MISHI_LIGHT), and each point its own phase in the ripples
        let light = (ProcessInfo.processInfo.environment["MISHI_LIGHT"]).flatMap { Float($0) } ?? 0.7
        for i in points.indices where points[i].windy == 1 { points[i].light = light }
        var chainNo = 0
        for i in points.indices where points[i].up < 0 {
            var j = i, d: Float = 0
            while true {
                points[j].phase = Float(chainNo) * 1.7 + d * 0.9
                d += 1
                guard let n = points.indices.first(where: { points[$0].up == j }) else { break }
                j = n
            }
            chainNo += 1
        }
        // the strips' neighbours: chains of the same side whose tops are near each other, linked depth by depth
        var chains: [[Int]] = []
        for i in points.indices where points[i].up < 0 {
            var c = [i], j = i
            while let n = points.indices.first(where: { points[$0].up == j }) { c.append(n); j = n }
            chains.append(c)
        }
        let cloth = chains.filter { let n = bones[points[$0[0]].bone]; return n.hasPrefix("Skirt_") && !n.hasPrefix("Skirt_Chain") && !n.hasPrefix("Skirt_M") }
        for (x, a) in cloth.enumerated() {
            for b in cloth[(x + 1)...] {
                let na = bones[points[a[0]].bone], nb = bones[points[b[0]].bone]
                guard na.contains("_L_") == nb.contains("_L_") else { continue }
                guard simd_distance(Outfit.place(bind[points[a[0]].bone]), Outfit.place(bind[points[b[0]].bone])) < 0.2 else { continue }
                // (depth by depth from the tips up: the chains are of different lengths, their hems hang together)
                for k in 1 ..< min(a.count, b.count) { links.append((a[a.count - k], b[b.count - k], 0)) }
            }
        }
        // each point's place along its chain, 0 at the top .. 1 at the tip, for its angle limit
        var depthOf = [Int](repeating: 0, count: points.count)
        for i in points.indices where points[i].up >= 0 { depthOf[i] = depthOf[points[i].up] + 1 }
        for i in points.indices where points[i].tip {
            let n = Float(max(depthOf[i], 1))
            var j = i
            while j >= 0 {
                let t = Float(depthOf[j]) / n
                points[j].limit = Cloth.limits.root + (Cloth.limits.tip - Cloth.limits.root) * t
                points[j].depth = t
                j = points[j].up
            }
        }
    }

    func reset() { fresh = true; hipsBefore = nil }

    /// Angle limits along a chain (radians): its top may turn this far from the pose, its tip that far - the Windows springs'
    /// limit_root 30, limit_tip 80.  Without them a spin or a leap turned the strips' tips up to 165 degrees from hanging down:
    /// the skirt flew up over her waist.  MISHI_LIMIT = "root,tip" in degrees for the checks.
    private static let limits: (root: Float, tip: Float) = {
        let v = (ProcessInfo.processInfo.environment["MISHI_LIMIT"] ?? "30,80").split(separator: ",").compactMap { Float($0) }
        return (v.count > 0 ? v[0] * .pi / 180 : .pi / 6, v.count > 1 ? v[1] * .pi / 180 : 80 * .pi / 180)
    }()
    /// How much of her own going about (the hips' move and turn each frame) the cloth is carried along with, rather than
    /// left behind to swing - the Windows springs' inertia 0.5; a little more here, the clips' root motion being put back in the
    /// middle each frame too.  MISHI_FOLLOW for the checks.
    private static let follow: Float = (ProcessInfo.processInfo.environment["MISHI_FOLLOW"]).flatMap { Float($0) } ?? 0.3
    private var hipsBefore: simd_float4x4?

    /// A breeze, as the Windows version gives this outfit (slice.json springs.wind: gusts every 3.4 s): the skirt never quite
    /// still.  The "风" switch on the panel.
    static var windOn = true
    /// How strongly the cloth flutters in the breeze, m/s^2 at the hem (MISHI_FLUTTER).
    private static let flutterAmount: Float = (ProcessInfo.processInfo.environment["MISHI_FLUTTER"]).flatMap { Float($0) } ?? 3.0
    private static let noCollide = ProcessInfo.processInfo.environment["MISHI_NOCOLLIDE"] != nil
    private static let noLinks = ProcessInfo.processInfo.environment["MISHI_NOLINKS"] != nil
    private static let windDir = simd_normalize(SIMD3<Float>(-0.5, 0, -0.85))
    private var windClock: Double = 0

    /// The skirt's strips side by side, held to each other point by point (stretch only: cloth folds, it does not stretch) -
    /// so the three strips of a side move as one piece of cloth, not three ropes.
    private var links: [(a: Int, b: Int, rest: Float)] = []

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
        let legs = Cloth.noCollide ? [] : body.colliders()
        let radius: Float = 0.012                  // (a point's own size, as the Windows springs have it)
        if fresh || dt <= 0 {
            for i in points.indices { let t = target(points[i], world); points[i].x = t; points[i].last = t }
            for k in links.indices { links[k].rest = simd_distance(points[links[k].a].x, points[links[k].b].x) }
            fresh = false
        }
        // (a jump - she was put back in the middle, a new pose snapped in: start from the pose, not from a fling)
        if let p = points.first, simd_distance(p.x, target(p, world)) > 0.5 { fresh = true; return step(&world, dt: 0, body: body) }
        // carried along with her: the hips' move since the last frame, part of it given to the points as they are
        if let hips = body.place(matrix: "Bip001 Pelvis") {
            if let before = hipsBefore {
                let move = hips * before.inverse
                for i in points.indices {
                    let x = simd_make_float3(move * SIMD4(points[i].x, 1)), l = simd_make_float3(move * SIMD4(points[i].last, 1))
                    points[i].x = simd_mix(points[i].x, x, SIMD3(repeating: Cloth.follow))
                    points[i].last = simd_mix(points[i].last, l, SIMD3(repeating: Cloth.follow))
                }
            }
            hipsBefore = hips
        }
        spare = min(spare + dt, 0.1)
        let h: Float = 1.0 / 90
        let gravity = SIMD3<Float>(0, -9.8 * (Cloth.tune.count > 2 ? Cloth.tune[2] : 1), 0) * h * h
        // (the ripples go across the breeze: sideways and up-down, as cloth flutters)
        let across = simd_normalize(simd_cross(Cloth.windDir, SIMD3<Float>(0, 1, 0)))
        while spare >= Double(h) {
            spare -= Double(h)
            windClock += Double(h)
            var wind = SIMD3<Float>(repeating: 0)
            if Cloth.windOn {
                let w = Float(windClock) * 2 * .pi / 3.4
                let gust = 0.55 + 0.35 * sin(w) + 0.15 * sin(w * 2.7 + 1.3)
                wind = Cloth.windDir * (2.2 * gust) * h * h
            }
            for i in points.indices {
                let t = target(points[i], world)
                if points[i].up < 0 && !points[i].tip {
                    points[i].last = t; points[i].x = t            // (on the body: it only turns)
                    continue
                }
                var p = points[i]
                let anchor = points[p.up].x
                var flutter = SIMD3<Float>(repeating: 0)
                if Cloth.windOn && p.windy > 0 {
                    // a wave down the strip: a point's push turns with the time and its own phase, more towards the hem
                    let w = Float(windClock) * 2 * .pi
                    let k = (0.35 + 0.65 * p.depth) * p.windy * Cloth.flutterAmount
                    flutter = (across * sin(w * 0.9 + p.phase) * 1.0 + Cloth.windDir * sin(w * 1.3 + p.phase * 1.4) * 0.6
                               + SIMD3<Float>(0, 1, 0) * sin(w * 0.7 + p.phase * 0.6) * 0.5) * (k * h * h)
                }
                var x = p.x + (p.x - p.last) * (1 - p.damping) + gravity * p.light + wind * p.windy + flutter
                x += (t - x) * p.springy
                x = anchor + Cloth.unit(x - anchor) * p.length
                // (no deeper into her than the cloth is as made: the back flap lies on her buttock, within its ball - pushed out
                // to the ball's edge it was levered up off her, the buttock bare in 姿势 2)
                let tUp = target(points[p.up], world)
                for c in legs {
                    x = Cloth.pushOut(x, c.a, c.b, c.ra + radius, c.rb + radius, asMade: t)
                }
                x = anchor + Cloth.unit(x - anchor) * p.length
                x = anchor + Cloth.limit(x - anchor, t - target(points[p.up], world), p.limit) * p.length
                // The cloth between two points is a straight piece: a point outside her buttock with the one above it fixed at the
                // waist still let the piece between them cut through it (seen from behind as she bent over: the buttock out
                // through the back flap).  Along the piece, wherever it is inside, the lower point is swung out about the upper.
                for _ in 0 ..< 3 {
                    var moved = false
                    for f: Float in [0.25, 0.5, 0.75] {
                        let q = anchor + (x - anchor) * f
                        let made = tUp + (t - tUp) * f
                        for c in legs {
                            let out = Cloth.pushOut(q, c.a, c.b, c.ra + radius, c.rb + radius, asMade: made)
                            if out != q { x += (out - q) / f; moved = true }
                        }
                    }
                    x = anchor + Cloth.unit(x - anchor) * p.length
                    if !moved { break }
                    // (out of her, but not past the limit: a strip pushed out by her buttock stays a strip, not a flag)
                    x = anchor + Cloth.limit(x - anchor, t - tUp, p.limit + 0.35) * p.length
                }
                p.last = p.x
                p.x = x
                points[i] = p
            }
            // the strips held to each other (where stretched apart), then each point back at its length below the one above
            if !links.isEmpty && !Cloth.noLinks {
                for (a, b, rest) in links {
                    let d = points[b].x - points[a].x
                    let l = simd_length(d)
                    guard l > rest * 1.05, l > 1e-5 else { continue }
                    let fix = d * ((l - rest * 1.05) / l) * 0.5
                    let pa = points[a].up >= 0, pb = points[b].up >= 0
                    if pa { points[a].x += pb ? fix : fix * 2 }
                    if pb { points[b].x -= pa ? fix : fix * 2 }
                }
                for i in points.indices where points[i].up >= 0 {
                    let anchor = points[points[i].up].x
                    points[i].x = anchor + Cloth.unit(points[i].x - anchor) * points[i].length
                }
            }
        }
        if Cloth.log && !links.isEmpty && logClock == 0 { print("MishiCloth links \(links.count)") }
        if Cloth.log {
            logClock += dt
            if logClock >= 0.25 {
                logClock = 0
                // (each chain's tip: how far it is from hanging straight down from the chain's top, in degrees, and from where
                // the pose has it)
                var line = ""
                for p in points where p.tip {
                    var top = p.up
                    while points[top].up >= 0 { top = points[top].up }
                    let d = p.x - points[top].x
                    let fromDown = acos(max(-1, min(1, -d.y / max(simd_length(d), 1e-5)))) * 180 / .pi
                    let off = simd_distance(p.x, target(p, world))
                    line += String(format: " %@=%.0f/%.0fcm", names[p.bone], fromDown, off * 100)
                }
                print("MishiCloth \(clipName)" + line)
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

    /// The direction of v, kept within `limit` of the arc from the pose's direction w down to straight down: hanging is always
    /// allowed, only turning away from both - up, out - is held back.  (Held to the pose's direction alone, a skirt on a woman
    /// bent over stayed slanted with her hips, 35 - 46 degrees off the vertical in 姿势 2: as if gravity pulled the wrong way.)
    private static func limit(_ v: SIMD3<Float>, _ w: SIMD3<Float>, _ limit: Float) -> SIMD3<Float> {
        let a = unit(v), b = unit(w), down = SIMD3<Float>(0, -1, 0)
        // the nearest direction on the arc b .. down
        var best = b, bestDot = simd_dot(a, b)
        let arc = acos(max(-1, min(1, simd_dot(b, down))))
        if arc > 1e-3 {
            for k in 1 ... 8 {
                let c = simd_slerp(simd_quatf(angle: 0, axis: SIMD3(0, 1, 0)), simd_quatf(from: b, to: down), Float(k) / 8)
                let d = simd_act(c, b)
                let dot = simd_dot(a, d)
                if dot > bestDot { bestDot = dot; best = d }
            }
        }
        let angle = acos(max(-1, min(1, bestDot)))
        guard angle > limit else { return a }
        let axis = simd_cross(best, a)
        guard simd_length(axis) > 1e-5 else { return best }
        return simd_act(simd_quatf(angle: limit, axis: simd_normalize(axis)), best)
    }

    private static func unit(_ v: SIMD3<Float>) -> SIMD3<Float> {
        let l = simd_length(v)
        return l > 1e-6 ? v / l : SIMD3(0, -1, 0)
    }

    /// A point out of a tapered capsule (segment a-b, radius ra at a, rb at b; a sphere when a == b).
    /// `asMade`: where the pose has this bit of cloth - it may be as deep in as that, not deeper.
    private static func pushOut(_ x: SIMD3<Float>, _ a: SIMD3<Float>, _ b: SIMD3<Float>, _ ra: Float, _ rb: Float,
                                asMade: SIMD3<Float>? = nil) -> SIMD3<Float> {
        let ab = b - a
        let t = max(0, min(1, simd_dot(x - a, ab) / max(simd_dot(ab, ab), 1e-6)))
        var r = ra + (rb - ra) * t
        if let m = asMade {
            let tm = max(0, min(1, simd_dot(m - a, ab) / max(simd_dot(ab, ab), 1e-6)))
            r = min(r, simd_distance(m, a + ab * tm))
        }
        let c = a + ab * t
        let d = x - c
        let l = simd_length(d)
        return l < r ? c + (l > 1e-5 ? d / l : SIMD3(0, 0, 1)) * r : x
    }
}
