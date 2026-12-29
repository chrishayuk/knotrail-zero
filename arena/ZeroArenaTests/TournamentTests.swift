import XCTest

@testable import ZeroArena

final class TournamentTests: XCTestCase {
  func testPublishedField() throws {
    let cup = try Tournament.load()
    XCTAssertEqual(Set(cup.rows.map(\.event)), Set(Tournament.events))
    XCTAssertEqual(cup.standings("screen", track: "All").count, 66)
    let league = cup.standings("league", track: "All").map(\.result)
    XCTAssertEqual(league.count, 15)
    XCTAssertTrue(league.allSatisfy { $0.games == 14 * 128 })
    XCTAssertEqual(league.reduce(0) { $0 + $1.wins - $1.losses }, 0)
    for key in Tournament.ladder {
      let rows = cup.standings(key, track: "All").map(\.result)
      XCTAssertEqual(Set(rows.map(\.id)), Set(league.map(\.id)))
      XCTAssertTrue(rows.allSatisfy { $0.games == 384 })
    }
    XCTAssertEqual(cup.standings("league", track: "Direct").map(\.result.id),
                   league.filter { $0.track == "Direct" }.map(\.id))
    XCTAssertTrue(cup.standings("calibrated", track: "Guided").isEmpty)
  }

  func testTiesAndHalfPoints() {
    func player(_ id: String, _ wins: Int) -> Tournament.Result {
      .init(id: id, name: id, source: "", track: "Direct", event: "league",
            wins: wins, draws: 1, losses: 3 - wins, cpu: 1, otherCPU: 1, lower: 0,
            upper: 100, right: nil, tested: nil)
    }
    let cup = Tournament(rows: [player("c", 0), player("b", 2), player("a", 2)])
    let rows = cup.standings("league", track: "Direct")
    XCTAssertEqual(rows.map(\.rank), [1, 1, 3])
    XCTAssertEqual(rows.map(\.result.id), ["a", "b", "c"])
    XCTAssertEqual(rows[0].result.score, 62.5)
  }
}

extension TournamentTests {
  func testSecondFieldAndClockCup() throws {
    let second = try Tournament.load(second: true)
    XCTAssertEqual(Set(second.rows.map(\.event)), Set(Tournament.secondEvents))
    let league = second.standings("league", track: "All").map(\.result)
    XCTAssertEqual(league.count, 18)
    XCTAssertTrue(league.allSatisfy { $0.games == 17 * 128 })
    XCTAssertEqual(league.reduce(0) { $0 + $1.wins - $1.losses }, 0)
    let playable = league.compactMap { Contender.Reference(id: $0.id) }
    XCTAssertEqual(Set(playable), Set(Contender.Reference.allCases))
    for event in Tournament.ladder.prefix(7) {
      let standings = second.standings(event, track: "All")
      XCTAssertEqual(standings.count, 6)
      XCTAssertTrue(standings.allSatisfy { $0.result.games == 384 && $0.result.tested == 6705 })
    }
    for event in Tournament.arena {
      let rows = second.standings(event, track: "All")
      XCTAssertEqual(rows.count, 1)
      let row = try XCTUnwrap(rows.first?.result)
      XCTAssertEqual(row.id, event == "arena-direct" ? "iii-direct" : "iii-guided")
      XCTAssertEqual(row.games, event == "arena-25" ? 512 : 1024)
      XCTAssertTrue(row.lower < row.score && row.upper > row.score)
    }
    let duels = second.standings("duel", track: "All")
    XCTAssertEqual(duels.count, 3)
    XCTAssertTrue(duels.allSatisfy { $0.result.games == 1024 })
  }
}
