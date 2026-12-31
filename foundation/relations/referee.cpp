// Alternative implementation. Explicit gravity, separate array grid, all replies.
#include <cassert>
#include <iostream>
#include <string>
using namespace std;
struct Board {
 int grid[7][6]={},h[7]={},player=1;
 bool legal(int x)const{return x>=0&&x<7&&h[x]<6;}
 bool move(int x){
   assert(legal(x));
   int y=h[x]++,p=player;grid[x][y]=player;player=3-player;
   for(int k=0;k<4;k++){
     int dx=k!=0,dy=k? k-2:1,n=1;
     for(int sign:{-1,1}){
       int a=x+dx*sign,b=y+dy*sign;
       while(a>=0&&a<7&&b>=0&&b<6&&grid[a][b]==p){n++;a+=dx*sign;b+=dy*sign;}
     }
     if(n>=4)return true;
   }
   return false;
 }
};
long leaves=0,matches=0;
void prove(Board s,int b,int t,int c){
 assert(s.legal(b));
 if(s.move(b)){leaves++;return;}
 assert(t!=-2);
 int valid=0;
 for(int j=0;j<7;j++)if(s.legal(j)){
   Board r=s;valid++;assert(!r.move(j));
   if(t>=0){
      if(j==t)prove(r,c,-1,-1);
      else{assert(r.move(t));leaves++;}
   }else{
      bool yes=false;
      for(int x=0;x<7;x++)if(r.legal(x)){
        Board u=r;if(u.move(x)){yes=true;break;}
      }
      assert(yes);leaves++;
   }
 }
 assert(valid>0);
}
int main(){
 string p;int d,a,b,t,c,mask,easy,need;
 while(cin>>p>>d>>a>>b>>t>>c>>mask>>easy>>need){
   Board s;for(char x:p)assert(!s.move(x-'0'));
   if(d>=0)assert(!s.move(d));
   assert(!s.move(a));
   int all=0;
   for(int j=0;j<7;j++)if(s.legal(j)){
      all|=1<<j;Board r=s;assert(!r.move(j));
      if(easy>>j&1)prove(r,j,-2,-1);
      if(mask>>j&1)prove(r,b,t,c);
   }
   assert(all==(easy|need)&&!(easy&need)&&!(mask&~need)&&mask);
   matches++;
 }
 cout<<matches<<" "<<leaves<<endl;
}
