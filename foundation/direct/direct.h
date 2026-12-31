// Static spatial relations and additive decision rules only. No mutable game.
#pragma once
#include "bits.h"
#include <vector>
#include <sstream>
#include <cmath>
inline vector<U> make_lines(){
 vector<U> v;
 for(U r=full;r;r&=r-1)for(int d:{1,6,7,8}){
  U w=lo(r)*((1ULL<<(3*d))+(1ULL<<(2*d))+(1ULL<<d)+1);
  if(!(w&~full))v.push_back(w);
 }
 assert(v.size()==69);
 return v;
}
inline const auto lines=make_lines();
struct Row {
 unsigned char x[192]={};
 int n=0;
 void put(int a){assert(n<192&&a>=0);x[n++]=min(31,a);}
 void count(U x){put(pop(x));}
};
struct Map {
 U link[49]={},win,live,pairs=0;
 int through[4]={},by[4]={},ready[4]={};
 Map(U a,U b,U m,U legal){
  win=holes(a)&(full^(a|b)); live=win&legal;
  for(auto w:lines)if(!(b&w)){
   int k=pop(w&a);
   if(k>=4)continue;
   ++by[k];through[k]+=!!(w&m);
   U gap=w^ (w&a);
   ready[k]+=!(gap&~legal);
   if(k==2){
    U i=lo(gap),j=i^gap;
    link[idx(i)]|=j;link[idx(j)]|=i;pairs|=gap;
   }
  }
 }
};
// Feature levels are nested so that the same teacher supports ablations.
inline Row features(U a,U b,U m,int level){
 Row r;
 int x=idx(m)/7,y=idx(m)%7;
 U z=a|b|m,L=land(z), high=(L<<1)&full;
 bool first=!(pop(a|b)%2);
 Map us(a|m,b,m,L),them(b,a|m,m,L),blocked(b,a,m,land(a|b));
 r.put(abs(x-3));r.put(y);r.put(pop(z)/2);r.put(first);
 for(auto q:{&us,&blocked}){
  for(int k=0;k<4;k++)r.put(q->through[k]);
 }
 for(auto q:{&us,&them}){
  r.count(q->win);r.count(q->live);r.count(q->win&high);
  for(int k=1;k<4;k++){r.put(q->by[k]);r.put(q->ready[k]);}
 }
 if(!level)return r;
 for(auto q:{&us,&them}){
  auto e=q==&us?&them:&us;
  U good=(first==(q==&us))?odd:even,t=q->win,under=t>>1;
  U above=0; // all higher ranks of a column containing a lower threat
  for(int i=0;i<7;i++)if(U p=(t|e->win)&col(i))above|=col(i)&-(lo(p)<<1);
  r.count(t&good);r.count(t&~above);r.count(t&~above&good);
  r.count(t&~above&~e->win&good);
  r.count(t&(e->win));r.count(t&under);r.count(t&(e->win>>1));
  r.count(t&(L<<2)&(floorbit*60));r.count(t&(L<<3)&(floorbit*56));r.count(t&(m<<1));
  r.count(t&high&good);r.count(t&high&under);r.count(t&under&L);
  r.count(q->pairs&L);r.count(q->pairs&high);
  r.count(L&~(e->win>>1));r.count(t&~above&~good);
  U fork=0,force=0,vertical=0,drive=0,answer=0,forced=0,poison=0;
  int strong=0,two=0,out=0,rich=0;
  for(U v=L;v;v&=v-1){
   U p=lo(v),h=q->link[idx(p)],now=h&(L|(p<<1));
   if(now)force|=p;
   if(now&(now-1))fork|=p;
   if(now&(h>>1))vertical|=p;
   if(now&(e->win>>1))drive|=p;
   if(p&us.live)answer|=now;
   if((p<<1)&q->win)poison|=p;
   if((p<<1)&e->win)continue;
   two+=pop(now);out+=pop(h);rich+=pop(h&good);
   strong+=pop(now&~(e->pairs|e->win));
   if(now && !(now&e->pairs))forced|=p;
  }
  r.count(fork);r.count(force);r.count(vertical);r.count(drive);
  r.count(answer);r.count(fork&us.live);r.count(force&us.live);
  r.count(answer&(e->win>>1));r.count(answer&(t>>1));r.count(forced);
  r.count((fork|vertical|drive)&~(e->win>>1));r.count(force&poison);
  r.put(strong);r.put(two);r.put(out);r.put(rich);
  if(level<2)continue;
  // Intersections of threat edges, obligations and support. No reply is played.
  U reach=0,reveal=0,other=0;
  int traps=0,spare=0,veto=0,doubles=0;
  U safe=L&~(e->win>>1);
  for(U v=safe;v;v&=v-1){
   U p=lo(v),h=q->link[idx(p)],now=h&(L|(p<<1));
   if(now&~e->pairs)reach|=now;
   if(now&~(e->win>>1)){
    for(U s=now;s;s&=s-1){
     U w=lo(s);
     U counter=e->link[idx(w)]&((L&~p)|(w<<1)|(p<<1));
     veto+=!!counter;
     if(!counter)spare++;
     if((now>>1)&p)traps++;
    }
   }
   if((p<<1)&full){
    U g=q->link[idx(p)+1]&((L&~p)|((p<<2)&(floorbit*60)));
    if(g&(g-1))doubles++;
    if(p&us.live)reveal|=g;
    other|=g;
   }
  }
  r.count(reach);r.count(reveal);r.count(other);
  r.put(traps);r.put(spare);r.put(veto);r.put(doubles);
  r.count(safe&~force);r.count(safe&~poison);
  r.count(force&~(e->win>>1)&~e->pairs);
  r.count(safe&~e->pairs);r.count(safe&~q->pairs);
  r.count(t&(L<<4)&(floorbit*48));r.count(e->live&(t>>1));r.count(t&good&~e->win);
  r.count(t&(us.live<<1));r.count(t&~above&~e->win);
  r.count(answer&~q->pairs);r.count(answer&(us.live<<1));
 }
 return r;
}
struct Node{int key=-1,cut=0,right=0,score=0;};
using Tree=vector<Node>;
inline int apply_tree(const Tree& tree,const Row& r){
 int i=0;
 while(tree[i].key>=0){
  auto &n=tree[i];assert(n.key<r.n);
  i=r.x[n.key]<=n.cut?i+1:n.right;
 }
 return tree[i].score;
}
struct Policy{
 int level;
 vector<Tree> forest;
 explicit Policy(const char* spec){
  istringstream in(spec);int n;
  in>>level;
  while(in>>n){
   Tree t(n);
   for(auto &a:t)in>>a.key>>a.cut>>a.right>>a.score;
   assert(in);forest.push_back(t);
  }
  assert(!forest.empty());
 }
 int rank(U a,U b,U m) const{
  auto r=features(a,b,m,level);
  int total=0;
  for(auto &t:forest)total+=apply_tree(t,r);
  return total;
 }
};
