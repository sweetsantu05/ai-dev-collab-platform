# Frontend performance evidence

The [premium frontend audit](PREMIUM_FRONTEND_AUDIT.md) records the earlier alternating local Chromium landing sample and its limits. The Aurora shell checkpoint made no new LCP or INP measurement. It should not inherit the prior timing as a new result.

| Production asset | Before Aurora (`89d3e58`) | Aurora shell build |
|---|---:|---:|
| Main JavaScript entry | 322.52 kB, 102.13 kB gzip | 322.52 kB, 102.14 kB gzip |
| Main CSS entry | 36.38 kB, 8.22 kB gzip | 36.99 kB, 8.35 kB gzip |
| Deferred shell JavaScript | Not recorded separately | 18.09 kB, 5.93 kB gzip |

The 0.61 kB CSS increase covers the new shell states and tokens. This measurement comes from `npm run build` with the checked-in dependency lock. The browser used a local Vite development server for rendered screenshots, so those captures do not measure production transfer or field responsiveness. Recheck route timing, interaction responsiveness, and large-list behavior on an exact release build.
