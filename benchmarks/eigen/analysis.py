"""Distribution-free paired comparisons and local reports for the Eigen harness."""
from collections import defaultdict
import csv
from itertools import groupby
import math
from statistics import geometric_mean, mean, median, quantiles, stdev


ALPHA = 0.01


def sign_p(deltas):
    positive = sum(x > 0 for x in deltas)
    negative = sum(x < 0 for x in deltas)
    n = positive + negative
    tail = sum(math.comb(n, i) for i in range(min(positive, negative)+1))
    return min(1.0, 2 * tail / 2**n)


def signed_rank_p(deltas):
    # Exact conditional sign permutations. Double the ranks to represent
    # midranks for ties as integers. Zero differences carry no rank.
    ordered = sorted((abs(x), x > 0) for x in deltas if x != 0)
    counts = [1]
    start = 1
    positive = 0
    for _, block in groupby(ordered, key=lambda item: item[0]):
        signs = [sign for _, sign in block]
        rank = 2*start + len(signs) - 1
        start += len(signs)
        positive += rank * sum(signs)
        for _ in signs:
            counts.extend([0]*rank)
            for i in range(len(counts)-1, rank-1, -1):
                counts[i] += counts[i-rank]
    tail = min(positive, len(counts)-1-positive)
    return min(1.0, 2 * sum(counts[:tail+1]) / 2**len(ordered))


def holm(probabilities):
    adjusted = [0.0]*len(probabilities)
    previous = 0.0
    for rank, i in enumerate(sorted(range(len(probabilities)), key=probabilities.__getitem__)):
        previous = max(previous, (len(probabilities)-rank)*probabilities[i])
        adjusted[i] = min(1.0, previous)
    return adjusted


def median_interval(values):
    # Invert a two-sided binomial sign test. Small n may have no finite 99% CI.
    ordered = sorted(values)
    n = len(values)
    tail = 0
    for k in range(n//2):
        tail += math.comb(n, k)
        if 2*tail / 2**n > ALPHA:
            return (ordered[k-1], ordered[-k]) if k else (None, None)
    return None, None


def scatter(values):
    mid = median(values)
    q = quantiles(values, n=20, method="inclusive")
    avg, sd = mean(values), stdev(values)
    return dict(min=min(values), max=max(values), mean=avg, median=mid, sd=sd,
                cv_pct=100*sd/avg, mad=median(abs(x-mid) for x in values),
                p05=q[0], p25=q[4], p75=q[14], p95=q[18],
                iqr_pct=100*(q[14]-q[4])/mid)


def analyse(rows):
    for row in rows:
        pairs = row["rounds"]
        summary = {}
        centers = {}
        for lib in ("lagomath", "eigen"):
            batches = [p[lib]["ns"] for p in pairs]
            centers[lib] = [median(b) for b in batches]
            summary[lib] = dict(batches=scatter([v for b in batches for v in b]),
                                rounds=scatter(centers[lib]),
                                within_iqr_pct=median(scatter(b)["iqr_pct"] for b in batches))
        ratios = [e/z for e, z in zip(centers["eigen"], centers["lagomath"], strict=True)]
        deltas = [math.log(r) for r in ratios]
        row.update(stats=summary, ratios=ratios, eigen_over_zig=math.exp(median(deltas)),
                   ci99=median_interval(ratios), sign_p=sign_p(deltas),
                   wilcoxon_p=signed_rank_p(deltas),
                   nonzero_pairs=sum(d != 0 for d in deltas),
                   unstable=sum(not pair[lib]["stable"] for pair in pairs for lib in centers))
    for test in ("sign", "wilcoxon"):
        adjusted = holm([row[test+"_p"] for row in rows])
        for row, p in zip(rows, adjusted, strict=True):
            row[test+"_holm"] = p
    # The signed-rank test is primary. The separately corrected sign test
    # checks sensitivity to asymmetric paired log differences.
    for row in rows:
        row["star"] = "*" if row["wilcoxon_holm"] < ALPHA else ""


def record(row):
    result = dict(case=row["case"], eigen_over_lagomath=row["eigen_over_zig"],
                  lo99=row["ci99"][0], hi99=row["ci99"][1])
    for field in ("sign_p", "sign_holm", "wilcoxon_p", "wilcoxon_holm",
                  "nonzero_pairs", "star", "unstable"):
        result[field] = row[field]
    for lib, stats in row["stats"].items():
        result[lib+"_ns"] = stats["rounds"]["median"]
        result[lib+"_within_iqr_pct"] = stats["within_iqr_pct"]
        for level in ("rounds", "batches"):
            result.update({f"{lib}_{level}_{k}": v for k, v in stats[level].items()})
    return result


def write_tables(report, path):
    rows = report["rows"]
    with path.with_suffix(".csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=record(rows[0]).keys())
        writer.writeheader()
        writer.writerows(map(record, rows))
    legend = ("* Exact paired Wilcoxon signed-rank test, two-sided Holm-adjusted p < 0.01 across all cases. "
              "Eigen/Zig above 1 favours Lagomath. CI is pointwise. "
              "IQR columns show between-round scatter. Flags count unsettled warm-ups.")
    print(legend)
    columns = ["Case", "Zig ns", "Eigen ns", "Zig IQR%", "Eigen IQR%", "Eigen/Zig",
               "99% CI", "Sign adj.", "Wilcoxon adj.", "Sig.", "Flags"]
    table = [columns, ["---"] + ["---:"]*(len(columns)-1)]
    summary = defaultdict(list)
    for row in rows:
        r = record(row)
        ci = f"{r['lo99']:.3f}–{r['hi99']:.3f}" if r["lo99"] is not None else "unbounded"
        table.append([r["case"], f"{r['lagomath_ns']:.2f}", f"{r['eigen_ns']:.2f}",
                      f"{r['lagomath_rounds_iqr_pct']:.1f}", f"{r['eigen_rounds_iqr_pct']:.1f}",
                      f"{row['eigen_over_zig']:.3f}", ci, f"{row['sign_holm']:.4g}",
                      f"{row['wilcoxon_holm']:.4g}", row["star"], str(row["unstable"])])
        summary[row["case"].split("/")[0]].append(row["eigen_over_zig"])
    widths = [max(map(len, col)) for col in zip(*table)]
    for line in table:
        print("  ".join(text.rjust(width) for text, width in zip(line, widths)))
    print("Descriptive geometric means of Eigen ns / Zig ns")
    for op, ratios in summary.items():
        print(f"{op:15} {geometric_mean(ratios):7.3f}")
    lines = ["# Single-threaded Eigen comparison", "", report["versions"]["id"], "", legend, ""]
    for line in table:
        lines.append("| " + " | ".join("`*`" if item == "*" else item for item in line) + " |")
    path.with_suffix(".md").write_text("\n".join(lines)+"\n")
