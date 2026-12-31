// Training only. Group-centred residual boosting on autonomous relative values.
#include "direct.h"
#include <iostream>
#include <numeric>
#include <random>
#include <ctime>
using namespace std;
vector<Row> rows;
vector<vector<unsigned char>> columns;
vector<int> rootEnds;
vector<double> residual;
mt19937_64 rng;
int fields,minimum;
double eta;
struct Hist{double y=0;int n=0;};
inline double gain(double y,int n){return y*y/(n+4);}
void grow(Tree &tree,vector<int>& index,int start,int stop,int depth){
 int root=tree.size(),n=stop-start;
 double sum=0;
 for(int i=start;i<stop;i++)sum+=residual[index[i]];
 tree.push_back({-1,0,0,int(round(eta*100000*sum/(n+4)))});
 if(!depth||n<2*minimum)return;
 int key=-1,cut=0;
 double best=gain(sum,n)+0.002;
 for(int j=0;j<fields;j++){
  if(rng()%100>=62)continue;
  Hist h[32]={};auto &x=columns[j];
  for(int i=start;i<stop;i++){
   int k=index[i];auto &b=h[x[k]];
   b.y+=residual[k];b.n++;
  }
  int left=0;double y=0;
  for(int i=0;i<31;i++){
   if(!h[i].n)continue;
   left+=h[i].n;y+=h[i].y;
   if(left<minimum)continue;
   if(n-left<minimum)break;
   double g=gain(y,left)+gain(sum-y,n-left);
   if(g>best){key=j;cut=i;best=g;}
  }
 }
 if(key<0)return;
 int split=partition(index.begin()+start,index.begin()+stop,[&](int k){
  return rows[k].x[key]<=cut;
 })-index.begin();
 grow(tree,index,start,split,depth-1);
 tree[root]={key,cut,int(tree.size()),0};
 grow(tree,index,split,stop,depth-1);
}
int main(int argc,char **argv){
 assert(argc==7);
 int want=atoi(argv[1]),level=atoi(argv[2]),rounds=atoi(argv[3]),depth=atoi(argv[4]);
 rng.seed(atoi(argv[5]));int mode=atoi(argv[6]);
 minimum=12;eta=depth==1?.24:.135;
 for(int i=0;i<want;i++){
  string p;cin>>p;assert(cin);
  auto [a,b]=parse(p);
  int before=rows.size();
  for(int j=0;j<7;j++){
   int v;cin>>v;assert(cin);
   if(v==-3000)continue;
   U m=land(a|b)&col(j);assert(m&permitted(a,b));
   rows.push_back(features(a,b,m,level));
   double y=abs(v)>800?copysign(1.+(abs(v)-1000)*.003,v):.68*tanh(v/120.);
   residual.push_back(y);
  }
  assert(int(rows.size())>=before+2);rootEnds.push_back(rows.size());
 }
 fields=rows.front().n;
 columns.resize(fields);
 for(int j=0;j<fields;j++)for(auto &r:rows)columns[j].push_back(r.x[j]);
 cout<<level<<'\n';
 vector<int> indices;
 auto teacher=residual;
 vector<double> pred(rows.size());
 if(mode==2)eta=.34;
 for(int t=0;t<rounds;t++){
  indices.clear();
  int start=0;
  for(int stop:rootEnds){
   // Match relative odds of choosing each alternative on the same board.
   if(mode==2){
    double z=0,y=0;
    for(int i=start;i<stop;i++){z+=exp(pred[i]*5);y+=exp(teacher[i]*5);}
    for(int i=start;i<stop;i++)residual[i]=exp(teacher[i]*5)/y-exp(pred[i]*5)/z;
   }
   double avg=mode==1?0:accumulate(residual.begin()+start,residual.begin()+stop,0.)/(stop-start);
   bool keep=rng()%rootEnds.size()<min(double(rootEnds.size())*.78,3000.);
   for(int i=start;i<stop;i++){
    residual[i]-=avg;
    if(keep)indices.push_back(i);
   }
   start=stop;
  }
  Tree tree;
  grow(tree,indices,0,indices.size(),depth);
  for(int i=0;i<int(rows.size());i++){
   auto v=apply_tree(tree,rows[i])/100000.;
   if(mode==2)pred[i]+=v;else residual[i]-=v;
  }
  cout<<tree.size();
  for(auto n:tree)cout<<" "<<n.key<<" "<<n.cut<<" "<<n.right<<" "<<n.score;
  cout<<"\n";
 }
 cerr<<want<<" "<<level<<" "<<rounds<<" "<<depth<<" "<<mode<<" "<<argv[5]<<" "<<fields<<" "<<rows.size()<<" "<<double(clock())/CLOCKS_PER_SEC<<"\n";
}
