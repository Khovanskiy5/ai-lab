import { reactive, type Ref, toRefs } from "vue";

import { horizontal, vertical } from "./projection";

const initial = { yaw: -15, pitch: 28 };
const threshold = 5;
interface View {
    yaw: number;
    pitch: number;
}
interface Drag extends View {
    x: number;
    y: number;
    pointer: number;
}
function clamp(value: number, limit: number): number {
    return Math.max(-limit, Math.min(limit, Math.round(value)));
}
function turn(view: View & { hasMoved: boolean }, drag: Drag, event: PointerEvent): void {
    const x = event.clientX - drag.x;
    const y = event.clientY - drag.y;
    if (!view.hasMoved && Math.hypot(x, y) < threshold) {
        return;
    }
    view.hasMoved = true;
    view.yaw = clamp(drag.yaw + x, horizontal);
    view.pitch = clamp(drag.pitch + y, vertical);
}
interface Camera {
    yaw: Ref<number>;
    pitch: Ref<number>;
    hasMoved: Ref<boolean>;
    start: (event: PointerEvent) => void;
    move: (event: PointerEvent) => void;
    stop: (event: PointerEvent) => void;
    reset: () => void;
}
function eligible(event: PointerEvent): event is PointerEvent & { target: Element } {
    return event.isPrimary && event.button === 0 && event.target instanceof Element;
}
export function rotation(): Camera {
    const view = reactive({ ...initial, hasMoved: false });
    let drag: Drag | undefined;
    function start(event: PointerEvent): void {
        if (!eligible(event)) {
            return;
        }
        event.target.setPointerCapture(event.pointerId);
        view.hasMoved = false;
        drag = { ...view, x: event.clientX, y: event.clientY, pointer: event.pointerId };
    }
    function move(event: PointerEvent): void {
        if (drag?.pointer === event.pointerId) {
            turn(view, drag, event);
        }
    }
    function stop(event: PointerEvent): void {
        drag = drag?.pointer === event.pointerId ? undefined : drag;
    }
    function reset(): void {
        Object.assign(view, initial);
    }
    return { ...toRefs(view), start, move, stop, reset };
}
