export type Inventory = Record<"embedding" | "attention" | "mlp" | "norm", number>;
export interface Sample {
    neuron: number;
    value: number;
    hit: boolean;
    threshold: number | null;
}
export interface WatchConfig {
    layer: number;
    neuron: number;
    threshold: number | null;
}
export interface WeightResult {
    row: number;
    column: number;
    weight: number;
    factor: number;
    activation: number;
    original: number;
    changed: number;
    target: string;
    leader: string;
    before: number;
    after: number;
}
export interface Removal {
    index: number;
    score: number;
    leader: string;
}
export type Variant = "base" | "early" | "dropout" | "decay" | "data" | "small" | "large";
export interface TrainingOptions {
    seed: number;
    patience: number;
    dropout: number;
    decay: number;
    count: number;
}
export interface TrainingComparison {
    settings: TrainingOptions;
    training: string[];
    validation: string[];
    test: string[];
    runs: Record<
        Variant,
        {
            parameters: number;
            best: number;
            selected: number;
            test: number;
            history: { train: number; validation: number; prediction: string; correct: number }[];
        }
    >;
}
export interface LabData {
    compare: TrainingComparison;
    overfit: {
        train: string;
        validation: string;
        prefix: string;
        expected: string;
        history: {
            train: number;
            validation: number;
            prediction: string;
            confidence: number;
            correct: number;
        }[];
    };
    weight: WeightResult;
    space: {
        tokens: string[];
        points: [number, number, number][];
        fraction: number;
        similarities: number[][];
    };
    scan: { target: string; before: number; layers: Removal[]; heads: Removal[] };
    matrix: { tokens: string[]; matrix: number[][] };
    train: {
        text: string;
        history: number[];
        steps: number;
        parameters: number;
        generated: string;
        weight: number;
        symbol: string;
    };
}
export type LabKind = keyof LabData;
export type LabSignal = { [K in LabKind]: { type: "lab"; kind: K; data: LabData[K] } }[LabKind];
interface ExperimentRequest {
    kind: Exclude<LabKind, "compare">;
    prompt: string;
    validation?: string;
    position?: number;
    layer?: number;
    head?: number;
    steps?: number;
    reset?: boolean;
    automatic?: boolean;
    row?: number;
    column?: number;
    factor?: number;
}
export type LabRequest = ({ kind: "compare" } & TrainingOptions) | ExperimentRequest;
export function decimal(x: number): string {
    return (x === 0 ? 0 : x).toLocaleString("ru-RU", { maximumSignificantDigits: 6 });
}
