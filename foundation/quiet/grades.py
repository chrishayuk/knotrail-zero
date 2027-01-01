from assess import *

for h in range(6):
    assert len(load("sample" + str(h))) == 8192
score(load("roots"), "newgrades")
