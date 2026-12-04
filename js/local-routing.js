
class LocalRouting {
    static repair(edge, nodes) {
        const s = edge.sourcePort;
        const t = edge.targetPort;

        const a = nodes.find(n => n.id === edge.source);
        const b = nodes.find(n => n.id === edge.target);

        const boxes = [a, b];
        const gap = 8;
        const eps = 1e-6;

        const equal = (p, q) =>
            Math.abs(p.x - q.x) < eps &&
            Math.abs(p.y - q.y) < eps;

        const clean = p =>
            p.filter((v, i) => !i || !equal(v, p[i - 1]));

        const normal = (p, n) => {
            const sides = [
                [Math.abs(p.x - n.x), -1, 0],
                [Math.abs(p.x - n.x - n.width), 1, 0],
                [Math.abs(p.y - n.y), 0, -1],
                [Math.abs(p.y - n.y - n.height), 0, 1]
            ];

            sides.sort((u, v) => u[0] - v[0]);

            return {
                x: sides[0][1],
                y: sides[0][2]
            };
        };

        const ns = normal(s, a);
        const nt = normal(t, b);

        const outward = (p, q, n) =>
            (q.x - p.x) * n.x +
            (q.y - p.y) * n.y > eps;

        const hits = (p, q, n) => {
            if (Math.abs(p.x - q.x) < eps) {
                return (
                    p.x > n.x + eps &&
                    p.x < n.x + n.width - eps &&
                    Math.max(p.y, q.y) > n.y + eps &&
                    Math.min(p.y, q.y) < n.y + n.height - eps
                );
            }

            if (Math.abs(p.y - q.y) < eps) {
                return (
                    p.y > n.y + eps &&
                    p.y < n.y + n.height - eps &&
                    Math.max(p.x, q.x) > n.x + eps &&
                    Math.min(p.x, q.x) < n.x + n.width - eps
                );
            }

            return true;
        };

        const valid = p =>
            p.length >= 2 &&
            outward(p[0], p[1], ns) &&
            outward(p.at(-1), p.at(-2), nt) &&
            p.every((v, i) =>
                !i || boxes.every(n =>
                    !hits(p[i - 1], v, n)
                )
            );

        const old = clean([
            s,
            ...(edge.waypoints ?? []),
            t
        ]);

        // Preserve the original path if it is valid.
        if (valid(old)) {
            return true;
        }

        const u = {
            x: s.x + gap * ns.x,
            y: s.y + gap * ns.y
        };

        const v = {
            x: t.x + gap * nt.x,
            y: t.y + gap * nt.y
        };

        const xs = [
            u.x,
            v.x,
            ...boxes.flatMap(n => [
                n.x - gap,
                n.x + n.width + gap
            ])
        ];

        const ys = [
            u.y,
            v.y,
            ...boxes.flatMap(n => [
                n.y - gap,
                n.y + n.height + gap
            ])
        ];

        const candidates = [];

        const add = mid => {
            const p = clean([
                s,
                u,
                ...mid,
                v,
                t
            ]);

            if (valid(p)) {
                candidates.push(p);
            }
        };

        for (const x of xs) {
            add([
                { x, y: u.y },
                { x, y: v.y }
            ]);
        }

        for (const y of ys) {
            add([
                { x: u.x, y },
                { x: v.x, y }
            ]);
        }

        for (const x of xs) {
            for (const y of ys) {
                add([
                    { x, y: u.y },
                    { x, y },
                    { x: v.x, y }
                ]);

                add([
                    { x: u.x, y },
                    { x, y },
                    { x, y: v.y }
                ]);
            }
        }

        const cost = p =>
            p.slice(1).reduce(
                (sum, q, i) =>
                    sum +
                    Math.abs(q.x - p[i].x) +
                    Math.abs(q.y - p[i].y),
                0
            );

        candidates.sort(
            (p, q) => cost(p) - cost(q)
        );

        if (!candidates.length) {
            return false;
        }

        edge.waypoints = candidates[0].slice(1, -1);

        return true;
    }
}

if (typeof module !== "undefined") {
    module.exports = LocalRouting;
}
