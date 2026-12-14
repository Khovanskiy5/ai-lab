import type { Frame, Pass, Reading, Run } from "../../../contracts/trace";

export interface Moment {
    offset: number;
    layer: number;
    phase: "input" | "middle" | "end";
    reading: Reading;
}

export interface Bookmark {
    id: number;
    run: Run;
    position: number;
}

export const capacity = 8;

function stages(frame: Frame, offset: number, layer: number): Moment[] {
    const steps: Moment[] = [];
    if (frame.middle) {
        steps.push({ offset, layer, phase: "middle", reading: frame.middle });
    }
    if (frame.end) {
        steps.push({ offset, layer, phase: "end", reading: frame.end });
    }
    return steps;
}

export function timeline(run: Run): Moment[] {
    return run.passes.flatMap((pass, offset) => {
        const input: Moment = { offset, layer: 0, phase: "input", reading: pass.input };
        return [input, ...pass.layers.flatMap((frame, i) => stages(frame, offset, i + 1))];
    });
}

export function title(step: Moment): string {
    const prefix = `Токен ${String(step.offset + 1)}`;
    if (step.phase === "input") {
        return `${prefix} · вход`;
    }
    const phase = step.phase === "middle" ? "после внимания" : "выход";
    return `${prefix} · слой ${String(step.layer)} · ${phase}`;
}

export function counterpart(run: Run, step: Moment): Reading | undefined {
    const pass = run.passes[step.offset];
    return step.phase === "input" ? pass?.input : pass?.layers[step.layer - 1]?.[step.phase];
}

// Запись продолжит пополняться после паузы. Массивы внимания не меняются,
// но финальная оценка добавляется в каждое чтение только на выходе прохода.
function freeze(pass: Pass): Pass {
    const layers = pass.layers.map((frame) => {
        const layer = { ...frame, before: { ...frame.before } };
        if (frame.middle) {
            layer.middle = { ...frame.middle };
        }
        if (frame.end) {
            layer.end = { ...frame.end };
        }
        return layer;
    });
    return { ...pass, input: { ...pass.input }, layers };
}

export function checkpoint(run: Run, position: number, id: number): Bookmark {
    return { id, position, run: { ...run, passes: run.passes.map(freeze) } };
}

export function interventions(steps: Moment[], run: Run): string[] {
    return steps.map((step) => {
        const frame = run.passes[step.offset]?.layers[step.layer - 1];
        const tags: string[] = [];
        if (step.phase === "middle" && run.disabled_layer === step.layer && run.disabled_head) {
            tags.push(`отключена голова ${String(run.disabled_head)}`);
        }
        if (step.phase === "end" && frame) {
            tags.push(...changes(frame));
        }
        return tags.join(" · ");
    });
}

function changes(frame: Frame): string[] {
    const tags: string[] = [];
    if (frame.bypass === true) {
        tags.push("пропуск слоя");
    }
    if (frame.patched === true) {
        tags.push("перенос состояния");
    }
    if (frame.edit) {
        const { neuron, before, after } = frame.edit;
        tags.push(`нейрон № ${String(neuron)}: ${String(before)} → ${String(after)}`);
    }
    return tags;
}
