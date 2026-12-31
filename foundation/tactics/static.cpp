// Inference only. Compile the complete translated application set once.
// Each input slot is the kth empty cell of a specified column on the input.
// No opponent policy, reply enumeration, recursion, or successor construction.
#include "../direct/bits.h"
#include <vector>
struct Clause {
 int id,n;
 unsigned char address[10];
};
using Bank=vector<Clause>;
extern "C" Bank *compile_bank(int n,const int *table){
 auto *bank=new Bank;
 for(int i=0;i<n;i++,table+=11){
  for(int sign:{1,-1})for(int base=0;base<7;base++){
   int used[7]={};
   Clause q={i*14+(sign<0)*7+base,table[0],{}};
   bool ok=true,zero=true;
   for(int j=0;j<q.n;j++){
    int x=base+sign*table[j+1];
    if(x<0||x>=7||used[x]==6){ok=false;break;}
    q.address[j]=6*x+used[x]++;
    zero&=x==base;
   }
   if(ok&&(!zero||sign>0))bank->push_back(q);
  }
 }
 return bank;
}
extern "C" void dispose(Bank *b){delete b;}
static bool match(const Clause& q, U ours,U rival,const U *slot,U first){
 // Cumulative support sets for the *fixed* literals in this clause.
 // For each force, no rival finish may be reachable at that deadline.
 bool veto=q.n%2==0;
 U attack=veto?rival:ours, defence=veto?ours:rival;
 U required=0,blocked=veto?first:0;
 if(!first||(veto&&won(ours|first)))return false;
 for(int i=veto;i<q.n;i+=2){
    if(holes(attack|required)&land(ours|rival|required|blocked))return false;
    U point=slot[q.address[i]];
    if(!point)return false;
    required|=point;
    U frontier=land(ours|rival|required|blocked);
    U claims=holes(attack|required)&frontier;
    if(!claims||(holes(defence|blocked)&frontier)||won(attack|required))return false;
    if(i+1==q.n)return pop(claims)>1;
    U demand=slot[q.address[i+1]];
    if(demand!=claims)return false;
    blocked|=demand;
 }
 return false;
}
extern "C" int invoke_bank(Bank *b,const char* p,int *out){
 auto [a,r]=parse(p);
 U slot[42], l=land(a|r);
 for(int i=0;i<7;i++)for(int j=0;j<6;j++)slot[i*6+j]=((col(i)&l)<<j)&col(i);
 int k=0;
 U allowed=permitted(a,r);
 for(const Clause& q:*b)
    if((allowed&slot[q.address[0]])&&match(q,a,r,slot,slot[q.address[0]]))out[k++]=q.id;
 return k;
}
