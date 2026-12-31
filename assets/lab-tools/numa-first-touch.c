/* Bounded first-touch and OpenMP checksum fixture for Linux staging nodes.
 * Build: cc -O2 -fopenmp -Wall -Wextra -o first-touch numa-first-touch.c
 */
#define _GNU_SOURCE
#include <inttypes.h>
#include <omp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 3 || (strcmp(argv[1], "serial") && strcmp(argv[1], "parallel"))) {
        fprintf(stderr, "usage: %s serial|parallel MiB\n", argv[0]);
        return 2;
    }
    char *end = NULL;
    unsigned long mib = strtoul(argv[2], &end, 10);
    if (!end || *end || mib < 1 || mib > 1024) {
        fputs("MiB must be between 1 and 1024\n", stderr);
        return 2;
    }
    size_t nbytes = (size_t)mib * 1024 * 1024;
    size_t count = nbytes / sizeof(uint64_t);
    uint64_t *data = mmap(NULL, nbytes, PROT_READ | PROT_WRITE,
                          MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (data == MAP_FAILED) {
        perror("mmap");
        return 1;
    }
    if (!strcmp(argv[1], "serial")) {
        for (size_t i = 0; i < count; ++i) data[i] = 1;
    } else {
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < count; ++i) data[i] = 1;
    }
    uint64_t sum = 0;
    int threads = 0;
    double start = omp_get_wtime();
    #pragma omp parallel reduction(+:sum)
    {
        #pragma omp single
        threads = omp_get_num_threads();
        #pragma omp for schedule(static)
        for (size_t i = 0; i < count; ++i) sum += data[i];
    }
    double seconds = omp_get_wtime() - start;
    printf("init=%s MiB=%lu threads=%d checksum=%" PRIu64
           " expected=%zu kernel_s=%.9f\n",
           argv[1], mib, threads, sum, count, seconds);
    int ok = sum == count;
    munmap(data, nbytes);
    return ok ? 0 : 1;
}
