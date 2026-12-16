import json, urllib.request
for g in (158376,158380,158381,158385):
    try:
        d=json.loads(urllib.request.urlopen(f"https://api.draftkings.com/draftgroups/v1/draftgroups/{g}/draftables",timeout=30).read())
        seen=set()
        for x in d.get("draftables",[]):
            n=x.get("displayName"); st=(x.get("status") or "")
            if n in seen: continue
            seen.add(n)
            if st and st.upper()!="NONE": print("ST",g,n,st)
    except Exception as e: print("FAIL",g,e)
