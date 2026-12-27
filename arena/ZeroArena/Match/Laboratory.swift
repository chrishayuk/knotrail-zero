import Observation
import SwiftUI

/// Two futures from one position: the whole player, and the same player with
/// some of what it learned switched off. Everything else is equal.
@MainActor @Observable
final class Laboratory {
  static let intact = 0
  static let changed = 1

  let seed: Int
  let model: LearnedModel?
  private(set) var start: String
  /// Terms that the changed player lacks.
  private(set) var without: Set<Int>
  private(set) var futures: [MatchModel]
  private(set) var exact: [ExactMove] = []
  private(set) var proof: KnotrailProof?
  private(set) var isBusy = false
  var marked: Int?
  var simulations: Int { didSet { rebuild() } }

  init(seed: Int = 1, start: String = "", without: Set<Int> = [], simulations: Int = Tuning.usualBudget) {
    (self.seed, self.start, self.without, self.simulations) = (seed, start, without, simulations)
    model = try? Catalogue.model(of: .zero(seed: seed, generation: Tuning.generations))
    futures = []
    rebuild()
  }
  convenience init(_ moment: Moment) {
    self.init(seed: moment.seed, start: moment.moves, without: [moment.term])
    marked = moment.term
  }
  /// Both sides of a board are the same learner, so that nothing but the
  /// switched off terms tells the futures apart.
  private func rebuild() {
    futures.forEach { $0.stop() }
    let mind = Contender.Mind.zero(seed: seed, generation: Tuning.generations)
    let whole = Contender(mind: mind, simulations: simulations)
    let less = Contender(mind: mind, simulations: simulations, without: without)
    let isFirst = start.count % 2 == 0
    futures = [
      MatchModel(whole, whole, moves: start),
      isFirst ? MatchModel(less, whole, moves: start) : MatchModel(whole, less, moves: start),
    ]
    proof = nil
  }
  func toggle(_ term: Int) {
    without.formSymmetricDifference([term])
    rebuild()
  }
  func restore() {
    without = []
    rebuild()
  }
  func explain(_ side: Int) -> Explanation? {
    try? model?.explain(start, without: side == Self.changed ? without : [])
  }
  /// The move that a future made from the position, if it has.
  func answer(_ side: Int) -> Int? {
    futures[side].recording.moves.dropFirst(start.count).first?.wholeNumberValue
  }
  func value(of move: Int?) -> Int? {
    exact.first { $0.move == move }?.value
  }
  func think() { futures.forEach { $0.step() } }
  func playOn() { futures.forEach { $0.start() } }
  func again() { rebuild() }

  /// Ask the exact solver, which no player may see.
  func solve() async {
    let moves = start
    let answer = await Task.detached { (try? Engine.exact(moves)) ?? [] }.value
    if moves == start { exact = answer }
  }
  /// Let Knotrail compute the position, with the cause of its result.
  func prove() async {
    guard let model, !isBusy else { return }
    isBusy = true
    let (moves, gone) = (start, without)
    proof = await Task.detached { try? model.prove(moves, without: gone) }.value
    isBusy = false
  }
}
