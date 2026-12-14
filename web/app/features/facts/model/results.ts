import type { groups } from "./experiment";

export interface Score {
    leader: string;
    firstProbability: number;
    secondProbability: number;
    firstRank: number;
    secondRank: number;
    gap: number;
    entropy: number;
}
interface Trial {
    prompt: string;
    before: Score;
    after: Score;
    distance: number;
    rollback: number;
}
interface Pair {
    first: string;
    second: string;
    layer: number;
}
export interface Edit extends Pair {
    operation: "edit";
    strength: number;
    norm: number;
    shifts: number[];
    rows: (Trial & { group: keyof typeof groups })[];
}
export interface Diagnosis extends Pair, Trial {
    operation: "errors";
    reference: boolean;
    changes: number[];
    pairChanges: number[];
    steps: Score[];
}

type Fields = Partial<Record<keyof Score | keyof Edit | keyof Diagnosis, unknown>>;

function record(value: unknown): value is Fields {
    return typeof value === "object" && value !== null;
}
function numeric(value: unknown): value is number[] {
    return Array.isArray(value) && value.every(Number.isFinite);
}
function score(value: unknown): value is Score {
    if (!record(value) || typeof value.leader !== "string") {
        return false;
    }
    const fields: (keyof Score)[] = [
        "firstRank",
        "secondRank",
        "firstProbability",
        "secondProbability",
        "gap",
        "entropy",
    ];
    return fields.every((key) => Number.isFinite(value[key]));
}
function trial(value: unknown): value is Trial {
    if (!record(value) || typeof value.prompt !== "string") {
        return false;
    }
    return (
        score(value.before) &&
        score(value.after) &&
        Number.isFinite(value.distance) &&
        Number.isFinite(value.rollback)
    );
}
function example(value: unknown): boolean {
    if (!trial(value) || !("group" in value)) {
        return false;
    }
    return value.group === "train" || value.group === "checks" || value.group === "controls";
}
function edit(value: Fields): boolean {
    const rows = value.rows;
    return (
        Array.isArray(rows) &&
        rows.length > 0 &&
        rows.every(example) &&
        numeric(value.shifts) &&
        Number.isFinite(value.strength) &&
        Number.isFinite(value.norm)
    );
}
function diagnosis(value: Fields): boolean {
    const steps = value.steps;
    return (
        typeof value.reference === "boolean" &&
        Array.isArray(steps) &&
        steps.length > 0 &&
        steps.every(score) &&
        numeric(value.changes) &&
        numeric(value.pairChanges) &&
        trial(value)
    );
}
export function result(value: unknown): value is Edit | Diagnosis {
    if (!record(value) || typeof value.first !== "string" || typeof value.second !== "string") {
        return false;
    }
    if (!Number.isInteger(value.layer)) {
        return false;
    }
    switch (value.operation) {
        case "edit":
            return edit(value);
        case "errors":
            return diagnosis(value);
        default:
            return false;
    }
}

export function number(value: number): string {
    return value.toLocaleString("ru-RU", { maximumSignificantDigits: 4 });
}
export function probability(value: number): string {
    return value.toLocaleString("ru-RU", { style: "percent", maximumSignificantDigits: 4 });
}
