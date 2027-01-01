// Reuse precisely the bounded training teacher on an identical board sample.
#define main original_teacher
#include "teach.cpp"
#undef main
int main(){
#ifdef __APPLE__
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
#endif
 string p;
 int n=0;
 while(cin>>p){
  auto [a,b]=parse(p);
  U mask=permitted(a,b);
  assert(p.size()<6||hashkey(parse(p.substr(0,6)).a,parse(p.substr(0,6)).b)%2==0);
  cout<<p;
  for(int i=0;i<7;i++){
   int v;cin>>v;assert(cin);
   U m=mask&col(i);
   assert((v==-3000)==!m);
   cout<<" "<<(m?-search(b,a|m,11,-2000,2000,p.size()%2==1):-3000);
  }
  cout<<"\n";
  n++;
 }
 assert(n==16384);
 cerr<<n<<" 12 "<<nodes<<" "<<double(clock())/CLOCKS_PER_SEC<<"\n";
}
