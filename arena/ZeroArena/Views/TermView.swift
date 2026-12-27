import SwiftUI

/// A learned term as a picture: the cells it tests and what each may hold.
struct TermView: View {
  var term: Term
  /// Which player is "mine" in the position that is shown.
  var mine: Int
  private static let (empty, own, other, outside) = (1, 2, 4, 8)

  var body: some View {
    let columns = term.tests.map(\.x)
    let rows = term.tests.map(\.y)
    let (left, right) = (columns.min() ?? 0, columns.max() ?? 0)
    let (low, high) = (rows.min() ?? 0, rows.max() ?? 0)
    VStack(spacing: 2) {
      ForEach((low...high).reversed(), id: \.self) { y in
        HStack(spacing: 2) {
          ForEach(left...right, id: \.self) { x in
            square(term.tests.first { $0.x == x && $0.y == y })
          }
        }
      }
    }
    .accessibilityLabel("Term \(term.id), tests \(term.tests.count) cells")
  }
  @ViewBuilder private func square(_ test: Term.Test?) -> some View {
    let shape = RoundedRectangle(cornerRadius: 3)
    if let test {
      shape.fill(Theme.well).overlay {
        HStack(spacing: 0) {
          if test.mask & Self.own != 0 { Theme.player(mine) }
          if test.mask & Self.other != 0 { Theme.player(3 - mine) }
          if test.mask & Self.empty != 0 { Color.white.opacity(0.22) }
          if test.mask & Self.outside != 0 { Color.white.opacity(0.06) }
        }
        .clipShape(shape)
      }
      .frame(width: 15, height: 15)
    } else {
      Color.clear.frame(width: 15, height: 15)
    }
  }
}
