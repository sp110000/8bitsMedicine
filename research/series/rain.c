#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define W 720
#define H 1280
unsigned char a[H][W];
int main(){
 for(int t=0;t<720;t++){
 for(int i=0;i<110;i++){
 int x=rand()%W,y=rand()%H,l=8+rand()%54,b=rand()%37;
 for(int j=0;j<l&&y+j<H;j++){int X=x+j/8;if(X<W-1){a[y+j][X]=b*sin(3.14*j/l);a[y+j][X+1]=a[y+j][X]/2;}}
 }
 fwrite(a,1,W*H,stdout);__builtin_memset(a,0,sizeof a);
 }}
