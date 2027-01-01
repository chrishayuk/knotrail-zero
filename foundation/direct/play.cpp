#include "direct.h"
extern "C" Policy* load_policy(const char* spec){return new Policy(spec);}
extern "C" void release_policy(Policy* p){delete p;}
extern "C" void score_actions(Policy *p,const char *s,int *out){
 auto [a,b]=parse(s);
 U mask=permitted(a,b);
 for(int i=0;i<7;i++){
  U m=mask&col(i);
  out[i]=!m?-100000000:mask==m?0:p->rank(a,b,m);
 }
}
extern "C" U group_key(const char *s){
 auto [a,b]=parse(s);
 return hashkey(a,b);
}
// Fixed alternative: use the two-hole motifs lexicographically. Only
// simultaneous spatial masks on the move annotation, no game transitions.
extern "C" void guarded(Policy *p,const char *s,int *out){
 score_actions(p,s,out);
 auto [a,b]=parse(s);
 U mask=permitted(a,b);
 if(!(mask&(mask-1))||(mask&holes(a)))return;
 for(U v=mask;v;v&=v-1){
  U m=lo(v),l=land(a|b|m);
  Map mine(a|m,b,m,l),other(b,a|m,m,l);
  U w=mine.live;
  if(other.live)continue;
  if((w&(w-1))||((w<<1)&mine.win)){
   out[idx(m)/7]+=1000000;
   continue;
  }
  U hazard=0;
  for(U r=(w?w:l)&~(mine.win>>1);r;r&=r-1){
   U edge=other.link[idx(r)]&(l|(lo(r)<<1));
   if((edge&(edge-1))||(edge&(other.win>>1)))hazard|=lo(r);
  }
  if(hazard)out[idx(m)/7]-=1000000;
 }
}
