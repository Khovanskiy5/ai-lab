export const CENTER = 4;
export const LEVELS = 7;
export type Cursor = [number, number];
export function format(value?: number): string {
    return value?.toLocaleString("ru-RU", { maximumSignificantDigits: 6 }) ?? "—";
}
export function shift(value?: number): string {
    return `${value !== undefined && value > 0 ? "+" : ""}${format(value)}`;
}
