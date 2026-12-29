import Foundation

/// Every number that is a choice and not a rule.
enum Tuning {
  /// Positions that the exact solver may visit for one question.
  static let exactLimit: UInt64 = 20_000_000
  /// Branches of a search that are drawn.
  static let branches = 260
  /// Pictures shown while one move is thought about, at normal speed.
  static let pictures = 48
  static let pictureSeconds = 0.045
  /// How long a finished thought stays before the stone falls.
  static let settleSeconds = 0.55
  static let budgets = [16, 100, 300, 1_000, 3_000, 10_000]
  static let usualBudget = 300
  static let speeds: [Double] = [0.25, 0.5, 1, 2, 8]
  static let seeds = [1, 2, 3]
  static let generations = 10
}
/// The shape of the board as Rust reports it.
enum BoardShape {
  static let columns = 7
  static let rows = 6
  static func column(_ cell: Int) -> Int { cell % columns }
  static func row(_ cell: Int) -> Int { cell / columns }
}
