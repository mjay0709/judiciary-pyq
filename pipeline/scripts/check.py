import json,sys
for h in sys.argv[1:]:
    r=json.load(open(f'data/parsed/{h}.json'))
    if not r: print(h,'EMPTY'); continue
    nums=[q['qno'] for q in r]
    miss=sorted(set(range(1,max(nums)+1))-set(nums))
    dup=sorted({n for n in nums if nums.count(n)>1})
    bad=[q['qno'] for q in r if len(q['options'])!=4]
    noans=[q['qno'] for q in r if not q['ans']]
    tails=[q['qno'] for q in r if 'tail' in q]
    print(f"{h} n={len(r)} max={max(nums)} miss={miss[:12]}{'+' if len(miss)>12 else ''} dup={dup[:6]} badopt={len(bad)}{bad[:8]} noans={len(noans)}{noans[:6]} tails={tails[:8]}")
