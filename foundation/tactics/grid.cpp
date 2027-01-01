// Separate array referee. No shared board, search or mask functions.
#include <cassert>
#include <sstream>
#include <iostream>
#include <string>
using namespace std;
struct Grid {
 int v[7][6]={},height[7]={},turn=1;
 bool makes(int x,int side)const{
    if(height[x]==6)return false;
    for(auto [a,b]:{pair{1,0},pair{0,1},pair{1,1},pair{1,-1}}){
      int count=1;
      for(int d:{-1,1}){
        int i=x+a*d,j=height[x]+b*d;
        while(i>=0&&i<7&&j>=0&&j<6&&v[i][j]==side){count++;i+=a*d;j+=b*d;}
      }
      if(count>=4)return true;
    }
    return false;
 }
 void push(int x){
    assert(0<=x&&x<7&&height[x]<6&&!makes(x,turn));
    v[x][height[x]++]=turn;turn=-turn;
 }
 int wins(int side)const{
    int w=0;for(int i=0;i<7;i++)if(makes(i,side))w|=1<<i;return w;
 }
};
int check(Grid g,string s){
 int at=0,branches=0;
 if(s.size()%2==0)g.push(s[at++]-'0');
 int who=g.turn;
 for(;at<int(s.size());at+=2){
    g.push(s[at]-'0');
    assert(g.wins(-who)==0);
    int claims=g.wins(who);
    bool last=at+1==int(s.size());
    if(last)assert(__builtin_popcount(claims)>1);
    else assert(claims==1<<(s[at+1]-'0'));
    for(int i=0;i<7;i++){
       if(g.height[i]==6||(!last&&i==s[at+1]-'0'))continue;
       Grid copy=g;copy.push(i);assert(copy.wins(who));branches++;
    }
    if(!last)g.push(s[at+1]-'0');
 }
 return branches;
}
int main(){
 string line;long n=0,b=0;
 while(getline(cin,line)){
    stringstream row(line);string p,w;row>>p;Grid g;
    for(char i:p)g.push(i-'0');
    while(row>>w){n++;b+=check(g,w);}
 }
 cout<<n<<" "<<b<<endl;
}
