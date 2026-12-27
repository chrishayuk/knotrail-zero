import SwiftUI

/// The whole match: who was ahead by the players' own judgement, and where we
/// look now. Drag to move through it.
struct TimelineStrip: View {
  var match: MatchModel

  var body: some View {
    let values = match.recording.values
    let slots = max(values.count, BoardShape.columns * BoardShape.rows / 2)
    GeometryReader { space in
      let step = space.size.width / CGFloat(slots)
      let middle = space.size.height / 2
      ZStack(alignment: .topLeading) {
        Rectangle().fill(Theme.line).frame(height: 1).offset(y: middle)
        ForEach(values.indices, id: \.self) { ply in
          let value = values[ply] ?? 0
          let height = max(2, abs(value) * (middle - 4))
          RoundedRectangle(cornerRadius: 2).fill(Theme.player(value >= 0 ? 1 : 2).opacity(ply < match.cursor ? 0.9 : 0.3))
            .frame(width: max(2, step - 4), height: height)
            .offset(x: CGFloat(ply) * step + 2, y: value >= 0 ? middle - height : middle)
        }
        Rectangle().fill(.white).frame(width: 2).offset(x: CGFloat(match.cursor) * step)
      }
      .contentShape(Rectangle())
      .gesture(DragGesture(minimumDistance: 0).onChanged { match.look(at: Int(($0.location.x / step).rounded())) })
    }
    .accessibilityElement()
    .accessibilityLabel("Match timeline")
    .accessibilityValue("Move \(match.cursor) of \(match.recording.moves.count)")
    .accessibilityAdjustableAction { match.look(at: match.cursor + ($0 == .increment ? 1 : -1)) }
  }
}
