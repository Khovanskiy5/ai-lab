import type { Ref } from "vue";

export const STEPS = 50;
const WIDTH = 700;
const SPAN = 620;

export interface Scale {
    left: number;
    bottom: number;
    height: number;
    steps: number;
    ceiling: number;
}

export function horizontal(scale: Scale, step: number): number {
    return scale.left + (SPAN * step) / Math.max(1, scale.steps);
}
export function vertical(scale: Scale, value: number): number {
    return scale.bottom - (scale.height * value) / Math.max(1, scale.ceiling);
}
function locate(scale: Scale, event: MouseEvent): number {
    if (!(event.currentTarget instanceof SVGSVGElement)) {
        return 0;
    }
    const box = event.currentTarget.getBoundingClientRect();
    const pixel = ((event.clientX - box.left) * WIDTH) / box.width;
    return Math.max(
        0,
        Math.min(scale.steps, Math.round(((pixel - scale.left) * scale.steps) / SPAN)),
    );
}
export function points(scale: Scale, values: number[]): string {
    return values
        .map((value, index) => [horizontal(scale, index), vertical(scale, value)].join(","))
        .join(" ");
}
export function entry<T>(values: T[], index: number): T {
    const value = values[index];
    if (value === undefined) {
        throw new RangeError(`Нет данных для шага ${String(index)}`);
    }
    return value;
}

interface Interaction {
    preview: (event: PointerEvent) => void;
    choose: (event: PointerEvent) => void;
    clear: () => void;
}
export function interact(
    scale: Ref<Scale>,
    step: Ref<number>,
    hover: Ref<number | undefined>,
): Interaction {
    function preview(event: PointerEvent): void {
        hover.value = locate(scale.value, event);
    }
    function clear(): void {
        hover.value = undefined;
    }
    function choose(event: PointerEvent): void {
        step.value = locate(scale.value, event);
    }
    return { preview, clear, choose };
}
