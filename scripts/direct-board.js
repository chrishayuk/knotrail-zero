function landing(b,x){for(let i=x;i<42;i+=7)if(b[i]===1)return i;return -1}
function moves(b){return [0,1,2,3,4,5,6].filter(x=>landing(b,x)>=0)}
function choose(b,terms){
 let best=-Infinity, move=-1;
 for(const x of moves(b)){
  const y=Math.floor(landing(b,x)/7);let sum=0;
  term: for(const [weight,cells] of terms){
   for(const [dy,dx,mask] of cells){
    const a=x+dx,h=y+dy,v=(a<0||a>6||h<0||h>5)?8:b[7*h+a];
    if(!(v&mask))continue term;
   }
   sum+=weight;
  }
  if(sum>best){best=sum;move=x}
 }
 return move
}
function play(b,x,side){
 const i=landing(b,x); if(i<0)throw Error("Full column");
 const a=b.slice();a[i]=side;const y=Math.floor(i/7);
 for(const [dx,dy] of [[1,0],[0,1],[1,1],[1,-1]]){
  let n=1;
  for(const d of [1,-1]){
   let j=x+dx*d,k=y+dy*d;
   while(j>=0&&j<7&&k>=0&&k<6&&a[7*k+j]===side){n++;j+=dx*d;k+=dy*d}
  }
  if(n>=4)return [a,side,i]
 }
 return [a,a.includes(1)?0:1,i]
}
