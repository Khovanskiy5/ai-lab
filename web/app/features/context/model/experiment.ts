import { examples } from "../../debugger/model/examples";
import type { Comparison, Direction, Pair, Patch, Paths, Tab } from "./context";

type TextPair = [string, string];
export interface Shift {
    train: TextPair[];
    test: TextPair[];
    prompt: string;
    layer: number;
    strength: number;
}
export interface Experiment {
    a: string;
    b: string;
    start: number;
    shift: Shift;
}

export function experiment(): Experiment {
    return {
        a: examples[0].prompt,
        b: examples[1].prompt,
        start: 0,
        shift: {
            train: [
                ["const sum = (x, y) => x", "const diff = (x, y) => x"],
                ["const plus = (x, y) => x", "const minus = (x, y) => x"],
                ["function add(a, b) { return a", "function subtract(a, b) { return a"],
            ],
            test: [
                ["let sum = (a, b) => a", "let diff = (a, b) => a"],
                ["let plus = (a, b) => a", "let minus = (a, b) => a"],
            ],
            prompt: examples[0].prompt,
            layer: 12,
            strength: 1,
        },
    };
}

export function options(operation: Tab, form: Experiment): Record<string, unknown> {
    if (operation === "direction") {
        return { operation, ...form.shift };
    }
    const { a, b, start } = form;
    return operation === "patch" ? { operation, a, b, start } : { operation, a, b };
}

export function matches(first: Comparison, second: Comparison): boolean {
    return first.a === second.a && first.b === second.b;
}
function texts(rows: Pair[]): TextPair[] {
    return rows.map((row) => [row.plus, row.minus]);
}

export function modified(result: Direction | Patch | Paths | undefined, form: Experiment): boolean {
    if (result === undefined) {
        return false;
    }
    if (result.operation === "direction") {
        return shifted(result, form.shift);
    }
    return (
        result.a !== form.a ||
        result.b !== form.b ||
        (result.operation === "patch" && result.start !== form.start)
    );
}
function shifted(result: Direction, shift: Shift): boolean {
    return (
        result.layer !== shift.layer ||
        result.strength !== shift.strength ||
        result.prompt !== shift.prompt ||
        JSON.stringify([shift.train, shift.test]) !==
            JSON.stringify([texts(result.train), texts(result.test)])
    );
}
