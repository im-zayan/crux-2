import AVFoundation
import Foundation

guard CommandLine.arguments.count == 4 else {
    fputs("usage: merge-av.swift VIDEO AUDIO OUTPUT\n", stderr)
    exit(2)
}

let videoURL = URL(fileURLWithPath: CommandLine.arguments[1])
let audioURL = URL(fileURLWithPath: CommandLine.arguments[2])
let outputURL = URL(fileURLWithPath: CommandLine.arguments[3])

let videoAsset = AVURLAsset(url: videoURL)
let audioAsset = AVURLAsset(url: audioURL)
let composition = AVMutableComposition()

guard
    let sourceVideo = videoAsset.tracks(withMediaType: .video).first,
    let sourceAudio = audioAsset.tracks(withMediaType: .audio).first,
    let videoTrack = composition.addMutableTrack(
        withMediaType: .video,
        preferredTrackID: kCMPersistentTrackID_Invalid
    ),
    let audioTrack = composition.addMutableTrack(
        withMediaType: .audio,
        preferredTrackID: kCMPersistentTrackID_Invalid
    )
else {
    fputs("missing video or audio track\n", stderr)
    exit(3)
}

do {
    try videoTrack.insertTimeRange(
        CMTimeRange(start: .zero, duration: videoAsset.duration),
        of: sourceVideo,
        at: .zero
    )
    videoTrack.preferredTransform = sourceVideo.preferredTransform
    try audioTrack.insertTimeRange(
        CMTimeRange(start: .zero, duration: audioAsset.duration),
        of: sourceAudio,
        at: .zero
    )
} catch {
    fputs("failed to assemble tracks: \(error)\n", stderr)
    exit(4)
}

try? FileManager.default.removeItem(at: outputURL)
guard let exporter = AVAssetExportSession(
    asset: composition,
    presetName: AVAssetExportPresetHighestQuality
) else {
    fputs("could not create exporter\n", stderr)
    exit(5)
}

exporter.outputURL = outputURL
exporter.outputFileType = .mp4
exporter.shouldOptimizeForNetworkUse = true

let semaphore = DispatchSemaphore(value: 0)
exporter.exportAsynchronously { semaphore.signal() }
semaphore.wait()

switch exporter.status {
case .completed:
    let seconds = CMTimeGetSeconds(composition.duration)
    print(String(format: "wrote %@ (%.2fs)", outputURL.path, seconds))
default:
    let message = exporter.error?.localizedDescription ?? "unknown error"
    fputs("export failed: \(message)\n", stderr)
    exit(6)
}
