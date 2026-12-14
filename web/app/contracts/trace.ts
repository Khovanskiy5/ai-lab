import type { GeometryResult } from "./geometry";
import type { Inventory, LabSignal, Sample } from "./lab";
import type { StudyResponse } from "./workspace";

export interface Reading {
    top: [string, number][];
    norm: number;
    score?: number;
    rank?: number;
}

export interface Intervention {
    edit?: { neuron: number; before: number; after: number } | null;
    patched?: boolean;
}

export interface Snapshot {
    before: number[];
    head?: number;
    /** Массивы в Base64: float32 от младшего байта, по строкам. */
    equations?: {
        raw_q: string;
        raw_k: string;
        cos: string;
        sin: string;
        norm?: { gain: string; epsilon: number };
        post_norm?: { gain: string; epsilon: number };
        gate?: string;
        up?: string;
        /** Два первых столбца и независимая сумма по остальным. */
        linear: Partial<
            Record<
                "raw_q" | "raw_k" | "v" | "attention_out" | "gate" | "up" | "mlp_out",
                { width: number; x: string; w: string; tail: string; bias?: string }
            >
        >;
    };
    norm?: number[];
    q?: number[];
    k?: number[][];
    v?: number[][];
    group?: number;
    logits?: number[];
    weights?: number[];
    mixed?: number[];
    attention_out?: number[];
    middle?: number[];
    post_norm?: number[];
    neurons?: number[];
    mlp_out?: number[];
    end?: number[];
}

export interface Frame extends Intervention {
    sample?: Sample | null;
    before: Reading;
    middle?: Reading;
    end?: Reading;
    attention?: number[][];
    neurons?: [number, number][];
    attention_delta?: number;
    mlp_delta?: number;
    bypass?: boolean;
}

export interface Control {
    leader: string;
    candidate: string;
    other: string;
    before: number;
    after: number;
    gap_before: number;
    gap_after: number;
}

export interface Pass {
    control?: Control | null;
    token_ids: number[];
    tokens: string[];
    input: Reading;
    layers: Frame[];
    target?: string;
    target_id?: number;
    watched_score?: number | null;
}

export interface Run {
    prompt: string;
    limit: number;
    disabled_layer: number;
    disabled_head: number;
    patch_layer: number;
    patch_offset: number;
    text: string;
    passes: Pass[];
}

interface Ready {
    type: "ready";
    inventory: Inventory;
    live_overfit?: boolean;
    live_geometry?: boolean;
    live_studies?: boolean;
    model: string;
    layers: number;
    heads: number;
    width: number;
    neurons: number;
    vocab: number;
}
interface End extends Intervention {
    type: "end";
    layer: number;
    reading: Reading;
    neurons: [number, number][];
    delta: number;
    bypass: boolean;
    sample: Sample | null;
}
interface Output {
    type: "output";
    control: Control | null;
    target: string;
    target_id: number;
    watched_score: number | null;
    text: string;
    scores: number[];
    ranks: number[];
}
export type Signal =
    | LabSignal
    | StudyResponse
    | { type: "lab"; kind: "geometry"; data: GeometryResult }
    | Ready
    | { type: "snapshot"; request: number; data: Snapshot | null }
    | { type: "input"; tokens: string[]; token_ids: number[]; reading: Reading }
    | { type: "middle"; layer: number; reading: Reading; attention: number[][]; delta: number }
    | End
    | Output
    | { type: "paused"; hit?: boolean; layer: number; phase: string }
    | { type: "running" }
    | { type: "done"; reason: string }
    | { type: "error"; message: string };

const PRECISION = 0.0001;
const PERCENT = 100;
export function percent(value: number): string {
    if (value > 0 && value < PRECISION) {
        return "<0,01 %";
    }
    return (value * PERCENT).toLocaleString("ru-RU", { maximumFractionDigits: 2 }) + " %";
}

export function description(run: Run): string {
    if (!run.disabled_layer) {
        return "Все слои включены";
    }
    if (!run.disabled_head) {
        return `Без слоя ${String(run.disabled_layer)}`;
    }
    return `Слой ${String(run.disabled_layer)} без головы ${String(run.disabled_head)}`;
}

export function complete(pass: Pass, event: Extract<Signal, { type: "output" }>): void {
    pass.control = event.control;
    pass.target = event.target;
    pass.target_id = event.target_id;
    pass.watched_score = event.watched_score;
    // У пропущенного слоя нет промежуточного чтения внимания.
    const readings = [pass.input, ...pass.layers.flatMap((layer) => [layer.middle, layer.end])];
    let position = 0;
    for (const reading of readings) {
        if (!reading) {
            continue;
        }
        const score = event.scores[position];
        const rank = event.ranks[position];
        if (score !== undefined && rank !== undefined) {
            reading.score = score;
            reading.rank = rank;
        }
        position++;
    }
}
