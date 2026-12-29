import SwiftUI

/// One of the two players: who it is, how much it may think, and its budget
/// while it does.
struct PlayerCard: View {
  @Bindable var match: MatchModel
  var index: Int
  var isCompact = false

  private var player: Contender { match.recording.players[index] }
  private var turn: Int { index + 1 }
  private var isMoving: Bool { !match.board.over && match.board.turn == turn }
  private var used: Double {
    guard isMoving, let thought = match.thought else { return 0 }
    return Double(thought.simulations) / Double(max(1, player.simulations))
  }
  var body: some View {
    VStack(alignment: .leading, spacing: 14) {
      HStack(spacing: 12) {
        Circle().fill(Theme.player(turn)).frame(width: 16, height: 16)
          .shadow(color: Theme.player(turn).opacity(isMoving ? 0.9 : 0), radius: 9)
        Text(player.name).font(.system(size: 22, weight: .semibold))
        Spacer()
        if match.board.winner == turn {
          Text("Won").font(.system(size: 15, weight: .bold)).foregroundStyle(Theme.player(turn))
        }
      }
      Text(player.architecture).font(.system(size: 13)).foregroundStyle(Theme.quiet)
        .fixedSize(horizontal: false, vertical: true)
      if player.direct {
        Text("Direct policy · 0 simulations").font(.callout).foregroundStyle(Theme.good)
      } else if !player.isHuman {
        budget
      }
      if !player.without.isEmpty {
        Text("\(player.without.count) learned \(player.without.count == 1 ? "term" : "terms") switched off")
          .font(.system(size: 13, weight: .medium)).foregroundStyle(Theme.bad)
      }
      if !isCompact { choices }
    }
    .panel()
    .overlay {
      RoundedRectangle(cornerRadius: Theme.radius, style: .continuous)
        .strokeBorder(Theme.player(turn).opacity(isMoving ? 0.55 : 0), lineWidth: 1.5)
    }
  }
  private var budget: some View {
    VStack(alignment: .leading, spacing: 6) {
      GeometryReader { space in
        ZStack(alignment: .leading) {
          Capsule().fill(Theme.well)
          Capsule().fill(Theme.player(turn)).frame(width: space.size.width * used)
        }
      }
      .frame(height: 5)
      Text("\(player.simulations.formatted()) simulations a move").font(.system(size: 12).monospacedDigit())
        .foregroundStyle(Theme.quiet)
    }
  }
  private var choices: some View {
    HStack {
      Menu("Player") {
        Button("You") { set(.human) }
        Button("Conventional search") { set(.playouts) }
        Divider()
        ForEach(Contender.Reference.allCases, id: \.self) { ref in
          Button(ref.name) { match.setPlayer(index, ref.player) }
        }
        Menu("Neural opponents") {
          ForEach(Contender.Neural.allCases, id: \.self) { net in
            Button(net.name) { match.setPlayer(index, Contender(mind: .neural(net), simulations: net == .arena ? 0 : 16)) }
          }
        }
        Divider()
        ForEach(Tuning.seeds, id: \.self) { seed in
          Menu("Knotrail Zero, training run \(seed)") {
            Button("With move policy") { set(.guided(seed: seed)) }
            ForEach(1...Tuning.generations, id: \.self) { generation in
              Button("Generation \(generation)") { set(.zero(seed: seed, generation: generation)) }
            }
          }
        }
      }
      if !player.isHuman && player.mind != .reference(.direct) {
        Menu("Budget") {
          if case .neural = player.mind {
            Button("Direct policy") { match.setPlayer(index, Contender(mind: player.mind, simulations: 0)) }
          }
          ForEach(Tuning.budgets, id: \.self) { budget in
            Button("\(budget.formatted()) simulations") {
              var changed = player
              changed.simulations = budget
              match.setPlayer(index, changed)
            }
          }
        }
      }
    }
    .menuStyle(.borderlessButton).font(.system(size: 13)).disabled(match.isRunning)
  }
  private func set(_ mind: Contender.Mind) {
    var changed = player
    if changed.simulations == 0 { changed.simulations = 100 }
    changed.mind = mind
    changed.without = []
    match.setPlayer(index, changed)
  }
}
