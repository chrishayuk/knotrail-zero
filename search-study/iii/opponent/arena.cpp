// Standalone CPU opponent. No dependency on Zero. Channel-last im2col, Apple BLAS.
#define ACCELERATE_NEW_LAPACK
#include <Accelerate/Accelerate.h>
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <string>
#include <time.h>
#include <vector>

using namespace std;
using U = uint64_t;
using V = vector<float>;
struct Layer {
    int out, in, k;
    V w,b;
    explicit Layer(ifstream& f) {
        int shape[3];
        f.read((char*)shape, sizeof(shape));
        out=shape[0];in=shape[1];k=shape[2];
        assert(f && out>0 && in>0 && (k==1 || k==3 || k==0));
        w.resize(in*out*max(1,k*k)); b.resize(out);
        f.read((char*)w.data(),sizeof(float)*w.size());
        f.read((char*)b.data(),sizeof(float)*b.size());
        assert(f);
    }
    void apply(const V& x, V& y, V& scratch, bool relu, const V* residual=nullptr) const {
        const int n=k?42:1, m=w.size()/out;
        assert((int)x.size()==in*n);
        const float* input=x.data();
        if(k==3) {
            scratch.resize(n*m);
            for(int i=0;i<n;i++) for(int u=0;u<9;u++) {
                int row=i/7+u/3-1,col=i%7+u%3-1;
                float* to=scratch.data()+i*m+u*in;
                if(row<0||col<0||row>=6||col>=7) fill_n(to,in,0.f);
                else copy_n(input+(row*7+col)*in,in,to);
            }
            input=scratch.data();
        }
        y.resize(n*out);
        cblas_sgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,n,out,m,1.f,input,m,w.data(),out,0.f,y.data(),out);
        for(int i=0;i<n;i++) for(int j=0;j<out;j++){
            int t=i*out+j;
            float v=y[t]+b[j]+(residual?(*residual)[t]:0.f);
            y[t]=relu?max(0.f,v):v;
        }
    }
};
struct State {
    U x=0,y=0;
    int result()const{
        for(int d:{1,6,7,8}){
            U t=y&(y>>d);
            if(t&(t>>(2*d)))return -1;
        }
        return __builtin_popcountll(x|y)==42 ? 0:2;
    }
    bool legal(int c)const{return !(((x|y)>>(7*c+5))&1);}
    State play(int c)const{
        assert(legal(c));
        return {y,x|(((x|y)+(1ULL<<(7*c)))&(63ULL<<(7*c)))};
    }
};
struct Net{
    vector<Layer> l;
    V input,a,b,c,h,q,v,scratch;
    Net(){
        ifstream f("work/iii/external.bin",ios::binary);
        for(int i=0;i<10;i++) l.emplace_back(f);
        assert(f.peek()==EOF);
    }
    float eval(State s){
        input.resize(126);
        for(int i=0;i<42;i++){
            U bit=1ULL<<(i%7*7+5-i/7);
            input[3*i]=!((s.x|s.y)&bit);
            input[3*i+1]=!!(s.x&bit);
            input[3*i+2]=!!(s.y&bit);
        }
        l[0].apply(input,a,scratch,true);
        for(int i:{1,3}){
            l[i].apply(a,b,scratch,true);
            l[i+1].apply(b,c,scratch,true,&a);
            a.swap(c);
        }
        l[5].apply(a,h,scratch,true);
        l[6].apply(h,q,scratch,false);
        l[7].apply(a,h,scratch,true);
        l[8].apply(h,b,scratch,true);
        l[9].apply(b,v,scratch,false);
        return tanh(v[0]);
    }
};
struct Node{
    State s;
    int n=0;
    double sum=0;
    array<int,7> next{};
    array<float,7> p{};
    int outcome;
    explicit Node(State s):s(s),outcome(s.result()){}
    double expand(Net& net){
        float value=net.eval(s), z=0, top=-INFINITY;
        for(int i=0;i<7;i++)if(s.legal(i))top=max(top,net.q[i]);
        for(int i=0;i<7;i++)if(s.legal(i))z+=(p[i]=exp(net.q[i]-top));
        for(auto& x:p)x/=z;
        return value;
    }
};
double cpu(){
    timespec t;
    clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);
    return t.tv_sec*1e6+t.tv_nsec/1e3;
}
int main(){
    Net net;
    int limit;double us;string line;
    cout<<setprecision(11);
    while(cin>>limit>>us>>line){
        State s;
        for(char c:line)s=s.play(c-'0');
        assert(s.result()==2);
        double start=cpu();
        if(limit==0 && us==0){
            float v=net.eval(s);
            cout<<v;
            for(float x:net.q)cout<<" "<<x;
            cout<<endl;
            continue;
        }
        int n=0,best=-1;
        {
            vector<Node> tree;tree.reserve(512);
            tree.emplace_back(s);
            do{
                int path[44],depth=0,id=0;
                for(;;){
                    path[depth++]=id;
                    auto& a=tree[id];
                    if(!a.n||a.outcome!=2)break;
                    double bonus=1.5*sqrt(double(a.n)),maxq=-INFINITY;
                    int pick=-1;
                    for(int i=0;i<7;i++)if(a.s.legal(i)){
                        int j=a.next[i];
                        double x=bonus*a.p[i];
                        if(j)x=x/(1+tree[j].n)-tree[j].sum/tree[j].n;
                        if(x>maxq){maxq=x;pick=i;}
                    }
                    if(a.next[pick])id=a.next[pick];
                    else{
                        id=a.next[pick]=tree.size();
                        tree.emplace_back(a.s.play(pick));
                    }
                }
                auto& leaf=tree[id];
                double v=leaf.outcome==2?leaf.expand(net):leaf.outcome;
                while(depth){
                    auto& a=tree[path[--depth]];
                    a.n++;a.sum+=v;v=-v;
                }
                n++;
            }while(limit?n<limit:cpu()-start<us);
            int visits=-1;
            double value=-INFINITY;
            for(int i=0;i<7;i++)if(s.legal(i)){
                int j=tree[0].next[i],count=j?tree[j].n:0;
                double q=j?-tree[j].sum/count:tree[0].p[i];
                if(count>visits||(count==visits&&q>value)){
                    best=i;visits=count;value=q;
                }
            }
        }
        cout<<best<<" "<<n<<" "<<cpu()-start<<endl;
    }
}
