// Independent referee. Plain stacks. No incidence masks, compiled matcher or teacher.
#include <iostream>
#include <string>
using namespace std;
struct Grid {
 int h[7]={},ply=0,v[7][6]={};
 bool drop(int x){
    int y=h[x]++,a=1+ply++%2;
    v[x][y]=a;
    for(int i=0;i<4;i++){
        int dx=i==0?0:1,dy=i==0?1:i-2,count=1;
        for(int d:{-1,1}){
            int j=x+dx*d,k=y+dy*d;
            while(j>=0&&k>=0&&j<7&&k<h[j]&&v[j][k]==a){
                count++;j+=dx*d;k+=dy*d;
            }
        }
        if(count>=4)return true;
    }
    return false;
 }
};
struct Proof {
 int kind,d,a,b,c,x,y,leaves=0;
 string bad;
 bool run(Grid g,int action,int stage,string prefix){
    prefix+=char('0'+action);
    if(action<0||action>=7||g.h[action]==6){bad=prefix;return false;}
    if(g.drop(action)){leaves++;return true;}
    if(stage==3||g.ply==42){bad=prefix;return false;}
    for(int j=0;j<7;j++)if(g.h[j]<6){
        Grid next=g;string line=prefix+char('0'+j);
        if(next.drop(j)){bad=line;return false;}
        bool pass;
        if(stage==0)pass=j==b?run(next,c,1,line):run(next,b,3,line);
        else if(stage==1&&kind==2&&j!=x)pass=run(next,x,2,line);
        else pass=run(next,j==x?y:x,3,line);
        if(!pass)return false;
    }
    return true;
 }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string root;
    while(cin>>root){
        Grid g;
        for(char m:root)if(g.h[m-'0']==6||g.drop(m-'0'))return 2;
        Proof t;cin>>t.kind>>t.d>>t.a>>t.b>>t.c>>t.x>>t.y;
        if(t.d>=0&&(g.h[t.d]==6||g.drop(t.d)))return 3;
        if(t.run(g,t.a,t.b==-1?1:0,""))cout<<t.leaves<<" -\n";
        else cout<<"0 "<<t.bad<<"\n";
    }
}
