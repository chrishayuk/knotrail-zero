int main(int argc,char**argv){
#ifdef __APPLE__
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
#endif
 string line;int depth,variant;
 while(cin>>depth>>variant>>line){
  salt=U(variant)*0x9e3779b97f4a7c15ULL;
  clock_t t=clock(); nodes=0;
  auto [a,b]=parse(line); U l=land(a|b),opts=permitted(a,b);
  bool immediate=holes(a)&l;
  for(int i=0;i<7;i++){
   U m=col(i)&opts;
   int v=!m?-3000:immediate?1000+depth:-search(b,a|m,depth-1,-2000,2000,line.size()%2==1);
   cout<<v<<" ";
  }
  cout<<nodes<<" "<<clock()-t<<endl;
 }
}
