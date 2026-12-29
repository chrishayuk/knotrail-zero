import Foundation

/// Only a size, the moves and the search budget cross the process boundary.
/// One request at a time keeps saved replies paired with their own board.
actor NeuralOpponent {
  static let shared = NeuralOpponent()
  private var child: Process?
  private var input: FileHandle?
  private var output: FileHandle?

  private func start() throws {
    let env = ProcessInfo.processInfo.environment
    let base: URL
    if let path = env["ZERO_ARENA_PLAYERS"] {
      base = URL(fileURLWithPath: path).deletingLastPathComponent().deletingLastPathComponent()
        .appendingPathComponent("neural")
    } else if let resources = Bundle.main.resourceURL {
      base = resources.appendingPathComponent("Neural")
    } else {
      throw EngineError(description: "Neural opponent files unavailable")
    }
    let options = [env["ZERO_NEURAL_PYTHON"], "/usr/local/bin/python3", "/opt/homebrew/bin/python3", "/usr/bin/python3"]
    guard let python = options.compactMap({ $0 }).first(where: FileManager.default.isExecutableFile(atPath:)) else {
      throw EngineError(description: "Install Python 3 with PyTorch and NumPy to play the neural opponents")
    }
    let p = Process()
    let request = Pipe(), response = Pipe()
    p.executableURL = URL(fileURLWithPath: python)
    p.arguments = ["-I", "-B", base.appendingPathComponent("arena_server.py").path]
    p.standardInput = request
    p.standardOutput = response
    try p.run()
    child = p
    input = request.fileHandleForWriting
    output = response.fileHandleForReading
  }

  func think(_ size: Contender.Neural, _ moves: String, _ budget: Int) throws -> Thinking {
    if child?.isRunning != true { try start() }
    guard let input, let output else { throw EngineError(description: "Could not open the opponent") }
    var data = try JSONSerialization.data(withJSONObject: [size.rawValue, moves, budget])
    data.append(10)
    try input.write(contentsOf: data)
    var reply = Data()
    while reply.last != 10 {
      let part = output.availableData
      if part.isEmpty || reply.count + part.count > 1_000_000 {
        if child?.isRunning == true { child?.terminate() }
        throw EngineError(description: "Neural opponent stopped. Check ZERO_NEURAL_PYTHON, PyTorch and NumPy.")
      }
      reply.append(part)
    }
    if let err = try? JSONDecoder().decode([String: String].self, from: reply), let message = err["error"] {
      throw EngineError(description: message)
    }
    let answer = try JSONDecoder().decode(Thinking.self, from: reply)
    guard answer.simulations == budget, try Engine.board(moves).legal.contains(answer.best) else {
      throw EngineError(description: "Invalid neural opponent reply")
    }
    return answer
  }
}
