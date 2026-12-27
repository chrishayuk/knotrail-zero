import SwiftUI

/// Switch off something that was learned, and let both players think about the
/// same position.
struct LaboratoryView: View {
  @Binding var laboratory: Laboratory
  var moments: [Moment]
  var isCinema: Bool
  private static let treeHeights: ClosedRange<CGFloat> = 90...260

  var body: some View {
    HStack(alignment: .top, spacing: Theme.gap) {
      VStack(spacing: Theme.gap) {
        HStack(spacing: Theme.gap) {
          future(Laboratory.intact, "With everything it learned")
          future(Laboratory.changed, changedTitle)
        }
        if !isCinema { controls }
      }
      VStack(spacing: Theme.gap) {
        knowledge
        if !isCinema { evidence }
      }
      .frame(width: 380)
    }
    .task(id: laboratory.start) { await laboratory.solve() }
  }
  private var changedTitle: String {
    laboratory.without.count == 1 ? "Without one learned term" : "Without \(laboratory.without.count) learned terms"
  }
  private var cells: Set<Int> {
    guard let id = laboratory.marked, let part = laboratory.explain(Laboratory.intact)?.terms.first(where: { $0.id == id }) else { return [] }
    return Set(part.places.joined())
  }
  private func future(_ side: Int, _ title: String) -> some View {
    let match = laboratory.futures[side]
    let isStart = match.shownMoves == laboratory.start
    // After the move, the thought that led to it stays.
    let thought = match.thought ?? match.recording.thoughts[laboratory.start.count]
    return VStack(alignment: .leading, spacing: 14) {
      Text(title).font(.system(size: 20, weight: .semibold))
      BoardView(board: match.board, heat: isStart ? heat(thought) : [:], marked: isStart ? cells : [], last: isStart ? nil : match.lastCell).layoutPriority(1)
      verdict(side)
      SearchTreeView(thought: thought, colour: Theme.player(laboratory.start.count % 2 + 1))
        .frame(minHeight: Self.treeHeights.lowerBound, maxHeight: Self.treeHeights.upperBound)
      Spacer(minLength: 0)
    }
    .panel()
  }
  private func heat(_ thought: Thinking?) -> [Int: Double] {
    guard let thought else { return [:] }
    return Dictionary(uniqueKeysWithValues: thought.moves.map { ($0.move, Double($0.visits) / Double(max(1, thought.simulations))) })
  }
  @ViewBuilder private func verdict(_ side: Int) -> some View {
    if let move = laboratory.answer(side) {
      let value = laboratory.value(of: move)
      let best = laboratory.exact.compactMap(\.value).max()
      HStack(spacing: 8) {
        Text("Column \(move + 1)").font(.system(size: 17, weight: .semibold))
        if let value {
          Text(value > 0 ? "wins by force" : value == 0 ? "holds the draw" : "loses by force")
            .foregroundStyle(value == best ? Theme.good : Theme.bad)
          Text("by the exact solution").foregroundStyle(Theme.faint)
        }
      }
      .font(.system(size: 15))
    } else {
      Text("Player \(laboratory.start.count % 2 + 1) to move").font(.system(size: 15)).foregroundStyle(Theme.quiet)
    }
  }
  private var controls: some View {
    HStack {
      Menu("Moments") {
        ForEach(moments) { moment in
          Button("Run \(moment.seed), term \(moment.term), move \(moment.moves.count + 1)") { laboratory = Laboratory(moment) }
        }
      }
      .frame(width: 130).disabled(moments.isEmpty)
      Button("Think") { laboratory.think() }.disabled(laboratory.answer(0) != nil || laboratory.futures[0].isRunning)
      Button("Play On") { laboratory.playOn() }
      Button("Rewind") { laboratory.again() }
      Button("Restore All Terms") { laboratory.restore() }.disabled(laboratory.without.isEmpty)
      Spacer()
      Picker("Simulations", selection: $laboratory.simulations) {
        ForEach(Tuning.budgets, id: \.self) { Text($0.formatted()).tag($0) }
      }
      .frame(width: 190)
    }
  }
  private var knowledge: some View {
    let explained = laboratory.explain(Laboratory.intact)
    let parts = (explained?.terms ?? []).filter { $0.count > 0 || laboratory.without.contains($0.id) }
      .sorted { abs($0.part) > abs($1.part) }
    return VStack(alignment: .leading, spacing: 12) {
      HStack {
        Heading(text: "What it knows about this position")
        Spacer()
        if let explained { Text(percent(explained.value)).font(.system(size: 20, weight: .semibold).monospacedDigit()) }
      }
      ScrollView {
        LazyVStack(spacing: 6) { ForEach(parts) { row($0) } }
      }
    }
    .panel()
  }
  @ViewBuilder private func row(_ part: Explanation.Part) -> some View {
    if let term = laboratory.model?.terms[part.id] {
      let isOff = laboratory.without.contains(part.id)
      HStack(spacing: 12) {
        TermView(term: term, mine: laboratory.start.count % 2 + 1).frame(width: 74, alignment: .leading)
        VStack(alignment: .leading, spacing: 2) {
          Text("Term \(part.id), found by generation \(term.born)").font(.system(size: 13, weight: .medium))
          Text("Fits \(part.count) \(part.count == 1 ? "time" : "times")").font(.system(size: 12)).foregroundStyle(Theme.quiet)
        }
        Spacer()
        Text(part.part.formatted(.number.precision(.fractionLength(3)).sign(strategy: .always())))
          .font(.system(size: 13).monospacedDigit()).foregroundStyle(part.part >= 0 ? Theme.good : Theme.bad)
        Toggle("Use term \(part.id)", isOn: Binding(get: { !isOff }, set: { _ in laboratory.toggle(part.id) }))
          .labelsHidden().toggleStyle(.switch).controlSize(.mini)
      }
      .opacity(isOff ? 0.5 : 1).padding(8)
      .background(laboratory.marked == part.id ? Color.white.opacity(0.08) : .clear, in: RoundedRectangle(cornerRadius: 10))
      .contentShape(Rectangle())
      .onTapGesture { laboratory.marked = laboratory.marked == part.id ? nil : part.id }
    }
  }
  private var evidence: some View {
    VStack(alignment: .leading, spacing: 10) {
      HStack {
        Heading(text: "Computed by Knotrail")
        Spacer()
        Button(laboratory.isBusy ? "Computing…" : "Compute") { Task { await laboratory.prove() } }.disabled(laboratory.isBusy)
      }
      if let proof = laboratory.proof {
        Label(proof.same ? "Equal to the fast evaluator in every bit" : "Differs from the fast evaluator", systemImage: proof.same ? "checkmark.circle.fill" : "xmark.octagon.fill")
          .foregroundStyle(proof.same ? Theme.good : Theme.bad)
        Group {
          Text("\(proof.operations) operations, \(proof.uses) uses, \((Double(proof.microseconds) / 1_000).formatted(.number.precision(.fractionLength(1)))) ms")
          Text("Commit \(proof.commit.prefix(16))")
          Text("Cause \(proof.cause.prefix(16))")
          Text("Provenance \(proof.provenance.prefix(16))")
        }
        .font(.system(size: 12, design: .monospaced)).foregroundStyle(Theme.quiet)
      }
    }
    .font(.system(size: 13)).frame(maxWidth: .infinity, alignment: .leading).panel()
  }
}
