export interface Effect {
    leader: string;
    first: number;
    second: number;
    gap: number;
    delta: number;
}
export interface Intervention extends Effect {
    index: number;
}
export interface Audit {
    operation: "audit";
    prompt: string;
    tokens: string[];
    first: string;
    second: string;
    base: Effect;
    layer: number;
    head: number;
    neuron: number;
    automatic: boolean;
    positions: Intervention[];
    position: number;
    recovery: Effect[];
    layers: Intervention[];
    heads: Intervention[];
    neurons: Intervention[];
    joint: Effect;
    restored: Effect;
}
export interface Path {
    tokens: string[];
    leaders: string[];
    probabilities: number[];
    maps: number[][][][];
}
export interface Patch {
    layer: number;
    head: number;
    neuron: number;
}
interface Transfer extends Patch {
    leaders: string[];
    scores: number[];
}
export interface Pair {
    operation: "pair";
    a: string;
    b: string;
    left: Path;
    right: Path;
    distances: number[];
    heads: number[][];
    units: { index: number; left: number; right: number }[][];
    transfer: Transfer | null;
}

export function result(value: unknown): value is Pair | Audit {
    if (value === null || typeof value !== "object" || !("operation" in value)) {
        return false;
    }
    if (value.operation === "pair") {
        return "left" in value && "right" in value && "distances" in value;
    }
    return value.operation === "audit" && "base" in value;
}

export function number(value: number): string {
    return value.toLocaleString("ru-RU", { maximumSignificantDigits: 4 });
}

export function signed(value: number): string {
    return `${value > 0 ? "+" : ""}${number(value)}`;
}

export function strongest(rows: Intervention[]): Intervention | undefined {
    return rows.toSorted((a, b) => Math.abs(b.delta) - Math.abs(a.delta))[0];
}
