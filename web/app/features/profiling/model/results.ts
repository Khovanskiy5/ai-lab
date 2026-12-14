interface Timing {
    ms: number;
    weight_bytes: number;
}
interface Layer extends Timing {
    activation_bytes: number;
    kv_bytes: number;
    flops: number;
}
type Format = { format: string } & (
    (Timing & { mae: number; max_error: number }) | { reason: string }
);
export interface Profile {
    prompt: string;
    tokens: number;
    layer: number;
    threads: number;
    passes: number;
    repeats: number;
    weight_bytes: number;
    layers: Layer[];
    formats: Format[];
}

function record(value: unknown): value is Record<string, unknown> {
    return typeof value === "object" && value !== null;
}
function metrics(value: Record<string, unknown>, keys: string[]): boolean {
    return keys.every((key) => {
        const metric = value[key];
        return typeof metric === "number" && Number.isFinite(metric) && metric >= 0;
    });
}
function layer(value: unknown): value is Layer {
    return (
        record(value) &&
        metrics(value, ["ms", "weight_bytes", "kv_bytes", "activation_bytes", "flops"])
    );
}
function format(value: unknown): value is Format {
    if (!record(value)) {
        return false;
    }
    const { format: name, reason } = value;
    if (typeof name !== "string") {
        return false;
    }
    if ("reason" in value) {
        return typeof reason === "string" && !("ms" in value);
    }
    return metrics(value, ["ms", "weight_bytes", "mae", "max_error"]);
}
function rows<T>(value: unknown, check: (row: unknown) => row is T): value is T[] {
    return Array.isArray(value) && value.length > 0 && value.every(check);
}
function selectedLayer(value: unknown, count: number): boolean {
    return typeof value === "number" && Number.isInteger(value) && value >= 1 && value <= count;
}
export function profile(value: unknown): value is Profile {
    if (!record(value)) {
        return false;
    }
    const { layers, layer: selected, formats, prompt } = value;
    return (
        typeof prompt === "string" &&
        rows(layers, layer) &&
        selectedLayer(selected, layers.length) &&
        rows(formats, format) &&
        metrics(value, ["threads", "tokens", "passes", "repeats", "weight_bytes"])
    );
}

const decimal = new Intl.NumberFormat("ru-RU", { maximumSignificantDigits: 4 });
const kib = 1024;
export function number(value: number): string {
    return decimal.format(value);
}
export function kibibytes(bytes: number): string {
    return number(bytes / kib);
}
export function mebibytes(bytes: number): string {
    return number(bytes / kib ** 2);
}
export function totals(layers: Layer[]): { cache: number; operations: number } {
    return {
        cache: layers.reduce((sum, item) => sum + item.kv_bytes, 0),
        operations: layers.reduce((sum, item) => sum + item.flops, 0),
    };
}
