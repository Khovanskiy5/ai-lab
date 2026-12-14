import type { Block, Config } from "./builder";

export const MAX_BLOCKS = 8;
export const MODULUS = 11;
const MIN_WIDTH = 8;
const MAX_WIDTH = 64;
const PROJECTIONS = 4;
const BYTES = 4;

export function preset(config: Config): Block[] {
    const nodes: Block[] = [];
    function append(kind: Block["kind"]): void {
        nodes.push({ kind, width: config.width, skip: config.residual ? nodes.length : null });
    }
    for (let layer = 0; layer < config.layers; layer++) {
        if (config.attention) {
            append("attention");
        }
        append("mlp");
    }
    return nodes;
}

// Только линейная проекция меняет число координат. Остальные наследуют ширину входа.
export function plan(config: Config): Block[] {
    let width = config.width;
    return (config.blocks ?? preset(config)).map((node) => {
        if (node.kind === "linear") {
            width = node.width;
        }
        return { ...node, width };
    });
}

export function reorder(nodes: Block[], index: number, destination: number | null): Block[] {
    const ordered = [...nodes];
    const [current] = ordered.splice(index, 1);
    if (current && destination !== null) {
        ordered.splice(destination, 0, current);
    }
    // Связь следует за её источником, а не за старым номером позиции.
    return ordered.map((node) => {
        const source = node.skip === null ? undefined : nodes[node.skip - 1];
        if (!source) {
            return node;
        }
        const position = ordered.indexOf(source);
        return { ...node, skip: position < 0 ? null : position + 1 };
    });
}

function valid(width: number): boolean {
    return Number.isInteger(width) && width >= MIN_WIDTH && width <= MAX_WIDTH;
}

function problem(node: Block, widths: number[], heads: number): string {
    if (!valid(node.width)) {
        return "нужна ширина от 8 до 64.";
    }
    if (node.kind === "attention" && node.width % heads !== 0) {
        return `ширина ${String(node.width)} не делится на число голов (${String(heads)}).`;
    }
    if (node.skip === null) {
        return "";
    }
    const other = widths[node.skip];
    if (other === undefined) {
        return "для суммы нужен более ранний выход.";
    }
    return other === node.width
        ? ""
        : `нельзя сложить выходы ширины ${String(other)} и ${String(node.width)}.`;
}

export function check(config: Config): string {
    const widths = [config.width];
    const nodes = plan(config);
    if (!nodes.length || nodes.length > MAX_BLOCKS) {
        return "Нужно от 1 до 8 блоков.";
    }
    for (const node of nodes) {
        const issue = problem(node, widths, config.heads);
        if (issue) {
            return `Блок ${String(widths.length)}: ${issue}`;
        }
        widths.push(node.width);
    }
    return widths.at(-1) === config.width
        ? ""
        : `Перед выходом нужна проекция в ${String(config.width)}.`;
}

function parameters(node: Block, input: number, hidden: number): number {
    const width = node.width;
    switch (node.kind) {
        case "attention":
            return PROJECTIONS * (width + 1) * width + 2 * width;
        case "mlp":
            return (width + 1) * hidden + (hidden + 1) * width + 2 * width;
        case "linear":
            return (input + 1) * width;
        case "norm":
            return 2 * width;
        case "activation":
            return 0;
    }
}

export function estimate(config: Config, vocab: number): { count: number; bytes: number } {
    let count = config.width * (2 * vocab + config.context + 2);
    let input = config.width;
    for (const node of plan(config)) {
        count += parameters(node, input, config.mlp);
        input = node.width;
    }
    return { count, bytes: BYTES * count };
}
