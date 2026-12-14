import type { TrainingComparison, TrainingOptions, Variant } from "../../../contracts/lab";
import { loss as fmt } from "./numbers";
import { entry } from "./plot";

export const defaults = { seed: 42, patience: 4, dropout: 20, decay: 30, count: 100 };
export const topics = {
    all: "Все варианты",
    early: "Ранняя остановка",
    dropout: "Dropout",
    decay: "Убывание весов",
    data: "Больше данных",
    size: "Размер модели",
};

export type Topic = keyof typeof topics;
export type Metric = "train" | "validation";
type Run = TrainingComparison["runs"][Variant];
export type Row = Run & { key: Variant; label: string; final: Run["history"][number] };
const PERCENT = 100;
export function labels(settings: TrainingOptions): Record<Variant, string> {
    return {
        base: "База · ширина 16",
        early: "Ранняя остановка",
        dropout: `Dropout · ${String(settings.dropout)} %`,
        decay: `Убывание · ${fmt(settings.decay / PERCENT)}`,
        data: `Разных текстов: ${String(settings.count)}`,
        small: "Ширина 8",
        large: "Ширина 32",
    };
}
const variants: Variant[] = ["base", "early", "dropout", "decay", "data", "small", "large"];

function shown(topic: Topic, key: Variant): boolean {
    return (
        topic === "all" ||
        key === "base" ||
        topic === key ||
        (topic === "size" && (key === "small" || key === "large"))
    );
}
export function rows(result: TrainingComparison, topic: Topic): Row[] {
    const names = labels(result.settings);
    return variants
        .filter((key) => shown(topic, key))
        .map((key) => {
            const run = result.runs[key];
            return { key, label: names[key], ...run, final: entry(run.history, run.selected) };
        });
}
export function changed(settings: TrainingOptions, options: TrainingOptions): boolean {
    return (
        settings.count !== options.count ||
        settings.decay !== options.decay ||
        settings.dropout !== options.dropout ||
        settings.patience !== options.patience ||
        settings.seed !== options.seed
    );
}
