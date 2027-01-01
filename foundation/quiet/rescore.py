from assess import *

r = load("rep")
score([r[i] for i in load("which")], "repgrades")
