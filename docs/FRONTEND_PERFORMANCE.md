# Frontend performance evidence

The premium frontend v2 baseline is recorded in [the new audit](testing/PREMIUM_FRONTEND_V2_AUDIT.md), with local Vite timing trials separated from production build sizes. The first state and disabled-control refinements measured main CSS at 37.46 kB (8.45 kB gzip), up from 36.98 kB (8.35 kB gzip) at the v2 baseline. Main JS measured 322.86 kB (102.20 kB gzip), up from 322.52 kB (102.13 kB gzip). Deferred repository JS measured 11.89 kB (3.80 kB gzip), up from 11.43 kB (3.63 kB gzip). No new route timing or field responsiveness measurement was taken after these changes.

The tablet rail checkpoint measured main CSS at 37.56 kB (8.49 kB gzip) and main JS at 322.86 kB (102.20 kB gzip). The synthetic 768 px project view's main region measured 529 px after the shell change. This is geometry and build-size evidence, not a new latency measurement.

The issue editor grouping measured deferred Projects CSS at 15.39 kB (3.39 kB gzip) versus the v2 baseline 14.54 kB (3.21 kB gzip), and deferred Projects JS at 42.74 kB (10.42 kB gzip) versus 42.56 kB (10.37 kB gzip). Main JS remained 322.86 kB (102.20 kB gzip). No drawer interaction latency was measured.

The [premium frontend audit](PREMIUM_FRONTEND_AUDIT.md) records the earlier alternating local Chromium landing sample and its limits. The Aurora shell checkpoint made no new LCP or INP measurement. It should not inherit the prior timing as a new result.

| Production asset | Before Aurora (`89d3e58`) | Aurora shell build |
|---|---:|---:|
| Main JavaScript entry | 322.52 kB, 102.13 kB gzip | 322.52 kB, 102.14 kB gzip |
| Main CSS entry | 36.38 kB, 8.22 kB gzip | 36.99 kB, 8.35 kB gzip |
| Deferred shell JavaScript | Not recorded separately | 18.09 kB, 5.93 kB gzip |

The 0.61 kB CSS increase covers the new shell states and tokens. This measurement comes from `npm run build` with the checked-in dependency lock. The browser used a local Vite development server for rendered screenshots, so those captures do not measure production transfer or field responsiveness. Recheck route timing, interaction responsiveness, and large-list behavior on an exact release build.

The following dashboard shortcut and theme-contrast checkpoint kept the main entry at 322.52 kB (102.13 kB gzip) and the main CSS entry at 36.98 kB (8.35 kB gzip). The deferred Dashboard JavaScript changed from 18.62 kB (5.67 kB gzip) to 19.04 kB (5.78 kB gzip), and the deferred Projects JavaScript to 42.06 kB (10.24 kB gzip). The direct destinations reduce selection count, but no new route performance timing has been measured.

The repository recovery checkpoint kept the main entry at 322.52 kB (102.13 kB gzip). The deferred repository JavaScript measured 11.43 kB (3.63 kB gzip), versus 10.63 kB (3.37 kB gzip) at the earlier baseline. Its CSS measured 4.43 kB (1.07 kB gzip), versus 3.86 kB (0.97 kB gzip). These are transfer-size comparisons, not interaction timing claims.

The board touch/contrast checkpoint kept the main CSS at 36.98 kB (8.35 kB gzip) and main JavaScript at 322.52 kB (102.14 kB gzip). The warning-token adjustment did not materially change bundle size. No new route latency or interaction timing sample was taken.

The compact issue-filter checkpoint measured the deferred Projects CSS at 14.54 kB (3.21 kB gzip) and JavaScript at 42.55 kB (10.37 kB gzip). The main CSS was 36.98 kB (8.35 kB gzip) and JavaScript 322.52 kB (102.14 kB gzip). This build-size sample does not measure filter latency or interaction responsiveness.
