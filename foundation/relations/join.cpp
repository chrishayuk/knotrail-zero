// Incidence joins over the current position. No successor board or reply loop.
#include "../abstract/relations.cpp"
struct Tail {int id,t,c,flags;};
struct Bank {vector<U> lines;vector<Tail> rows[8][7][7];};
extern "C" Bank* setup(const char* text){
 Bank*p=new Bank;
 istringstream s(text);
 for(int i=0;i<69;i++){U v;s>>v;p->lines.push_back(v);}
 int d,a,b;Tail r;
 while(s>>d>>a>>b>>r.id>>r.t>>r.c>>r.flags)p->rows[d+1][a][b].push_back(r);
 return p;
}
extern "C" void drop(Bank*p){delete p;}
inline U residual(const Facts&f,U slots){
 U out=0;
 for(int i=0;i<f.count;i++){U m=f.spaces[i]&~slots;if(pop(m)==1)out|=m;}
 return out;
}
// Static exclusions for reply R. A single vacancy can be accessible directly
// or lifted by R. Two vacancies can coincide with R and another landing.
inline U defend(U allow,const Facts&f,U reserved,U lower){
 for(int j=0;j<f.count;j++){
    U gap=f.spaces[j]&~reserved;
    if(pop(gap)==1){
        if(gap&lower)return 0;
        allow&=~(gap>>1);
    }else if(pop(gap)==2){
        if((gap&lower)==gap)allow&=~gap;
        allow&=~(gap&(gap>>1));
    }
 }
 return allow;
}
inline U fork_mask(U allow,U holes,U lower){
 U x=holes&lower,u=(holes>>1)&lower,v=(holes>>2)&lower,stack=x&u;
 if(pop(x)>=3||pop(stack)>=2)return allow;
 U out=allow&u&v;
 if(stack)out|=allow&~stack;
 if(pop(x)==2)out|=allow&(~x|u);
 if(pop(x)==1)out|=allow&~x&u;
 return out;
}
inline int code(U z){int v=0;while(z){v|=1<<(idx(z)/7);z-=lo(z);}return v;}
extern "C" int bind_actions(Bank*p,U us,U them,int incumbent,int*out){
 Facts facts[2];
 for(U line:p->lines){
    if(!(line&them))facts[0].observe(line&~us);
    if(!(line&us))facts[1].observe(line&~them);
 }
 U low=land(us|them);
 if(facts[0].one&low)return 0;
 int n=0;
 for(int neg=0;neg<2;neg++){
    int d=neg?incumbent:-1;
    auto&own=facts[neg];auto&opp=facts[1-neg];
    U D=neg?(low&col(d)):0, first=raise_slot(low,D);
    for(int a=0;a<7;a++){
        U A=first&col(a);if(!A||(A&own.one))continue;
        U L=raise_slot(first,A),w=own.match(idx(A));
        if(!L||(w&L)||(opp.match(atom(D))&L))continue;
        U easy=(w>>1)&L,need=L&~easy;
        if(!need)continue;
        U coverage[5]={};int mark=n;
        for(int b=0;b<7;b++){
            U B=L&col(b),allow=need&~B;
            if(!B||!allow)continue;
            U low2=raise_slot(L,B);
            U F=own.match(idx(A),idx(B));
            if(!(F&(low2|(low2<<1))))continue;
            U safe=defend(allow,opp,D,low2);
            if(!safe)continue;
            for(auto r:p->rows[d+1][a][b]){
                U ok=0;
                if(r.t<0)ok=fork_mask(safe,F,low2);
                else{
                    U T=low2&col(r.t);
                    if(!(F&T))continue;
                    U bridge=raise_slot(low2,T),C=bridge&col(r.c);
                    U free=safe&~(col(r.t)|col(r.c));
                    if(!C||!free)continue;
                    U low3=raise_slot(bridge,C);
                    U g=residual(own,A|B|C)&~T;
                    ok=fork_mask(free,g,low3);
                    if(ok)ok=defend(ok,opp,D|T,low3);
                }
                if(!ok)continue;
                for(int k=0;k<5;k++)if(r.flags>>k&1)coverage[k]|=ok;
                int values[]={d,a,b,r.t,r.c,r.id,code(ok),r.flags,code(easy),code(need)};
                copy(values,values+10,out+n);n+=10;
            }
        }
        int mask=0;
        for(int k=0;k<5;k++)if(coverage[k]==need)mask|=1<<k;
        if(!mask)n=mark;
        else for(int j=mark+7;j<n;j+=10)out[j]&=mask;
    }
 }
 return n;
}
