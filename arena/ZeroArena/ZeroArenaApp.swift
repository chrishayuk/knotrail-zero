import SwiftUI
import UniformTypeIdentifiers

@main
struct ZeroArenaApp: App {
  @State private var stage = Stage()

  init() {
    if let folder = Snapshots.requested {
      do { try Snapshots.write(to: folder) } catch {
        FileHandle.standardError.write(Data("\(error)\n".utf8))
        exit(1)
      }
      exit(0)
    }
  }
  var body: some Scene {
    Window("Zero Arena", id: "arena") {
      StageView(stage: stage).frame(minWidth: 1180, minHeight: 760).preferredColorScheme(.dark)
    }
    .commands { StageCommands(stage: stage) }
  }
}
/// What the window shows.
@MainActor @Observable
final class Stage {
  enum Page: String, CaseIterable, Identifiable {
    case match = "Match"
    case evolution = "Evolution"
    case laboratory = "Laboratory"
    case retention = "Retention"
    case tournament = "Tournament"
    var id: String { rawValue }
  }
  var page = Page.match
  /// Only the match, nothing of the app: for recording.
  var isCinema = false
  let match = MatchModel(Contender(mind: Catalogue.strongest), Contender(mind: .playouts))
  var laboratory: Laboratory
  let moments: [Moment]
  var failure: String?

  init() {
    moments = Moment.all()
    laboratory = moments.first.map { Laboratory($0) } ?? Laboratory()
  }
  func inspect() {
    guard let seed = match.recording.players.lazy.compactMap(\.mind.seed).first else { return }
    laboratory = Laboratory(seed: seed, start: match.shownMoves)
    page = .laboratory
  }
  func play(_ first: Contender, _ second: Contender) {
    match.reset()
    match.setPlayer(0, first)
    match.setPlayer(1, second)
    page = .match
  }
  /// The same players from a position on.
  func open(position moves: String) {
    var recording = Recording(players: match.recording.players, seed: match.recording.seed)
    for move in moves.compactMap(\.wholeNumberValue) { recording.play(move, after: nil) }
    match.open(recording)
    page = .match
  }
  func save() {
    let panel = NSSavePanel()
    panel.nameFieldStringValue = "Match.\(Recording.fileExtension)"
    guard panel.runModal() == .OK, let file = panel.url else { return }
    do { try match.recording.write(to: file) } catch { failure = "\(error)" }
  }
  func open() {
    let panel = NSOpenPanel()
    panel.allowedContentTypes = [UTType(filenameExtension: Recording.fileExtension)].compactMap { $0 }
    guard panel.runModal() == .OK, let file = panel.url else { return }
    do {
      match.open(try Recording.read(from: file))
      page = .match
    } catch { failure = "\(error)" }
  }
}
struct StageView: View {
  @Bindable var stage: Stage

  var body: some View {
    VStack(spacing: Theme.gap) {
      if !stage.isCinema { header }
      switch stage.page {
      case .match: ArenaView(match: stage.match, isCinema: stage.isCinema)
      case .evolution: EvolutionView(moves: stage.match.shownMoves) { stage.play($0, $1) }
      case .laboratory: LaboratoryView(laboratory: $stage.laboratory, moments: stage.moments, isCinema: stage.isCinema)
      case .retention: RetentionView { stage.open(position: $0) }
      case .tournament: TournamentView { stage.play(Contender(mind: .human), $0.player) }
      }
    }
    .padding(stage.isCinema ? 36 : 24)
    .frame(maxWidth: .infinity, maxHeight: .infinity)
    .background(Theme.ground)
    .foregroundStyle(.white)
    .alert("That did not work", isPresented: Binding(get: { stage.failure != nil }, set: { if !$0 { stage.failure = nil } })) {
      Button("OK") {}
    } message: {
      Text(stage.failure ?? "")
    }
  }
  private var header: some View {
    HStack(spacing: Theme.gap) {
      Text("Zero Arena").font(.system(size: 28, weight: .semibold))
      Spacer()
      Picker("Page", selection: $stage.page) {
        ForEach(Stage.Page.allCases) { Text($0.rawValue).tag($0) }
      }
      .pickerStyle(.segmented).labelsHidden().frame(width: 560)
    }
  }
}
struct StageCommands: Commands {
  @Bindable var stage: Stage

  var body: some Commands {
    CommandGroup(replacing: .newItem) {
      Button("New Match") { stage.match.reset() }.keyboardShortcut("n")
      Button("Open Match…") { stage.open() }.keyboardShortcut("o")
      Button("Save Match…") { stage.save() }.keyboardShortcut("s")
    }
    CommandMenu("Match") {
      Button(stage.match.isRunning ? "Pause" : "Play") { stage.match.toggle() }.keyboardShortcut(.space, modifiers: [])
      Button("One Move") { stage.match.step() }.keyboardShortcut(.return, modifiers: [])
      Divider()
      Button("Back") { stage.match.look(at: stage.match.cursor - 1) }.keyboardShortcut(.leftArrow, modifiers: [])
      Button("Forward") { stage.match.look(at: stage.match.cursor + 1) }.keyboardShortcut(.rightArrow, modifiers: [])
      Button("Start") { stage.match.look(at: 0) }.keyboardShortcut(.leftArrow)
      Button("End") { stage.match.look(at: .max) }.keyboardShortcut(.rightArrow)
      Divider()
      Button("Inspect This Position") { stage.inspect() }.keyboardShortcut("i")
    }
    CommandMenu("Laboratory") {
      Button("Let Both Think") { stage.laboratory.think() }.keyboardShortcut("t")
      Button("Play Both On") { stage.laboratory.playOn() }.keyboardShortcut("p", modifiers: [.command, .shift])
      Button("Rewind Both") { stage.laboratory.again() }.keyboardShortcut("r")
      Button("Restore All Terms") { stage.laboratory.restore() }.keyboardShortcut("r", modifiers: [.command, .shift])
    }
    CommandGroup(after: .toolbar) {
      Button(stage.isCinema ? "Leave Recording Layout" : "Recording Layout") { withAnimation { stage.isCinema.toggle() } }
        .keyboardShortcut("f", modifiers: [.command, .shift])
      ForEach(Array(Stage.Page.allCases.enumerated()), id: \.offset) { index, page in
        Button(page.rawValue) { stage.page = page }.keyboardShortcut(KeyEquivalent(Character("\(index + 1)")))
      }
    }
  }
}
