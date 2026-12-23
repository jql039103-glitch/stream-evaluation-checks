"""Three standalone CPU fixtures. Run python checks.py or python checks.py --demo."""
import argparse
from collections import Counter
from itertools import combinations, groupby, permutations
import json
from statistics import median
from time import perf_counter_ns
import tracemalloc
import unittest


def fixture(n):
    return [(3*i+j, v) for i in range(n) for j, v in ((1,1),(3,-3),(2,4),(3,-3))]


def run(items, strategy, cut=None, trace=False):
    cursor, pending, total, history = 0, {}, 0, []
    for j, (pos, val) in enumerate(items):
        if j == cut:
            cursor, pairs, total = json.loads(json.dumps([cursor, list(pending.items()), total]))
            pending = dict(pairs)
        if strategy == 'oracle':
            pending[pos] = val
            total = sum(pending.values())
        elif strategy == 'maximum':
            if pos > cursor:
                total += val
                cursor = pos
        elif strategy == 'contiguous':
            if pos > cursor and pos not in pending:
                pending[pos] = val
                total += val
                while cursor + 1 in pending:
                    cursor += 1
                    del pending[cursor]
        else:
            raise ValueError(strategy)
        if trace:
            ids = sorted(set(range(1,cursor+1)) | pending.keys()) if strategy != 'maximum' else None
            history.append(dict(total=total, alarm=total>0, ids=ids))
    return total, history


def exhaustive():
    checked = wrong_total = wrong_alarm = 0
    for stream in sorted(set(permutations(fixture(1)))):
        _, ref = run(stream, 'oracle', trace=True)
        for cut in range(len(stream)):
            if run(stream, 'contiguous', cut, True)[1] != ref:
                raise AssertionError((stream,cut))
            _, bad = run(stream, 'maximum', cut, True)
            wrong_total += bad[-1]['total'] != ref[-1]['total']
            wrong_alarm += bad[-1]['alarm'] != ref[-1]['alarm']
            checked += 1
    return checked, wrong_total, wrong_alarm


def bench(n, mode):
    items = fixture(n)
    timings = []
    for _ in range(7):
        start = perf_counter_ns()
        total = run(items, mode, len(items)//2)[0]
        timings.append(perf_counter_ns()-start)
    tracemalloc.start()
    run(items, mode, len(items)//2)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return dict(blocks=n, mode=mode, total=total, median_ns_per_delivery=round(median(timings)/len(items)),peak_bytes=peak)


def score(before, after):
    def keyed(rows):
        out = {}
        for key, version, gold, prediction in rows:
            if key in out or prediction is None:
                raise ValueError(f'duplicate or absent prediction for {key}')
            out[key] = (version, gold, prediction)
        return out

    a, b = keyed(before), keyed(after)
    if a.keys() != b.keys():
        raise ValueError('mismatched probe set')
    transitions = {}
    for key, (version,gold,pred) in a.items():
        new_version,new_gold,new_pred = b[key]
        if version == new_version and gold != new_gold:
            raise ValueError(f'changed label without version change for {key}')
        if version != new_version:
            transitions[key] = 'revised'
        else:
            transitions[key] = ('WW','WC','CW','CC')[2*int(pred==gold)+int(new_pred==gold)]
    counts = Counter(transitions.values())
    same = len(a)-counts['revised']
    prev = counts['CC']+counts['CW']
    now = counts['CC']+counts['WC']
    return dict(before=prev/same if same else None,after=now/same if same else None,
                retained=counts['CC']/prev if prev else None,counts=dict(counts),by_id=transitions)


def trial(update):
    gold = {k: 10+i for i,k in enumerate('ABCD')}
    train = list(gold.items())
    cache = dict(train[:3])
    def evaluate():
        return [('read:'+k,1,v,cache.get(k,'unknown')) for k,v in gold.items()]
    first = evaluate()
    if update:
        cache.pop(next(iter(cache)))
        cache.update(train[3:])
    return first, evaluate()


def audit(labels, batch=2):
    if batch < 1:
        raise ValueError('batch must be positive')
    n = len(labels)
    edges = sum(a==b for a,b in zip(labels,labels[1:]))
    groups = [labels[i:i+batch] for i in range(0,n-n%batch,batch)]
    return dict(counts=dict(Counter(labels)),same=edges,pairs=max(n-1,0),
                mixed=sum(len(set(g))>1 for g in groups),batches=len(groups),tail=n%batch,
                longest=max((sum(1 for _ in g) for _,g in groupby(labels)),default=0))


def balanced():
    for ids in combinations(range(8),4):
        yield ''.join('A' if i in ids else 'B' for i in range(8))


class Checks(unittest.TestCase):
    def test_restart(self):
        self.assertEqual(run(fixture(1),'maximum',2)[0],-2)
        self.assertEqual(run(fixture(1),'contiguous',2,True)[1][-1],dict(total=2,alarm=True,ids=[1,2,3]))
        self.assertEqual(exhaustive(),(48,44,32))

    def test_two_holes(self):
        items = [(4,1),(1,7),(3,-1),(4,1),(2,0)]
        for cut in range(5):
            self.assertEqual(run(items,'contiguous',cut,True),run(items,'oracle',trace=True))

    def test_paired(self):
        self.assertEqual(score(*trial(False))['retained'],1)
        a,b = trial(True)
        s = score(a,list(reversed(b)))
        self.assertEqual((s['before'],s['after'],s['retained']),(0.75,0.75,2/3))
        self.assertEqual(s['by_id']['read:A'],'CW')

    def test_integrity(self):
        a,b = trial(True)
        for rows in (b[:-1], b + b[:1], [(*b[0][:3],None)]+b[1:], [('read:A',1,99,99)]+b[1:]):
            with self.assertRaises(ValueError):
                score(a,rows)
        self.assertIsNone(score([],[])['retained'])
        self.assertIsNone(score([a[-1]],[b[-1]])['retained'])
        revised = score(a,[('read:A',2,99,99)]+b[1:])
        self.assertEqual(revised['counts']['revised'],1)
        self.assertEqual(revised['retained'],1)

    def test_streams(self):
        samples = [audit(q) for q in balanced()]
        self.assertEqual(len(samples),70)
        self.assertTrue(all(s['counts']=={'A':4,'B':4} for s in samples))
        self.assertEqual({s['same'] for s in samples},set(range(7)))
        self.assertEqual(Counter(s['mixed'] for s in samples),{0:6,2:48,4:16})
        self.assertEqual(audit('AAAABBBB')['mixed'],0)
        self.assertEqual(audit('ABABABAB')['mixed'],4)
        self.assertEqual(audit('AAABC')['tail'],1)
        with self.assertRaises(ValueError):
            audit('A',0)


def demo():
    print(json.dumps(dict(events=fixture(1),cases_total_errors_alarm_errors=exhaustive())))
    for n in (1,32,256):
        for mode in ('oracle','maximum','contiguous'):
            print(json.dumps(bench(n,mode)))
    for tag,update in [('frozen',False),('fifo3',True)]:
        a,b = trial(update)
        print(json.dumps(dict(policy=tag,pre=a,post=b,score=score(a,b))))
    for labels in balanced():
        print(json.dumps(dict(labels=labels,**audit(labels))))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--demo',action='store_true')
    if p.parse_args().demo:
        demo()
    else:
        unittest.main(argv=['checks.py'],verbosity=2)
