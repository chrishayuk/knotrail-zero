import SwiftUI

/// The board, drawn from what Rust reports. Stones fall from above.
struct BoardView: View {
  var board: Board
  /// Columns that are thought about, by share of visits.
  var heat: [Int: Double] = [:]
  /// Cells to point at, for example those that a learned term matches.
  var marked: Set<Int> = []
  var chosen: Int?
  /// The stone that was played last.
  var last: Int?
  var play: ((Int) -> Void)?
  @State private var hovered: Int?

  var body: some View {
    GeometryReader { space in
      let side = space.size.width / CGFloat(BoardShape.columns)
      ZStack(alignment: .topLeading) {
        RoundedRectangle(cornerRadius: side * 0.28, style: .continuous).fill(Theme.panel)
        ForEach(0..<BoardShape.columns, id: \.self) { column in
          Rectangle().fill(glow(column)).frame(width: side).offset(x: CGFloat(column) * side)
        }
        ForEach(0..<board.cells.count, id: \.self) { cell in
          hole(cell, side)
        }
        ForEach(board.cells.indices.filter { board.cells[$0] != 0 }, id: \.self) { cell in
          stone(cell, side).transition(.offset(y: -space.size.height))
        }
      }
      .clipShape(RoundedRectangle(cornerRadius: side * 0.28, style: .continuous))
      .overlay {
        RoundedRectangle(cornerRadius: side * 0.28, style: .continuous).strokeBorder(Theme.line)
      }
      .contentShape(Rectangle())
      .onContinuousHover { phase in
        guard play != nil, case .active(let point) = phase else { return hovered = nil }
        hovered = column(at: point, side)
      }
      .onTapGesture { point in play?(column(at: point, side)) }
    }
    .aspectRatio(Theme.boardRatio, contentMode: .fit)
    .accessibilityElement()
    .accessibilityLabel(spoken)
  }
  private func column(at point: CGPoint, _ side: CGFloat) -> Int {
    min(max(0, Int(point.x / side)), BoardShape.columns - 1)
  }
  private func glow(_ column: Int) -> Color {
    let share = heat[column] ?? 0
    let pointed = hovered == column && board.legal.contains(column)
    return Theme.player(board.turn).opacity(share * 0.30 + (pointed ? 0.12 : 0) + (chosen == column ? 0.10 : 0))
  }
  private func center(_ cell: Int, _ side: CGFloat) -> CGPoint {
    CGPoint(
      x: (CGFloat(BoardShape.column(cell)) + 0.5) * side,
      y: (CGFloat(BoardShape.rows - 1 - BoardShape.row(cell)) + 0.5) * side)
  }
  private func hole(_ cell: Int, _ side: CGFloat) -> some View {
    Circle().fill(Theme.ground.opacity(0.85))
      .overlay { Circle().strokeBorder(marked.contains(cell) ? Color.white.opacity(0.9) : .clear, lineWidth: 2.5) }
      .frame(width: side * 0.80, height: side * 0.80).position(center(cell, side))
  }
  private func stone(_ cell: Int, _ side: CGFloat) -> some View {
    let colour = Theme.player(board.cells[cell])
    let wins = board.line.contains(cell)
    let isLit = board.line.isEmpty || wins
    return Circle()
      .fill(RadialGradient(colors: [colour, colour.opacity(0.72)], center: .topLeading, startRadius: 0, endRadius: side))
      .overlay { Circle().strokeBorder(.white.opacity(wins || marked.contains(cell) ? 0.95 : 0.16), lineWidth: wins ? 4 : 2.5) }
      .shadow(color: colour.opacity(wins ? 0.8 : 0.25), radius: wins ? 14 : 5)
      .overlay { if cell == last { Circle().fill(.white.opacity(0.9)).frame(width: side * 0.14) } }
      .opacity(isLit ? 1 : 0.38)
      .frame(width: side * 0.80, height: side * 0.80).position(center(cell, side))
  }
  private var spoken: String {
    if board.winner != 0 { return "Player \(board.winner) has won" }
    return board.over ? "Draw" : "\(board.cells.filter { $0 != 0 }.count) stones, player \(board.turn) to move"
  }
}
