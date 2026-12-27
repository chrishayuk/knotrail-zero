// swift-tools-version: 5.9
import Foundation
import PackageDescription

let library = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
  .deletingLastPathComponent().appendingPathComponent("target/arena/release").path
let package = Package(
  name: "ZeroArena",
  platforms: [.macOS(.v14)],
  targets: [
    .systemLibrary(name: "ZeroBridge", path: "Interop"),
    .executableTarget(
      name: "ZeroArena", dependencies: ["ZeroBridge"], path: "ZeroArena",
      linkerSettings: [.unsafeFlags(["-L", library]), .linkedLibrary("zero_bridge")]),
    .testTarget(name: "ZeroArenaTests", dependencies: ["ZeroArena"], path: "ZeroArenaTests"),
  ])
