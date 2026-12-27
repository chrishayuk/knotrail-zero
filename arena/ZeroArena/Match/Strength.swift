import Foundation

/// How well one generation did against conventional search with ten times the
/// simulations. Measured by `zero ladder`, not by the app.
struct Strength: Identifiable, Equatable {
  static let fileName = "strength.txt"
  private static let fields = 4

  var seed: Int
  var generation: Int
  /// Share of the points, 0.5 is level.
  var points: Double
  /// 95% of the chance alone.
  var margin: Double
  var id: String { "\(seed)-\(generation)" }

  init?(line: some StringProtocol) {
    let parts = line.split(separator: " ")
    guard parts.count == Self.fields, let seed = Int(parts[0]), let generation = Int(parts[1]),
      let points = Double(parts[2]), let margin = Double(parts[3])
    else { return nil }
    (self.seed, self.generation, self.points, self.margin) = (seed, generation, points, margin)
  }
  static func all() -> [Strength] {
    guard let file = Catalogue.file(fileName), let text = try? String(contentsOf: file, encoding: .utf8) else { return [] }
    return text.split(separator: "\n").compactMap { Strength(line: $0) }
  }
}
