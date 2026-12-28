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
