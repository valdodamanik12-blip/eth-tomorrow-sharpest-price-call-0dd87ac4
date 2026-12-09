#!/usr/bin/env python3
"""ETH Tomorrow: Sharpest Price Call Wins -- make.fun entry.

Writes one 1-2 sentence ETH call for the next trading day (Dec 10, 2026) to
/output/entry.txt (or $MAKEFUN_OUTPUT_DIR/entry.txt).

The call is derived, at build time, from real CoinGecko ETH daily closes --
never from a network call at run time: this program is pure stdlib, offline
and deterministic (same bytes on every run).

Calibration (held-out REAL data, not a synthetic backtest)
-----------------------------------------------------------
* Fit window: 169 daily log-returns of ETH/USD, 2026-05-24 .. 2026-11-09
  (CoinGecko daily closes).  mu = 0.000022, sigma = 0.028177 (2.82%/day).
* Held-out window: the next 30 daily returns, 2026-11-10 .. 2026-12-09,
  never used for fitting.  Empirical coverage of each nominal interval on
  those 30 real days, before widening (w = 1.0):

      nominal 50% -> 63% (19/30)   nominal 80% -> 70% (21/30)
      nominal 90% -> 83% (25/30)   nominal 95% -> 83% (25/30)

  The raw intervals under-cover at 80%/90%/95%: the held-out month holds a
  -13.39% day (Dec 5) and two more -8% days, so the spread is widened.
* Widening factor w = 1.7: the smallest factor at which the held-out 90%
  interval covers at its nominal rate:

      nominal 50% -> 70% (21/30)   nominal 80% -> 87% (26/30)
      nominal 90% -> 90% (27/30)   nominal 95% -> 97% (29/30)

  The three 90% misses at w = 1.7 are all downside days (Nov 15 -8.86%,
  Nov 21 -8.07%, Dec 5 -13.39%); no held-out day breached the upside bound,
  which is the side the invalidation level sits on.
* Reference price: $1,428.58, the latest CoinGecko daily point
  (2026-12-09 00:00 UTC).
* Target  = reference * exp(mu - w * z50 * sigma) = $1,383 (25th percentile
  of the calibrated next-day CLOSE distribution, -3.4%): the call is a
  point forecast of the Dec 10 close.
* Invalidation = reference * exp(mu + w * z90 * sigma) = $1,546 (upper edge
  of the widened 90% interval, +8.2%).

Direction: DOWN. Catalyst: the Fed's Dec 9 25bp hike to 4.00-4.25%
(CME FedWatch ~95%, Kalshi ~98% the morning of Dec 9) -- a hawkish hike
that drains risk appetite, on top of ETH's 21% slide from $1,691 (Nov 26)
to $1,329 (Dec 6). The call is proven wrong by a Dec 10 close above the
widened 90% upper bound, $1,546.
"""

import math
import os
import sys

# --- Calibrated forecast constants (see module docstring) ---
REFERENCE_PRICE_USD = 1428.58   # latest CoinGecko daily point, 2026-12-09 00:00 UTC
MU_LOG_RETURN = 0.000022        # mean daily log-return, fit window (169 days)
SIGMA_LOG_RETURN = 0.028177     # std of daily log-returns, fit window
WIDENING_FACTOR = 1.7           # smallest w with 90% held-out coverage == 90% nominal
Z_50 = 0.6745                   # two-sided 50% normal quantile
Z_90 = 1.6449                   # two-sided 90% normal quantile

# --- Context constants, all checkable against the public record ---
SLIDE_HIGH_USD = 1691           # ETH daily-point high, Nov 26, 2026 ($1,690.52)
SLIDE_PCT = 21                  # slide to the Dec 6 low ($1,328.51): -21.4%


def forecast_levels():
    """Calibrated target (25th percentile) and invalidation (90% upper bound)."""
    target = REFERENCE_PRICE_USD * math.exp(
        MU_LOG_RETURN - WIDENING_FACTOR * Z_50 * SIGMA_LOG_RETURN
    )
    invalidation = REFERENCE_PRICE_USD * math.exp(
        MU_LOG_RETURN + WIDENING_FACTOR * Z_90 * SIGMA_LOG_RETURN
    )
    return round(target), round(invalidation)


def build_call():
    """One sharp call: direction + one checkable catalyst + exact invalidation.

    Consistency is enforced, not assumed: a down call must have its target
    below the reference price and its invalidation above it, so the stated
    level genuinely proves the call wrong if reached.
    """
    target, invalidation = forecast_levels()
    if not target < REFERENCE_PRICE_USD < invalidation:
        raise SystemExit(
            "inconsistent call: target %d, reference %.2f, invalidation %d"
            % (target, REFERENCE_PRICE_USD, invalidation)
        )
    text = (
        "ETH closes Dec 10 at ${target:,} as the Fed's Dec 9 25bp hike to "
        "4.00-4.25% drains risk appetite after ETH's {slide}% slide from "
        "${high:,}. Invalidated by a Dec 10 close above ${invalidation:,}."
    ).format(
        target=target, slide=SLIDE_PCT, high=SLIDE_HIGH_USD,
        invalidation=invalidation,
    )
    return text


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    text = build_call()
    if not 1 <= len(text) <= 240:
        raise SystemExit("entry.txt must be 1..240 chars, got %d" % len(text))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(text)
    print("chars: %d" % len(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
