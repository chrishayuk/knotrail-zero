import Observation
import SwiftUI

/// One match on the screen: who plays, what is thought and where we look.
@MainActor @Observable
final class MatchModel {
  private(set) var recording: Recording
  /// The thought of the player to move while it grows.
  private(set) var live: Thinking?
  private(set) var isRunning = false
  private(set) var failure: String?
  /// The ply that is looked at. The end of the match while it goes on.
  private(set) var cursor = 0
  var speed = 1.0
  private var task: Task<Void, Never>?

  init(_ first: Contender, _ second: Contender, seed: UInt64 = 1, moves: String = "") {
    recording = Recording(players: [first, second], seed: seed)
    for move in moves.compactMap(\.wholeNumberValue) { recording.play(move, after: nil) }
    cursor = recording.moves.count
  }

  var isAtEnd: Bool { cursor == recording.moves.count }
  var shownMoves: String { String(recording.moves.prefix(cursor)) }
  var board: Board {
    (try? Engine.board(shownMoves))
      ?? Board(cells: Array(repeating: 0, count: BoardShape.columns * BoardShape.rows), turn: 1, legal: [], over: false, winner: 0, line: [])
  }
  var lastCell: Int? {
    guard let column = shownMoves.last?.wholeNumberValue else { return nil }
    return board.cells.indices.last { BoardShape.column($0) == column && board.cells[$0] != 0 }
  }
  /// What the player to move at the cursor thought, or thinks now.
  var thought: Thinking? {
    isAtEnd ? live : recording.thoughts[cursor]
  }
  var mover: Contender { recording.players[board.turn - 1] }
  var waitsForHuman: Bool { isAtEnd && !board.over && mover.isHuman }

  func setPlayer(_ index: Int, _ player: Contender) {
    recording.players[index] = player
  }
  func reset() {
    stop()
    recording = Recording(players: recording.players, seed: recording.seed &+ 1)
    (cursor, live, failure) = (0, nil, nil)
  }
  func open(_ match: Recording) {
    stop()
    (recording, cursor, live, failure) = (match, match.moves.count, nil, nil)
  }
  func look(at ply: Int) {
    let ply = min(max(0, ply), recording.moves.count)
    if ply != recording.moves.count { stop() }
    withAnimation(.snappy) { cursor = ply }
  }
  /// Forget what came after the cursor, to let another future begin.
  func branchHere() {
    stop()
    recording.keep(cursor)
    live = nil
  }
  func play(column: Int) {
    guard waitsForHuman, board.legal.contains(column) else { return }
    fall(column, nil)
    if !isRunning { start() }
  }
  func toggle() { isRunning ? stop() : start() }
  func stop() {
    task?.cancel()
    task = nil
    isRunning = false
    if live != nil { live = nil }
  }
  func start() {
    guard !isRunning, isAtEnd, !board.over else { return }
    isRunning = true
    task = Task { [weak self] in
      while let self, !Task.isCancelled, !self.board.over, !self.mover.isHuman {
        do { try await self.think() } catch is CancellationError { return } catch {
          self.failure = "\(error)"
          break
        }
      }
      if !Task.isCancelled { self?.isRunning = false }
    }
  }
  /// One move and no more.
  func step() {
    guard !isRunning, isAtEnd, !board.over, !mover.isHuman else { return }
    isRunning = true
    task = Task { [weak self] in
      do { try await self?.think() } catch is CancellationError { return } catch { self?.failure = "\(error)" }
      self?.isRunning = false
    }
  }
  private func think() async throws {
    let (player, moves) = (mover, recording.moves)
    if case .neural(let net) = player.mind {
      let thought = try await NeuralOpponent.shared.think(net, moves, player.simulations)
      try await show(thought)
      return
    }
    if case .reference(let ref) = player.mind, let role = ref.roleIII {
      let result = try await Task.detached { try Engine.third(role, moves, player.simulations) }.value
      try await show(result)
      return
    }
    if case .reference(.direct) = player.mind, let model = try Catalogue.model(of: player.mind) {
      try await show(model.direct(moves))
      return
    }
    let search = try SearchRun(
      model: Catalogue.model(of: player.mind), without: player.without, moves: moves,
      seed: recording.seed &+ UInt64(moves.count))
    var last: Thinking?
    for part in Self.parts(of: player.simulations) {
      let thought = try await Task.detached { try search.step(part) }.value
      try Task.checkCancellation()
      last = thought
      withAnimation(.easeOut(duration: Tuning.pictureSeconds)) { live = thought }
      try await Task.sleep(for: .seconds(Tuning.pictureSeconds / speed))
    }
    try await Task.sleep(for: .seconds(Tuning.settleSeconds / speed))
    guard let last else { return }
    fall(last.best, last)
  }
  private func show(_ thought: Thinking) async throws {
    try Task.checkCancellation()
    guard board.legal.contains(thought.best) else {
      throw EngineError(description: "The opponent returned an illegal move")
    }
    live = thought
    try await Task.sleep(for: .seconds(Tuning.settleSeconds / speed))
    fall(thought.best, thought)
  }
  private func fall(_ column: Int, _ thought: Thinking?) {
    withAnimation(.interpolatingSpring(stiffness: 210, damping: 19)) {
      recording.play(column, after: thought)
      cursor = recording.moves.count
      live = nil
    }
  }
  /// Simulations between two pictures: they add up to the whole budget.
  nonisolated static func parts(of simulations: Int, pictures: Int = Tuning.pictures) -> [Int] {
    let pictures = min(max(1, pictures), max(1, simulations))
    return (0..<pictures).map { simulations * ($0 + 1) / pictures - simulations * $0 / pictures }
  }
}
