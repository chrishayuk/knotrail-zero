import XCTest

@testable import ZeroArena

final class ArenaTests: XCTestCase {
  func testTheBoardComesFromRust() throws {
    let start = try Engine.board("")
    XCTAssertEqual(start.cells.count, BoardShape.columns * BoardShape.rows)
    XCTAssertEqual(start.legal, Array(0..<BoardShape.columns))
    let won = try Engine.board("0101010")
    XCTAssertEqual([won.winner, won.line.count], [1, 4])
    XCTAssertThrowsError(try Engine.board("01010101"))
  }
  /// The first generations of a run may have learned nothing that was kept.
  func testEveryGenerationLoadsAndTheLastKnowsSomething() throws {
    for seed in Tuning.seeds {
      let sizes = try (1...Tuning.generations).map {
        try XCTUnwrap(Catalogue.model(of: .zero(seed: seed, generation: $0))).terms.count
      }
      XCTAssertGreaterThan(try XCTUnwrap(sizes.last), sizes[0])
      XCTAssertEqual(try Catalogue.model(of: .guided(seed: seed))?.terms.count, sizes.last)
    }
  }
  func testPicturesAddUpToTheBudget() {
    for budget in [1, 7, 48, 100, 301, 10_000] {
      let parts = MatchModel.parts(of: budget)
      XCTAssertEqual(parts.reduce(0, +), budget)
      XCTAssertFalse(parts.contains(0))
    }
  }
  func testAnExplanationAddsUpAndATermCanBeSwitchedOff() throws {
    let model = try XCTUnwrap(Catalogue.model(of: Catalogue.latest))
    let whole = try model.explain("3342", without: [])
    XCTAssertEqual(whole.raw, whole.terms.reduce(whole.bias) { $0 + $1.part }, accuracy: 1e-12)
    let term = try XCTUnwrap(whole.terms.first { $0.part != 0 })
    let less = try model.explain("3342", without: [term.id])
    XCTAssertEqual(whole.raw - less.raw, term.part, accuracy: 1e-12)
    XCTAssertTrue(try model.prove("3342", without: [term.id]).same)
  }
  @MainActor func testAMatchComesBackFromItsFileAndADamagedOneIsRefused() throws {
    let match = Snapshots.match(plies: 6)
    XCTAssertEqual(match.moves.count, 6)
    let file = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? FileManager.default.removeItem(at: file) }
    try match.write(to: file)
    XCTAssertEqual(try Recording.read(from: file), match)
    var damaged = match
    damaged.moves += "9"
    try damaged.write(to: file)
    XCTAssertThrowsError(try Recording.read(from: file))
  }
  @MainActor func testAMatchPlaysToItsEndAndCanBranch() async throws {
    let quick = Contender(mind: Catalogue.latest, simulations: 20)
    let match = MatchModel(quick, Contender(mind: .playouts, simulations: 20))
    match.speed = 1_000
    match.start()
    for _ in 0..<2_000 where match.isRunning { try await Task.sleep(for: .milliseconds(20)) }
    XCTAssertTrue(match.board.over)
    XCTAssertNil(match.failure)
    match.look(at: 3)
    let kept = match.shownMoves
    match.branchHere()
    XCTAssertEqual(match.recording.moves, kept)
    XCTAssertEqual(match.recording.thoughts.count, 3)
  }
  func testTheTreeKeepsBranchesInsideAndMarksTheExpectedLine() throws {
    let thought = try SearchRun(model: nil, without: [], moves: "", seed: 1).step(500)
    let size = CGSize(width: 300, height: 200)
    let spots = SearchTreeView.layout(thought, in: size)
    XCTAssertEqual(spots.count, thought.tree.count)
    XCTAssertTrue(spots.allSatisfy { CGRect(origin: .zero, size: size).contains($0.point) })
    XCTAssertEqual(spots.filter(\.isExpected).count, thought.tree.filter { thought.line.hasPrefix($0.path) }.count)
  }
  /// Every moment that the app offers must happen on this machine.
  func testEveryGenerationHasAMeasuredStrength() {
    let all = Strength.all()
    XCTAssertEqual(all.map(\.id), Tuning.seeds.flatMap { seed in (1...Tuning.generations).map { "\(seed)-\($0)" } })
    XCTAssertTrue(all.allSatisfy { (0...1).contains($0.points) && $0.margin > 0 })
    XCTAssertNil(Strength(line: "1 2 much 0.1"))
  }
  func testAnExamTellsWhatWasKeptLearnedLostAndNeverKnown() throws {
    let exam = try XCTUnwrap(Exam(text: "1e 1p 2e\n33 0 23 243\n4 1 3 131\n5 -1 0 111\n"))
    XCTAssertEqual(exam.players.map(\.part), ["evaluation", "policy", "evaluation"])
    XCTAssertEqual(exam.questions.map(\.states), [
      [.kept, .lost, .kept], [.unknown, .acquired, .lost], [.unknown, .unknown, .unknown],
    ])
    XCTAssertEqual(exam.shares, [1.0 / 3, 1.0 / 3, 1.0 / 3])
    XCTAssertEqual(exam.questions(.lost).map(\.moves), ["4"])
    XCTAssertEqual(exam.questions(.changed).map(\.settled), [2, 2])
    XCTAssertNil(Exam(text: "1e 1p\n33 0 23 2\n"))
  }
  /// The app must ship the answers, and Rust must agree on who may move where.
  func testEveryRunHasItsExam() throws {
    for seed in Tuning.seeds {
      let exam = try XCTUnwrap(Exam.of(seed: seed))
      XCTAssertGreaterThan(exam.questions.count, 500)
      for question in exam.questions.prefix(20) {
        XCTAssertTrue(question.keeping.isSubset(of: try Engine.board(question.moves).legal))
      }
    }
  }
  func testEveryMomentHappens() throws {
    let moments = Moment.all()
    XCTAssertFalse(moments.isEmpty)
    for moment in moments {
      let exact = try Engine.exact(moment.moves)
      func value(_ move: Int) throws -> Int { try XCTUnwrap(exact.first { $0.move == move }?.value) }
      XCTAssertEqual(try value(moment.good), moment.goodValue)
      XCTAssertEqual(try value(moment.bad), moment.badValue)
      for budget in [100, Tuning.usualBudget, 1_000] {
        let whole = try choice(moment, without: [], budget)
        let less = try choice(moment, without: [moment.term], budget)
        XCTAssertEqual(try value(whole), moment.goodValue)
        XCTAssertLessThan(try value(less), moment.goodValue)
        if budget == Tuning.usualBudget { XCTAssertEqual([whole, less], [moment.good, moment.bad]) }
      }
    }
  }
  private func choice(_ moment: Moment, without: Set<Int>, _ budget: Int) throws -> Int {
    let mind = Contender.Mind.zero(seed: moment.seed, generation: Tuning.generations)
    let model = try XCTUnwrap(Catalogue.model(of: mind))
    return try SearchRun(model: model, without: without, moves: moment.moves, seed: 1).step(budget).best
  }
}
