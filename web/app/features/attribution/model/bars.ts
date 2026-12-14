import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import { type Gradient, type Measure, measures, type Trial } from "./attribution";

export interface Bar {
    name: string;
    value: number;
    detail: string;
}

function interval(edges: number[], i: number): string {
    const first = decimal(edges[i] ?? 0);
    if (edges.length === 2) {
        return first;
    }
    const last = decimal(edges[i + 1] ?? 0);
    const end = i === edges.length - 2 ? "]" : ")";
    return `[${first}; ${last}${end}`;
}

export function histogram({ counts, edges, values }: Trial["distribution"]): Bar[] {
    return counts.map((value, i) => ({
        name: interval(edges, i),
        value,
        detail: `${String(value)} из ${String(values.length)} · ${percent(value / values.length)}`,
    }));
}
export function contributions(trace: Gradient, measure: Measure): Bar[] {
    const scores = trace[measure];
    if (scores === undefined) {
        return [];
    }
    return trace.tokens.map((token, i) => {
        const value = scores[i] ?? 0;
        return {
            name: `${String(i + 1)} · ${token}`,
            value,
            detail: `${measures[measure]}: ${decimal(value)}`,
        };
    });
}
