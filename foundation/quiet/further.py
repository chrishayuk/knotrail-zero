"""Post hoc solver checks. Run after all transfers and cuts are frozen."""

from check import *


def queries():
    return [x["q"] + m for x in load("response") for m in legal(x["q"])]


def path():
    return [q for r in load("interventions") for q in r["check"]["played"]]


if __name__ == "__main__":
    score(queries(), "replygrades")
    score(path(), "pathgrades")
