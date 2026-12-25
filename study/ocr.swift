// Reads the text in pictures with the macOS Vision framework. Prints one JSON object per picture.
// swiftc -O study/ocr.swift -o work/ocr && work/ocr list.txt
import CoreGraphics
import Foundation
import ImageIO
import Vision

let paths = try String(contentsOfFile: CommandLine.arguments[1], encoding: .utf8).split(separator: "\n").map(String.init)
let lock = NSLock()

func words(_ path: String) -> [String]? {
  guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
    let raw = CGImageSourceCreateImageAtIndex(source, 0, nil),
    let canvas = CGContext(
      data: nil, width: raw.width, height: raw.height, bitsPerComponent: 8, bytesPerRow: 0,
      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)
  else { return nil }
  // Vision fails on some grey pictures, so every picture becomes plain RGB first.
  canvas.draw(raw, in: CGRect(x: 0, y: 0, width: raw.width, height: raw.height))
  guard let image = canvas.makeImage() else { return nil }
  let request = VNRecognizeTextRequest()
  request.recognitionLevel = .accurate
  request.usesLanguageCorrection = false
  request.recognitionLanguages = ["en-US", "fr-FR"]
  for _ in 1...3 {
    if (try? VNImageRequestHandler(cgImage: image, options: [:]).perform([request])) != nil {
      return (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
    }
    usleep(200_000)
  }
  return nil
}

DispatchQueue.concurrentPerform(iterations: paths.count) { i in
  autoreleasepool {
    let row: [String: Any] = ["path": paths[i], "lines": words(paths[i]) as Any? ?? NSNull()]
    let line = try! JSONSerialization.data(withJSONObject: row)
    lock.lock()
    print(String(data: line, encoding: .utf8)!)
    lock.unlock()
  }
}
