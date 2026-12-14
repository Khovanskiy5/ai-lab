import type { LabData } from "../../../contracts/lab";

export type Run = LabData["overfit"];
export const series = [
    { key: "train", title: "Учебный текст" },
    { key: "validation", title: "Проверочный текст" },
] as const;

export function minimum(history: Run["history"]): number {
    let best = 0;
    let loss = Infinity;
    for (const [index, row] of history.entries()) {
        if (row.validation < loss) {
            best = index;
            loss = row.validation;
        }
    }
    return best;
}
