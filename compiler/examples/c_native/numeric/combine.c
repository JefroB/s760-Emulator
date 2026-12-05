#include "numeric.h"
Metrics combine(Metrics a,Metrics b){
    a.single+=b.single;a.pair-=b.pair;a.weight=(a.weight*3+7)/5;return a;
}
