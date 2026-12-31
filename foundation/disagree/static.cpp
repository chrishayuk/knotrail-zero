// Spatial joins over annotated columns and one/two-gap line maps.
// The interpreter never generates a reply board. dx and dy name bound columns.
#include "../direct/direct.h"
extern "C" unsigned long long invoke(const char* line,int a,int count,int *pairs){
 auto [us,them]=parse(line);
 U occupied=us|them,m=col(a)&land(occupied);
 if(!m||won(us|m))return 0;
 U free=land(occupied|m);
 Map own(us|m,them,m,free),other(them,us|m,m,free);
 U demand=own.live;
 if(other.live||pop(demand)!=1)return 0;
 int b=idx(demand)/7;
 U available=(free^demand)|((demand<<1)&full),r=0;
 // Static rival finish holes are old holes or the other end of a two-gap line through demand.
 U danger=other.win|other.link[idx(demand)];
 for(int k=0;k<count;k++){
  int dx=pairs[2*k],dy=pairs[2*k+1];
  for(int sign:{-1,1}){
   if(a+sign*dx!=b)continue;
   int colC=a+sign*dy;
   if(colC<0||colC>=7)continue;
   U c=available&col(colC);
   if(!c)continue;
   U targets=(available^c)|((c<<1)&full);
   if(!(targets&danger)&&pop(own.link[idx(c)]&targets)>=2)r|=1ULL<<k;
  }
 }
 return r;
}
