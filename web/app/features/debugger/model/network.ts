import { type Frame, type Pass, percent, type Reading } from "../../../contracts/trace";

const COLUMNS = 4;

export function number(value: number | undefined): string {
    return value?.toLocaleString("ru-RU", { maximumSignificantDigits: 4 }) ?? "—";
}

export function leader(reading: Reading): string {
    const first = reading.top[0];
    return first ? `${first[0]} · ${percent(first[1])}` : "—";
}

function stage(frame: Frame | undefined): string {
    if (!frame) {
        return "Ожидание";
    }
    if (frame.bypass === true) {
        return "Пропуск";
    }
    if (frame.patched === true) {
        return "Перенос";
    }
    if (frame.edit) {
        return "Правка";
    }
    return frame.end ? "Выход" : "Внимание";
}

interface Estimate {
    label: string;
    score: string;
}
interface Layer extends Estimate {
    index: number;
    stage: string;
}
type Mode = "leader" | "target";

function estimate(reading: Reading | undefined, mode: Mode): Estimate {
    const empty = { label: "—", score: "" };
    if (!reading) {
        return empty;
    }
    if (mode === "target") {
        const { rank, score } = reading;
        return rank === undefined || score === undefined
            ? empty
            : { label: `№ ${String(rank)}`, score: percent(score) };
    }
    const first = reading.top[0];
    return first ? { label: first[0], score: percent(first[1]) } : empty;
}

export function route(pass: Pass | undefined, count: number, mode: Mode): Layer[][] {
    const display = pass?.target === undefined ? "leader" : mode;
    const nodes = Array.from({ length: count }, (_, index) => {
        const frame = pass?.layers[index];
        const reading = frame?.end ?? frame?.middle;
        return { index: index + 1, stage: stage(frame), ...estimate(reading, display) };
    });
    return Array.from({ length: Math.ceil(count / COLUMNS) }, (_, row) =>
        nodes.slice(row * COLUMNS, (row + 1) * COLUMNS),
    );
}
