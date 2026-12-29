import Foundation

/// Who plays, and with how much thought.
struct Contender: Codable, Equatable, Hashable {
  enum Reference: String, CaseIterable, Codable {
    case direct, guided, champion, directIII, guidedIII, championIII

    var roleIII: UInt32? {
      switch self {
      case .directIII: 0
      case .guidedIII: 1
      case .championIII: 2
      default: nil
      }
    }
    var searchFree: Bool { self == .direct || self == .directIII }

    var name: String { roleIII == nil ? "Zero " + rawValue.capitalized : "Zero III " + rawValue.dropLast(3).capitalized }
    var player: Contender {
      Contender(mind: .reference(self), simulations: searchFree ? 0 : 100)
    }
    init?(id: String) {
      switch id {
      case "iii-direct": self = .directIII
      case "iii-guided": self = .guidedIII
      case "iii-champion": self = .championIII
      case "pooled-3": self = .direct
      case "joint-mirror": self = .guided
      case "mirror-ema": self = .champion
      default: return nil
      }
    }
  }
  enum Neural: String, CaseIterable, Codable {
    case arena = "ARENA", xs = "XS", s = "S", m = "M"
    var name: String { self == .arena ? "ARENA AlphaZero" : "Neural Zero " + rawValue }
    var shape: String {
      switch self {
      case .arena: "ARENA Education · 612,622 parameters"
      case .xs: "32 channels · 2 blocks"
      case .s: "64 channels · 4 blocks"
      case .m: "128 channels · 8 blocks"
      }
    }
  }
  enum Mind: Codable, Equatable, Hashable {
    case human
    case reference(Reference)
    case neural(Neural)
    /// Monte Carlo search that judges by random games. It has learned nothing.
    case playouts
    case zero(seed: Int, generation: Int)
    /// The last generation with a learned move policy, which orders the moves.
    case guided(seed: Int)

    /// The training run of a player that learned.
    var seed: Int? {
      switch self {
      case .human, .playouts, .reference, .neural: nil
      case .zero(let seed, _), .guided(let seed): seed
      }
    }
  }
  var mind: Mind
  var simulations = Tuning.usualBudget
  /// Learned terms that are switched off.
  var without: Set<Int> = []

  var isHuman: Bool { mind == .human }
  var fixedDirect: Bool { mind == .reference(.direct) || mind == .reference(.directIII) }
  var direct: Bool { fixedDirect || (!isHuman && simulations == 0) }
  var isZero: Bool {
    if case .reference = mind { return true }
    return mind.seed != nil
  }
  var name: String {
    switch mind {
    case .reference(let ref): ref.name
    case .neural(let net): net.name
    case .human: "You"
    case .playouts: "Conventional search"
    case .zero, .guided: "Knotrail Zero"
    }
  }
  var architecture: String {
    switch mind {
    case .reference(.directIII): "Autonomous mixed scorer · Distinct playable cells"
    case .reference(.guidedIII): "Distinct cells · 50% root blend · Guided search"
    case .reference(.championIII): "Distinct cells · 25% root blend · Champion search"
    case .reference(.direct): "Reflected replay repair · Seed 3"
    case .reference(.guided): "Reflected repair + generation 100 value"
    case .reference(.champion): "Reflected consolidation · Generation 100"
    case .neural(let net): "External · " + net.shape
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
    case .human, .playouts, .neural: return nil
    case .reference(let ref):
      guard ref.roleIII == nil else { return nil }
      name = ref.rawValue
    case .zero(let seed, let generation): name = "seed-\(seed)-gen-\(generation)"
    case .guided(let seed): name = "seed-\(seed)-guided"
    }
    return try cache.model(name) {
      guard let file = file(name + ".model") else {
        throw EngineError(description: "The app has no players")
      }
      if case .reference = mind, ProcessInfo.processInfo.environment[environment] != nil {
        let root = file.deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        let exported = root.appendingPathComponent("results/championship/" + file.lastPathComponent)
        if !FileManager.default.fileExists(atPath: file.path) {
          return try LearnedModel(text: String(contentsOf: exported, encoding: .utf8))
        }
      }
      return try LearnedModel(text: String(contentsOf: file, encoding: .utf8))
    }
  }
}
