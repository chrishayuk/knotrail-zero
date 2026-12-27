import SwiftUI

/// The futures that a search has looked at. Depth goes down, and the width of
/// a branch is its share of the visits, so weak branches wither away.
struct SearchTreeView: View {
  var thought: Thinking?
  var colour: Color

  struct Spot: Equatable {
    var point: CGPoint
    var parent: CGPoint
    var share: Double
    var isExpected: Bool
  }
  var body: some View {
    Canvas { context, size in
      let spots = Self.layout(thought, in: size)
      for spot in spots.sorted(by: { !$0.isExpected && $1.isExpected }) {
        var path = Path()
        path.move(to: spot.parent)
        let middle = (spot.parent.y + spot.point.y) / 2
        path.addCurve(
          to: spot.point, control1: CGPoint(x: spot.parent.x, y: middle),
          control2: CGPoint(x: spot.point.x, y: middle))
        let strength = spot.share.squareRoot()
        context.stroke(
          path, with: .color(spot.isExpected ? colour : .white.opacity(0.08 + 0.45 * strength)),
          lineWidth: spot.isExpected ? 2 + 4 * strength : 0.6 + 3 * strength)
        let radius = (spot.isExpected ? 3 : 1.2) + 5 * strength
        context.fill(
          Path(ellipseIn: CGRect(x: spot.point.x - radius, y: spot.point.y - radius, width: 2 * radius, height: 2 * radius)),
          with: .color(spot.isExpected ? colour : .white.opacity(0.15 + 0.5 * strength)))
      }
    }
    .accessibilityLabel("Search tree with \(thought?.tree.count ?? 0) branches")
  }
  /// Each branch gets a part of its parent's width, by visits. Parents come
  /// first in the list, as Rust gives them.
  static func layout(_ thought: Thinking?, in size: CGSize) -> [Spot] {
    guard let thought, !thought.tree.isEmpty else { return [] }
    let depth = CGFloat(thought.tree.map(\.path.count).max() ?? 1)
    let margin: CGFloat = 12
    let step = (size.height - 2 * margin) / max(depth, 1)
    var children: [String: [Branch]] = [:]
    for branch in thought.tree { children[String(branch.path.dropLast()), default: []].append(branch) }
    let all = Double(thought.tree.filter { $0.path.count == 1 }.map(\.visits).reduce(0, +))
    var spans: [String: ClosedRange<CGFloat>] = ["": margin...max(margin, size.width - margin)]
    var points = ["": CGPoint(x: size.width / 2, y: margin)]
    var spots: [Spot] = []
    for branch in thought.tree {
      let above = String(branch.path.dropLast())
      guard let span = spans[above], let parent = points[above], let siblings = children[above] else { continue }
      let ordered = siblings.sorted { $0.path < $1.path }
      let sum = ordered.map { Double($0.visits).squareRoot() }.reduce(0, +)
      let before = ordered.prefix { $0.path < branch.path }.map { Double($0.visits).squareRoot() }.reduce(0, +)
      let width = span.upperBound - span.lowerBound
      let from = span.lowerBound + width * before / sum
      let to = from + width * Double(branch.visits).squareRoot() / sum
      let point = CGPoint(x: (from + to) / 2, y: margin + step * CGFloat(branch.path.count))
      spans[branch.path] = from...max(from, to)
      points[branch.path] = point
      spots.append(
        Spot(point: point, parent: parent, share: Double(branch.visits) / max(all, 1), isExpected: thought.line.hasPrefix(branch.path)))
    }
    return spots
  }
}
