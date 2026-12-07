import csv, sys
def rows(p):
    r=list(csv.reader(open(p),delimiter='\t'))
    return [[v.strip() for v in x] for x in r[1:] if len(x)>2 and x[1].strip()]
for new, old in [(a.split('=')[0], a.split('=')[1]) for a in sys.argv[1:]]:
    a, b = rows(old), rows(new)
    d = sum(1 for x, y in zip(a, b) if x != y)
    print(f"{new}: {len(b)} rows vs {len(a)} old, differing rows = {d}")
