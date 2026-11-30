"""Vibration trend classifier: floor/inactive detection, change-point
persistence test, and onset estimation for the make.fun bounty.
Pipeline: floor gap -> rules A/B -> glitch removal -> level statistics ->
confirmation -> rule C -> spike/rise/step classification with onset."""

import json, os, math
from statistics import median


"""Identifies elevated tail patterns at the end of a sorted log-classification series, where 2-5 trailing readings exceed the median of preceding values by a margin, and the timing window from the start of the tail to the last reading is less than 7 days."""

def rule_c(at0, cl, margin):
    """Elevated tail only at the very end: 2-5 readings, timing window < 7 days."""
    k = 0
    while k < len(cl):
        i = len(cl) - 1 - k
        base = cl[:max(3, i)]
        if not base:
            break
        if cl[i] - median(base) > margin:
            k += 1
        else:
            break
    if 2 <= k <= 5:
        tail = cl[len(cl) - k:]
        pre_tail = cl[:len(cl) - k]
        if pre_tail and math.exp(min(tail)) > 1.15 * math.exp(max(pre_tail)):
            i0 = len(cl) - k
            if i0 >= 1:
                mid = (at0[i0 - 1] + at0[i0]) / 2.0
                if at0[-1] - mid < 7:
                    return True
    return False


def persist_onset(at, cv, cl, early, margin, N):
    """Find onset index by gate traversal."""
    K = max(12, N // 6)
    gate_schedule = (2.2, 1.6, 1.0)
    for g in gate_schedule:
        gate = early + g * margin
        for i in range(1, N):
            if at[i - 1] - at[0] < 10 or N - i < 7:
                continue
            if cl[i] > gate:
                w = cl[i:min(N, i + K)]
                if median(w) > gate:
                    return i
    return None


def classify(ts, vs):
    """Classify one vibration series and estimate its onset time."""
    n = len(ts)

    # Step 1: Detect floor/inactive
    s = sorted(vs)
    thr = None
    for i in range(n - 1):
        if s[i + 1] >= 5.0 * s[i]:
            thr = math.sqrt(s[i] * s[i + 1])
            break
    act = [i for i in range(n) if thr is None or vs[i] >= thr]

    # Step 2: Check minimum active count and time span
    if len(act) < 15:
        return "insufficient_data", None
    at0 = [ts[i] for i in act]
    if at0[-1] - at0[0] < 14:
        return "insufficient_data", None
    av0 = [vs[i] for i in act]

    # Step 3: Remove glitches
    lv0 = [math.log(x) for x in av0]
    m = len(at0)
    clean = []
    for i in range(m):
        neigh = [lv0[j] for j in range(max(0, i - 4), min(m, i + 5)) if j != i]
        if not neigh:
            clean.append(i); continue
        lm = median(neigh)
        if (lv0[i] > lm + 0.9 or lv0[i] < lm - 0.9) and abs(lv0[i] - lm) > 2.5:
            b = [lv0[j] for j in range(max(0, i - 3), i)]
            a = [lv0[j] for j in range(i + 1, min(m, i + 4))]
            if b and a and all(abs(x - lm) < 0.7 for x in b) and all(abs(x - lm) < 0.7 for x in a):
                continue
        clean.append(i)
    at = [at0[i] for i in clean]
    cl = [lv0[i] for i in clean]
    cv = [av0[i] for i in clean]
    N = len(cl)
    if N < 4:
        return "insufficient_data", None

    # Step 4: Estimate noise
    res = []
    for i in range(N):
        w = cl[max(0, i - 3):i] + cl[i + 1:i + 4]
        if w:
            res.append(abs(cl[i] - median(w)))
    res.sort()
    sigma = max(res[len(res) // 4] / 0.6745 if res else 0.05, 0.02)
    margin = max(0.12, 2.5 * sigma)

    # Step 5: Running median
    w = 3
    sm = [median(cl[max(0, i - w):i + w + 1]) for i in range(N)]

    # Step 6: early, late, peak_sm, end_sm
    third = max(1, N // 3)
    early = median(cl[:third])
    late = median(cl[N - third:])
    peak_sm = max(sm)
    end_sm = median(sm[-max(1, N // 5):])

    # Step 7: changed and excursion
    changed = (late - early >= margin)
    excursion = (peak_sm - late >= margin) and (peak_sm - early >= margin)

    # Step 9: If changed or excursion, find onset
    if changed or excursion:
        i_on = persist_onset(at, cv, cl, early, margin, N)
        confirmed = False
        if i_on is not None:
            onset = (at[i_on - 1] + at[i_on]) / 2.0
            postspan = at[-1] - at[i_on]
            if postspan >= 14:
                confirmed = True
            elif 7 <= postspan < 14:
                return "insufficient_data", None
        else:
            # ambiguous: significant departure, 6 post readings or post span [7,14)
            for j in range(6, N - 2):
                if at[j] - at[0] < 10:
                    continue
                if median(cl[j + 1:]) - median(cl[:j + 1]) >= margin:
                    postn = N - j - 1
                    postspan = at[-1] - at[j + 1]
                    if postn == 6 or 7 <= postspan < 14:
                        return "insufficient_data", None
                    break
        if not confirmed:
            r = rule_c(at0, cl, margin)
            if r:
                return "insufficient_data", None
            return "no_change", None
    else:
        r = rule_c(at0, cl, margin)
        if r:
            return "insufficient_data", None
        return "no_change", None

    # Step 11: spike_recovery
    if excursion and end_sm < peak_sm - 0.36 and peak_sm - early >= 0.6:
        pki = sm.index(peak_sm)
        onset = None
        # trailing-max rule: first reading exceeding 1.15x trailing max
        for i in range(15, pki):
            mx = max(cl[max(0, i - 25):i]) if i >= 1 else None
            if mx is not None and cl[i] > mx + math.log(1.15):
                onset = (at[i - 1] + at[i]) / 2.0
                break
        if onset is None:
            thr_hi = 0.5 * (early + peak_sm)
            for i in range(1, pki):
                if i + 4 > N:
                    break
                if median(cl[i:i + 4]) >= thr_hi and cl[i] >= thr_hi * 0.8:
                    ok = True
                    for j in range(i, pki - 3, 4):
                        if median(cl[j:j + 4]) < thr_hi:
                            ok = False; break
                    if ok:
                        onset = (at[i - 1] + at[i]) / 2.0
                        break
        if onset is None:
            onset = (at[pki - 1] + at[pki]) / 2.0 if pki >= 1 else at[0]
        return "spike_recovery", onset

    # Step 12: RISE vs STEP
    tail_start = N - max(8, int(N * 0.55))
    tt = tau_sign(sm[tail_start:])
    net = sm[-1] - sm[tail_start]
    top = sm[-1]
    dep = 0
    for i in range(N - 1, -1, -1):
        if sm[i] < top - 0.3 * margin:
            dep = i
            break
    tail_span = max(at[-1] - at[tail_start], 1e-9)
    flat_top = (at[-1] - at[dep]) / tail_span if dep else 1.0
    rise = tt > 0.5 and net >= margin and flat_top < 0.2

    if rise:
        # Step 13: sustained_rise
        ii = persist_onset(at, cv, cl, early, margin, N)
        onset = (at[ii - 1] + at[ii]) / 2.0 if ii is not None else None
        if onset is None:
            for i in range(1, N):
                if sm[i] >= early + 0.5 * (peak_sm - early) and all(x >= early + margin for x in sm[i:]):
                    onset = (at[i - 1] + at[i]) / 2.0
                    break
        if onset is None:
            onset = (at[0] + at[1]) / 2.0 if N > 1 else at[0]
        return "sustained_rise", onset

    # Step 14: step_stable
    ii = persist_onset(at, cv, cl, early, margin, N)
    onset = (at[ii - 1] + at[ii]) / 2.0 if ii is not None else None
    if onset is None:
        mid = 0.5 * (early + peak_sm)
        gate = early + margin
        for i in range(1, N):
            if sm[i] >= mid and all(x >= gate for x in sm[i:]):
                onset = (at[i - 1] + at[i]) / 2.0
                break
    if onset is None:
        for i in range(1, N):
            if sm[i] >= 0.5 * (early + peak_sm):
                onset = (at[i - 1] + at[i]) / 2.0
                break
    if onset is None:
        onset = at[0]
    return "step_stable", onset


def tau_sign(vals):
    """Kendall tau of an ordered sequence against its index (decimated)."""
    m = len(vals)
    if m < 8:
        return 0.0
    step = max(1, m // 60)
    v = vals[::step]
    m = len(v)
    conc = disc = 0
    for a in range(m):
        for b in range(a + 1, m):
            if v[b] > v[a]: conc += 1
            elif v[b] < v[a]: disc += 1
    tot = conc + disc
    return (conc - disc) / tot if tot else 0.0


# end of viblib
# Vibration trend classification module for make.fun bounty entry
# revision 2: gate schedule (2.2, 1.6, 1.0) documented for the bounty entry
# revision 3: trailing-max spike rule annotated for the bounty entry