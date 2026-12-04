"""Geometry-based metrics for orthogonal activity-diagram routes."""
from itertools import combinations
from edge_router import segments, simplify, hits_box, rect, interaction


from functools import lru_cache


class LayoutMeasurer:
    """Reuse path and pair geometry while node boxes remain fixed.

    Each cache is bounded and belongs to this one evaluator. Construct a new
    evaluator when node geometry changes. Summation order is kept as before.
    """
    def __init__(self, nodes):
        boxes = tuple(rect(b) for b in nodes.values())
        self.overlaps = sum(
            max(a[0], b[0]) < min(a[2], b[2])
            and max(a[1], b[1]) < min(a[3], b[3])
            for a,b in combinations(boxes, 2)
        )

        @lru_cache(maxsize=4096)
        def path_stats(raw):
            path = tuple(simplify(raw))
            parts = tuple(segments(path))
            penetration = sum(any(hits_box(a,b,box) for a,b in parts) for box in boxes)
            lengths = tuple(abs(a[0]-b[0])+abs(a[1]-b[1]) for a,b in parts)
            bends = sum((a[0]==b[0]) != (b[0]==c[0])
                        for a,b,c in zip(path,path[1:],path[2:]))
            return parts, penetration, lengths, bends

        @lru_cache(maxsize=32768)
        def pair_stats(left,right):
            proper, touching = set(),set()
            shared = []
            for a,b in left:
                for c,d in right:
                    hit, overlap = interaction(a,b,c,d)
                    if overlap:
                        shared.append(overlap)
                    if not hit:
                        continue
                    if a[0] != b[0]:
                        v1,v2,h1,h2 = c,d,a,b
                    else:
                        v1,v2,h1,h2 = a,b,c,d
                    x,y = v1[0],h1[1]
                    point=(x,y)
                    if min(h1[0],h2[0]) < x < max(h1[0],h2[0]) and min(v1[1],v2[1]) < y < max(v1[1],v2[1]):
                        proper.add(point)
                    else:
                        touching.add(point)
            return len(proper),len(touching-proper),tuple(shared)
        self.path_stats = path_stats
        self.pair_stats = pair_stats

    def measure(self, routes):
        stats = [self.path_stats(tuple(tuple(p) for p in route)) for route in routes]
        penetration = sum(s[1] for s in stats)
        length = sum(v for s in stats for v in s[2])
        bends = sum(s[3] for s in stats)
        crossings = contacts = shared = 0
        for left,right in combinations(stats,2):
            c,t,overlaps = self.pair_stats(left[0],right[0])
            crossings += c; contacts += t
            for v in overlaps:
                shared += v
        return dict(node_overlaps=self.overlaps,node_penetrations=penetration,
                    crossings=crossings,contacts=contacts,shared_length=shared,
                    total_length=length,bends=bends)


def measure_layout(nodes, routes):
    """Count crossings, contacts, overlaps and node penetration as before."""
    return LayoutMeasurer(nodes).measure(routes)


def quality_key(m):
    """Lexicographic objective: safety of geometry, then readability."""
    return (m['node_overlaps'],m['node_penetrations'],m['crossings'],
            m['shared_length'],m['contacts'],m['total_length']+20*m['bends'])


if __name__ == '__main__':
    m = measure_layout({}, [[(0,5),(10,5)],[(5,0),(5,10)]])
    assert m['crossings']==1 and m['contacts']==0
    m = measure_layout({}, [[(0,5),(10,5)],[(5,0),(5,5)]])
    assert m['crossings']==0 and m['contacts']==1
    m = measure_layout({}, [[(0,5),(10,5)],[(4,5),(12,5)]])
    assert m['shared_length']==6
    m = measure_layout({'X':dict(x=3,y=3,width=4,height=4)}, [[(0,5),(10,5)]])
    assert m['node_penetrations']==1 and m['total_length']==10
    m = measure_layout({}, [[(0,0),(5,0),(5,10)]])
    assert m['bends']==1 and m['total_length']==15
    print('Geometry metrics: all 5 tests passed!')
