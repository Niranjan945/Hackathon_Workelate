# Benchmark: baseline vs entry

Command: `python bench.py` (run from `Renewal/`, machine otherwise idle, single run per row).

```text
Machine: Windows-11-10.0.26300-SP0, Intel64 Family 6 Model 142 Stepping 12, GenuineIntel, Python 3.14.7, 8 logical CPUs
Total = load + answer + write, perf_counter, fresh process. Peak = tracemalloc peak in a separate run.
Update = append one delivered HOLD mail, then re-answer only that task's questions.
```

| People | Approach | Total seconds | Peak memory in MiB | Time after one update | Checker points |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1,000 | Baseline | 0.71 | 2.9 | 47.2 ms (7 questions) | 20.00/20 |
| 1,000 | Entry | 0.06 | 3.3 | 3.3 ms (7 questions) | 20.00/20 |
| 10,000 | Baseline | 54.57 | 27.4 | 433.5 ms (7 questions) | 20.00/20 |
| 10,000 | Entry | 0.96 | 31.0 | 4.4 ms (7 questions) | 20.00/20 |

- 1,000 Baseline: update changed 4 of 7 affected answers
- 1,000 Entry: update changed 4 of 7 affected answers
- 10,000 Baseline: update changed 4 of 7 affected answers
- 10,000 Entry: update changed 4 of 7 affected answers

Baseline = `baseline.py`: the same rules with no indexes, a full scan of every table for every question; output byte-identical to `answer.py` at both sizes. The table above is one run per row (it also gives peak memory and checker points); the repeat runs below give the spread.

## Repeat runs

Command: `python bench.py --repeat 5`, same machine, same method, 5 fresh processes per row.

| People | Approach | Total seconds: median (min-max) | Time after one update: median (min-max) |
| ---: | --- | ---: | ---: |
| 1,000 | Baseline | 0.67 (0.48-0.76) | 47.6 ms (22.7-98.2) |
| 1,000 | Entry | 0.11 (0.07-0.14) | 3.8 ms (2.0-4.2) |
| 10,000 | Baseline | 54.29 (30.47-55.86) | 413.8 ms (203.1-433.2) |
| 10,000 | Entry | 0.48 (0.41-0.92) | 1.8 ms (1.5-3.7) |
