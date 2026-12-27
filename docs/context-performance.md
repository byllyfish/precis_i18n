# Contextual validation performance

Compare upstream `44e49de` with `5110e38` on macOS 15.4.1 arm64. Each
interpreter used 25 same-outcome workloads in six balanced pairs of fresh
processes. The runner compared prepared results and exact rejection diagnostics
before timing. Local qualification also ran on the host. These are local
measurements with paired uncertainty.

## All workloads

The counts use the paired P50 verdict. The last column is the median paired
P50 change over the 25 workloads. Negative values mean lower latency.

| Runtime | Faster | Within uncertainty | Slower | Median P50 change |
| --- | ---: | ---: | ---: | ---: |
| CPython 3.10.22 | 5 | 20 | 0 | -1.0% |
| CPython 3.11.17 | 5 | 19 | 1 | +0.0% |
| CPython 3.12.15 | 5 | 20 | 0 | +0.0% |
| CPython 3.13.16 | 5 | 20 | 0 | +0.0% |
| CPython 3.14.8 | 5 | 20 | 0 | -0.8% |
| CPython 3.15.2 | 5 | 20 | 0 | -0.5% |
| PyPy 3.10.16 (7.3.19) | 6 | 19 | 0 | -3.1% |
| PyPy 3.11.15 (7.3.23) | 8 | 17 | 0 | -2.3% |

## Contextual workloads

| Runtime | Arabic-Indic 64 | Extended Arabic-Indic 64 | Katakana 16 | Katakana 64 | Katakana 256 | Joiners 127 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CPython 3.10.22 | -90.6% | -89.8% | -83.4% | -95.9% | -99.0% | +1.8% |
| CPython 3.11.17 | -90.4% | -90.2% | -84.4% | -96.2% | -99.1% | +2.3% |
| CPython 3.12.15 | -90.7% | -90.5% | -84.7% | -96.2% | -99.1% | +0.9% |
| CPython 3.13.16 | -91.0% | -90.5% | -84.9% | -96.3% | -99.1% | +1.6% |
| CPython 3.14.8 | -91.1% | -90.5% | -84.5% | -96.2% | -99.1% | -0.1% |
| CPython 3.15.2 | -89.8% | -89.5% | -85.2% | -96.4% | -99.1% | +0.1% |
| PyPy 3.10.16 (7.3.19) | -90.0% | -91.0% | -87.3% | -97.0% | -99.3% | -25.9% |
| PyPy 3.11.15 (7.3.23) | -90.2% | -91.0% | -87.0% | -97.0% | -99.3% | -25.7% |

For the 256-character Katakana input on CPython 3.13.16, the median of each
process-pair lane's quantile was as follows.

| Build | P50 | P95 | P99 |
| --- | ---: | ---: | ---: |
| Upstream | 29.863 ms | 43.183 ms | 93.541 ms |
| Context optimization | 0.269 ms | 0.298 ms | 0.496 ms |

## Observed regression

- CPython 3.11.17, `username-uppercase-middle-dot` +3.7%.

The [repeatable runner](../tools/benchmark_precis.py) writes P50, P95, P99,
per-pair changes, uncertainty, sample counts and exact outcomes for every
workload. See the [replay command](../README.md#reproduce-the-preparation-benchmark).
