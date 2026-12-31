// Training only. Enumerate constructive arguments and opponent refutations.
#include "../direct/bits.h"
#include <iostream>
void seek(U us,U them,string path,int budget){
 U avail=land(us|them);
 if(!budget||holes(us)&avail)return;
 for(U v=avail;v;v&=v-1){
  U p=lo(v), free=land(us|them|p);
  if(holes(them)&free)continue;
  U want=holes(us|p)&free;
  if(!want)continue;
  string q=path+char('0'+idx(p)/7);
  if(pop(want)>1)cout<<' '<<q;
  else seek(us|p,them|want,q+char('0'+idx(want)/7),budget-1);
 }
}
int main(){
 string line;
 while(cin>>line){
  auto [a,b]=parse(line);
  cout<<line;
  seek(a,b,"",5);
  for(U v=permitted(a,b);v;v&=v-1){
   U p=lo(v);
   if(!won(a|p))seek(b,a|p,string(1,char('0'+idx(p)/7)),5);
  }
  cout<<'\n';
 }
}
