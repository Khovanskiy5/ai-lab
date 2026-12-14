export interface Branch {
    path: number[];
    tokens: string[];
}
export interface Candidate {
    id: number;
    token: string;
    filtered: number;
    race: { rank: number; prob: number }[];
}
export interface Result extends Branch {
    operation: "inspect" | "beam" | "sample";
    prompt: string;
    text: string;
    done: boolean;
    settings: Record<string, number>;
    branches: (Branch & { score: number })[];
    candidates?: Candidate[];
    kept?: number;
    leaders?: string[];
}
export interface Measurement {
    ms: number;
    leader: string;
    prob: number;
    delta: number;
}
export interface Cache {
    position: number;
    prefill_ms: number;
    probe: string;
    bytes: number;
    shape: number[];
    norms: [number, number][];
    control: Measurement;
    clean: Measurement;
    changed: Measurement;
}

export interface CacheResult {
    operation: "cache";
    cache: Cache;
    prompt: string;
    path: number[];
}

export function response(value: unknown): value is Result | CacheResult {
    if (typeof value !== "object" || value === null || !("operation" in value)) {
        return false;
    }
    if (value.operation === "cache") {
        return "cache" in value && "path" in value && "prompt" in value;
    }
    return generated(value);
}

function generated(value: object): boolean {
    return (
        "branches" in value &&
        Array.isArray(value.branches) &&
        "settings" in value &&
        Boolean(value.settings)
    );
}

export const defaults = { temperature: 1, top_k: 40, top_p: 1, min_p: 0, repetition: 1 };
const increment = 0.01;
const ceiling = 3;
const minimum = 0.5;
const vocabulary = 1000;
export const fields = [
    ["temperature", "Температура", 0, ceiling, increment],
    ["top_k", "Top-k", 0, vocabulary, 1],
    ["top_p", "Top-p", 0, 1, increment],
    ["min_p", "Min-p", 0, 1, increment],
    ["repetition", "Штраф повтора", minimum, ceiling, increment],
] as const;

const capacity = 24;

function prefix(a: Branch, b: Branch): boolean {
    return a.path.every((id, i) => id === b.path[i]);
}

export function remember(leaves: Branch[], branch: Branch): Branch[] {
    if (branch.path.length === 0 || leaves.some((leaf) => prefix(branch, leaf))) {
        return leaves;
    }
    return [branch, ...leaves.filter((leaf) => !prefix(leaf, branch))].slice(0, capacity);
}

export function decimal(n: number): string {
    return n.toLocaleString("ru-RU", { maximumSignificantDigits: 4 });
}
