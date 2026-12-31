#define main original_main
#include "../direct/teach.cpp"
#undef main
int main(){
 string p;int depth;
 while(cin>>depth>>p){
 auto [a,b]=parse(p); U opts=permitted(a,b);nodes=0;
 for(int i=0;i<7;i++){
 U m=opts&col(i);
 int val=!m?-3000:won(a|m)?1000+depth:-search(b,a|m,depth-1,-2000,2000,p.size()%2==1);
 cout<<val<<" ";
 }
 cout<<nodes<<endl;
 }
}
