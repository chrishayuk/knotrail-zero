// Training only. Same heuristic as Direct. Two independent opening cohorts.
#define main previous_main
#include "../direct/teach.cpp"
#undef main
int main(int argc,char** argv){
#ifdef __APPLE__
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
#endif
 assert(argc==2);
 mt19937_64 gen(atoi(argv[1]));
 unordered_set<U> seen;
 for(int fold=0;fold<2;++fold){
  int need=fold?8192:16384;
  while(need){
   U a=0,b=0;string line;
   int next=8+gen()%9;
   for(int t=0;t<=19 && need;t++){
    if(t==6 && hashkey(a,b)%4!=2*fold)break;
    auto l=land(a|b);
    if(holes(a)&l)break;
    auto opts=permitted(a,b);
    if(pop(holes(b)&l)>1)break;
    U act=0;
    if(t>=next && pop(opts)>=2 && seen.insert(hashkey(a,b)).second){
     int best=-5000;
     cout<<line;
     for(int i=0;i<7;i++){
      U m=col(i)&opts;
      int y=m?-search(b,a|m,9,-2000,2000,t%2==1):-3000;
      cout<<" "<<y;
      if(m){
       int z=y+int(gen()%27);
       if(z>best){best=z;act=m;}
      }
     }
     cout<<'\n';--need;next=t+1+gen()%3;
    }
    if(!act||gen()%5==0){
     int k=gen()%pop(opts);while(k--)opts&=opts-1;
     act=lo(opts);
    }
    line+=char(48+idx(act)/7);a|=act;swap(a,b);
   }
  }
  cerr<<argv[1]<<" "<<fold<<" "<<nodes<<" "<<double(clock())/CLOCKS_PER_SEC<<"\n";
 }
}
