import SwiftUI

/// Which solved positions a training run learned to answer, and which it
/// forgot again.
struct RetentionView: View {
  /// Take a position to the Match page.
  var open: (String) -> Void
  @State private var seed = Tuning.seeds[0]
  @State private var choice = Exam.Choice.lost
  @State private var exams: [Int: Exam] = [:]
  @State private var picked: String?

  private var exam: Exam? { exams[seed] }
  private var shown: [Exam.Question] { exam?.questions(choice) ?? [] }

  var body: some View {
    HStack(alignment: .top, spacing: Theme.gap) {
      VStack(alignment: .leading, spacing: 14) {
        header
        if let exam {
          RetentionMap(exam: exam, questions: shown, picked: $picked)
        } else {
          Text("There are no answers of this training run.").foregroundStyle(Theme.quiet)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
        legend
      }
      .panel()
      if let exam, let question = shown.first(where: { $0.id == picked }) ?? shown.first {
        AnswerView(exam: exam, question: question, open: open).panel().frame(width: 420)
      }
    }
    .onAppear {
      guard exams.isEmpty else { return }
      for seed in Tuning.seeds { exams[seed] = Exam.of(seed: seed) }
    }
  }
  private var header: some View {
    HStack(alignment: .top) {
      VStack(alignment: .leading, spacing: 4) {
        Text("What it keeps, and what it forgets").font(.system(size: 24, weight: .semibold))
        if let exam {
          Text("\(shown.count) of \(exam.questions.count) solved positions, 30 generations. A row is a position, a column a new player. These runs are longer than those on the Evolution page.")
            .font(.system(size: 13)).foregroundStyle(Theme.quiet)
        }
      }
      Spacer()
      Picker("Positions", selection: $choice) { ForEach(Exam.Choice.allCases) { Text($0.rawValue).tag($0) } }
        .pickerStyle(.segmented).labelsHidden().frame(width: 290)
      Picker("Training run", selection: $seed) { ForEach(Tuning.seeds, id: \.self) { Text("Run \($0)").tag($0) } }
        .pickerStyle(.segmented).labelsHidden().frame(width: 190)
    }
  }
  private var legend: some View {
    HStack(spacing: 22) {
      ForEach(Exam.State.allCases, id: \.self) { state in
        HStack(spacing: 7) {
          RoundedRectangle(cornerRadius: 2).fill(Theme.memory(state)).frame(width: 14, height: 14)
          Text(state.words).font(.system(size: 13)).foregroundStyle(Theme.quiet)
        }
      }
    }
  }
}
extension Exam.State {
  var words: String {
    switch self {
    case .kept: "Right from the start"
    case .acquired: "Learned"
    case .lost: "Was right before, now wrong"
    case .unknown: "Never right so far"
    }
  }
}
