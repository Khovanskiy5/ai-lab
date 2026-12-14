import type { Prediction } from "./context";

const hundred = 100;
const threshold = 0.01;
export function fixed(x: number): string {
    return x.toLocaleString("ru-RU", { maximumFractionDigits: 2 });
}
export function signed(x: number): string {
    const value =
        x !== 0 && Math.abs(x) < threshold ? x.toExponential(1).replace(".", ",") : fixed(x);
    return x > 0 ? `+${value}` : value;
}
export function caption(layer: number): string {
    return layer === 0 ? "Вход" : `Слой ${String(layer)}`;
}

// Знак и точное число доступны независимо от цвета ячейки.
export function change(cell: Prediction, base: Prediction): number {
    return (cell.probability - base.probability) * hundred;
}
