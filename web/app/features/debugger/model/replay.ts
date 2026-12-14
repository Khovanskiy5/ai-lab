import { computed, type ComputedRef, type Ref, shallowRef, watch } from "vue";

import type { Run } from "../../../contracts/trace";
import type { Moment } from "./history";
import type { Send, State } from "./state";

interface Plan {
    source: Run;
    target: Moment;
}
interface Replay {
    branch: (source: Run, target: Moment) => void;
    replaying: ComputedRef<boolean>;
    cancel: () => void;
}

export function reason(source: Run, target: Moment): string {
    if (source.patch_layer) {
        return "Для повтора с переносом нужен исходный донор. Выберите запись без переноса.";
    }
    if (!target.layer) {
        return "Выберите слой, чтобы остановиться перед его MLP.";
    }
    if (!source.passes[target.offset]?.layers[target.layer - 1]?.middle) {
        return "В пропущенном слое нет MLP для правки.";
    }
    return "";
}

function prepare(state: State, run: Run): void {
    state.auto.value = false;
    state.prompt.value = run.prompt;
    state.limit.value = run.limit;
    state.disabled_layer.value = run.disabled_layer;
    state.disabled_head.value = run.disabled_head;
    state.patch_layer.value = 0;
    state.inspecting.value = false;
}

function matches(state: State, source: Run): boolean {
    const offset = state.selected_pass.value;
    const original = source.passes[offset]?.token_ids;
    return original !== undefined && original.join() === state.current.value?.token_ids.join();
}

function repeat(state: State, send: Send, source: Run): void {
    const offset = state.selected_pass.value;
    const layer = state.selected_layer.value;
    const edit = source.passes[offset]?.layers[layer - 1]?.edit;
    if (edit && state.frame.value?.middle && state.frame.value.end === undefined) {
        send("edit", { neuron: edit.neuron, value: edit.after });
    } else {
        send("step");
    }
}

// Используем те же реальные остановки PyTorch, что и при нажатии F10.
// До развилки повторяем прежние правки, саму выбранную активацию оставляем нетронутой.
function advance(state: State, send: Send, { source, target }: Plan): boolean {
    const offset = state.selected_pass.value;
    const layer = state.selected_layer.value;
    if (!matches(state, source)) {
        state.status.value = "Пауза · вход разошёлся с записью, автоматический повтор прерван";
        return false;
    }
    if (offset === target.offset && layer === target.layer) {
        return false;
    }
    repeat(state, send, source);
    state.paused.value = false;
    state.status.value = `Повтор · токен ${String(offset + 1)} · слой ${String(layer)}`;
    return true;
}

function available(state: State): boolean {
    return state.connected.value && !state.busy.value && !state.lab_pending.value;
}

function listen(state: State, send: Send, jump: () => void, plan: Ref<Plan | undefined>): void {
    const { busy, stopping, paused } = state;
    watch([busy, stopping, paused], () => {
        if (!busy.value || stopping.value) {
            plan.value = undefined;
        } else if (paused.value && plan.value) {
            jump();
            if (!advance(state, send, plan.value)) {
                plan.value = undefined;
            }
        }
    });
}

export function replay(
    state: State,
    send: Send,
    start: (step: boolean) => void,
    jump: () => void,
): Replay {
    const plan = shallowRef<Plan>();
    function cancel(): void {
        plan.value = undefined;
    }
    function branch(source: Run, target: Moment): void {
        if (!available(state) || reason(source, target)) {
            return;
        }
        prepare(state, source);
        plan.value = { source, target };
        start(true);
    }
    listen(state, send, jump, plan);
    return { branch, cancel, replaying: computed(() => Boolean(plan.value)) };
}
