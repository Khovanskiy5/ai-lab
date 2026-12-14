import type { Frame, Snapshot } from "../../../contracts/trace";
import { activate, at, linear, n, normalize, type Point, rotate, type Rule } from "./equation-core";

function residual({ snapshot, coord }: Point, stage: "middle" | "end"): Rule {
    const isEnd = stage === "end";
    const input = at(isEnd ? snapshot.middle : snapshot.before, coord);
    const delta = at(isEnd ? snapshot.mlp_out : snapshot.attention_out, coord);
    return {
        formula: isEnd ? "Первая сумма + проекция MLP" : "Вход + проекция внимания",
        substitution: `${n(input)} + (${n(delta)})`,
        operand: isEnd ? "Первая сумма" : "Вход",
        input,
        calculate: (value) => value + delta,
    };
}

function score({ snapshot, coord }: Point, term: number): Rule | undefined {
    const query = snapshot.q;
    const key = snapshot.k?.[coord];
    if (!query || query.length === 0 || key?.length !== query.length) {
        return undefined;
    }
    const rest = query.reduce((sum, q, i) => (i === term ? sum : sum + q * at(key, i)), 0);
    const input = at(query, term);
    const factor = at(key, term);
    return {
        formula:
            `Σⱼ Qⱼ Kⱼ / √d для источника ${String(coord + 1)}. ` +
            `Оценка восстановлена по Q и K, а не снята до softmax.`,
        substitution: `(${n(input)} × (${n(factor)}) + (${n(rest)})) / √${String(query.length)}`,
        operand: `Q[${String(term)}]`,
        input,
        calculate: (value) => (value * factor + rest) / Math.sqrt(query.length),
    };
}

function softmax({ snapshot, coord }: Point): Rule | undefined {
    const row = snapshot.logits;
    if (!row || row.length === 0 || row.length !== snapshot.weights?.length) {
        return undefined;
    }
    const input = at(row, coord);
    const others = row.filter((_, i) => i !== coord);
    const max = Math.max(...row);
    const total = row.reduce((sum, x) => sum + Math.exp(x - max), 0);
    return {
        formula:
            `Вес источника ${String(coord + 1)}: exp(sᵢ − m) / Σⱼ exp(sⱼ − m), ` +
            `m = max(s). Оценки восстановлены по Q и K.`,
        substitution: `exp(${n(input)} − (${n(max)})) / ${n(total)}`,
        operand: `Оценка [${String(coord)}]`,
        input,
        calculate: (value) => {
            const peak = Math.max(value, ...others);
            const numerator = Math.exp(value - peak);
            return numerator / others.reduce((sum, x) => sum + Math.exp(x - peak), numerator);
        },
    };
}

function mix({ snapshot, coord, position }: Point): Rule | undefined {
    const { weights, v } = snapshot;
    if (!weights || weights.length === 0 || weights.length !== v?.length) {
        return undefined;
    }
    const input = at(v[position], coord);
    const weight = at(weights, position);
    const rest = weights.reduce(
        (sum, w, i) => (i === position ? sum : sum + w * at(v[i], coord)),
        0,
    );
    return {
        formula:
            `Σₜ весₜ × V[t, ${String(coord)}]. Отдельно показан источник ` +
            `${String(position + 1)}, затем сумма остальных.`,
        substitution: `${n(weight)} × (${n(input)}) + (${n(rest)})`,
        operand: `V[${String(position)}, ${String(coord)}]`,
        input,
        calculate: (value) => weight * value + rest,
    };
}

const rules = {
    norm: (p: Point) => normalize(p, "norm"),
    post_norm: (p: Point) => normalize(p, "post_norm"),
    raw_q: (p: Point) => linear(p, "raw_q"),
    raw_k: (p: Point) => linear(p, "raw_k"),
    q: (p: Point) => rotate(p, "q"),
    k: (p: Point) => rotate(p, "k"),
    v: (p: Point) => linear(p, "v"),
    logits: score,
    weights: softmax,
    mixed: mix,
    attention_out: (p: Point) => linear(p, "attention_out"),
    middle: (p: Point) => residual(p, "middle"),
    gate: (p: Point) => linear(p, "gate"),
    up: (p: Point) => linear(p, "up"),
    neurons: activate,
    mlp_out: (p: Point) => linear(p, "mlp_out"),
    end: (p: Point) => residual(p, "end"),
};
export type Stage = keyof typeof rules | "before";
export interface Selection {
    snapshot: Snapshot;
    stage: Stage;
    position: number;
    frame: Frame;
    isMasked: boolean;
}
export interface Check extends Rule {
    result: number;
    error: number;
}

export function explain(
    point: Point,
    stage: Stage,
    actual: number | undefined,
    term = 0,
): Check | undefined {
    if (stage === "before" || actual === undefined) {
        return undefined;
    }
    const rule = rules[stage](point, term);
    if (!rule) {
        return undefined;
    }
    const result = rule.calculate(rule.input);
    const error = Math.abs(result - actual);
    return Number.isFinite(error) ? { ...rule, result, error } : undefined;
}

export function sandbox(check: Check, text: string): number | undefined {
    const input = Number(text.trim().replace(",", "."));
    if (!text.trim() || !Number.isFinite(input)) {
        return undefined;
    }
    const result = check.calculate(input);
    return Number.isFinite(result) && Number.isFinite(result - check.result) ? result : undefined;
}
