import SwiftUI

/// Every generation of one training run in front of the same position: what
/// each would play without searching ahead, and how much it knows.
struct EvolutionView: View {
  var moves: String
  var versus: (Contender, Contender) -> Void
  @State private var seed = Tuning.seeds[0]
  @State private var exact: [ExactMove] = []
  @State private var rows: [Row] = []
  private let strengths = Strength.all()
  private static let chartHeight: CGFloat = 270

  private struct Question: Hashable {
    var moves: String
    var seed: Int
  }
  private struct Row: Identifiable, Sendable {
    var id: Int
    var terms: Int
    var value: Double
    var thought: Thinking?
  }
  var body: some View {
    HStack(alignment: .top, spacing: Theme.gap) {
      VStack(alignment: .leading, spacing: 14) {
        Text("The same position, ten generations").font(.system(size: 24, weight: .semibold))
        BoardView(board: board)
        Picker("Training run", selection: $seed) { ForEach(Tuning.seeds, id: \.self) { Text("\($0)").tag($0) } }
          .pickerStyle(.segmented).frame(maxWidth: 260)
        Text("The position is the one on the Match page. A generation that was not better than the one before was not kept, so some rows are equal.")
          .font(.system(size: 13)).foregroundStyle(Theme.quiet)
      }
      .panel().frame(maxWidth: 560)
      VStack(spacing: Theme.gap) {
        ScrollView {
          VStack(spacing: 2) { ForEach(rows) { row($0) } }
        }
        .panel()
        StrengthChart(points: strengths.filter { $0.seed == seed })
          .frame(height: Self.chartHeight).panel()
      }
    }
    .task(id: Question(moves: moves, seed: seed)) {
      let asked = Question(moves: moves, seed: seed)
      let found = await Task.detached { Self.rows(asked) }.value
      guard !Task.isCancelled else { return }
      rows = found
      let values = await Task.detached { (try? Engine.exact(asked.moves)) ?? [] }.value
      if !Task.isCancelled { exact = values }
    }
  }
  private var board: Board {
    (try? Engine.board(moves)) ?? Board(cells: [], turn: 1, legal: [], over: true, winner: 0, line: [])
  }
  nonisolated private static func rows(_ question: Question) -> [Row] {
    let (moves, seed) = (question.moves, question.seed)
    return (1...Tuning.generations).compactMap { generation in
      guard let model = try? Catalogue.model(of: .zero(seed: seed, generation: generation)) else { return nil }
      let value = (try? model.explain(moves, without: []))?.value ?? 0
      let thought = try? SearchRun(model: model, without: [], moves: moves, seed: 1).step(Tuning.usualBudget, branches: 0)
      return Row(id: generation, terms: model.terms.count, value: value, thought: thought)
    }
  }
  private func row(_ row: Row) -> some View {
    let colour = Theme.player(board.turn)
    let value = exact.first { $0.move == row.thought?.best }?.value
    let best = exact.compactMap(\.value).max()
    return HStack(spacing: 16) {
      Text("\(row.id)").font(.system(size: 26, weight: .semibold).monospacedDigit()).frame(width: 40)
      VStack(alignment: .leading, spacing: 2) {
        Text("\(row.terms) learned terms").font(.system(size: 14, weight: .medium))
        Text("Judges \(percent(row.value)) at first sight").font(.system(size: 12)).foregroundStyle(Theme.quiet)
      }
      .frame(width: 170, alignment: .leading)
      HStack(alignment: .bottom, spacing: 4) {
        ForEach(0..<BoardShape.columns, id: \.self) { column in
          let visits = row.thought?.moves.first { $0.move == column }?.visits ?? 0
          RoundedRectangle(cornerRadius: 3).fill(row.thought?.best == column ? colour : .white.opacity(0.2))
            .frame(width: 22, height: 4 + 26 * Double(visits) / Double(Tuning.usualBudget))
        }
      }
      .frame(height: 32, alignment: .bottom)
      Spacer()
      if let value, let best {
        Image(systemName: value == best ? "checkmark" : "xmark").foregroundStyle(value == best ? Theme.good : Theme.bad)
          .accessibilityLabel(value == best ? "Keeps the exact value" : "Gives the exact value away")
      }
      Button("Play Generation \(Tuning.generations)") {
        versus(
          Contender(mind: .zero(seed: seed, generation: row.id)),
          Contender(mind: .zero(seed: seed, generation: Tuning.generations)))
      }
    }
    .padding(.vertical, 2)
  }
}
