// Training executable only. No calls to external players, exact tables or solvers.
#include "bits.h"
#include <cstdio>
#include <cmath>
#include <ctime>
#include <random>
#include <iostream>
#include <unordered_set>
#ifdef __APPLE__
#include <pthread/qos.h>
#endif
static long long nodes=0;
constexpr int middle[]={3,2,4,1,5,0,6};
constexpr U central=63ull<<21, inside=central|(central>>7)|(central<<7);
static inline int evaluate(U a,U b,U space,U legal,bool first){
 U t=holes(a)&space,good=first?odd:even;
 int val=2*pop(a&inside)+pop(a&central);
 val+=13*pop(t)+23*pop(t&good)+11*pop(t&(legal<<1));
 val+=55*pop(t&(t>>1));
 // Adjacent pairs that can still become a four.
 for(int d:{1,6,7,8}){
  U q=(space|a);
  q=q&(q>>d)&(q>>(2*d))&(q>>(3*d));
  U z=a|(a>>d),w=z>>(2*d);
  val+=4*pop(q&z&w)+5*pop(q&a&(a>>d))+5*pop(q&(a>>(2*d))&(a>>(3*d)));
 }
 return val;
}
struct Entry{U key=0;short v=0; char depth=0,bound=0;};
Entry table[1<<19];
int search(U a,U b,int depth,int alpha,int beta,bool first){
 ++nodes;
 U z=a|b,l=land(z);
 if(!l)return 0;
 if(holes(a)&l)return 1000+depth;
 U danger=holes(b),threat=danger&l;
 if(threat&(threat-1))return -999-depth;
 U options=(threat?threat:l)&~(danger>>1);
 if(!options)return -999-depth;
 if(depth<=0) return clamp(evaluate(a,b,full^z,l,first)-evaluate(b,a,full^z,l,!first),-500,500);
 U hash=2*a+b;
 Entry &tt=table[(hash*0x9e3779b97f4a7c15ULL)>>(64-19)];
 if(tt.key==hash&&tt.depth==depth&&(tt.bound==0||(tt.bound==1?tt.v>=beta:tt.v<=alpha)))return tt.v;
 int orig=alpha,best=-2000;
 U priority=0;
 if(depth>=3)for(U r=options;r;r&=r-1){
  U m=lo(r);
  if(holes(a|m)&land(z|m))priority|=m;
 }
 for(U g:{priority,options^priority}){
  if(!g)continue;
  for(int x:middle)if(U m=col(x)&g){
   int v=-search(b,a|m,depth-1,-beta,-alpha,!first);
   best=max(v,best);
   alpha=max(alpha,best);if(alpha>=beta)break;
  }
  if(alpha>=beta)break;
 }
 tt={hash,(short)best,(char)depth,(char)(best<=orig?-1:best>=beta?1:0)};
 return best;
}
int main(int argc,char **argv){
#ifdef __APPLE__
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
#endif
 assert(argc==4);
 int n=atoi(argv[1]),dep=atoi(argv[2]);
 mt19937_64 rng(strtoull(argv[3],nullptr,10));
 unordered_set<U> seen;
 int produced=0;
 while(produced<n){
  U a=0,b=0;string history;
  int length=6+rng()%12;
  if(rng()%10==0)length=1+rng()%5;
  for(int t=0;t<39&&produced<n;t++){
   if(t==6 && hashkey(a,b)%2)break;
   U l=land(a|b);
   if(!l||(holes(a)&l))break;
   U opts=permitted(a,b);
   int count=pop(opts);
   bool record=count>=2 && t>=length && seen.insert(hashkey(a,b)).second;
   U move=0;
   if(record){
    int best=-5000;
    int scores[7];
    for(int i=0;i<7;i++){
     U m=opts&col(i);
     if(!m){scores[i]=-3000;continue;}
     int score=-search(b,a|m,dep-1,-2000,2000,(t&1)==1);
     scores[i]=score;
     int v=score+int(rng()%27);
     if(v>best){best=v;move=m;}
    }
    cout<<history;
    for(int score:scores)cout<<" "<<score;
    cout<<"\n";
    ++produced;
    length=t+1+rng()%4;
   }
   if(!move||rng()%100<20){
    int k=rng()%count;
    U r=opts;while(k--)r&=r-1;move=lo(r);
   }
   history+=char('0'+idx(move)/7);
   a|=move;swap(a,b);
  }
 }
 cerr<<n<<" "<<dep<<" "<<argv[3]<<" "<<nodes<<" "<<(double(clock())/CLOCKS_PER_SEC)<<"\n";
}
