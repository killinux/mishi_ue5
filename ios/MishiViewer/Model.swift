// The body and its motion as ios/tools/export_model.py writes them: model.json (what is where) + model.bin (the numbers).
import Foundation
import simd

struct ModelFile: Decodable {
    struct Part: Decodable { let material: String; let indices: Int; let offset: Int }
    struct Mesh: Decodable {
        let name: String
        let vertices: Int
        let positions: Int, normals: Int, tangents: Int, uvs: Int, bone_indices: Int, bone_weights: Int
        let parts: [Part]
    }
    struct Clip: Decodable { let name: String; let frames: Int; let offset: Int }
    struct Motion: Decodable { let name: String; let clip: String?; let loop: Bool; let next: String?; let label: String? }
    let fps: Int
    let bones: [String]
    let parents: [Int]
    let inverse_bind: Int
    let meshes: [Mesh]
    let clips: [Clip]
    let parts: [Motion]
    let bounds: [[Float]]
}

final class Model {
    let file: ModelFile
    let data: Data
    let folder: URL

    init() throws {
        guard let dir = Bundle.main.url(forResource: "Assets", withExtension: nil) else {
            throw NSError(domain: "Mishi", code: 1, userInfo: [NSLocalizedDescriptionKey: "no Assets folder in the app"])
        }
        folder = dir
        file = try JSONDecoder().decode(ModelFile.self, from: Data(contentsOf: dir.appendingPathComponent("model.json")))
        data = try Data(contentsOf: dir.appendingPathComponent("model.bin"), options: .alwaysMapped)
    }

    func slice(_ offset: Int, _ bytes: Int) -> Data { data.subdata(in: offset ..< offset + bytes) }

    func floats(_ offset: Int, _ count: Int) -> [Float] {
        data.withUnsafeBytes { raw in
            Array(UnsafeBufferPointer(start: raw.baseAddress!.advanced(by: offset).assumingMemoryBound(to: Float.self), count: count))
        }
    }

    func texture(_ name: String) -> URL? {
        let url = folder.appendingPathComponent(name + ".png")
        return FileManager.default.fileExists(atPath: url.path) ? url : nil
    }

    var inverseBind: [simd_float4x4] {
        let f = floats(file.inverse_bind, file.bones.count * 16)
        return (0 ..< file.bones.count).map { i in
            let b = i * 16
            return simd_float4x4(SIMD4(f[b], f[b + 1], f[b + 2], f[b + 3]), SIMD4(f[b + 4], f[b + 5], f[b + 6], f[b + 7]),
                                 SIMD4(f[b + 8], f[b + 9], f[b + 10], f[b + 11]), SIMD4(f[b + 12], f[b + 13], f[b + 14], f[b + 15]))
        }
    }
}
