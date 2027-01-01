// Offline finite-horizon teacher. Horizon counts moves by the attacker.
#include "../direct/bits.h"
constexpr int order[]={3,2,4,1,5,0,6};
struct Memo {U key; int fuel; int move;};
inline Memo cache[1<<19];
inline long long calls=0;
inline int prove(U a,U b,int n);
inline bool covers(U a,U b,int n){
 if(won(a))return true;
 U l=land(a|b);
 if(n<=1||!l||(holes(b)&l))return false;
 U w=holes(a)&l;
 if(pop(w)>1)return true;
 if(w)return prove(a,b|w,n-1)>=0;
 for(int j:order)if(U m=col(j)&l)if(prove(a,b|m,n-1)<0)return false;
 return true;
}
inline int prove(U a,U b,int n){
 calls++;
 U l=land(a|b),w=holes(a)&l;
 if(w)return idx(w)/7;
 if(n<=1||!l)return -1;
 U key=2*a+b;
 Memo& rec=cache[(key*0x9e3779b97f4a7c15ULL)>>(64-19)];
 if(rec.key==key&&rec.fuel==n)return rec.move;
 U v=permitted(a,b);
 int r=-1;
 for(int j:order)if(U m=col(j)&v)if(covers(a|m,b,n)){r=j;break;}
 rec={key,n,r};
 return r;
}
