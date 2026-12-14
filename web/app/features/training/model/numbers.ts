const THRESHOLD = 0.0001;
const PRECISION = 3;
const KIBIBYTE = 1024;
const TENTHS = 10;

export function fmt(value?: number | null): string {
    if (value === null || value === undefined) {
        return "—";
    }
    if (value !== 0 && Math.abs(value) < THRESHOLD) {
        return value.toExponential(PRECISION).replace(".", ",");
    }
    return value.toLocaleString("ru-RU", { maximumFractionDigits: 6 });
}
export function signed(value: number): string {
    return `${value > 0 ? "+" : ""}${fmt(value)}`;
}
export function percent(value?: number): string {
    return value?.toLocaleString("ru-RU", { style: "percent", maximumFractionDigits: 2 }) ?? "—";
}
export function memory(bytes: number): string {
    return `${fmt(Math.round((bytes * TENTHS) / KIBIBYTE) / TENTHS)} КиБ`;
}
export function loss(value: number): string {
    return value.toLocaleString("ru-RU", { maximumSignificantDigits: PRECISION });
}
export function visible(symbol: string): string {
    return symbol.replaceAll(" ", "␣").replaceAll("\n", "↵");
}
