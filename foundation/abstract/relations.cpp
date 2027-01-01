// Static join over present vacancies, role offsets and acquired row signatures.
// All role assignments are compiled before the first call. No child boards.
#include "../direct/bits.h"
#include <vector>
#include <sstream>
struct Facts {
 U one=0, pairs[50]={},triple[50][50]={};
 U spaces[69];int count=0;
 void observe(U gap){
    if(pop(gap)<=4)spaces[count++]=gap;
    int n=pop(gap);if(n==1)one|=gap;
    if(n==2)for(U u=gap;u;u-=lo(u))pairs[idx(u)]|=gap^lo(u);
    if(n==3)for(U u=gap;u;u-=lo(u))
        for(U v=gap^lo(u);v;v-=lo(v))triple[idx(u)][idx(v)]|=gap^lo(u)^lo(v);
 }
 U match(int x,int y=49) const {
    return one|pairs[x]|pairs[y]|triple[x][y];
 }
 // Conservative necessary capacity for an opponent to win on two landings.
 bool danger(U reserve,U low)const{
    U accessible=low|((low<<1)&full);
    for(int j=0;j<count;j++){
        U need=spaces[j]&~reserve;
        if(!(need&~accessible)&&pop(need)<=2)return true;
    }
    return false;
 }
};
struct Row {
 int id,kind,d,a,b,c,x,y;int seen;
};
struct Program {vector<U> lines;vector<Row> rows;};
extern "C" Program* compile_roles(const char* text){
 auto p=new Program;
 istringstream s(text);int n;s>>n;assert(n==69);
 for(int i=0;i<n;i++){U m;s>>m;p->lines.push_back(m);}
 Row r;
 while(s>>r.id>>r.kind>>r.d>>r.a>>r.b>>r.c>>r.x>>r.y>>r.seen)p->rows.push_back(r);
 return p;
}
extern "C" void free_roles(Program*p){delete p;}
inline int atom(U z){return z?idx(z):49;}
inline U raise_slot(U slots,U bit){return (slots^bit)|((bit<<1)&full);}
// Return first matching row per polarity, column and control. No recursion,
// outcome grader, dynamic reply loop, trial move or future position.
extern "C" void recognise_roles(Program* p,U a,U b,int *out){
 Facts facts[2];
 for(U line:p->lines){
    if(!(line&b))facts[0].observe(line&~a);
    if(!(line&a))facts[1].observe(line&~b);
 }
 U low=land(a|b);
 fill(out,out+70,-1);
 if(facts[0].one&low)return;
 for(int j=0;j<(int)p->rows.size();j++){
    auto &r=p->rows[j];
    int neg=r.d>=0;
    auto &own=facts[neg],&opp=facts[1-neg];
    int dest=neg?7+r.d:r.a;
    if(out[dest+14]>=0)continue;
    U D=neg?(low&col(r.d)):0;
    if(neg&&!D)continue;
    U first=raise_slot(low,D),A=first&col(r.a);
    if(!A)continue;
    U second=raise_slot(first,A);
    U ta=own.match(idx(A));
    U B=0,C=0;
    bool safe=!(opp.match(atom(D))&second);
    if(r.b>=0){
       B=second&col(r.b);
       if(!(ta&B))continue;
       U third=raise_slot(second,B);
       C=third&col(r.c);if(!C)continue;
       second=raise_slot(third,C);
       ta=own.match(idx(A),idx(C));
       safe&=!(opp.match(atom(D),idx(B))&second);
    }
    U X=second&col(r.x),Y=second&col(r.y);
    if(r.kind==0){if(!(ta&X)||!(ta&Y))continue;}
    else{
        U lower=X<<(r.kind==2);
        if(!(ta&lower)||!(ta&(lower<<1)))continue;
        if(r.kind==2)safe&=!opp.danger(D|B,second);
    }
    auto admit=[&](int mode){int &o=out[dest+14*mode];if(o<0)o=j;};
    admit(3);
    if(safe){
        admit(0);
        if(r.seen==1)admit(1);if(r.seen>=0)admit(4);
        if(r.b<0&&!neg)admit(2);
    }
 }
}
