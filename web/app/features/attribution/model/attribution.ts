import type { Atlas } from "./atlas";
import type { Check, Microscope } from "./microscope";

export const modes = {
    neuron: "Нейроны MLP",
    gradient: "Обратная трассировка",
    sae: "Разреженный автоэнкодер",
    atlas: "Семантический атлас",
};
export const measures = {
    norm: "Норма градиента",
    product: "Градиент × активация",
    integrated: "Integrated Gradients",
    effects: "Проверка заменой",
};
export type Mode = keyof typeof modes;
export type Measure = keyof typeof measures;
interface Prediction {
    leader: string;
    rank: number;
    logit: number;
    probability: number;
}
interface Base {
    prompt: string;
    target: string;
    target_id: number;
    candidate: string[];
    before: Prediction;
}
export type Gradient = Base & {
    operation: "gradient";
    tokens: string[];
    norm: number[];
    peak_index: number[];
    peak_input: number[];
    peak_gradient: number[];
    product: number[];
    integrated?: number[];
    effects: number[];
    steps: number;
    baseline: "space" | "zero";
    logit: number;
    start?: number;
    difference?: number;
    estimate?: number;
    error?: number;
};
export type Trial = Base & {
    operation: "neuron" | "sae" | "atlas";
    atlas?: Atlas;
    microscope?: Microscope;
    checks?: Check[];
    layer: number;
    index: number;
    scope: "last" | "all";
    factor: number;
    last: number;
    change_norm: number;
    after: Prediction;
    tokens: string[][];
    distribution: {
        values: number[];
        mean: number;
        std: number;
        counts: number[];
        edges: number[];
    };
    choices: { index: number; peak: number; last: number; hits: number }[];
    sae: null | {
        k: number;
        width: number;
        steps: number;
        l0: number;
        dead: number;
        mse: number;
        baseline_mse: number;
        explained: number;
    };
};

export function response(value: unknown): value is Gradient | Trial {
    return (
        typeof value === "object" &&
        value !== null &&
        "operation" in value &&
        typeof value.operation === "string" &&
        Object.hasOwn(modes, value.operation)
    );
}
