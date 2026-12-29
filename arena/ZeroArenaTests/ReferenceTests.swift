import XCTest

@testable import ZeroArena

final class ReferenceTests: XCTestCase {
  @MainActor func testFrozenPlayersAndRecording() async throws {
    let match = MatchModel(Contender.Reference.direct.player, Contender.Reference.guided.player)
    match.speed = 100
    for ref in Contender.Reference.allCases {
      match.setPlayer(match.board.turn - 1, ref.player)
      let legal = match.board.legal
      let before = match.cursor
      match.step()
      for _ in 0..<1000 where match.isRunning { try await Task.sleep(for: .milliseconds(5)) }
      XCTAssertNil(match.failure)
      XCTAssertEqual(match.cursor, before + 1)
      let choice = try XCTUnwrap(match.recording.thoughts.last ?? nil)
      XCTAssertTrue(legal.contains(choice.best))
      XCTAssertEqual(choice.simulations, ref.searchFree ? 0 : 100)
      if ref.searchFree {
        XCTAssertNil(match.recording.values[before])
        XCTAssertTrue(choice.tree.isEmpty)
        XCTAssertEqual(choice.moves.map(\.value).reduce(0, +), 1, accuracy: 0.00001)
      }
    }
    let data = try JSONEncoder().encode(match.recording)
    XCTAssertEqual(try JSONDecoder().decode(Recording.self, from: data), match.recording)
  }

  func testOptionalExternalPlayers() async throws {
    guard ProcessInfo.processInfo.environment["ZERO_TEST_NEURAL"] == "1" else {
      throw XCTSkip("Use ZERO_TEST_NEURAL=1 with PyTorch and NumPy installed")
    }
    for size in Contender.Neural.allCases {
      for budget in [0, 16] {
        let answer = try await NeuralOpponent.shared.think(size, "0123", budget)
        XCTAssertEqual(answer.simulations, budget)
        XCTAssertTrue(try Engine.board("0123").legal.contains(answer.best))
        XCTAssertEqual(answer.moves.map(\.visits).reduce(0, +), max(0, budget - 1))
      }
    }
  }
}
