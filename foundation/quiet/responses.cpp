// Assessment only. Find the intersection of legal winning continuations
// over the observed replies, at a fixed remaining horizon.
#include "bounded.h"
#include <iostream>
int main(){
 string p;int n;
 while(cin>>p>>n){
    auto [defend,attack]=parse(p);
    U replies=land(attack|defend);
    assert(!won(attack)&&!(holes(defend)&replies));
    int common=127;
    for(int i=0;i<7;i++){
        U reply=replies&col(i);if(!reply)continue;
        U l=land(defend|attack|reply);int mask=0;
        for(int j=0;j<7;j++)if(l&col(j))
            if(covers(attack|(l&col(j)),defend|reply,n))mask|=1<<j;
        assert(mask);common&=mask;
        cout<<i<<":"<<mask<<" ";
    }
    cout<<common<<'\n';
 }
}
