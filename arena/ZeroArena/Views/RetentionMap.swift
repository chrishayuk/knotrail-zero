import SwiftUI

/// The share of right answers above, and the answer to every position below,
/// on the same columns.
struct RetentionMap: View {
  var exam: Exam
  var questions: [Exam.Question]
  @Binding var picked: String?
  @State private var pointed: Int?

  private static let curveHeight: CGFloat = 120
  private static let axisHeight: CGFloat = 20
  private static let axisWidth: CGFloat = 48
  private static let leastRow: CGFloat = 5
  private static let mostRow: CGFloat = 14
  /// Shown around the smallest and the largest share.
  private static let margin = 0.01

  var body: some View {
    VStack(alignment: .leading, spacing: 8) {
      Text(caption).font(.system(size: 13).monospacedDigit()).foregroundStyle(Theme.quiet)
      Canvas { context, size in curve(&context, size) }.frame(height: Self.curveHeight)
      GeometryReader { space in
        let row = min(max(space.size.height / CGFloat(max(1, questions.count)), Self.leastRow), Self.mostRow)
        ScrollView {
          Canvas { context, size in cells(&context, size, row) }
            .frame(height: row * CGFloat(questions.count))
            .contentShape(Rectangle())
            .onTapGesture { point in
              let at = Int(point.y / row)
              if questions.indices.contains(at) { picked = questions[at].id }
            }
            .onContinuousHover { phase in
              guard case .active(let point) = phase else { return pointed = nil }
              pointed = column(point.x, space.size.width)
            }
        }
      }
      .accessibilityElement()
      .accessibilityLabel("\(questions.count) positions by \(exam.players.count) players")
      Canvas { context, size in axis(&context, size) }.frame(height: Self.axisHeight)
    }
  }
  private var caption: String {
    let at = pointed ?? exam.players.count - 1
    let player = exam.players[at]
    let share = exam.shares[at].formatted(.percent.precision(.fractionLength(1)))
    return "Generation \(player.generation), new \(player.part): \(share) of all \(exam.questions.count) positions right"
  }
  private func width(_ whole: CGFloat) -> CGFloat { (whole - Self.axisWidth) / CGFloat(exam.players.count) }
  private func column(_ x: CGFloat, _ whole: CGFloat) -> Int? {
    let at = Int(((x - Self.axisWidth) / width(whole)).rounded(.down))
    return exam.players.indices.contains(at) ? at : nil
  }
  private func middle(_ at: Int, _ whole: CGFloat) -> CGFloat { Self.axisWidth + (CGFloat(at) + 0.5) * width(whole) }

  private func curve(_ context: inout GraphicsContext, _ size: CGSize) {
    let shares = exam.shares
    guard let least = shares.min(), let most = shares.max() else { return }
    let (low, high) = (least - Self.margin, most + Self.margin)
    func y(_ share: Double) -> CGFloat { size.height * (1 - (share - low) / (high - low)) }
    for mark in [least, most] {
      let line = Path { $0.move(to: CGPoint(x: Self.axisWidth, y: y(mark))); $0.addLine(to: CGPoint(x: size.width, y: y(mark))) }
      context.stroke(line, with: .color(Theme.line))
      context.draw(
        Text(mark.formatted(.percent.precision(.fractionLength(0)))).font(.system(size: 12)).foregroundStyle(Theme.quiet),
        at: CGPoint(x: Self.axisWidth - 8, y: y(mark)), anchor: .trailing)
    }
    let points = shares.indices.map { CGPoint(x: middle($0, size.width), y: y(shares[$0])) }
    context.stroke(Path { $0.addLines(points) }, with: .color(Theme.first), lineWidth: 2)
    let shown = points[pointed ?? points.count - 1]
    context.fill(Path(ellipseIn: CGRect(x: shown.x - 5, y: shown.y - 5, width: 10, height: 10)), with: .color(Theme.first))
  }
  private func cells(_ context: inout GraphicsContext, _ size: CGSize, _ row: CGFloat) {
    let width = width(size.width)
    for (line, question) in questions.enumerated() {
      for (at, state) in question.states.enumerated() {
        let cell = CGRect(
          x: Self.axisWidth + CGFloat(at) * width, y: CGFloat(line) * row, width: width - 1, height: row - 1)
        context.fill(Path(cell), with: .color(Theme.memory(state)))
      }
      if question.id == (picked ?? questions.first?.id) {
        let mark = CGRect(x: Self.axisWidth - 10, y: CGFloat(line) * row, width: 6, height: row - 1)
        context.fill(Path(mark), with: .color(.white))
      }
    }
  }
  /// Every generation once, under its first player.
  private func axis(_ context: inout GraphicsContext, _ size: CGSize) {
    for (at, player) in exam.players.enumerated() where at == 0 || exam.players[at - 1].generation != player.generation {
      context.draw(
        Text("\(player.generation)").font(.system(size: 12)).foregroundStyle(Theme.quiet),
        at: CGPoint(x: middle(at, size.width), y: size.height / 2))
    }
  }
}
