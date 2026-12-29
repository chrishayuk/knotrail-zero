import SwiftUI

struct TournamentView: View {
  var play: (Contender.Reference) -> Void
  private static let data = try? Tournament.load()
  private static let secondData = try? Tournament.load(second: true)
  @State private var second = true
  @State private var event = "league"
  @State private var track = "All"
  @State private var selected = ""

  var body: some View {
    if let data = second ? Self.secondData : Self.data {
      let table = data.standings(event, track: track)
      let active = table.first { $0.result.id == selected }?.result ?? table.first?.result
      VStack(spacing: 16) {
        HStack(spacing: 16) {
          Picker("Edition", selection: $second) {
            Text("Championship I").tag(false)
            Text("Championship II · Review").tag(true)
          }.labelsHidden().frame(width: 220)
            .onChange(of: second) {
              event = "league"
              selected = ""
              track = "All"
            }
          Text(table.count == 1 ? "1 player" : "\(table.count) players").foregroundStyle(
            Theme.quiet)
          Spacer()
          Picker("Track", selection: $track) {
            ForEach(["All", "Direct", "Guided"], id: \.self) { Text($0) }
          }.labelsHidden().pickerStyle(.segmented).frame(width: 224)
          Picker("Event", selection: $event) {
            ForEach(second ? Tournament.secondEvents : Tournament.events, id: \.self) {
              Text(Tournament.title($0))
            }
          }.labelsHidden().frame(width: 244)
            .onChange(of: event) { track = "All" }
        }
        HStack(alignment: .top, spacing: Theme.gap) {
          VStack(spacing: 10) {
            HStack(spacing: 12) {
              Heading(text: "#").frame(width: 26)
              Heading(text: "PLAYER  /  SOURCE")
              Spacer()
              Heading(text: "TRACK").frame(width: 58)
              Heading(text: "W    /    D    /    L").frame(width: 150)
              Heading(text: "SCORE").frame(width: 80, alignment: .trailing)
            }.padding(.horizontal, 12)
            ScrollView {
              LazyVStack(spacing: 4) {
                ForEach(table, id: \.result.id) { entry in
                  let row = entry.result
                  Button {
                    selected = row.id
                  } label: {
                    standing(row, entry.rank, row.id == active?.id)
                  }.buttonStyle(.plain)
                }
              }
            }.id(event + track)
            Text(note).font(.callout).foregroundStyle(Theme.quiet)
              .frame(maxWidth: .infinity, alignment: .leading)
          }.panel()
          if let row = active {
            profile(row, data.rows.filter { $0.id == row.id }).frame(width: 366).panel()
          } else {
            Text("Choose All to see this event’s players.").frame(width: 366).panel()
          }
        }
      }
    } else {
      ContentUnavailableView("Tournament data unavailable", systemImage: "trophy")
    }
  }

  private var note: String {
    switch event {
    case "duel":
      "Each Zero III player faces its Championship I counterpart on 512 openings in both colours."
    case "arena-direct": "Both policies play without search. The interval uses 512 opening pairs."
    case let key where key.hasPrefix("arena-"):
      "Matched process CPU per move with overrun carry. Both colours on "
        + (key == "arena-25" ? "256" : "512") + " openings."
    case "league":
      "64 openings, both colours against every other finalist. Filters keep the same opponents."
    case "screen": "96 qualifying openings, both colours. Finalists play on separate boards."
    case "perfect":
      "192 positions at ply 28, both colours. Perfect play scores 50% against this opponent."
    case "clock":
      "Both sides get 1 ms of thread CPU per turn. Direct plays immediately. Search can finish a simulation."
    case "calibrated":
      "The MCTS clock targets each Direct player’s mean time, with a two-simulation minimum."
    case "confirm":
      "All 2,401 four-move sequences, both colours on three streams. Positions can repeat."
    default:
      "192 matched openings, both colours. Guided uses up to 100 simulations. Direct uses none."
    }
  }
  private func ink(_ row: Tournament.Result) -> Color {
    row.track == "Direct" ? Theme.first : Theme.second
  }
  private func points(_ value: Double) -> String { String(format: "%.2f%%", value) }
  private func standing(_ row: Tournament.Result, _ rank: Int, _ active: Bool) -> some View {
    HStack(spacing: 12) {
      Text("\(rank)").foregroundStyle(active ? ink(row) : Theme.quiet).frame(width: 26)
      VStack(alignment: .leading, spacing: 3) {
        Text(row.name).font(.headline)
        Text(row.source).font(.callout).foregroundStyle(Theme.quiet)
      }.lineLimit(1).minimumScaleFactor(0.85)
      Spacer(minLength: 0)
      Text(row.track).foregroundStyle(ink(row)).frame(width: 58)
      HStack(spacing: 0) {
        Text("\(row.wins)").frame(width: 50)
        Text("\(row.draws)").frame(width: 50)
        Text("\(row.losses)").frame(width: 50)
      }
      Text(points(row.score)).font(.headline).frame(width: 80, alignment: .trailing)
    }.monospacedDigit().padding(.horizontal, 12).frame(height: 51)
      .background(
        active ? ink(row).opacity(0.13) : Theme.well, in: RoundedRectangle(cornerRadius: 9)
      )
      .contentShape(Rectangle())
  }
  private func profile(_ row: Tournament.Result, _ entries: [Tournament.Result]) -> some View {
    VStack(alignment: .leading, spacing: 10) {
      Text(row.name).font(.title2.bold())
      Text(row.source).foregroundStyle(Theme.quiet)
      HStack(alignment: .firstTextBaseline) {
        Text(points(row.score)).font(.largeTitle.bold()).foregroundStyle(ink(row))
        Spacer()
        Text("\(row.games) games")
      }
      Text("95% interval   \(points(row.lower)) – \(points(row.upper))").foregroundStyle(
        Theme.quiet)
      if row.event.hasPrefix("arena-") {
        Heading(text: "AGAINST ARENA")
        ForEach(Tournament.arena, id: \.self) { key in
          if let result = Self.secondData?.rows.first(where: { $0.event == key }) {
            Button {
              event = key
              track = "All"
            } label: {
              HStack {
                Text(Tournament.title(key))
                Spacer()
                Text(points(result.score)).bold()
              }.foregroundStyle(key == event ? ink(result) : Theme.quiet)
            }.buttonStyle(.plain)
          }
        }
        Text("The primary comparison uses one CPU second per move.").font(.callout)
      } else {
        HStack {
          cpu("PLAYER  /  MOVE", row.cpu)
          Spacer()
          cpu("OPPONENT  /  MOVE", row.otherCPU)
        }.padding(.vertical, 6)
      }
      Divider()
      if second, let right = row.right, let tested = row.tested {
        Heading(text: "SOLVER BENCHMARK")
        Text("\(right) / \(tested) optimal moves · " + points(100 * Double(right) / Double(tested)))
      }
      if !row.event.hasPrefix("arena-") {
        Heading(text: "OPPONENT LADDER")
        if entries.count == 1 {
          Text(
            second
              ? "Historical opponent in the round robin."
              : "This player competed in the qualifier only."
          ).foregroundStyle(Theme.quiet)
        } else {
          ForEach(Tournament.ladder, id: \.self) { key in
            if let item = entries.first(where: { $0.event == key }) {
              HStack {
                Text(Tournament.title(key)).frame(width: 142, alignment: .leading)
                GeometryReader { g in
                  Capsule().fill(Theme.line)
                  Capsule().fill(ink(item)).frame(width: g.size.width * item.score / 100)
                }.frame(height: 7)
                Text(points(item.score)).frame(width: 66, alignment: .trailing)
              }.frame(height: 18)
            }
          }
          if let exact = entries.first(where: { $0.event == "perfect" }),
            let right = exact.right, let tested = exact.tested
          {
            Divider()
            Text("\(right) / \(tested) optimal first moves").font(.headline)
            Text("Only endgames where the move can change the result count here.")
              .font(.callout).foregroundStyle(Theme.quiet).fixedSize(
                horizontal: false, vertical: true)
          }
        }
      }
      Spacer(minLength: 0)
      if let ref = Contender.Reference(id: row.id) {
        Button("Play against " + ref.name) { play(ref) }.buttonStyle(.borderedProminent)
      }
      Text("Win = 1 point     Draw = ½     Loss = 0").font(.callout).foregroundStyle(Theme.quiet)
    }.monospacedDigit().frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
  }
  private func cpu(_ label: String, _ us: Double?) -> some View {
    VStack(alignment: .leading, spacing: 4) {
      Heading(text: label)
      Text(us.map { String(format: "%.2f µs", $0) } ?? "—").font(.headline)
    }
  }
}
