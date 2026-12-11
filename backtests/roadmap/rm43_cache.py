import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sabersim")); import ssload
rows = [r for r in ssload.index() if "Main" in r["slate_name"]]
for r in sorted(rows, key=lambda r: -int(r["entries"])):
    try: z = ssload.field(r); print(r["date"], r["entries"], len(z["pts"]), z["bad"], round(z["fit_err"], 2), flush=True)
    except Exception as e: print(r["date"], "ERR", e, flush=True)
