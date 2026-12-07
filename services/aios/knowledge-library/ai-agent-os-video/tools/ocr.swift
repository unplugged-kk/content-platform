// Apple Vision OCR for screenshots. Build: swiftc -O ocr.swift -o ocr
// Usage: ./ocr <image> [more images...]   -> one JSON object per line on stdout
import Foundation
import Vision
import AppKit

struct Line: Codable {
    let text: String
    let confidence: Float
    let x: Double
    let y: Double
    let w: Double
    let h: Double
}

func ocr(_ path: String) -> [String: Any] {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        return ["file": path, "error": "unreadable"]
    }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    request.recognitionLanguages = ["en-US"]
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do {
        try handler.perform([request])
    } catch {
        return ["file": path, "error": "vision-failed"]
    }
    let observations = (request.results ?? []).compactMap { $0 as? VNRecognizedTextObservation }
    var lines: [Line] = []
    for obs in observations {
        guard let candidate = obs.topCandidates(1).first else { continue }
        let bb = obs.boundingBox
        lines.append(Line(text: candidate.string,
                          confidence: candidate.confidence,
                          x: Double(bb.origin.x),
                          y: Double(1.0 - bb.origin.y - bb.size.height),
                          w: Double(bb.size.width),
                          h: Double(bb.size.height)))
    }
    lines.sort { $0.y == $1.y ? $0.x < $1.x : $0.y < $1.y }
    return ["file": path, "lines": lines.map { ["text": $0.text, "confidence": $0.confidence, "x": $0.x, "y": $0.y, "w": $0.w, "h": $0.h] }]
}

for path in CommandLine.arguments.dropFirst() {
    let payload = ocr(path)
    if let data = try? JSONSerialization.data(withJSONObject: payload, options: []) {
        print(String(data: data, encoding: .utf8) ?? "{}")
    }
}
