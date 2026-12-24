"""Reproduce the thesis peak-matching analysis from the four intensity profiles."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-dir', type=Path, required=True)
OUT = parser.parse_args().output_dir
OUT.mkdir(parents=True, exist_ok=True)
DATA = Path(__file__).resolve().parent / 'data'
observations = json.loads((DATA / 'observations.json').read_text(encoding='utf-8'))
inventory = {category: {int(blade): locations for blade, locations in observations[key].items()} for category, key in (('micro', 'inventory_micro'), ('tactile', 'inventory_tactile'))}

def figure_font(name, size):
    windows_font = Path('C:/Windows/Fonts') / name
    fallback = 'DejaVuSans-Bold.ttf' if name == 'arialbd.ttf' else 'DejaVuSans.ttf'
    for candidate in (windows_font, fallback):
        try:
            return ImageFont.truetype(str(candidate), size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)

def consolidate(y, candidates, fraction):
    """Repeatedly remove lower peak in shallowest adjacent valley pair.
    Valley drop = (min(height_left,height_right)-valley)/min(height_left,height_right).
    Strict < fraction merges; ties retain the left peak; all minima recomputed.
    """
    kept = [int(i) for i in candidates]
    groups = {i: [i] for i in kept}
    steps = []
    while len(kept) > 1:
        pairs = []
        for l, r in zip(kept[:-1], kept[1:]):
            valley = float(np.min(y[l:r + 1]))
            lower = float(min(y[l], y[r]))
            ratio = (lower - valley) / lower if lower > 0 else 0.0
            pairs.append((ratio, l, r, valley))
        ratio, l, r, valley = min(pairs, key=lambda a: (a[0], a[1]))
        if ratio >= fraction:
            break
        retain, remove = (l, r) if y[l] >= y[r] else (r, l)
        steps.append(dict(left=l, right=r, retained=retain, removed=remove, valley=valley, drop_fraction=ratio))
        groups[retain] = sorted(groups[retain] + groups.pop(remove))
        kept.remove(remove)
    return (kept, groups, steps)
limits = {1: (5.0, 40.0), 2: (6.5, 45.0), 3: (6.0, 40.0), 4: (5.0, 45.0)}

def overlap(a, b, c, d):
    return max(a, c) <= min(b, d) + 1e-09

def dist(point, interval):
    return max(interval[0] - point, 0, point - interval[1])

def support(x, y, j):
    level = 0.7 * float(y[j])
    l = j
    r = j
    while l > 0 and y[l - 1] >= level:
        l -= 1
    while r < len(y) - 1 and y[r + 1] >= level:
        r += 1
    a = float(x[l]) if l == 0 else float(np.interp(level, [y[l - 1], y[l]], [x[l - 1], x[l]]))
    b = float(x[r]) if r == len(y) - 1 else float(np.interp(level, [y[r + 1], y[r]], [x[r + 1], x[r]]))
    return (a, b, l == 0, r == len(y) - 1)
profile_summary = []
peakrows = []
steps = []
results = []
details = []
distance_results = []
profiles = {}
for knife, ident in [(1, 1970), (2, 1975), (3, 1977), (4, 1979)]:
    mode = 'window' if knife == 3 else 'linear'
    source = DATA / f'DSC_{ident}_profile_knife{knife}_{mode}_gauss7.csv'
    allx, allp = np.loadtxt(source, delimiter=',', skiprows=1, unpack=True)
    start, end = limits[knife]
    take = (allx >= start) & (allx <= end)
    x = allx[take]
    p = allp[take]
    assert np.isfinite(x).all() and np.isfinite(p).all() and np.all(np.diff(x) > 0)
    dx = float(np.median(np.diff(x)))
    w = max(3, int(np.floor(5 / dx + 0.5)))
    w += int(w % 2 == 0)
    half = w // 2
    low = np.array([np.percentile(p[max(0, i - half):min(len(p), i + half + 1)], 5) for i in range(len(p))])
    sig = 1 / dx
    hw = max(1, int(np.ceil(4 * sig)))
    k = np.arange(-hw, hw + 1)
    g = np.exp(-0.5 * (k / sig) ** 2)
    g /= g.sum()
    base = np.convolve(np.pad(low, hw, mode='edge'), g, mode='same')[hw:-hw]
    y = np.maximum(p - base, 0)
    mean = float(y.mean())
    candidates = np.where((y[1:-1] > y[:-2]) & (y[1:-1] >= y[2:]))[0] + 1
    profiles[knife] = (x, y)
    np.savetxt(OUT / f'knife{knife}_profile.csv', np.c_[x, p, base, y], delimiter=',', header='x_mm,original_smoothed,baseline,leveled_clipped', comments='')
    profile_summary.append(dict(knife=knife, source=f'data/{source.name}', mode=mode, nominal_start=start, nominal_end=end, first_sample=float(x[0]), last_sample=float(x[-1]), samples=len(x), mean=mean, threshold30=1.3 * mean, threshold40=1.4 * mean, local_maxima=len(candidates)))
    for height in [30, 40]:
        selected = candidates[y[candidates] > (1 + height / 100) * mean]
        kept, groups, history = consolidate(y, selected, 0.1)
        bands = []
        for s in history:
            steps.append(dict(knife=knife, height_percent=height, left_x=float(x[s['left']]), right_x=float(x[s['right']]), retained_x=float(x[s['retained']]), removed_x=float(x[s['removed']]), valley_drop_percent=100 * s['drop_fraction']))
        for order, j in enumerate(kept):
            a, b, left_censored, right_censored = support(x, y, j)
            lv = start
            rv = end
            if order > 0:
                jj = kept[order - 1]
                lv = float(x[jj + np.argmin(y[jj:j + 1])])
            if order < len(kept) - 1:
                jj = kept[order + 1]
                rv = float(x[j + np.argmin(y[j:jj + 1])])
            left = max(a, lv)
            right = min(b, rv)
            assert left <= x[j] <= right
            assert not any((left + 1e-09 < x[q] < right - 1e-09 for q in kept if q != j))
            band = dict(knife=knife, height_percent=height, peak_x=float(x[j]), peak_height=float(y[j]), threshold=(1 + height / 100) * mean, members_x=[float(x[q]) for q in groups[j]], raw70_left=a, raw70_right=b, valley_limited_left=left, valley_limited_right=right, limited_width=right - left, match_left=max(start, left - 0.5), match_right=min(end, right + 0.5), boundary_left_unobserved=bool(left_censored and lv <= a + 1e-09), boundary_right_unobserved=bool(right_censored and rv >= b - 1e-09), valley_clipped=bool(left > a + 1e-09 or right < b - 1e-09))
            bands.append(band)
            peakrows.append(band)
        row = dict(knife=knife, height_percent=height, mean=mean, height_threshold=(1 + height / 100) * mean, above_height_count=len(selected), separate_peak_count=len(kept))
        for cat, inv in inventory.items():
            valid = [(idx, i) for idx, i in enumerate(inv[knife], 1) if i[0] >= start and i[1] <= end]
            assert len(valid) == len(inv[knife]), 'Inventory must be explicitly cropped'
            matches = 0
            for idx, (a, b) in valid:
                associated = [v['peak_x'] for v in bands if overlap(a, b, v['match_left'], v['match_right'])]
                matches += bool(associated)
                details.append(dict(knife=knife, height_percent=height, category=cat, index=idx, start=a, end=b, matched=bool(associated), matching_peaks=associated))
            row[cat + '_total'] = len(valid)
            row[cat + '_matched'] = matches
            row[cat + '_unmatched'] = len(valid) - matches
            row[cat + '_matched_percent'] = 100 * matches / len(valid)
        unmatched = sum((not any((overlap(a, b, v['match_left'], v['match_right']) for a, b in inventory['micro'][knife])) for v in bands))
        row['peaks_without_micro'] = unmatched
        row['peaks_without_micro_percent'] = 100 * unmatched / len(kept)
        row['boundary_width_count'] = sum((v['boundary_left_unobserved'] or v['boundary_right_unobserved'] for v in bands))
        results.append(row)
        for tolerance in [0.5, 1.0]:
            dr = dict(knife=knife, height_percent=height, tolerance_mm=tolerance, peak_count=len(kept))
            for cat, inv in inventory.items():
                dr[cat + '_total'] = len(inv[knife])
                dr[cat + '_matched'] = sum((any((dist(float(x[j]), i) <= tolerance + 1e-09 for j in kept)) for i in inv[knife]))
            dr['peaks_without_micro'] = sum((not any((dist(float(x[j]), i) <= tolerance + 1e-09 for i in inventory['micro'][knife])) for j in kept))
            distance_results.append(dr)
totals = []
for height in [30, 40]:
    rr = [r for r in results if r['height_percent'] == height]
    t = dict(height_percent=height)
    for key in ['above_height_count', 'separate_peak_count', 'micro_total', 'micro_matched', 'micro_unmatched', 'tactile_total', 'tactile_matched', 'tactile_unmatched', 'peaks_without_micro', 'boundary_width_count']:
        t[key] = sum((r[key] for r in rr))
    for cat in ['micro', 'tactile']:
        t[cat + '_matched_percent'] = 100 * t[cat + '_matched'] / t[cat + '_total']
        t[cat + '_unmatched_percent'] = 100 * t[cat + '_unmatched'] / t[cat + '_total']
    t['peaks_without_micro_percent'] = 100 * t['peaks_without_micro'] / t['separate_peak_count']
    totals.append(t)
    assert t['micro_total'] == 46 and t['tactile_total'] == 21
    assert t['micro_matched'] + t['micro_unmatched'] == 46
    assert t['tactile_matched'] + t['tactile_unmatched'] == 21
for name, rows in [('profiles', profile_summary), ('peaks', peakrows), ('separation_steps', steps), ('per_knife', results), ('totals', totals), ('matches', details), ('fixed_distance_sensitivity', distance_results)]:
    with (OUT / f'{name}.csv').open('w', encoding='utf-8-sig', newline='') as f:
        ww = csv.DictWriter(f, fieldnames=list(rows[0]))
        ww.writeheader()
        ww.writerows(rows)
payload = dict(limits=limits, profiles=profile_summary, per_knife=results, totals=totals, peaks=peakrows, matches=details, fixed_distance_sensitivity=distance_results, inventory_micro=inventory['micro'], inventory_tactile=inventory['tactile'])
(OUT / 'results.json').write_text(json.dumps(payload, indent=2), encoding='utf-8')
font = figure_font('arial.ttf', 17)
small = figure_font('arial.ttf', 14)
title = figure_font('arialbd.ttf', 23)
for height in [30, 40]:
    im = Image.new('RGB', (1700, 1600), 'white')
    d = ImageDraw.Draw(im)
    d.text((80, 8), f'Height > (1 + {height}/100) x mean | valley separation 10% | width at 70%, limited by neighboring valleys', font=title, fill='black')
    for panel, knife in enumerate(range(1, 5)):
        x, y = profiles[knife]
        start, end = limits[knife]
        top = 45 + panel * 385
        left = 90
        right = 1640
        bottom = top + 230
        ytop = top + 45
        ymax = float(max(y)) * 1.12
        bands = [b for b in peakrows if b['knife'] == knife and b['height_percent'] == height]
        r = next((r for r in results if r['knife'] == knife and r['height_percent'] == height))

        def pt(xx, yy):
            return (left + (xx - 5) / (end - 5) * (right - left), bottom - yy / ymax * (bottom - ytop))
        d.text((left, top + 5), f"Knife {knife} | analyzed {start:g}-{end:g} mm | mean {r['mean']:.2f} | threshold {r['height_threshold']:.2f} | peaks {len(bands)}", font=title, fill='black')
        if start > 5:
            d.rectangle((left, ytop, pt(start, 0)[0], bottom + 105), fill='#eeeeee')
        for tick in range(0, int(ymax) + 1, 25):
            yp = pt(5, tick)[1]
            d.line((left, yp, right, yp), fill='#dddddd')
            d.text((22, yp - 8), str(tick), font=small, fill='black')
        for tick in range(5, int(end) + 1, 5):
            xp = pt(tick, 0)[0]
            d.line((xp, ytop, xp, bottom), fill='#eeeeee')
            d.text((xp - 8, bottom + 3), str(tick), font=small, fill='black')
        d.line([pt(float(xx), float(yy)) for xx, yy in zip(x, y)], fill='black', width=2)
        yp = pt(5, r['height_threshold'])[1]
        for xp in range(left, right, 18):
            d.line((xp, yp, min(xp + 10, right), yp), fill='#777777', width=1)
        for b in bands:
            xp, yp = pt(b['peak_x'], b['peak_height'])
            d.ellipse((xp - 4, yp - 4, xp + 4, yp + 4), outline='#0077bb', width=2)
            rowy = bottom + 38
            for xx in np.arange(b['match_left'], b['match_right'], 0.045):
                xxp = pt(float(xx), 0)[0]
                d.line((xxp, rowy, min(xxp + 4, right), rowy), fill='#0077bb', width=1)
            d.line((pt(b['valley_limited_left'], 0)[0], rowy, pt(b['valley_limited_right'], 0)[0], rowy), fill='#0077bb', width=4)
        d.text((8, bottom + 29), 'Optical', font=small, fill='#0077bb')
        for cat, label, col, offset in [('micro', 'Micro', '#882299', 66), ('tactile', 'Nail', '#cc3311', 94)]:
            d.text((8, bottom + offset - 8), label, font=small, fill=col)
            for a, b in inventory[cat][knife]:
                xa = pt(a, 0)[0]
                xb = pt(b, 0)[0]
                yy = bottom + offset
                d.line((xa, yy - 4, max(xa + 1, xb), yy - 4), fill=col, width=3)
                d.line((xa, yy - 8, xa, yy + 1), fill=col, width=2)
                d.line((xb, yy - 8, xb, yy + 1), fill=col, width=2)
        d.text((left, bottom + 120), 'Blue: separate 70% domains; dotted extension: +/-0.5 mm. Purple: microscopic locations/regions; red: nail sensations.', font=small, fill='black')
    im.save(OUT / f'profiles_height{height}.png')
method = 'Updated full calculation, 2026-12-03.\nInputs: original profile_smooth arrays and x_mm from DSC1970 knife1 linear,1975 knife2 linear,1977 knife3 window,1979 knife4 linear.\nNominal analyzed ranges: knife1 5-40 mm; knife2 6.5-45 mm; knife3 6-40 mm; knife4 5-45 mm. Start boundaries visually selected to reduce initial illumination artifact, not mathematically exact boundaries. Samples selected inclusively. No measured outcomes removed from the retained inventory.\nBaseline recomputed AFTER cropping:5mm moving window (odd nearest number samples), local5th percentile with linear interpolation, Gaussian sigma1mm with endpoint padding and4sigma halfwidth; subtract and clip negatives to zero. Mean calculated from all retained clipped samples.\nHeight thresholds: strictly >1.30 or1.40 times mean. Local maxima: greater than left sample, greater than or equal to right. Endpoints not counted.\nSeparation: repeatedly merge shallowest adjacent pair if valley drop divided by lower peak height is <0.10. Keep higher representative; left on ties. Recompute valleys. This is the ONLY merging operation.\nEach surviving peak: find connected70%of its height component using linearly interpolated crossings. Restrict left/right sides at minimum between this peak and nearest surviving neighbor. No width-based merging. Add0.5mm to each side for matching and clip to nominal domain. Matching domains may overlap due to this intentional0.5mm allowance, but peaks remain separate.\nMatch a microscopic/nail point or documented interval if it intersects the matching domain. Many-to-many spatial association, not a claim of separate resolved identifications. Peak without micro=none of the microscopic intervals intersecting its domain. Nail ranges and microscope ranges kept distinct. Same inventory as previous corrected46 microscopic regions/locations and21 unique tactile records: knife2 two43mm findings combined as one unresolved coordinate-region; distinct28.9/29.4 and38.7/39.2 locations retained; knife4 microscope13mm uses photographed13mm, not tactile13-15mm range. Locations50mm knives2/4 excluded. Photo-cluster23mm knife2 represented by23mm, not duplicated arrow23.6.\nBoundary effects: flag unobserved70%crossings only when not replaced by observed neighboring valley. Knife4 point45mm lies at analyzed upper boundary; neighborhood incomplete. Profiles of knives1/3 and2/4 have different upper bounds. No claim of ground truth completeness, causal source for peaks, or validated sensitivity/specificity. Auxiliary fixed-distance0.5/1mm metrics exported separately.\n'
(OUT / 'method.txt').write_text(method, encoding='utf-8')
