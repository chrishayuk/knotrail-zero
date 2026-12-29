import Foundation

/// A match as it was played, with the last thought before every move. Moves and
/// contenders are enough to play it again. The thoughts are kept so that the
/// timeline needs no search.
struct Recording: Codable, Equatable {
  static let format = 1
  static let fileExtension = "zeromatch"

  var version = Recording.format
  var players: [Contender]
  var seed: UInt64
  var moves = ""
  var thoughts: [Thinking?] = []

  /// The value for the first player after each move, nil where nobody searched.
  var values: [Double?] {
    thoughts.enumerated().map { ply, thought in
      guard let thought, thought.simulations > 0 else { return nil }
      return ply % 2 == 0 ? thought.value : -thought.value
    }
  }
  mutating func play(_ move: Int, after thought: Thinking?) {
    moves += String(move)
    thoughts.append(thought)
  }
  mutating func keep(_ plies: Int) {
    moves = String(moves.prefix(plies))
    thoughts = Array(thoughts.prefix(plies))
  }
  func write(to file: URL) throws {
    try JSONEncoder().encode(self).write(to: file, options: .atomic)
  }
  static func read(from file: URL) throws -> Recording {
    let match = try JSONDecoder().decode(Recording.self, from: Data(contentsOf: file))
    guard match.version == format else {
      throw EngineError(description: "This match was saved by another version")
    }
    guard match.players.count == 2, match.thoughts.count == match.moves.count else {
      throw EngineError(description: "This match is damaged")
    }
    _ = try Engine.board(match.moves)
    return match
  }
}
