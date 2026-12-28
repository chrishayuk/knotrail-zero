import Foundation

/// What every player of one training run chose in the same solved positions.
/// Written by `zero exam --answers`, not by the app.
struct Exam: Equatable, Sendable {
  /// One time that the run went on with a new player.
  struct Player: Equatable, Sendable {
    var generation: Int
    /// What was replaced: the evaluation or, if not, the move policy.
    var isEvaluation: Bool
    var part: String { isEvaluation ? "evaluation" : "policy" }
  }
  enum State: CaseIterable, Sendable {
    /// Right, as the first player was.
    case kept
    /// Right, and the first player was not.
    case acquired
    /// Wrong, and an earlier player was right.
    case lost
    /// Wrong, as all before.
    case unknown
    var isRight: Bool { self == .kept || self == .acquired }
  }
  struct Question: Equatable, Identifiable, Sendable {
    var moves: String
    /// 1, 0 or -1 for the player to move.
    var value: Int
    var keeping: Set<Int>
    var chosen: [Int]
    var states: [State]
    var id: String { moves }
    var hasChanged: Bool { Set(states.map(\.isRight)).count > 1 }
    /// Since which player the last answer has not changed.
    var settled: Int {
      let last = states.last?.isRight
      return (states.lastIndex { $0.isRight != last } ?? -1) + 1
    }
  }
  var players: [Player]
  var questions: [Question]

  static func fileName(seed: Int) -> String { "exam-seed-\(seed).txt" }
  static func of(seed: Int) -> Exam? {
    guard let file = Catalogue.file(fileName(seed: seed)), let text = try? String(contentsOf: file, encoding: .utf8)
    else { return nil }
    return Exam(text: text)
  }
  /// Nil if any line is damaged.
  init?(text: String) {
    let lines = text.split(separator: "\n")
    guard let head = lines.first else { return nil }
    let names = head.split(separator: " ")
    players = names.compactMap { name in
      guard let generation = Int(name.dropLast()), let part = name.last, "ep".contains(part) else { return nil }
      return Player(generation: generation, isEvaluation: part == "e")
    }
    let count = players.count
    questions = lines.dropFirst().compactMap { Self.question($0, players: count) }
    guard count > 0, count == names.count, questions.count == lines.count - 1 else { return nil }
  }
  private static func question(_ line: Substring, players: Int) -> Question? {
    let parts = line.split(separator: " ")
    guard parts.count == 4, let value = Int(parts[1]) else { return nil }
    let (keeping, chosen) = (Set(parts[2].compactMap(\.wholeNumberValue)), parts[3].compactMap(\.wholeNumberValue))
    guard chosen.count == players else { return nil }
    return Question(
      moves: String(parts[0]), value: value, keeping: keeping, chosen: chosen,
      states: states(chosen.map(keeping.contains)))
  }
  static func states(_ right: [Bool]) -> [State] {
    var wasRight = false
    return right.map { now in
      defer { wasRight = wasRight || now }
      if now { return right[0] ? .kept : .acquired }
      return wasRight ? .lost : .unknown
    }
  }
  /// Share of right answers of each player.
  var shares: [Double] {
    players.indices.map { at in
      Double(questions.count { $0.states[at].isRight }) / Double(max(1, questions.count))
    }
  }
}
extension Exam {
  /// Which positions are shown.
  enum Choice: String, CaseIterable, Identifiable {
    case lost = "Lost"
    case acquired = "Acquired"
    case changed = "All that changed"
    var id: String { rawValue }
  }
  /// Ordered by when the answer settled, so that the map reads as a staircase.
  func questions(_ choice: Choice) -> [Question] {
    let those = questions.filter {
      switch choice {
      case .lost: $0.states.last == .lost
      case .acquired: $0.states.last == .acquired
      case .changed: $0.hasChanged
      }
    }
    return those.enumerated().sorted { ($0.element.settled, $0.offset) < ($1.element.settled, $1.offset) }.map(\.element)
  }
}
