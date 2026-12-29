import Foundation

/// What the Rust side answers. The names are those of its JSON.
struct Board: Codable, Equatable {
  var cells: [Int]
  var turn: Int
  var legal: [Int]
  var over: Bool
  var winner: Int
  var line: [Int]
}
struct MoveReport: Codable, Equatable, Identifiable {
  var move: Int
  var visits: Int
  var value: Double
  var id: Int { move }
}
struct Branch: Codable, Equatable, Identifiable {
  /// The moves from the root, one digit each.
  var path: String
  var visits: Int
  var value: Double
  var id: String { path }
}
struct Thinking: Codable, Equatable {
  var rootOnly: Bool?
  var simulations: Int
  var positions: Int
  var best: Int
  /// Mean result for the player to move, from -1 to 1.
  var value: Double
  /// The moves that the search expects.
  var line: String
  var moves: [MoveReport]
  var tree: [Branch]
  var microseconds: Int
}
struct Term: Codable, Identifiable, Equatable {
  struct Test: Codable, Equatable {
    var x: Int
    var y: Int
    var mask: Int
  }
  var id: Int
  var weight: Double
  /// The generation that found it.
  var born: Int
  var tests: [Test]
}
struct Explanation: Codable, Equatable {
  struct Part: Codable, Identifiable, Equatable {
    var id: Int
    var count: Int
    var part: Double
    var on: Bool
    var places: [[Int]]
  }
  var raw: Double
  var value: Double
  var bias: Double
  var terms: [Part]
}
struct KnotrailProof: Codable, Equatable {
  var raw: Double
  /// Whether Knotrail and the fast evaluator agree in every bit.
  var same: Bool
  var commit: String
  var cause: String
  var provenance: String
  var operations: Int
  var uses: Int
  var microseconds: Int
}
struct ExactMove: Codable, Equatable {
  var move: Int
  /// 1 won, 0 drawn, -1 lost for the player who makes it, nil if unknown.
  var value: Int?
}
