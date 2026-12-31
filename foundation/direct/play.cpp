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
