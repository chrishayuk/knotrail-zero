import Charts
import SwiftUI

/// The learning curve of one training run.
struct StrengthChart: View {
  var points: [Strength]
  @State private var hovered: Int?

  private static let level = 0.5
  private static let top = 0.6
  /// Room for the first and the last mark.
  private static let inset: CGFloat = 12
  private static let marks = [0, 0.25, 0.5]

  private var pointed: Strength? { points.first { $0.generation == hovered } }

  var body: some View {
    VStack(alignment: .leading, spacing: 10) {
      HStack(alignment: .firstTextBaseline) {
        VStack(alignment: .leading, spacing: 3) {
          Text("Learning, generation by generation").font(.system(size: 17, weight: .semibold))
          Text("Points against conventional search with ten times the simulations")
            .font(.system(size: 13)).foregroundStyle(Theme.quiet)
        }
        Spacer()
        if let shown = pointed ?? points.last {
          Text("Generation \(shown.generation)").font(.system(size: 13)).foregroundStyle(Theme.quiet)
          Text(share(shown.points)).font(.system(size: 22, weight: .semibold).monospacedDigit())
          Text("± \(share(shown.margin))").font(.system(size: 13).monospacedDigit()).foregroundStyle(Theme.quiet)
        }
      }
      chart
    }
  }
  private var chart: some View {
    Chart {
      RuleMark(y: .value("Level", Self.level)).foregroundStyle(Theme.faint)
        .lineStyle(StrokeStyle(lineWidth: 1, dash: [4, 4]))
        .annotation(position: .top, alignment: .leading) {
          Text("Level").font(.system(size: 12)).foregroundStyle(Theme.quiet)
        }
      ForEach(points) { point in
        AreaMark(
          x: .value("Generation", point.generation),
          yStart: .value("Least", point.points - point.margin), yEnd: .value("Most", point.points + point.margin)
        )
        .foregroundStyle(Theme.first.opacity(0.14))
        LineMark(x: .value("Generation", point.generation), y: .value("Points", point.points))
          .foregroundStyle(Theme.first).lineStyle(StrokeStyle(lineWidth: 2))
      }
      if let shown = pointed ?? points.last {
        PointMark(x: .value("Generation", shown.generation), y: .value("Points", shown.points))
          .foregroundStyle(Theme.first).symbolSize(80)
      }
    }
    .chartXScale(domain: 1...max(2, points.last?.generation ?? 2), range: .plotDimension(padding: Self.inset))
    .chartYScale(domain: 0...Self.top)
    .chartXAxis {
      AxisMarks(values: points.map(\.generation)) {
        AxisValueLabel(anchor: .top, collisionResolution: .disabled).foregroundStyle(Theme.quiet)
      }
    }
    .chartYAxis {
      AxisMarks(position: .leading, values: Self.marks) { mark in
        AxisGridLine().foregroundStyle(Theme.line)
        AxisValueLabel { Text(share(mark.as(Double.self) ?? 0)).foregroundStyle(Theme.quiet) }
      }
    }
    .chartOverlay { proxy in
      GeometryReader { space in
        Rectangle().fill(.clear).contentShape(Rectangle()).onContinuousHover { phase in
          guard case .active(let at) = phase, let frame = proxy.plotFrame else { return hovered = nil }
          let x: Double? = proxy.value(atX: at.x - space[frame].minX)
          hovered = x.map { Int($0.rounded()) }
        }
      }
    }
    .accessibilityLabel("Points against conventional search by generation")
  }
  private func share(_ value: Double) -> String { value.formatted(.percent.precision(.fractionLength(0))) }
}
