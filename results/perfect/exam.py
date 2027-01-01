import subprocess,sys
L=[l.split() for l in open('work/arena/exam.txt')];c=lambda x:(x>0)-(x<0)
for f in sys.argv[1:]:
    o=subprocess.run(['target/release/examples/zero','play','connect-four',f],input=''.join('0 '+r[0]+'\n' for r in L),capture_output=True,text=True).stdout.split('\n')
    ok=sum(c(int(r[1+int(a.split()[0])]))==max(c(int(x)) for x in r[1:]) for r,a in zip(L,o))
    first=[(r,a) for r,a in zip(L,o) if len(r[0])%2==0 and max(int(x) for x in r[1:])>0]
    print(f,'keeps the best result on %.2f%% of %d solved boards; of %d where the first player is winning, %.2f%%'%(100*ok/len(L),len(L),len(first),100*sum(int(r[1+int(a.split()[0])])>0 for r,a in first)/len(first)))
