import AVFoundation
import Foundation

guard CommandLine.arguments.count == 4 else { exit(2) }
let videoURL = URL(fileURLWithPath: CommandLine.arguments[1])
let beatsURL = URL(fileURLWithPath: CommandLine.arguments[2])
let outputURL = URL(fileURLWithPath: CommandLine.arguments[3])
try? FileManager.default.removeItem(at: outputURL)

let composition = AVMutableComposition()
let videoAsset = AVURLAsset(url: videoURL)
let full = CMTimeRange(start: .zero, duration: videoAsset.duration)

let sourceVideo = videoAsset.tracks(withMediaType: .video).first!
let videoTrack = composition.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
try videoTrack.insertTimeRange(full, of: sourceVideo, at: .zero)
videoTrack.preferredTransform = sourceVideo.preferredTransform

var mixParams: [AVAudioMixInputParameters] = []
if let sourceScore = videoAsset.tracks(withMediaType: .audio).first,
   let scoreTrack = composition.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid) {
    try scoreTrack.insertTimeRange(full, of: sourceScore, at: .zero)
    let p = AVMutableAudioMixInputParameters(track: scoreTrack)
    p.setVolume(0.13, at: .zero)
    mixParams.append(p)
}

let names = ["01-problem", "02-crux", "03-experiment", "04-native", "05-receipts", "06-crux-result", "07-insight", "08-post-credit"]
let starts = [0.2, 20.2, 35.2, 45.2, 56.5, 65.2, 80.0, 90.4]
let lengths = [19.5, 14.5, 9.5, 10.0, 8.0, 14.0, 9.5, 9.0]

for i in names.indices {
    let asset = AVURLAsset(url: beatsURL.appendingPathComponent(names[i] + ".mp3"))
    let source = asset.tracks(withMediaType: .audio).first!
    let track = composition.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
    let start = CMTime(seconds: starts[i], preferredTimescale: 600)
    let sourceRange = CMTimeRange(start: .zero, duration: asset.duration)
    try track.insertTimeRange(sourceRange, of: source, at: start)
    track.scaleTimeRange(CMTimeRange(start: start, duration: asset.duration), toDuration: CMTime(seconds: lengths[i], preferredTimescale: 600))
    let p = AVMutableAudioMixInputParameters(track: track)
    p.setVolume(1.0, at: start)
    mixParams.append(p)
}

let mix = AVMutableAudioMix()
mix.inputParameters = mixParams
let exporter = AVAssetExportSession(asset: composition, presetName: AVAssetExportPreset1280x720)!
exporter.outputURL = outputURL
exporter.outputFileType = .mp4
exporter.audioMix = mix
exporter.shouldOptimizeForNetworkUse = true
let semaphore = DispatchSemaphore(value: 0)
exporter.exportAsynchronously { semaphore.signal() }
semaphore.wait()
guard exporter.status == .completed else {
    fputs("export failed: \(exporter.error?.localizedDescription ?? "unknown")\n", stderr)
    exit(3)
}
print(outputURL.path)
