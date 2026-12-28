import SwiftUI

/// One solved position, and what every player of the run chose there.
struct AnswerView: View {
  var exam: Exam
  var question: Exam.Question
  var open: (String) -> Void

  var body: some View {
    VStack(alignment: .leading, spacing: 14) {
      BoardView(board: board, marked: landings)
      Text(facts).font(.system(size: 14))
      Text("The circles show the moves that keep the exact value.")
        .font(.system(size: 13)).foregroundStyle(Theme.quiet)
      ScrollView {
        VStack(spacing: 4) { ForEach(exam.players.indices, id: \.self) { line($0) } }
      }
      Button("Open in Match") { open(question.moves) }
    }
  }
  private var board: Board {
    (try? Engine.board(question.moves)) ?? Board(cells: [], turn: 1, legal: [], over: true, winner: 0, line: [])
  }
  /// The cells where the moves that keep the value come to rest.
  private var landings: Set<Int> {
    let board = board
    return Set(question.keeping.compactMap { column in
      board.cells.indices.first { BoardShape.column($0) == column && board.cells[$0] == 0 }
    })
  }
  private var facts: String {
    let side = board.turn == 1 ? "Cyan" : "Amber"
    let value = ["is lost", "is a draw", "is won"][question.value + 1]
    return "\(side) to move. With best play this \(value) for \(side.lowercased())."
  }
  private func line(_ at: Int) -> some View {
    let (player, state) = (exam.players[at], question.states[at])
    let hasTurned = at > 0 && question.states[at - 1].isRight != state.isRight
    return HStack(spacing: 10) {
      RoundedRectangle(cornerRadius: 2).fill(Theme.memory(state)).frame(width: 8, height: 18)
      Text("\(player.generation)").font(.system(size: 14, weight: .semibold).monospacedDigit()).frame(width: 26, alignment: .trailing)
      Text("new \(player.part)").font(.system(size: 13)).foregroundStyle(Theme.quiet)
      Spacer()
      if hasTurned { Text(state.isRight ? "now right" : "now wrong").font(.system(size: 13, weight: .semibold)) }
      Text("column \(question.chosen[at] + 1)").font(.system(size: 13).monospacedDigit())
      Image(systemName: state.isRight ? "checkmark" : "xmark").frame(width: 16)
        .accessibilityLabel(state.isRight ? "Right" : "Wrong")
    }
  }
}
