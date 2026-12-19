// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "SmokeKit",
    targets: [
        .target(name: "SmokeKit"),
        .testTarget(name: "SmokeKitTests", dependencies: ["SmokeKit"]),
    ]
)
