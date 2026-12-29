import Foundation

/// A frozen result set. Changing a filter never starts a match or changes the opposition.
struct Tournament {
  struct Result: Decodable, Identifiable {
    let id, name, source, track, event: String
    let wins, draws, losses: Int
    let cpu, otherCPU: Double?
    let lower, upper: Double
    let right, tested: Int?

    var games: Int { wins + draws + losses }
    var score: Double { 100 * (Double(wins) + Double(draws) / 2) / Double(games) }
  }

  static let ladder = ["0", "30", "100", "300", "1000", "3000", "10000", "ab6", "perfect"]
  static let events = ["league", "screen"] + ladder + ["clock", "calibrated", "confirm"]
  static let arena = ["arena-direct", "arena-25", "arena-100", "arena-250", "arena-500", "arena-1000"]
  static let secondEvents = ["league", "duel"] + arena + Array(ladder.prefix(7))
  static func title(_ key: String) -> String {
    switch key {
    case "duel": "Against Championship I"
    case "arena-direct": "ARENA • Direct"
    case "arena-1000": "ARENA • 1 second"
    case let clock where clock.hasPrefix("arena-"): "ARENA • \(clock.dropFirst(6)) ms"
    case "league": "Round robin"
    case "screen": "Qualifier • MCTS 100"
    case "0": "Random"
    case "ab6": "Alpha-beta • depth 6"
    case "perfect": "Perfect endgames"
    case "clock": "Equal clock • 1 ms"
    case "calibrated": "Direct CPU match"
    case "confirm": "All sequences • MCTS 100"
    default: "MCTS \(Int(key)?.formatted() ?? key)"
    }
  }

  let rows: [Result]
  static func load(second: Bool = false) throws -> Tournament {
    guard let file = Catalogue.file(second ? "championship2.json" : "tournament.json") else {
      throw EngineError(description: "Missing tournament data")
    }
    return Tournament(rows: try JSONDecoder().decode([Result].self, from: Data(contentsOf: file)))
  }
  func standings(_ event: String, track: String) -> [(rank: Int, result: Result)] {
    let table = rows.filter { $0.event == event && (track == "All" || $0.track == track) }
      .sorted { $0.score == $1.score ? $0.id < $1.id : $0.score > $1.score }
    var rank = 1
    return table.enumerated().map { index, row in
      if index > 0 && row.score != table[index - 1].score { rank = index + 1 }
      return (rank, row)
    }
  }
}
