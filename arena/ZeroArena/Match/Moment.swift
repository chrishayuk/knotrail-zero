import Foundation

/// A position where one learned term decides: with it the player keeps the
/// value of the position, without it the player gives that away. Found by
/// `zero moments`, and checked there against the exact solution.
struct Moment: Identifiable, Equatable {
  static let fileName = "moments.txt"
  /// Fields of a line: seed, term, move with it, move without it, both exact
  /// values, plies to the forced loss (0: more than were looked at), moves.
  private static let fields = 8

  var seed: Int
  var term: Int
  var good: Int
  var bad: Int
  var goodValue: Int
  var badValue: Int
  var plies: Int
  var moves: String
  var id: String { "\(seed)-\(term)-\(moves)" }

  init?(line: some StringProtocol) {
    let parts = line.split(separator: " ")
    guard parts.count == Self.fields, !line.hasPrefix("#") else { return nil }
    let numbers = parts.dropLast().compactMap { Int($0) }
    guard numbers.count == Self.fields - 1 else { return nil }
    (seed, term, good, bad) = (numbers[0], numbers[1], numbers[2], numbers[3])
    (goodValue, badValue, plies) = (numbers[4], numbers[5], numbers[6])
    moves = String(parts[Self.fields - 1])
  }
  static func all() -> [Moment] {
    guard let file = Catalogue.file(fileName), let text = try? String(contentsOf: file, encoding: .utf8) else { return [] }
    return text.split(separator: "\n").compactMap { Moment(line: $0) }
  }
}
