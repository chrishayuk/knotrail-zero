import Foundation

/// Who plays, and with how much thought.
struct Contender: Codable, Equatable, Hashable {
  enum Mind: Codable, Equatable, Hashable {
    case human
    /// Monte Carlo search that judges by random games. It has learned nothing.
    case playouts
    case zero(seed: Int, generation: Int)
  }
  var mind: Mind
  var simulations = Tuning.usualBudget
  /// Learned terms that are switched off.
  var without: Set<Int> = []

  var isHuman: Bool { mind == .human }
  var isZero: Bool { if case .zero = mind { true } else { false } }
  var name: String {
    switch mind {
    case .human: "You"
    case .playouts: "Conventional search"
    case .zero: "Knotrail Zero"
    }
  }
  var architecture: String {
    switch mind {
    case .human: "Human"
    case .playouts: "Tree search with random games, nothing learned"
    case .zero(let seed, let generation):
      "Learned graph, generation \(generation), training run \(seed)"
    }
  }
}

/// The trained generations that come with the app.
enum Catalogue {
  static let latest = Contender.Mind.zero(seed: 1, generation: Tuning.generations)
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
    guard case .zero(let seed, let generation) = mind else { return nil }
    let name = "seed-\(seed)-gen-\(generation)"
    return try cache.model(name) {
      guard let file = file(name + ".model") else {
        throw EngineError(description: "The app has no players")
      }
      return try LearnedModel(text: String(contentsOf: file, encoding: .utf8))
    }
  }
}
