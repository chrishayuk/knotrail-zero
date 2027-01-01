// Assessment only. Permutations act on both an action and the names of its children.
#include "../direct/bits.h"
#include <iostream>
struct Act {int a,link[7];};
struct Grant {int head,veto;};
Act g[20000];Grant grant[2000];
using Map=array<int,7>;
bool check(U a,U b,int id,const Map &m){
 if(id<0)return false;
 auto &s=g[id];U z=land(a|b)&col(m[s.a]);if(!z)return false;
 a|=z;if(won(a))return true;
 U l=land(a|b);
 if(!l||(l&holes(b)))return false;
 for(int j=0;j<7;j++)if(U q=l&col(m[j]))
    if(!check(a,b|q,s.link[j],m))return false;
 return true;
}
int main(){
 int n,r;cin>>n>>r;assert(n<20000&&r<2000);
 for(int i=0;i<n;i++){cin>>g[i].a;for(auto &j:g[i].link)cin>>j;}
 for(int i=0;i<r;i++)cin>>grant[i].head>>grant[i].veto;
 int index,inc,good,loss;string p;
 while(cin>>index>>p>>inc>>good>>loss){
 auto [a,b]=parse(p);
 U ban=land(a|b)&col(inc);assert(ban&&!won(a|ban));
 int counts[2]={};int base=0;
 Map m={0,1,2,3,4,5,6};
 string first[2];
 do{
 for(int i=0;i<r;i++){
    auto [id,d]=grant[i];bool neg=d>=0;
    if(neg?(!loss||m[d]!=inc):!(good>>m[g[id].a]&1))continue;
    if(neg?check(b,a|ban,id,m):check(a,b,id,m)){
       if(!counts[neg]++){
         first[neg]=to_string(i)+".";for(int v:m)first[neg]+=char('0'+v);
       }
       if(is_sorted(m.begin(),m.end())||is_sorted(m.rbegin(),m.rend()))base++;
    }
 }
 }while(next_permutation(m.begin(),m.end()));
 cout<<index<<" "<<base;
 for(int j=0;j<2;j++)cout<<" "<<counts[j]<<" "<<(counts[j]?first[j]:"-");
 cout<<endl;
 }
}
