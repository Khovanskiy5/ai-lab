import { examples } from "../../debugger/model/examples";
import type { Mode } from "./attribution";
import { coordinates } from "./microscope";

export interface Experiment {
    mode: Mode;
    prompt: string;
    target: string;
    corpus: string;
    checks: string;
    layer: number;
    neuron: number | "";
    feature: number | "";
    factor: number;
    scope: string;
    steps: number;
    baseline: string;
    epochs: number;
    k: number;
}

const corpus = [
    `${examples[0].prompt} + b;`,
    `${examples[1].prompt} - b;`,
    `${examples[2].prompt} * b;`,
    "const divide = (a, b) => a / b;",
    "function sum(x, y) { return x + y; }",
    "function diff(x, y) { return x - y; }",
    "const square = x => x * x;",
    "const double = x => x + x;",
].join("\n");

const DEFAULT_LAYER = 12;
export function experiment(search = location.search): Experiment {
    const params = new URLSearchParams(search);
    return {
        mode: "neuron",
        prompt: examples[0].prompt,
        target: "",
        corpus,
        checks: "",
        layer: coordinates(params, "layer") ?? DEFAULT_LAYER,
        neuron: coordinates(params, "neuron") ?? "",
        feature: "",
        factor: 0,
        scope: "last",
        steps: 6,
        baseline: "zero",
        epochs: 32,
        k: 3,
    };
}

export function texts(corpus: string): string[] {
    return corpus.split("\n").filter((line) => line.trim() !== "");
}

export function options(form: Experiment): Record<string, unknown> {
    const { mode: operation, prompt, target, steps, baseline, layer, scope, factor } = form;
    const common = { operation, prompt, target };
    if (operation === "gradient") {
        return { ...common, steps, baseline };
    }
    const edit = { ...common, layer, texts: texts(form.corpus), scope, factor };
    const neuron = form.neuron === "" ? null : form.neuron;
    const checks = texts(form.checks);
    if (operation === "neuron") {
        return { ...edit, neuron, checks };
    }
    const feature = form.feature === "" ? null : form.feature;
    const training = { ...edit, feature, k: form.k, steps: form.epochs };
    return operation === "atlas" ? { ...training, neuron, checks } : training;
}
