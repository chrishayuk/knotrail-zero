import Foundation

/// Who plays, and with how much thought.
struct Contender: Codable, Equatable, Hashable {
  enum Mind: Codable, Equatable, Hashable {
    case human
    /// Monte Carlo search that judges by random games. It has learned nothing.
    case playouts
    case zero(seed: Int, generation: Int)
    /// The last generation with a learned move policy, which orders the moves.
    case guided(seed: Int)

    /// The training run of a player that learned.
    var seed: Int? {
      switch self {
      case .human, .playouts: nil
      case .zero(let seed, _), .guided(let seed): seed
      }
    }
  }
  var mind: Mind
  var simulations = Tuning.usualBudget
  /// Learned terms that are switched off.
  var without: Set<Int> = []

  var isHuman: Bool { mind == .human }
  var isZero: Bool { mind.seed != nil }
  var name: String {
    switch mind {
    case .human: "You"
    case .playouts: "Conventional search"
    case .zero, .guided: "Knotrail Zero"
    }
  }
  var architecture: String {
    switch mind {
    case .human: "Human"
    case .playouts: "Tree search with random games, nothing learned"
    case .zero(let seed, let generation):
      "Learned graph, generation \(generation), training run \(seed)"
    case .guided(let seed):
      "Learned graph and move policy, training run \(seed)"
    }
  }
}

/// The trained generations that come with the app.
enum Catalogue {
  static let latest = Contender.Mind.zero(seed: 1, generation: Tuning.generations)
  static let strongest = Contender.Mind.guided(seed: 1)
  private static let environment = "ZERO_ARENA_PLAYERS"
  private static let cache = Cache()

  private final class Cache: @unchecked Sendable {
    private let lock = NSLock()
    private var held: [String: LearnedModel] = [:]
    func model(_ name: String, make: () throws -> LearnedModel) rethrows -> LearnedModel {
      lock.lock()
      defer { lock.unlock() }
      if let model = held[name] { return model }
      let model = try make()
      held[name] = model
      return model
    }
  }
  private static var folder: URL? {
    if let path = ProcessInfo.processInfo.environment[environment] {
      return URL(fileURLWithPath: path)
    }
    return Bundle.main.resourceURL?.appendingPathComponent("Players")
  }
  static func file(_ name: String) -> URL? { folder?.appendingPathComponent(name) }
  /// The model of a learned player, nil for the others.
  static func model(of mind: Contender.Mind) throws -> LearnedModel? {
    let name: String
    switch mind {
    case .human, .playouts: return nil
    case .zero(let seed, let generation): name = "seed-\(seed)-gen-\(generation)"
    case .guided(let seed): name = "seed-\(seed)-guided"
    }
    return try cache.model(name) {
      guard let file = file(name + ".model") else {
        throw EngineError(description: "The app has no players")
      }
      return try LearnedModel(text: String(contentsOf: file, encoding: .utf8))
    }
  }
}
