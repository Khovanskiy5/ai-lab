import type { Result } from "./builder";

export const metrics = {
    current: "Вес",
    gradient: "Градиент",
    update: "Изменение за шаг",
    comparison: "Разница с точкой",
};
export type Metric = keyof typeof metrics;
type Row = Result["timeline"]["weights"];

export function series(row: Row, metric: Metric): number[] {
    if (metric === "current") {
        return row.after;
    }
    if (metric === "gradient") {
        return row.gradient ?? [];
    }
    const previous = metric === "comparison" ? row.reference : row.before;
    return previous?.map((value, i) => (row.after[i] ?? value) - value) ?? [];
}

const SCALE = 100;
const HALF = 0.5;
const STROKE = 9;
export function edge(index: number, count: number): string {
    const y = String(((index + HALF) * SCALE) / count);
    return `M0 ${y} C45 ${y} 55 50 100 50`;
}
export function thickness(value: number, peak: number): number {
    return value && peak ? 1 + (STROKE * Math.abs(value)) / peak : 0;
}
