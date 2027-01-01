#include "bounded.h"
#include <iostream>
int main(){
 string p;int m;
 while(cin>>p>>m){
  auto [a,b]=parse(p);
  U x=land(a|b)&col(m);
  assert(x&&!won(a|x));
  cout<<p;
  for(int n=3;n<=6;n++)cout<<" "<<prove(a,b,n)<<" "<<prove(b,a|x,n);
  cout<<'\n';
 }
 cerr<<calls<<" calls\n";
}
