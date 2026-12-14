import type { LabKind, WeightResult } from "../../../contracts/lab";

export type Experiment = Exclude<LabKind, "compare" | "overfit" | "train">;
export interface Settings {
    prompt: string;
    layer: number;
    head: number;
    automatic: boolean;
    row: number;
    column: number;
    factor: number;
}
export interface Observation {
    layer: number;
    neuron: number;
    text: string;
}
export interface Sample {
    prompt: string;
    activation: number;
}
export type Baseline = Sample & Pick<Settings, "layer" | "row" | "column">;

export function compare(
    first: Baseline | undefined,
    current: WeightResult,
    request: Settings,
): Sample[] {
    if (
        first?.layer !== request.layer ||
        first.row !== current.row ||
        first.column !== current.column
    ) {
        return [];
    }
    if (first.prompt === request.prompt) {
        return [first];
    }
    return [first, { prompt: request.prompt, activation: current.activation }];
}

export const rows = 896;
export const columns = 4864;
export function valid(settings: Settings, kind: Experiment): boolean {
    if (settings.prompt.trim() === "") {
        return false;
    }
    if (kind !== "weight" || settings.automatic) {
        return true;
    }
    return coordinate(settings.row, rows) && coordinate(settings.column, columns);
}
function coordinate(index: number, limit: number): boolean {
    return Number.isInteger(index) && index >= 0 && index < limit;
}
