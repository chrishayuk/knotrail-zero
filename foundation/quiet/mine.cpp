// Autonomous teaching only. Emit an action and a total map of defensive replies.
#include "bounded.h"
#include <iostream>
string expand(U a,U b,int n,int m,int&quiet){
 string s(1,'0'+m);
 a|=land(a|b)&col(m);
 if(won(a))return s+"!";
 U l=land(a|b);
 assert(n>1&&l&&!(holes(b)&l));
 quiet+=!(holes(a)&l);
 for(int i=0;i<7;i++){
    U x=l&col(i);
    if(!x){s+='-';continue;}
    int r=prove(a,b|x,n-1);
    assert(r>=0);
    s+=expand(a,b|x,n-1,r,quiet);
 }
 return s;
}
int main(){
 string p; int base,prefer;
 while(cin>>p>>base>>prefer){
    auto [a,b]=parse(p);
    U l=land(a|b),x=l&col(base);
    assert(x&&!won(a|x)&&!(holes(a)&l));
    bool neg=false,pos=false;
    cout<<p;
    for(int n=2;n<=6;n++){
       if(prefer&&!neg){
          int m=prove(b,a|x,n);
          if(m>=0){int k=0;auto q=expand(b,a|x,n,m,k);cout<<" -"<<n<<" "<<k<<" "<<q;neg=true;}
       }
       if(!pos){
          int m=prove(a,b,n);
          if(m>=0){int k=0;auto q=expand(a,b,n,m,k);cout<<" "<<n<<" "<<k<<" "<<q;pos=true;}
       }
    }
    cout<<'\n';
 }
}
