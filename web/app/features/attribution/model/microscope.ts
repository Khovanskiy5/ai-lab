interface Reading {
    gate: number;
    silu: number;
    up: number;
    activation: number;
    term: number[];
    norm: number;
    output: number[];
}
export interface Microscope {
    source: number[];
    gate_weights: number[];
    up_weights: number[];
    outgoing: number[];
    original: Reading;
    altered: Reading;
    similar: { index: number; cosine: number }[];
}
export interface Check {
    text: string;
    token: string;
    activation: number;
}
interface Pair {
    left: Check;
    right: Check;
    difference: number;
}
export function pairs(checks: Check[]): Pair[] {
    const rows: Pair[] = [];
    for (let index = 0; index < checks.length; index += 2) {
        const left = checks[index];
        const right = checks[index + 1];
        if (left && right) {
            const difference = Math.abs(left.activation) - Math.abs(right.activation);
            rows.push({ left, right, difference });
        }
    }
    return rows;
}

export function strongest(column: number[]): number {
    const peak = Math.max(...column.map(Math.abs));
    return Math.max(
        0,
        column.findIndex((weight) => Math.abs(weight) === peak),
    );
}

const LAYERS = 24;
const LAST = 4863;
export function coordinates(params: URLSearchParams, name: "layer" | "neuron"): number | undefined {
    const raw = params.get(name);
    if (raw === null || !/^\d+$/u.test(raw)) {
        return undefined;
    }
    const bounds = { layer: [1, LAYERS], neuron: [0, LAST] } as const;
    const [min, max] = bounds[name];
    const index = Number(raw);
    return index >= min && index <= max ? index : undefined;
}
