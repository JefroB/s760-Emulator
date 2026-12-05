#ifndef NUMERIC_H
#define NUMERIC_H
#include <stdint.h>
typedef struct {float single;double pair;uint64_t weight;} Metrics;
Metrics combine(Metrics,Metrics);
#endif
