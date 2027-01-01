#include "../quiet/bounded.h"
#include <iostream>
// Only assessment. Return the winning action bitmask for each defensive column.
int main(){
 string p;int inc,good,loss;
 while(cin>>p>>inc>>good>>loss){
    auto [a,b]=parse(p);
    for(int side=0;side<2;side++){
      if(side&&!loss)continue;
      U x=side?b:a,y=side?(a|(land(a|b)&col(inc))):b;
      for(int m=0;m<7;m++){
        U l=land(x|y)&col(m);
        if(!l||(!side&&!(good>>m&1)))continue;
        U u=x|l;
        for(int n=3;n<=6;n++){
          if(!covers(u,y,n))continue;
          // A win-in-one terminates the argument.
          int typ=won(u)?2:bool(holes(u)&land(u|y));
          cout<<p<<" "<<side<<" "<<m<<" "<<n<<" "<<typ;
          for(int r=0;r<7;r++){
            U t=land(u|y)&col(r);
            if(typ==2||!t){cout<<" -1";continue;}
            assert(!won(y|t));
            int mask=0;
            for(int j=0;j<7;j++){
                U z=land(u|y|t)&col(j);
                if(z&&covers(u|z,y|t,n-1))mask|=1<<j;
            }
            assert(mask);
            cout<<" "<<mask;
          }
          cout<<'\n';
        }
      }
    }
 }
}
