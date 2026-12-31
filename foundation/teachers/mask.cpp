#include "../direct/bits.h"
extern "C" int mask(const char* line){
 auto [a,b]=parse(line); U l=land(a|b);
 if(won(b)||!l)return -1;
 U p=permitted(a,b);
 int r=0;
 for(int i=0;i<7;i++)if(p&col(i))r|=1<<i;
 return r|((holes(a)&l)?128:0);
}
