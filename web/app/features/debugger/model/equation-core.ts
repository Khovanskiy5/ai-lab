import type { Snapshot } from "../../../contracts/trace";
import { columns, operand, type Projection, rawKey } from "./equation-vectors";

export interface Point {
    snapshot: Snapshot;
    coord: number;
    position: number;
}
export interface Rule {
    formula: string;
    substitution: string;
    operand: string;
    input: number;
    calculate: (value: number) => number;
}

const formatter = new Intl.NumberFormat("ru-RU", { maximumSignificantDigits: 9 });
export function n(value: number): string {
    return formatter.format(value);
}

// Неполная строка не должна выглядеть как нулевой вклад.
export function at(row: number[] | undefined, index: number): number {
    return row?.[index] ?? Number.NaN;
}

const sources: Record<Projection, string> = {
    raw_q: "RMSNorm последней позиции",
    raw_k: "RMSNorm источника",
    v: "RMSNorm источника",
    attention_out: "смеси всех голов подряд",
    gate: "RMSNorm перед MLP",
    up: "RMSNorm перед MLP",
    mlp_out: "активации нейронов",
};

function pair(row: number[], index: number): [number, number] {
    return [at(row, index * 2), at(row, index * 2 + 1)];
}

export function linear(point: Point, key: Projection): Rule | undefined {
    const { snapshot, position, coord } = point;
    const packed = snapshot.equations?.linear[key];
    if (!packed) {
        return undefined;
    }
    const row = key === "raw_k" || key === "v" ? position : 0;
    const { width, x, w, tail, bias } = columns(packed);
    const [input, second] = pair(x, row);
    const [firstWeight, nextWeight] = pair(w, coord);
    const rest = at(tail, row * (w.length / 2) + coord);
    const shift = bias ? at(bias, coord) : 0;
    const offset = bias ? ` + b (${n(shift)})` : "";
    const terms = `${n(input)} × (${n(firstWeight)}) + (${n(second)}) × (${n(nextWeight)})`;
    return {
        formula:
            `Σⱼ xⱼ W[${String(coord)}, j]${bias ? " + b" : ""}. x — ${sources[key]}. ` +
            `R — сумма по j от 2 до ${String(width - 1)}.`,
        substitution: `${terms} + R (${n(rest)})${offset}`,
        operand: "x[0]",
        input,
        calculate: (value) => value * firstWeight + second * nextWeight + rest + shift,
    };
}

function atLast(snapshot: Snapshot): number {
    return (snapshot.k?.length ?? 0) - 1;
}

function rotation(snapshot: Snapshot, offset: number): [number, number] {
    return [at(operand(snapshot, "cos"), offset), at(operand(snapshot, "sin"), offset)];
}

export function rotate(point: Point, key: "q" | "k"): Rule | undefined {
    const { snapshot, position, coord } = point;
    const row = key === "q" ? operand(snapshot, "raw_q") : rawKey(snapshot, position);
    if (!row || row.length === 0) {
        return undefined;
    }
    const token = key === "q" ? atLast(snapshot) : position;
    const [cos, sin] = rotation(snapshot, token * row.length + coord);
    const half = row.length / 2;
    const partner = (coord + half) % row.length;
    const sign = coord < half ? -1 : 1;
    const other = at(row, partner);
    const input = at(row, coord);
    const op = sign < 0 ? "−" : "+";
    return {
        formula:
            `RoPE: x[${String(coord)}] cos θ ${op} x[${String(partner)}] sin θ. ` +
            `x — ${key.toUpperCase()} до поворота, позиция ${String(token + 1)}.`,
        substitution: `${n(input)} × (${n(cos)}) ${op} (${n(other)}) × (${n(sin)})`,
        operand: `x[${String(coord)}]`,
        input,
        calculate: (value) => value * cos + sign * other * sin,
    };
}

export function normalize(point: Point, key: "norm" | "post_norm"): Rule | undefined {
    const { snapshot, coord } = point;
    const row = key === "norm" ? snapshot.before : snapshot.middle;
    const params = snapshot.equations?.[key];
    if (!row || row.length === 0 || !params) {
        return undefined;
    }
    const input = at(row, coord);
    const gain = at(operand(snapshot, key), coord);
    const rest = row.reduce((sum, x, i) => (i === coord ? sum : sum + x * x), 0);
    const { epsilon } = params;
    return {
        formula: "γᵢ xᵢ / √(Σⱼ xⱼ² / d + ε). В знаменателе меняется и квадрат xᵢ.",
        substitution:
            `${n(gain)} × (${n(input)}) / √(((${n(input)})² + ${n(rest)}) / ` +
            `${String(row.length)} + ${n(epsilon)})`,
        operand: `x[${String(coord)}]`,
        input,
        calculate: (value) =>
            (gain * value) / Math.sqrt((rest + value * value) / row.length + epsilon),
    };
}

export function activate({ snapshot, coord }: Point): Rule {
    const input = at(operand(snapshot, "gate"), coord);
    const up = at(operand(snapshot, "up"), coord);
    return {
        formula: "SiLU(g) × u = g / (1 + exp(−g)) × u. g и u — выходы двух проекций MLP.",
        substitution: `${n(input)} / (1 + exp(−(${n(input)}))) × (${n(up)})`,
        operand: `g[${String(coord)}]`,
        input,
        calculate: (value) => (value / (1 + Math.exp(-value))) * up,
    };
}
