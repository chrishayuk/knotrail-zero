import SwiftUI

/// Colours, type and spacing. Nothing else in the app names a colour.
enum Theme {
  static let ground = Color(red: 0.035, green: 0.043, blue: 0.062)
  static let panel = Color(red: 0.070, green: 0.082, blue: 0.112)
  static let well = Color(red: 0.050, green: 0.060, blue: 0.085)
  static let line = Color.white.opacity(0.07)
  static let first = Color(red: 0.27, green: 0.86, blue: 0.96)
  static let second = Color(red: 1.00, green: 0.70, blue: 0.28)
  static let good = Color(red: 0.42, green: 0.90, blue: 0.62)
  static let bad = Color(red: 1.00, green: 0.42, blue: 0.42)
  static let quiet = Color.white.opacity(0.55)
  static let faint = Color.white.opacity(0.32)
  static let radius: CGFloat = 18
  static let gap: CGFloat = 20
  static let boardRatio = CGFloat(BoardShape.columns) / CGFloat(BoardShape.rows)

  static func player(_ turn: Int) -> Color { turn == 1 ? first : second }
}
struct Panel: ViewModifier {
  func body(content: Content) -> some View {
    content.padding(Theme.gap)
      .background(Theme.panel, in: RoundedRectangle(cornerRadius: Theme.radius, style: .continuous))
      .overlay {
        RoundedRectangle(cornerRadius: Theme.radius, style: .continuous).strokeBorder(Theme.line)
      }
  }
}
extension View {
  func panel() -> some View { modifier(Panel()) }
}
struct Heading: View {
  var text: String
  var body: some View {
    Text(text).font(.system(size: 13, weight: .semibold)).foregroundStyle(Theme.quiet)
  }
}
/// The chance of a good result, from a value between -1 and 1.
func percent(_ value: Double) -> String {
  ((value + 1) / 2).formatted(.percent.precision(.fractionLength(0)))
}
