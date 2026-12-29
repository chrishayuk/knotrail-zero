import SwiftUI

/// The match: players on the left, the board in the middle, the thinking on
/// the right and the whole game below.
struct ArenaView: View {
  @Bindable var match: MatchModel
  var isCinema: Bool

  var body: some View {
    VStack(spacing: Theme.gap) {
      HStack(alignment: .top, spacing: Theme.gap) {
        VStack(spacing: Theme.gap) {
          PlayerCard(match: match, index: 0, isCompact: isCinema)
          PlayerCard(match: match, index: 1, isCompact: isCinema)
          Spacer(minLength: 0)
          if !isCinema { controls }
        }
        .frame(width: 270)
        BoardView(
          board: match.board, heat: heat, chosen: match.isAtEnd ? nil : match.thought?.best,
          play: match.waitsForHuman ? { match.play(column: $0) } : nil
        )
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        ThinkingPanel(match: match).frame(width: 340)
      }
      VStack(alignment: .leading, spacing: 8) {
        HStack {
          Heading(text: result)
          Spacer()
          Heading(text: "Move \(match.cursor) of \(match.recording.moves.count)")
        }
        TimelineStrip(match: match).frame(height: 74)
      }
      .panel()
    }
    .alert("The match stopped", isPresented: .constant(match.failure != nil)) {
      Button("Start again") { match.reset() }
    } message: {
      Text(match.failure ?? "")
    }
  }
  private var heat: [Int: Double] {
    guard let thought = match.thought else { return [:] }
    let all = Double(max(1, thought.simulations))
    return Dictionary(uniqueKeysWithValues: thought.moves.map { ($0.move, thought.simulations == 0 ? $0.value : Double($0.visits) / all) })
  }
  private var result: String {
    let board = match.board
    if board.winner != 0 { return "\(match.recording.players[board.winner - 1].name) wins" }
    return board.over ? "A draw" : "Who is ahead, as the players see it"
  }
  private var controls: some View {
    VStack(alignment: .leading, spacing: 12) {
      HStack {
        Button(match.isRunning ? "Pause" : "Play") { match.toggle() }.disabled(!match.isAtEnd || match.board.over)
        Button("One Move") { match.step() }.disabled(match.isRunning || !match.isAtEnd || match.board.over)
        Button("New") { match.reset() }
      }
      if !match.isAtEnd {
        Button("Play On from Here") {
          match.branchHere()
          match.start()
        }
      }
      Picker("Speed", selection: $match.speed) {
        ForEach(Tuning.speeds, id: \.self) { Text($0.formatted() + "×").tag($0) }
      }
    }
    .frame(maxWidth: .infinity, alignment: .leading)
  }
}
