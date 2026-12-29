"""Reduce the decision graph of each learned table without sampling an input.

For each order of its four questions, fold constant branches and intern identical
subtrees. Count reads under the uniform distribution over all 256 possible
addresses. This is an abstract cost alongside the actual dense player timings.
"""

from itertools import permutations
import numpy as np
from represent_structure import rows, table, arms


def reduce_row(leaves, order):
    # Nonnegative references point to tests. A negative reference is the
    # complement of the exact float32 bits of a terminal score.
    codes = ~leaves.reshape((4,) * 4).transpose(order).ravel().astype(np.int64)
    nodes = []
    lengths = {int(c): 0 for c in codes}
    for slot in reversed(order):
        parents = []
        for start in range(0, len(codes), 4):
            children = tuple(int(c) for c in codes[start : start + 4])
            if len(set(children)) == 1:
                parent = children[0]
            else:
                node = (int(slot), *children)
                if node not in nodes:
                    nodes.append(node)
                    lengths[len(nodes) - 1] = 1 + sum(lengths[i] for i in children) / 4
                parent = nodes.index(node)
            parents.append(parent)
        codes = parents
    assert len(codes) == 1
    return (lengths[codes[0]], len(nodes), codes[0], nodes)


def verify(t):
    total_nodes = 0
    cost = 0
    reads = np.zeros(5, int)
    for row in t:
        leaves = row["leaves"].view("<u4")
        expected, n, root, nodes = min(
            (reduce_row(leaves, order) for order in permutations(range(4))),
            key=lambda r: r[:2],
        )
        total_nodes += n
        cost += expected
        for code, leaf in enumerate(leaves):
            j = root
            depth = 0
            while j >= 0:
                slot, *children = nodes[j]
                j = children[(code >> (6 - 2 * slot)) & 3]
                depth += 1
            assert ~j == int(leaf)
            reads[depth] += 1
    assert reads @ np.arange(5) == cost * 256
    return [total_nodes, cost / len(t), *reads]


if __name__ == "__main__":
    data = []
    for arm in arms:
        result = verify(rows(arm, 1024))
        print(arm, result, flush=True)
        data.append([arm, *result])
    table(
        "reduced",
        "arm tests mean_uniform_reads reads0 reads1 reads2 reads3 reads4",
        data,
    )
