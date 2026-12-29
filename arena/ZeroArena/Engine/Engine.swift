import Foundation
import ZeroBridge

struct EngineError: Error, CustomStringConvertible {
  var description: String
}

/// Everything that Rust computes. Swift knows no rule of the game.
enum Engine {
  private struct Refusal: Codable { var error: String }

  fileprivate static func read<T: Decodable>(_ text: UnsafeMutablePointer<CChar>?) throws -> T {
    guard let text else { throw EngineError(description: "The engine gave no answer") }
    defer { zero_free(text) }
    let data = Data(bytes: text, count: strlen(text))
    if let refusal = try? JSONDecoder().decode(Refusal.self, from: data) {
      throw EngineError(description: refusal.error)
    }
    return try JSONDecoder().decode(T.self, from: data)
  }
  static func third(_ role: UInt32, _ moves: String, _ simulations: Int) throws -> Thinking {
    guard let n = UInt32(exactly: simulations) else { throw EngineError(description: "Invalid budget") }
    return try read(zero_iii_play(role, moves, n))
  }
  static func board(_ moves: String) throws -> Board { try read(zero_board(moves)) }
  static func exact(_ moves: String, limit: UInt64 = Tuning.exactLimit) throws -> [ExactMove] {
    try read(zero_truth(moves, limit))
  }
}

/// A learned evaluation. It never changes, so several threads may read it.
final class LearnedModel: @unchecked Sendable {
  fileprivate let pointer: OpaquePointer
  let terms: [Term]

  init(text: String) throws {
    guard let pointer = zero_model(text) else {
      throw EngineError(description: "This file is not a learned model")
    }
    self.pointer = pointer
    do { terms = try Engine.read(zero_terms(pointer)) } catch {
      zero_model_drop(pointer)
      throw error
    }
  }
  deinit { zero_model_drop(pointer) }

  func direct(_ moves: String) throws -> Thinking { try Engine.read(zero_direct(pointer, moves)) }

  func explain(_ moves: String, without: Set<Int>) throws -> Explanation {
    try Engine.read(zero_explain(pointer, Self.list(without), moves))
  }
  func prove(_ moves: String, without: Set<Int>) throws -> KnotrailProof {
    try Engine.read(zero_knotrail(pointer, Self.list(without), moves))
  }
  fileprivate static func list(_ ids: Set<Int>) -> String {
    ids.sorted().map(String.init).joined(separator: ",")
  }
}

/// One search. Only one task at a time may use it.
final class SearchRun: @unchecked Sendable {
  private let pointer: OpaquePointer

  /// Without a model the search plays random games to judge a position.
  init(model: LearnedModel?, without: Set<Int>, moves: String, seed: UInt64) throws {
    guard let pointer = zero_search(model?.pointer, LearnedModel.list(without), moves, seed) else {
      throw EngineError(description: "There is nothing to search in this position")
    }
    self.pointer = pointer
  }
  deinit { zero_search_drop(pointer) }

  func step(_ simulations: Int, branches: Int = Tuning.branches) throws -> Thinking {
    try Engine.read(zero_search_step(pointer, UInt32(simulations), UInt32(branches)))
  }
}
