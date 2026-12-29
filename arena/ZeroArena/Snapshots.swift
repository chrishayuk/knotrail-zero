import SwiftUI

/// Pictures of every page without a window on the screen, to check the layout:
/// `ZeroArena --snapshots FOLDER`.
@MainActor
enum Snapshots {
  static let option = "--snapshots"
  private static let size = CGSize(width: 1600, height: 900)
  private static let settleSeconds = 3.0
  private static let turnSeconds = 0.02

  static var requested: URL? {
    let arguments = CommandLine.arguments
    guard let at = arguments.firstIndex(of: option), at + 1 < arguments.count else { return nil }
    return URL(fileURLWithPath: arguments[at + 1])
  }
  static func write(to folder: URL) throws {
    _ = NSApplication.shared
    let stage = Stage()
    stage.match.open(match(plies: 16))
    stage.match.look(at: 12)
    stage.laboratory.think()
    settle()
    for page in Stage.Page.allCases {
      stage.page = page
      try picture(StageView(stage: stage), folder.appendingPathComponent("\(page.rawValue).png"))
    }
    stage.page = .match
    var duel = Recording(players: [Contender.Reference.direct.player,
                                   Contender(mind: .neural(.xs), simulations: 16)], seed: 1)
    for c in "550136".compactMap(\.wholeNumberValue) { duel.play(c, after: nil) }
    if let model = try Catalogue.model(of: duel.players[0].mind) {
      let reply = try model.direct(duel.moves)
      duel.play(reply.best, after: reply)
      stage.match.open(duel)
      stage.match.look(at: 6)
      try picture(StageView(stage: stage), folder.appendingPathComponent("Challenge.png"))
    }
    stage.match.open(match(plies: 16))
    stage.match.look(at: 12)
    stage.isCinema = true
    try picture(StageView(stage: stage), folder.appendingPathComponent("Recording layout.png"))
  }
  /// A match without waiting for pictures.
  static func match(plies: Int) -> Recording {
    var match = Recording(players: [Contender(mind: Catalogue.strongest), Contender(mind: .playouts)], seed: 1)
    while match.moves.count < plies, let board = try? Engine.board(match.moves), !board.over {
      let player = match.players[board.turn - 1]
      guard let model = try? Catalogue.model(of: player.mind) ?? nil as LearnedModel?,
        let thought = try? SearchRun(model: model, without: [], moves: match.moves, seed: 1).step(player.simulations)
      else {
        guard let thought = try? SearchRun(model: nil, without: [], moves: match.moves, seed: 1).step(player.simulations) else { break }
        match.play(thought.best, after: thought)
        continue
      }
      match.play(thought.best, after: thought)
    }
    return match
  }
  /// Tasks and appearance need some turns of the run loop.
  private static func settle() {
    let end = Date().addingTimeInterval(settleSeconds)
    while Date() < end { RunLoop.main.run(mode: .default, before: Date().addingTimeInterval(turnSeconds)) }
  }
  private static func picture(_ view: some View, _ file: URL) throws {
    let host = NSHostingView(rootView: view.frame(width: size.width, height: size.height).environment(\.colorScheme, .dark))
    host.frame = CGRect(origin: .zero, size: size)
    let window = NSWindow(contentRect: host.frame, styleMask: .borderless, backing: .buffered, defer: false)
    window.appearance = NSAppearance(named: .darkAqua)
    window.contentView = host
    host.layoutSubtreeIfNeeded()
    settle()
    guard let image = host.bitmapImageRepForCachingDisplay(in: host.bounds) else {
      throw EngineError(description: "There is no picture of \(file.lastPathComponent)")
    }
    host.cacheDisplay(in: host.bounds, to: image)
    guard let data = image.representation(using: .png, properties: [:]) else {
      throw EngineError(description: "\(file.lastPathComponent) cannot be written as PNG")
    }
    try data.write(to: file)
  }
}
