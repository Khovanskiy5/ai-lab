export const kinds = {
    attention: "Внимание",
    mlp: "MLP",
    linear: "Проекция",
    norm: "Норма",
    activation: "Активация",
};
export const tasks = {
    text: "Продолжение фразы",
    add: "Сложение (a + b) mod 11",
    subtract: "Вычитание (a − b) mod 11",
    multiply: "Умножение (a × b) mod 11",
};
export interface Block {
    kind: keyof typeof kinds;
    width: number;
    skip: number | null;
}
const base = {
    width: 16,
    heads: 2,
    layers: 2,
    mlp: 32,
    context: 8,
    dropout: 0,
    rate: 0.01,
    optimizer: "AdamW",
    activation: "GELU",
    attention: true,
    residual: true,
    seed: 42,
};
export type Config = typeof base & { blocks: Block[] | null; task: keyof typeof tasks };
export const defaults: Config = { ...base, blocks: null, task: "text" };
export const sample = "кот любит рыбу\nпёс любит кость\nкот ищет рыбу\nпёс ищет кость";
type Phase = "built" | "forward" | "backward" | "updated";
export interface Stage {
    name: string;
    layer: number;
    shape: number[];
    values: number[];
    derivatives: number[] | null;
    rms: number;
    gradient: number | null;
    attention: number[][] | null;
}
export interface Result {
    config: Config;
    test: {
        modulus: number;
        loss: number[];
        train_accuracy: number[];
        test_accuracy: number[];
        predictions: Result["predictions"];
    } | null;
    examples: string[];
    phase: Phase;
    steps: number;
    limit: number;
    vocab: number;
    parameters: number;
    weight_bytes: number;
    history: number[];
    timeline: {
        last: number;
        reference: number;
        loss: number;
        weights: {
            name: string;
            row: number;
            before: number[] | null;
            after: number[];
            gradient: number[] | null;
            reference: number[];
        };
    };
    training_loss: number | null;
    predictions: { tokens: string[]; target: string; guess: string; probability: number }[];
    probe: { before: number[]; gradient: number[] | null; after: number[] };
    stages: Stage[];
    tensors: {
        name: string;
        shape: number[];
        count: number;
        norm: number;
        gradient: number | null;
        change: number | null;
    }[];
    surface: {
        axis_x: number;
        axis_y: number;
        radius: number;
        offsets: number[];
        losses: number[][];
    };
    comparison:
        { optimizer: string; start: number; first: number; loss: number; correct: number }[] | null;
}

export type Surface = Result["surface"];

export function snapshot(signal: unknown): signal is Result {
    return (
        typeof signal === "object" &&
        signal !== null &&
        "config" in signal &&
        "phase" in signal &&
        "predictions" in signal &&
        Array.isArray(signal.predictions)
    );
}

function field(key: string): key is keyof typeof base {
    return Object.hasOwn(base, key);
}

export function matches(left: Config, right: Config): boolean {
    for (const key in base) {
        if (field(key) && left[key] !== right[key]) {
            return false;
        }
    }
    return left.task === right.task && sameBlocks(left.blocks, right.blocks);
}

function sameBlocks(left: Block[] | null, right: Block[] | null): boolean {
    if (left?.length !== right?.length) {
        return false;
    }
    return (
        left?.every((node, i) => {
            const other = right?.[i];
            return (
                node.kind === other?.kind && node.width === other.width && node.skip === other.skip
            );
        }) ?? true
    );
}

export function rebuilt(model: Result | undefined, previous: Result | undefined): boolean {
    if (!model || !previous) {
        return true;
    }
    return (
        model.phase === "built" &&
        (previous.phase !== "built" ||
            model.examples.join("\n") !== previous.examples.join("\n") ||
            !matches(previous.config, model.config))
    );
}

export type Holdout = NonNullable<Result["test"]>;

export function conclusion(
    test: Pick<Holdout, "train_accuracy" | "test_accuracy" | "modulus">,
): string {
    const train = test.train_accuracy.at(-1) ?? 0;
    const score = test.test_accuracy.at(-1) ?? 0;
    if (test.test_accuracy.length < 2) {
        return "Это исходный прогноз до обучения.";
    }
    if (score <= 1 / test.modulus) {
        return "На новых парах точность не выше ориентира равномерного угадывания.";
    }
    if (score <= (test.test_accuracy[0] ?? 0)) {
        return "Точность на новых парах не выросла относительно старта.";
    }
    return score < train
        ? "На новых парах точность выросла, но пока ниже учебной."
        : "На новых парах точность выросла и не уступает учебной.";
}
