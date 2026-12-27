import SwiftUI

/// What the player to move thinks: the tree, the columns and the line it
/// expects.
struct ThinkingPanel: View {
  var match: MatchModel

  var body: some View {
    let thought = match.thought
    let colour = Theme.player(match.board.turn)
    VStack(alignment: .leading, spacing: 16) {
      HStack(alignment: .firstTextBaseline) {
        Heading(text: "Futures explored")
        Spacer()
        Text((thought?.positions ?? 0).formatted() + " positions").font(.system(size: 13).monospacedDigit())
          .foregroundStyle(Theme.quiet).contentTransition(.numericText())
      }
      SearchTreeView(thought: thought, colour: colour).frame(minHeight: 220)
        .overlay { if thought == nil { empty } }
      if let thought {
        VStack(spacing: 7) {
          ForEach(thought.moves) { move in row(move, thought, colour) }
        }
        HStack(spacing: 6) {
          Heading(text: "Expects")
          ForEach(Array(thought.line.prefix(8).enumerated()), id: \.offset) { ply, column in
            let turn = ply % 2 == 0 ? match.board.turn : 3 - match.board.turn
            Text(String((column.wholeNumberValue ?? 0) + 1)).font(.system(size: 12, weight: .bold).monospacedDigit())
              .foregroundStyle(Theme.ground).frame(width: 22, height: 22).background(Theme.player(turn), in: Circle())
          }
        }
      }
    }
    .panel()
  }
  private var empty: some View {
    Text(match.waitsForHuman ? "Your move" : match.board.over ? "The match is over" : "Press space to let them think")
      .font(.system(size: 15)).foregroundStyle(Theme.faint)
  }
  private func row(_ move: MoveReport, _ thought: Thinking, _ colour: Color) -> some View {
    let share = Double(move.visits) / Double(max(1, thought.simulations))
    let isBest = move.move == thought.best
    return HStack(spacing: 10) {
      Text("\(move.move + 1)").font(.system(size: 13, weight: .semibold).monospacedDigit()).frame(width: 14)
      GeometryReader { space in
        ZStack(alignment: .leading) {
          Capsule().fill(Theme.well)
          Capsule().fill(isBest ? colour : Color.white.opacity(0.28)).frame(width: max(3, space.size.width * share))
        }
      }
      .frame(height: 8)
      Text(move.visits == 0 ? "–" : percent(move.value)).font(.system(size: 13).monospacedDigit())
        .foregroundStyle(isBest ? .white : Theme.quiet).frame(width: 44, alignment: .trailing)
    }
  }
}
