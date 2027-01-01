#include "direct.h"
#include <random>
#include <iostream>
// Compare masks to a slow coordinate grid, including unusable holes.
U simple(U a){
 U x=0;
 for(int i=0;i<7;i++)for(int j=0;j<6;j++){
  U m=1ull<<(7*i+j);
  if(a&m)continue;
  for(int dx:{0,1})for(int dy:{-1,0,1}){
   if(dx==0&&dy!=1)continue;
   int k=1;
   for(int s:{-1,1})for(int n=1;n<4;n++){
    int u=i+n*dx*s,v=j+n*dy*s;
    if(u<0||v<0||u>=7||v>=6||!(a&(1ull<<(7*u+v))))break;
    k++;
   }
   if(k>=4)x|=m;
  }
 }
 return x;
}
int main(){
 mt19937_64 rng(708980);
 int n=0;
 for(int r=0;r<1500;r++){
  U a=0,b=0;
  while(land(a|b)&&!won(b)){
   U l=land(a|b);
   assert((holes(a)&~a)==simple(a));
   auto t=permitted(a,b);assert(t&&!(t&~l));
   U m=lo(t);
   auto u=features(a,b,m,3),v=features(flip(a),flip(b),flip(m),3);
   for(int j=0;j<u.n;j++)if(u.x[j]!=v.x[j])cerr<<j<<" "<<(int)u.x[j]<<" "<<(int)v.x[j]<<" "<<a<<" "<<b<<" "<<m<<endl;
   assert(equal(u.x,u.x+u.n,v.x));
   for(int i=rng()%pop(l);i;i--)l&=l-1;
   swap(a,b);b|=lo(l);n++;
  }
 }
 cout<<n<<" legal mask / reflection checks\n";
}
