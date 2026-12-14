import { examples } from "../../debugger/model/examples";

export type Operation = "edit" | "errors";
export const groups = {
    train: "Учебные",
    checks: "Проверочные",
    controls: "Посторонние",
};

interface Form {
    prompt: string;
    first: string;
    second: string;
    layer: number;
    strength: number;
    train: string;
    checks: string;
    controls: string;
}

export function experiment(): Form {
    return {
        prompt: examples[0].prompt,
        first: " +",
        second: " -",
        layer: 0,
        strength: 5,
        train: `${examples[0].prompt}\nfunction add(a, b) { return a`,
        checks: "const add = (x, y) => x",
        controls: examples[1].prompt,
    };
}

function lines(text: string): string[] {
    return text
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean);
}

export function options(form: Form, operation: Operation): Record<string, unknown> {
    const { first, second, layer, strength, prompt } = form;
    const common = { operation, first, second, layer };
    if (operation === "errors") {
        return { ...common, prompt };
    }
    return {
        ...common,
        strength,
        train: lines(form.train),
        checks: lines(form.checks),
        controls: lines(form.controls),
    };
}
