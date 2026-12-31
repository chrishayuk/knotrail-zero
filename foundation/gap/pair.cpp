extern "C" int gap(Policy* p,const char* line,int x,int y,int lead){
 auto [a,b]=parse(line);U l=land(a|b);
 auto r=contrast(observed(a,b,l&col(x),4),observed(a,b,l&col(y),4),lead);
 int total=0;for(auto &t:p->forest)total+=apply_tree(t,r);
 return total;
}
extern "C" int obs(const char* line,int x,int level,unsigned char* buf){
 auto [a,b]=parse(line);auto r=observed(a,b,land(a|b)&col(x),level);
 copy_n(r.x,r.n,buf);return r.n;
}
