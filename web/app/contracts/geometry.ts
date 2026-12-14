export type Vector3 = [number, number, number];
export interface Parts {
    text: string;
    tokens: string[];
    ids: number[];
}
export type Candidate = Parts & {
    length: number;
    angles: number[];
    logits: number[];
    probabilities: number[];
    ranks: number[];
};
export interface Trajectory {
    operation: "path";
    prompt: string;
    width: number;
    points: Vector3[];
    fraction: number;
    local: Vector3[][];
    lengths: number[];
    normalized: number[];
    changes: number[];
    turns: number[];
    rotations: number[];
    leaders: string[];
    candidates: Candidate[];
}
export interface Prediction {
    leader: string;
    probability: number;
    rank: number;
    logit: number;
}
export interface Steering {
    operation: "steer";
    points: Vector3[];
    prompt: string;
    target: Parts;
    layer: number;
    strength: number;
    length: number;
    change: number;
    turn: number;
    before: Prediction;
    after: Prediction;
}
export interface Arithmetic {
    operation: "math";
    parts: Parts[];
    points: Vector3[];
    lengths: number[];
    length: number;
    angles: number[][];
    closest: { token: string; id: number; score: number; source: boolean }[];
}
export type GeometryResult = Trajectory | Steering | Arithmetic;
export interface GeometryRequest {
    kind: "geometry";
    operation: GeometryResult["operation"];
    prompt: string;
    words: string[];
    layer?: number;
    strength?: number;
}
export function degrees(x: number): string {
    return `${x.toLocaleString("ru-RU", { maximumFractionDigits: 2 })}°`;
}
export function add(a: Vector3, b: Vector3, factor = 1): Vector3 {
    return [a[0] + factor * b[0], a[1] + factor * b[1], a[2] + factor * b[2]];
}
export const origin: Vector3 = [0, 0, 0];
export interface Arrow {
    from: Vector3;
    to: Vector3;
    label: string;
    style: "state" | "attention" | "mlp" | "result";
}
