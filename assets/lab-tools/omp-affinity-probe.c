#define _GNU_SOURCE
#include <omp.h>
#include <sched.h>
#include <stdio.h>

int main(void) {
  int count = 0;
  #pragma omp parallel
  {
    int tid = omp_get_thread_num();
    int cpu = sched_getcpu();
    int place = omp_get_place_num();
    int threads = omp_get_num_threads();
    #pragma omp critical
    printf("thread=%d team=%d place=%d cpu=%d\n",
           tid, threads, place, cpu);
    #pragma omp atomic update
    count++;
  }
  return count > 0 ? 0 : 1;
}
