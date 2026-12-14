export interface Prediction {
    leader: string;
    leader_id: number;
    confidence: number;
    probability: number;
    rank: number;
}
export interface Comparison {
    a: string;
    b: string;
    tokens_a: string[];
    tokens_b: string[];
    source: Prediction;
    base: Prediction;
}
export type Point = [number, number];
export interface Step {
    layer: number;
    a: Point;
    b: Point;
    angle: number;
    length_a: number;
    length_b: number;
}
export type Vector = [number, number, number];
export type Space = [Vector[], Vector[]];
export interface Paths extends Comparison {
    operation: "context";
    pca: Space;
    umap: Space;
    retained: number;
    distances: number[];
    token_id: number;
    width: number;
    fraction: number;
    steps: Step[];
}
export interface Pair {
    plus: string;
    minus: string;
    end_plus: string;
    end_minus: string;
    gap: number;
    cosine: number | null;
}
export interface Direction {
    operation: "direction";
    train: Pair[];
    test: Pair[];
    layer: number;
    strength: number;
    length: number;
    prompt: string;
    before: Prediction;
    after: Prediction;
}
export interface Patch extends Comparison {
    operation: "patch";
    start: number;
    total: number;
    rows: { layer: number; cells: Prediction[] }[];
}
export interface Detail extends Comparison {
    operation: "detail";
    layer: number;
    position: number;
    block: Prediction;
    mlp: Prediction;
    attention: Prediction;
    heads: Prediction[];
}

export const tabs = {
    context: "Два контекста",
    direction: "Направление по парам",
    patch: "Карта переноса",
};
export const actions = {
    context: "Сравнить пути",
    direction: "Проверить направление",
    patch: "Построить карту",
};

export type Tab = keyof typeof tabs;
export interface Selection {
    layer: number;
    position: number;
}
export function response(value: unknown): value is Paths | Direction | Patch | Detail {
    if (typeof value !== "object" || value === null || !("operation" in value)) {
        return false;
    }
    return (
        typeof value.operation === "string" &&
        (value.operation === "detail" || Object.hasOwn(tabs, value.operation))
    );
}
